# CCReimbursement Fuel Report — Server-Side PDF Implementation Spec

## Why this architecture

FileMaker Server has no WebViewer (no browser engine, no DOM), so the usual ProofKit
approach — a React app rendered in a WebViewer — can't run unattended on a schedule.
The one MBS component that *is* server-safe for the hard part of this job is its
**JavaScript** component (`JS.*`), which runs a headless Duktape JS engine with no
WebViewer dependency. The reconciliation logic (batch/epos/card/date-window
matching, with the non-unique/recycled-batch-number handling) isn't something plain
FileMaker relationships can express cleanly, so that stays in JS regardless of how
the PDF itself gets produced.

**For turning the result into a PDF, native FileMaker wins over DynaPDF.**
`Save Records as PDF` runs headless on FileMaker Server (it uses the layout's print
engine, not a WebViewer, so the "no WebViewer on Server" problem that rules out the
React/ProofKit path doesn't apply here) and needs no extra MBS license tier.
DynaPDF is a fallback if the report ever needs pixel-level control a native layout
can't give you (exact rounded badges, hairline rules in unusual places) — noted at
the bottom of this doc — but it's more code to write and maintain for no benefit
if a native layout gets you the same look.

## Pipeline

```
FileMaker Server schedule
  └─ ExecuteSQL: pull CCReimbursement + Transaction rows (date-ranged)
       └─ Build JSON for both arrays
            └─ MBS JS.New → JS.AddFunction(ccreimbursement-report.js source)
                 └─ JS.CallFunction("buildReconciliationReport", jsonArgs)
                      └─ JSON result: invoices → batches → cards → transactions
                           └─ Loop the JSON, writing one staging-table
                              record per report line (invoice header,
                              batch header, card header, transaction row)
                                └─ Save Records as PDF against a List View
                                   layout over the staging table's found set
                                     → email or drop in server folder
```

## What's been built and verified (this session)

- `ccreimbursement-report.js` — the reconciliation engine, plain ES5 (Duktape-safe),
  zero dependencies. Exports `buildReconciliationReport(input)`.
- `test-golden.js` — a test suite built from **real rows pulled live from
  PBSalesForce** via ProofKit's `execute_filemaker_sql`, not synthetic data:
  - **Positive fixture**: CC Invoice `2627124007`, batch `25`, epos `9910232397`,
    7 card-type rows (MasterCard, Visa, Avcard CoBrand, MasterCard Fleet, American
    Express, Avcard, Visa Purch) against their 13 real Transaction rows. Every
    card's `cSaleCount`/`cGross` reconciles exactly against the matched
    transactions — hand-verified before the test was written, then confirmed by
    the engine.
  - **Negative control**: CC Invoice `2627056033`, batch `65`, epos `9910232397`,
    American Express, `cSaleCount=2`. Confirmed via SQL that **zero** Transaction
    rows currently exist for that batch+epos+card combo. The engine correctly
    reports `matched: false, actualCount: 0` instead of fabricating a match —
    proof the "no match" indicator in the original report will fire correctly on
    real data gaps, not just in theory.
  - All 13 assertions pass (`node test-golden.js`).
- `report-preview.html` — visual sanity check rendering the engine's JSON output
  as a styled table (hierarchy, match/no-match badges), so the grouping can be
  eyeballed before anyone builds the staging table/layout. **This HTML is not
  the deliverable format** — it's scaffolding to confirm the shape is right.

## Field mapping confirmed against live data

| CCReimbursement field | Transaction field | Role |
|---|---|---|
| `cRefdocNo` | — | "CC Invoice #" (top grouping level, e.g. `2627124007`) |
| `cBatchNo` | `Batch Nbr` | batch join key |
| `cEpos` | `Epos Nbr` | epos join key |
| `dBatchDate` | `Trans Date` | must be within 10 days (both directions) |
| `nCardType` | `Card Type` | **not stated in the original request, but required in practice** — see below |
| `cSaleCount` | (count of matched rows) | expected transaction count |
| `cGross` (stored negative) | sum of `Trans Amt` | expected dollar total; compare `abs(cGross)` to the sum |
| `cProcFee` | sum of `Charges _ Fees` | not required for the match check, but rolls up the same way |
| `cNet` | sum of `Customer Net` | ditto |

**Important addition beyond the original three join keys:** the same `cBatchNo` +
`cEpos` pair is shared by *multiple* CCReimbursement rows — one per card type (see
the 7-row cluster above, all sharing batch `25` / epos `9910232397`). Matching on
just batch+epos+date would merge all seven card types' transactions into one
undifferentiated pool. The engine also matches on **normalized card type**
(`CCReimbursement::nCardType` code, e.g. `"MASTERCRD"`, mapped to the same display
name FileMaker uses in `Transaction::Card Type`, e.g. `"MasterCard"`). This is an
assumption worth confirming with whoever owns the source data, though the live
7-for-7 exact reconciliation makes it very likely correct.

Card type codes mapped so far (extend `CARD_TYPE_MAP` in the engine if more turn
up): `DISCOVER`→Discover, `MASTERCRD`→MasterCard, `VISA`→Visa, `AMEX`→American
Express, `VISA PUR`→Visa Purch, `VISA FLT`→Visa Fleet, `MULTI`→MultiService,
`AVCARD`→Avcard, `AVCARDCOB`→Avcard CoBrand, `MC FLEET`→MasterCard Fleet,
`BRANDED`→Synchrony Branded, `WEX P66`→WEX P66. Anything unmapped falls back to a
safe title-case that won't corrupt already-correct display names.

**Non-uniqueness handling** (per your note that "the epos and batch numbers don't
necessarily make the match unique"): batch numbers recycle across cycles/months —
e.g. batch `33` shows up on 6/7, 6/14, 6/21, 6/28 with completely different
transactions each time. The engine resolves this with two phases per
CCReimbursement row: (1) prefer transactions whose date exactly equals
`dBatchDate`, if the count/sum reconcile; (2) otherwise widen to the ±10-day
window and greedily claim the closest-dated unclaimed transactions up to
`cSaleCount`. Every transaction can only be claimed once, so earlier cycles don't
steal a later cycle's rows.

**"CC Invoice" date**: there's no separate invoice-date field on CCReimbursement.
The attached sample report shows the invoice date as one day after the latest
batch date underneath it (batches on 7/14 → invoice dated 7/15). The engine
reproduces that as `max(batchDate in group) + 1 day`. Flag if that's wrong —
there may be a real invoice-date field elsewhere (e.g. on a parent table) that
should be used instead.

## Open items to confirm before building the drawing/export script

1. **Card-type join key** — confirmed as very likely correct by live data, but
   worth a sign-off since it's an addition to your stated rules.
2. **"Transaction Data" tab** — the attached PDF has a second tab we haven't seen
   the layout of. The engine already emits `flatTransactions` (every transaction,
   matched or not, annotated with `matched: true/false`) which should cover it,
   but the exact columns/sort order for that tab need a look at page 2+ of a PDF
   that actually shows it, or a description of what should be on it. With the
   native-layout approach this just means a second staging table (or a second
   layout over the same one, filtered) and a second `Save Records as PDF` call —
   or both tabs' worth of rows can be appended into one PDF back-to-back.
3. **Report scope/trigger** — one PDF per CC Invoice, one per date range, per
   site? The engine takes whatever CCReimbursement/Transaction rows you feed it
   and groups them, so scope is just a matter of what SQL WHERE clause the
   FileMaker script uses before calling `buildReconciliationReport`.

## Staging table for the native-layout approach (recommended)

Create a table (e.g. `ReportLine`) that gets cleared and repopulated each run
(scope by a `RunID` if you want to keep history instead of clearing). One record
per line the PDF should show, **already in display order** — since the JS engine
already walks the tree in the right order, a plain `SortOrder` field (just an
incrementing counter as you loop and create records) is enough; no need for
FileMaker's leading/trailing sub-summary parts or sorted break fields at all.

| Field | Purpose |
|---|---|
| `RunID` | scopes one export's rows if you keep history instead of deleting between runs |
| `SortOrder` | integer, increments as the loop creates records — this alone defines row order on the layout |
| `RowType` | `"invoice"` \| `"batch"` \| `"card"` \| `"transaction"` — drives conditional formatting |
| `IndentLevel` | 0–3, used by a calculation to left-pad `DisplayLabel` |
| `DisplayLabel` | pre-formatted left-column text, e.g. `"CC Invoice # 2627124007"`, `"Batch # 25  ✓ match"`, `"MasterCard"`, `"6/24/2026  000614"` |
| `DateOrEpos` | batch date at batch-row level, epos/tail # elsewhere |
| `TxnCount` | count column |
| `Gross`, `ProcFee`, `Net` | currency columns (number fields, formatted on the layout) |
| `GallonsNote` | e.g. `"14.3 gal"`, blank except on transaction rows |
| `Matched` | 1/0 — drives the green/red match badge via conditional formatting |

Build one List View layout over `ReportLine`, sorted by `SortOrder`, **Body part
only** (no sub-summary parts needed — the pre-flattening already did that job).
Conditional formatting rules keyed on `RowType`/`Matched` reproduce the shading
and badges (invoice rows: dark background + white bold text; batch rows: light
shading + bold; card rows: green/red badge; transaction rows: smaller/muted
text). Then:

```
# Runs on FileMaker Server schedule
Set Variable [ $reimb ; ExecuteSQL(...) → JSON array, shape per field-mapping table above ]
Set Variable [ $txns  ; ExecuteSQL(...) → JSON array, shape per field-mapping table above ]
Set Variable [ $args  ; JSONSetElement("{}"; "reimbursements"; $reimb; JSONArray; "transactions"; $txns; JSONArray) ]
Set Variable [ $env    ; MBS("JS.New") ]
Set Variable [ $ok     ; MBS("JS.AddFunction"; $env; $jsSource) ]   # $jsSource = ccreimbursement-report.js contents
Set Variable [ $result ; MBS("JS.CallFunction"; $env; "buildReconciliationReport"; $args) ]
MBS("JS.Release"; $env)
Set Variable [ $report ; JSONParse($result) ]

Go to Layout [ ReportLine ]
Enter Find Mode / Delete All Records [ scoped to prior RunID, if reusing the table ]
# Loop $report.invoices → .batches → .cards → .transactions:
#   New Record; Set Field [ RowType ; ... ] ; Set Field [ DisplayLabel ; ... ] ; etc.
#   increment a $sortOrder variable each time

Perform Find [ this run's RunID ]  # if scoping by RunID
Sort Records [ SortOrder, ascending ]
Save Records as PDF [ Records being browsed ; "output.pdf" ]
```

The staging-table population loop and the layout's conditional formatting rules
have to be built in FileMaker's script/layout editors — that's outside what can be
authored/tested through this session's tools. The JSON this engine produces is
shaped so that loop is a straightforward tree-walk with no further data logic
needed: one `New Record` + a handful of `Set Field` calls per node.

## DynaPDF fallback (only if the native layout can't match the look closely enough)

DynaPDF draws PDF pages programmatically (text, tables, lines, fonts) rather than
rendering HTML/CSS — there's no HTML→PDF function in it, so it's a from-scratch
drawing API, not a shortcut. MonkeyBread's own guidance for server PDF generation
is "build the layout in DynaPDF." Building from scratch (not importing existing
PDFs) only needs a DynaPDF Lite license per their docs. Use this path only if
conditional formatting on a native layout genuinely can't reproduce a required
visual detail — it's meaningfully more code to write and maintain (manual text
positioning, manual page-break tracking, manual table borders) for a look native
layouts can usually get close enough to.

## Files delivered

- `ccreimbursement-report.js` — the engine (drop into MBS `JS.AddFunction` as-is)
- `test-golden.js` — run with `node test-golden.js`; all assertions pass against
  live-pulled data
- `report-preview.html` — visual check of the output shape
