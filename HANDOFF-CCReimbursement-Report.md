# Handoff: CCReimbursement Fuel Report (server-side scheduled PDF)

Context for picking this project back up in a new session/tool (e.g. Claude Code).
Everything below reflects real, verified work — not assumptions.

## Goal

Build a report from the FileMaker file **PBSalesForce** (connected via ProofKit MCP;
FileMaker Pro 26.0.1, hosted remotely via `fmnet://`, ProofKit 3.1.0 — confirmed
healthy via `troubleshoot_setup`) that reconciles `CCReimbursement` records against
`Transaction` records and renders as a PDF matching the style of an attached sample
(`ErieOttawa_FuelReport_072326.pdf`): a hierarchy of CC Invoice → Batch → Card type →
individual Transactions, with match/no-match indicators and subtotals at each level.

It needs to run **unattended on a FileMaker Server schedule**, which rules out any
WebViewer-based approach (no browser engine on Server) — including the normal
ProofKit React/WebViewer app pattern.

## Architecture decided on

1. **Reconciliation logic → MBS JavaScript component** (`JS.*`, Duktape engine,
   headless, works on Server — unlike WebViewer-based JS). This is the only piece
   complex enough to need real code (non-unique batch/epos matching, ±10-day date
   windows, card-type disambiguation).
2. **PDF output → native FileMaker `Save Records as PDF`**, not MBS DynaPDF.
   Considered DynaPDF first, but it has no HTML→PDF function (MonkeyBread's own
   guidance is "draw it like a canvas"), and native `Save Records as PDF` already
   runs headless on Server with no extra MBS license needed. DynaPDF is documented
   as a fallback only if a native layout can't match some specific visual detail.
3. Bridge between the two: a staging table (`ReportLine`) that the JS engine's JSON
   output gets walked into (one record per report line, pre-sorted), which a plain
   List View layout then prints via `Save Records as PDF`.

## Schema facts (verified live via `execute_filemaker_sql`)

**CCReimbursement** fields used: `cRefdocNo` (= "CC Invoice #"), `cBatchNo`, `cEpos`,
`dBatchDate`, `nCardType` (code, e.g. `"MASTERCRD"`), `cSaleCount`, `cGross` (stored
**negative**), `cProcFee`, `cNet`, `transId`.

**Transaction** fields used: `"Trans Date"` (text, `"M/D/YYYY"` format — NOT a real
date field, doesn't sort/compare correctly with SQL `BETWEEN`; a `CAST(...AS DATE)`
attempt failed with "Field failed date value validation test" on some rows), `"Batch
Nbr"`, `"Epos Nbr"`, `"Invoice Nbr"`, `"Card Type"` (display name, e.g.
`"MasterCard"`), `"Trans Id"`, `"Aviation Tail"`, `"Product"`, `"Trans Amt"`,
`"Charges _ Fees"`, `"Customer Net"`, `"Gallons"`.

**Join rule** (confirmed correct against live data, see golden fixture below):
`cBatchNo` = `Batch Nbr`, `cEpos` = `Epos Nbr`, **plus normalized card type**
(`nCardType` → display name, e.g. `MASTERCRD`→`MasterCard`; **this card-type match
wasn't in the original spec but is required** — the same batch+epos pair is shared
by multiple CCReimbursement rows, one per card type), and `dBatchDate` within 10
days of `Trans Date`. Batch numbers recycle across cycles/months (same batch # shows
up with completely different transactions weeks apart), so date-window + card-type
are both load-bearing, not redundant.

## Golden fixture (real data, hand-verified, used in tests)

**Positive**: CC Invoice `2627124007`, batch `25`, epos `9910232397`, dated
2026-06-24 — 7 CCReimbursement rows (one per card type), all reconciling exactly
against 13 real Transaction rows:
MasterCard 3 txns/$374.92, Visa 3/$246.06, Avcard CoBrand 2/$194.29, MasterCard
Fleet 1/$1389.74, American Express 1/$433.99, Avcard 2/$1168.32, Visa Purch
1/$382.79.

**Negative control**: CC Invoice `2627056033`, batch `65`, epos `9910232397`,
American Express, `cSaleCount=2` — confirmed via SQL that **zero** Transaction rows
currently exist for that exact batch+epos+card combo (real data gap, not a bug).

## Files already built and delivered (in the outputs folder)

- **`ccreimbursement-report.js`** — the reconciliation engine. Plain ES5 (no
  dependencies, Duktape-safe for MBS `JS.AddFunction`). Exports
  `buildReconciliationReport({reimbursements, transactions, options})` →
  `{invoices, unmatchedTransactions, flatTransactions, grandTotal}`. Handles card
  type normalization (`CARD_TYPE_MAP`), date parsing (`"YYYY-MM-DD"` and
  `"M/D/YYYY"`), and the two-phase match (exact-same-day first, then ±10-day
  closest-unclaimed fallback) so recycled batch numbers don't cross-contaminate.
- **`test-golden.js`** — 13 assertions against the golden fixture above, all
  passing (`node test-golden.js`).
- **`report-preview.html`** — visual sanity check of the engine's JSON output.
- **`CCReimbursement-Report-Implementation-Spec.md`** — full architecture doc:
  why native PDF over DynaPDF, field mapping table, `ReportLine` staging table
  field list, layout guidance (Body-part-only List View, conditional formatting
  keyed on `RowType`/`Matched`, no sub-summary parts needed since JS pre-sorts
  everything via `SortOrder`).
- **`CCReimbursement-Report-Script-Recipe.md`** — the full manual script build
  recipe in 3 parts (this is the actual ground-truth reference for the script
  logic; the FileMaker Server section below records what's *actually been built*
  so far, which has since diverged slightly/improved on the recipe).
- **`ReportLine-fields.fmxmlsnippet.xml`** — attempted; see clipboard note below.
- **`Build-CCReimbursement-Report.fmxmlsnippet.xml`** — the full "Build CCReimbursement
  Report" script (all 3 parts, 115 steps), generated 2026-08-03 as real
  `fmxmlsnippet` XML for native copy/paste (Cmd+C in a text editor, Cmd+V into
  Script Workspace) — NOT via ProofKit's clipboard bridge, which is the broken
  path (see below). Includes both MBS fixes (`Text.ReadTextFile`, `JS.Evaluate`).
  Schema reverse-engineered from the open-source `agentic-fm` project's
  step catalog/snippet examples (github.com/petrowsky/agentic-fm), cross-checked
  against real MBS/Claris docs where it touches those steps — but this exact
  file has **not yet been paste-tested against FileMaker 26.0.1**. Test it on a
  copy of the file first. `$startDate`/`$endDate` and the PDF output path
  (`$pdfPath`) are still placeholder literals — edit before a real run.

## Clipboard XML paste — doesn't work, don't retry it

ProofKit's `clipboard_write`/`clipboard_read` tools were tried for both Field
definitions and Script steps. Content round-trips correctly through ProofKit's own
reader, but lands on generic macOS `dyn.*` pasteboard types that FileMaker's Paste
command doesn't recognize — confirmed FileMaker-native copy/paste works fine
(ruling out a general clipboard/OS/permissions issue), so this is isolated to
ProofKit's clipboard bridge itself (marked "experimental" in its own tool
description). User was advised to report it to ProofKit/MonkeyBread. **Don't spend
more time on this path** — go straight to manual script building instead, which is
what's actually in progress now.

## Current build status in FileMaker (as of this handoff)

`ReportLine` table exists with 12 fields, created by hand: `RunID` (text),
`SortOrder` (number), `RowType` (text), `IndentLevel` (number), `DisplayLabel`
(text), `DateOrEpos` (text), `TxnCount` (number), `Gross` (number), `ProcFee`
(number), `Net` (number), `GallonsNote` (text), `Matched` (number).

**Updated 2026-08-03**: Script **"Build CCReimbursement Report"** now contains
all three parts, all 115 steps, built in one shot by deleting the old
hand-built Part 1 and native-clipboard-pasting
`Build-CCReimbursement-Report.fmxmlsnippet.xml` (generated `fmxmlsnippet` XML,
schema verified against a real Copy-exported sample of this exact script) into
Script Workspace. Paste confirmed working by the user. Contents, in order:

**Part 1** — pull data, run reconciliation:
1. `$runID` = `GetAsText ( Get ( CurrentTimestamp ) )`
2. `$startDate` / `$endDate` — currently `"2026-06-20"` / `"2026-06-28"` literals
   for testing; swap to relative calcs later for scheduled/relative runs.
3. `$reimbRows` — `ExecuteSQL` against `CCReimbursement`, bound to
   `$startDate`/`$endDate` via `WHERE dBatchDate BETWEEN ? AND ?`.
4. Loop building `$reimbursementsJSON` via `MiddleValues`.
5. `$txnRows` — `ExecuteSQL` against `"Transaction"`, intentionally unfiltered by date.
6. Loop building `$transactionsJSON` via `MiddleValues`.
7. `$args` = `JSONSetElement` combining both arrays.
8. `$jsSource` = `MBS("Text.ReadTextFile"; "/Users/bradleyjcranstonjr/Documents/Clients/Purvis Bros/Code/PurvisBrosPDFReport/ccreimbursement-report.js"; "UTF-8")`
   — real local path, not a placeholder (will need to change for Server deployment).
9. `$env` = `MBS("JS.New")` → `$evalOk` = `MBS("JS.Evaluate"; $env; $jsSource)` →
   `$result` = `MBS("JS.CallFunction"; $env; "buildReconciliationReport"; $args)` →
   `MBS("JS.Release"; $env)` → `$report` = `$result`.

**Part 2** — walk `$report` into `ReportLine` records: `Go to Layout ["ReportLine"]`,
then four nested loops (`invoices` → `batches` → `cards` → `transactions`), each
doing `New Record/Request` + `Set Field`s + incrementing a shared `$sortOrder`.

**Part 3** — export: `Perform Find` (embedded Query, `ReportLine::RunID == $runID`,
Restore) → `Sort Records` (`SortOrder` ascending) → `Save Records as PDF`
(`$pdfPath`, currently a placeholder literal — must be set to a real path before
a real run).

**Bug found and fixed (2026-08-03), first live test run**: ran the script and
watched `$report` — the JS engine executed fine end-to-end (`JS.Evaluate` +
`JS.CallFunction` both work), but every reconciliation field came back wrong:
`refdocNo` contained the *entire* `|`-joined SQL row, and every other field
(`batchNo`, `epos`, `batchDate`, etc.) was empty/zero. Root cause: `MiddleValues`
(like `GetValue`/`ValueCount`) only ever splits text on return characters, never
on `|` — `$row`/`$trow` are single lines with no real returns in them, so
`MiddleValues ( $row ; N ; 1 )` returned the whole string for N=1 and `""` for
every other N. Fix: added `$cols = Substitute ( $row ; "|" ; "¶" )` (and
`$tcols` for `$trow`) right after fetching each row, and pointed every
`MiddleValues` call at `$cols`/`$tcols` instead of `$row`/`$trow`. Applied in
`Build-CCReimbursement-Report.fmxmlsnippet.xml` (now 117 steps) and
`CCReimbursement-Report-Script-Recipe.md`. **Second bug found in the same live test run**: after the `$cols`/`$tcols` fix,
re-running showed correct field alignment and real numbers, but every raw
text field (`refdocNo`, `batchNo`, `epos`, `batchDate`/`cardTypeRaw`,
`transDate`, `product`, `transId`, `aviationTail` — but notably NOT
`invoiceNbr`) carried a literal trailing `Char(13)` in its value (confirmed by
round-tripping the dialog's JSON output through a parser — it's genuinely
valid, properly-escaped JSON with a real embedded CR in the string, not a
display artifact). Root cause: `ExecuteSQL` is returning some text columns
with a stray embedded CR baked into the value itself, inconsistently by
column. Numeric fields were unaffected only because numeric parsing silently
drops trailing whitespace/CR. Fix: `$cols`/`$tcols` now strip `Char(13)` and
`Char(10)` before the `"|"`→`"¶"` substitution:
`Substitute ( $row ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ; [ "|" ; "¶" ] )`.
Applied in `Build-CCReimbursement-Report.fmxmlsnippet.xml` (still 117 steps)
and the recipe doc. **Not yet re-tested after this fix** — next step is
deleting the current script steps and re-pasting the corrected XML again,
same delete-then-paste workflow that's now worked twice.

**Not yet tested end-to-end** — next immediate step is running the whole script
(or just watching `$report` via a temporary `Show Custom Dialog [ Left ( $report ; 2000 ) ]`
after Part 1) and confirming it matches the golden-fixture numbers above for the
2026-06-20–2026-06-28 window, then checking the `ReportLine` records Part 2
creates against `report-preview.html` for the same data, then confirming Part 3
actually produces a PDF once `$pdfPath` is set to something real.

**Not yet built at all**: the print layout (List View over `ReportLine`, sorted
by `SortOrder`, conditional formatting keyed on `RowType`/`Matched`) and the
Server schedule itself.

**Not yet built at all**: the actual print layout (List View over `ReportLine`,
Body part only — no sub-summary parts needed, sort by `SortOrder`, conditional
formatting keyed on `RowType`/`Matched` for the shading/badges), and the Server
schedule itself.

## Open items needing sign-off / more info (not blockers, just unresolved)

1. **Card-type join key** — very likely correct (proven 7-for-7 on live data) but
   worth a sign-off from whoever owns the source data, since it's an addition
   beyond the three join keys originally specified.
2. **"Transaction Data" tab** — the attached sample PDF has a second tab whose
   layout was never seen (only the tab label). The engine already emits
   `flatTransactions` (every transaction, matched or not, tagged `matched:
   true/false`) which should cover it, but exact columns/sort order are unconfirmed.
3. **Report scope/trigger** — one PDF per CC Invoice vs. a date range vs. per site
   hasn't been decided; right now scope is just whatever the `$startDate`/`$endDate`
   WHERE clause says.
