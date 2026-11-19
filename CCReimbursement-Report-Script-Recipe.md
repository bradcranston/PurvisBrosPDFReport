# "Build CCReimbursement Report" — script recipe

Build this in Script Workspace as a new script called **Build CCReimbursement Report**.
Every calculation below is copy-paste-ready into that step's Specify Calculation
dialog. Field references assume the `ReportLine` table you just created by hand.

Adjust the two `ExecuteSQL` WHERE clauses (marked below) to scope the date
range / site you want in the report — everything else works unchanged once that's
set.

---

## Part 1 — pull the data and call the JS engine

```
# Step: Comment
CCReimbursement Report — pull data, run reconciliation, populate ReportLine, export PDF

# Step: Set Variable
Name:        $runID
Calculation: GetAsText ( Get ( CurrentTimeStamp ) )

# Step: Comment
--- Pull CCReimbursement rows (adjust WHERE clause for your date range/site) ---

# Step: Set Variable
Name:        $reimbRows
Calculation:
ExecuteSQL (
  "SELECT cRefdocNo, cBatchNo, cEpos, dBatchDate, nCardType, cSaleCount, cGross, cProcFee, cNet, transId
   FROM CCReimbursement
   WHERE dBatchDate BETWEEN ? AND ?" ;
  Char ( 31 ) ; Char ( 30 ) ;
  "2026-01-01" ; "2026-12-31"
)

# Step: Set Variable
Name:        $reimbRows
Calculation: Substitute ( $reimbRows ; Char ( 30 ) ; Char ( 13 ) )
# Converts our row separator into a real Return so GetValue/ValueCount can
# split on it. Safe to do in one global pass because Char(30) never appears
# inside real field data (unlike Char(13) — see correction below).

# Step: Set Variable
Name:        $reimbursementsJSON
Calculation: "[]"

# Step: Set Variable
Name:        $i
Calculation: 1

# Step: Loop
  # Step: Exit Loop If
  Calculation: $i > ValueCount ( $reimbRows )

  # Step: Set Variable
  Name:        $row
  Calculation: GetValue ( $reimbRows ; $i )

  # Step: Set Variable
  Name:        $cols
  Calculation: Substitute ( $row ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ; [ Char ( 31 ) ; Char ( 13 ) ] )
  # NOTE: REQUIRED, not optional — MiddleValues/GetValue only ever split on
  # return characters, never on Char(31). Without this substitution, every
  # MiddleValues($row;N;1) call below silently returns the ENTIRE row string
  # for N=1 and "" for every other N, because $row has no real returns in it
  # (confirmed live 2026-08-03: this is exactly what happened before this fix).
  # ALSO REQUIRED: stripping Char(13)/Char(10) first — confirmed live 2026-08-03
  # that ExecuteSQL returns some text columns (not all — e.g. Invoice Nbr was
  # clean, but CC Invoice #, Batch Nbr, Epos Nbr, Trans Date, Product, Trans Id
  # all had it) with a stray embedded CR baked into the value itself.
  #
  # CORRECTION 2026-08-05 (v1): originally used a literal typed "¶" character
  # (both here and as ExecuteSQL's row separator) instead of a function call.
  # That worked in one earlier manual test, but after round-tripping through
  # the generated fmxmlsnippet XML clipboard paste, the literal "¶" was NOT
  # recognized as a real Return by GetValue/ValueCount/MiddleValues — the
  # entire multi-row ExecuteSQL result collapsed into a single "row".
  #
  # CORRECTION 2026-08-05 (v2): switching straight to Char(13) as the row
  # separator (fix v1's replacement) was ALSO wrong, for a different reason:
  # Char(13) is exactly the character that leaks into text columns as the
  # artifact described two paragraphs up, so using it as our own row
  # separator made every leaked artifact CR look like a row boundary,
  # corrupting field alignment again (confirmed live 2026-08-05 — every text
  # field came back with a trailing \r baked in). Fixed by using Char(30)
  # (row) / Char(31) (field) — ASCII control characters that never occur in
  # real transaction data — as the ExecuteSQL separators, then converting
  # Char(30) to a real Char(13) in one global pass (safe, since Char(30) is
  # never a leaked artifact) before looping with GetValue.

  # Step: Set Variable
  Name:        $rowObj
  Calculation:
  JSONSetElement ( "{}" ;
    [ "refdocNo"  ; MiddleValues ( $cols ; 1 ; 1 ) ; JSONString ] ;
    [ "batchNo"   ; MiddleValues ( $cols ; 2 ; 1 ) ; JSONString ] ;
    [ "epos"      ; MiddleValues ( $cols ; 3 ; 1 ) ; JSONString ] ;
    [ "batchDate" ; MiddleValues ( $cols ; 4 ; 1 ) ; JSONString ] ;
    [ "cardType"  ; MiddleValues ( $cols ; 5 ; 1 ) ; JSONString ] ;
    [ "saleCount" ; MiddleValues ( $cols ; 6 ; 1 ) ; JSONNumber ] ;
    [ "gross"     ; MiddleValues ( $cols ; 7 ; 1 ) ; JSONNumber ] ;
    [ "procFee"   ; MiddleValues ( $cols ; 8 ; 1 ) ; JSONNumber ] ;
    [ "net"       ; MiddleValues ( $cols ; 9 ; 1 ) ; JSONNumber ] ;
    [ "id"        ; MiddleValues ( $cols ; 10 ; 1 ) ; JSONString ]
  )

  # Step: Set Variable
  Name:        $reimbursementsJSON
  Calculation: JSONSetElement ( $reimbursementsJSON ; "[" & ( $i - 1 ) & "]" ; $rowObj ; JSONObject )

  # Step: Set Variable
  Name:        $i
  Calculation: $i + 1
# Step: End Loop

# Step: Comment
--- Pull Transaction rows (same date range) ---

# Step: Set Variable
Name:        $txnRows
Calculation:
ExecuteSQL (
  "SELECT \"Trans Date\", \"Batch Nbr\", \"Epos Nbr\", \"Invoice Nbr\", \"Card Type\", \"Trans Id\", \"Aviation Tail\", \"Product\", \"Trans Amt\", \"Charges _ Fees\", \"Customer Net\", \"Gallons\"
   FROM \"Transaction\"" ;
  Char ( 31 ) ; Char ( 30 )
)
# NOTE: Transaction dates are stored "M/D/YYYY" as text — filter in FileMaker
# after parsing, or widen this SELECT and let the JS engine's own date-window
# matching do the filtering (it already handles this format).

# Step: Set Variable
Name:        $txnRows
Calculation: Substitute ( $txnRows ; Char ( 30 ) ; Char ( 13 ) )
# Same reason as the $reimbRows conversion above — see correction note.

# Step: Set Variable
Name:        $transactionsJSON
Calculation: "[]"

# Step: Set Variable
Name:        $j
Calculation: 1

# Step: Loop
  # Step: Exit Loop If
  Calculation: $j > ValueCount ( $txnRows )

  # Step: Set Variable
  Name:        $trow
  Calculation: GetValue ( $txnRows ; $j )

  # Step: Set Variable
  Name:        $tcols
  Calculation: Substitute ( $trow ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ; [ Char ( 31 ) ; Char ( 13 ) ] )
  # NOTE: same reason as $cols above — required before any MiddleValues call.
  # Use Char(31)->Char(13), not "|" or a typed "¶" literal — see correction above.

  # Step: Set Variable
  Name:        $trowObj
  Calculation:
  JSONSetElement ( "{}" ;
    [ "transDate"    ; MiddleValues ( $tcols ; 1 ; 1 )  ; JSONString ] ;
    [ "batchNbr"     ; MiddleValues ( $tcols ; 2 ; 1 )  ; JSONString ] ;
    [ "eposNbr"      ; MiddleValues ( $tcols ; 3 ; 1 )  ; JSONString ] ;
    [ "invoiceNbr"   ; MiddleValues ( $tcols ; 4 ; 1 )  ; JSONString ] ;
    [ "cardType"     ; MiddleValues ( $tcols ; 5 ; 1 )  ; JSONString ] ;
    [ "transId"      ; MiddleValues ( $tcols ; 6 ; 1 )  ; JSONString ] ;
    [ "aviationTail" ; MiddleValues ( $tcols ; 7 ; 1 )  ; JSONString ] ;
    [ "product"      ; MiddleValues ( $tcols ; 8 ; 1 )  ; JSONString ] ;
    [ "transAmt"     ; MiddleValues ( $tcols ; 9 ; 1 )  ; JSONNumber ] ;
    [ "chargesFees"  ; MiddleValues ( $tcols ; 10 ; 1 ) ; JSONNumber ] ;
    [ "customerNet"  ; MiddleValues ( $tcols ; 11 ; 1 ) ; JSONNumber ] ;
    [ "gallons"      ; MiddleValues ( $tcols ; 12 ; 1 ) ; JSONNumber ]
  )

  # Step: Set Variable
  Name:        $transactionsJSON
  Calculation: JSONSetElement ( $transactionsJSON ; "[" & ( $j - 1 ) & "]" ; $trowObj ; JSONObject )

  # Step: Set Variable
  Name:        $j
  Calculation: $j + 1
# Step: End Loop

# Step: Comment
--- Run the reconciliation engine via MBS JS ---

# Step: Set Variable
Name:        $args
Calculation:
JSONSetElement ( "{}" ;
  [ "reimbursements" ; $reimbursementsJSON ; JSONArray ] ;
  [ "transactions"   ; $transactionsJSON   ; JSONArray ]
)

# Step: Set Variable
Name:        $jsSource
Calculation: MBS ( "Text.ReadTextFile" ; "/path/to/ccreimbursement-report.js" ; "UTF-8" )
# NOTE: put the actual server-accessible path to ccreimbursement-report.js here.

# Step: Set Variable
Name:        $env
Calculation: MBS ( "JS.New" )

# Step: Set Variable
Name:        $evalOk
Calculation: MBS ( "JS.Evaluate" ; $env ; $jsSource )
# NOTE: NOT JS.AddFunction — that expects a single function-literal string as
# its 3rd param and registers it under an explicit Name (4 total args:
# JSRef, Name, JavaScript, plus the selector itself). ccreimbursement-report.js
# is a whole script (an IIFE that assigns `global.buildReconciliationReport`
# as a side effect), so it must be run with JS.Evaluate ( JSRef ; JavaScript ),
# which executes arbitrary JS in the environment. JS.CallFunction below then
# finds buildReconciliationReport because JS.Evaluate already defined it globally.

# Step: Set Variable
Name:        $result
Calculation: MBS ( "JS.CallFunction" ; $env ; "buildReconciliationReport" ; $args )

# Step: Set Variable
Name:        $releaseOk
Calculation: MBS ( "JS.Release" ; $env )

# Step: Set Variable
Name:        $report
Calculation: $result
# $result is already JSON text — JSONGetElement works directly on it,
# no separate "parse" step exists or is needed in FileMaker.
```

---

## Part 2 — walk the JSON into ReportLine records

Every text value pulled out of `$report` via `JSONGetElement` is wrapped in
`Substitute ( ... ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )` before being
written to a `ReportLine` field. **Correction 2026-08-05:** confirmed live
that text fields sourced from raw `ExecuteSQL` passthrough (refdocNo,
batchNo, epos, batchDate, transDate, product, invoiceNbr, aviationTail, etc.)
can carry a stray trailing `Char(13)` all the way through to `$report`, even
with the Part 1 `Char(30)`/`Char(31)` separator fix and its own defensive
Char(13)/Char(10) stripping in place — the exact origin wasn't fully isolated
(likely somewhere in the MBS JS round-trip), so this is a second, defensive
strip at the point of writing to `ReportLine`.

**Do NOT use `Trim()` for this** — first attempt used `Trim()`, which only
strips plain space characters (`Char(32)`) in FileMaker, not Return/Linefeed,
so it silently did nothing here (confirmed live 2026-08-05: the trailing `\r`
was still present, byte-for-byte, after adding `Trim()`). `Substitute()` with
explicit `Char(13)`/`Char(10)` targets is required.

```
# Step: Go to Layout
["ReportLine"]

# Step: Set Variable
Name:        $sortOrder
Calculation: 0

# Step: Set Variable
Name:        $i
Calculation: 0

# Step: Loop
  # Step: Set Variable
  Name:        $invoiceJSON
  Calculation: JSONGetElement ( $report ; "invoices[" & $i & "]" )

  # Step: Exit Loop If
  Calculation: IsEmpty ( $invoiceJSON ) or $invoiceJSON = "?"

  # Step: New Record/Request

  # Step: Set Field [ ReportLine::RunID ]        $runID
  # Step: Set Field [ ReportLine::SortOrder ]    $sortOrder
  # Step: Set Field [ ReportLine::RowType ]      "invoice"
  # Step: Set Field [ ReportLine::IndentLevel ]  0
  # Step: Set Field [ ReportLine::DisplayLabel ] "CC Invoice # " & Substitute ( JSONGetElement ( $invoiceJSON ; "refdocNo" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )
  # Step: Set Field [ ReportLine::DateOrEpos ]   Substitute ( JSONGetElement ( $invoiceJSON ; "invoiceDate" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )
  # Step: Set Field [ ReportLine::TxnCount ]     JSONGetElement ( $invoiceJSON ; "txnCount" )
  # Step: Set Field [ ReportLine::Gross ]        JSONGetElement ( $invoiceJSON ; "gross" )
  # Step: Set Field [ ReportLine::ProcFee ]      JSONGetElement ( $invoiceJSON ; "procFee" )
  # Step: Set Field [ ReportLine::Net ]          JSONGetElement ( $invoiceJSON ; "net" )

  # Step: Set Variable
  Name:        $sortOrder
  Calculation: $sortOrder + 1

  # Step: Set Variable
  Name:        $j
  Calculation: 0

  # Step: Loop
    # Step: Set Variable
    Name:        $batchJSON
    Calculation: JSONGetElement ( $invoiceJSON ; "batches[" & $j & "]" )

    # Step: Exit Loop If
    Calculation: IsEmpty ( $batchJSON ) or $batchJSON = "?"

    # Step: New Record/Request

    # Step: Set Field [ ReportLine::RunID ]        $runID
    # Step: Set Field [ ReportLine::SortOrder ]    $sortOrder
    # Step: Set Field [ ReportLine::RowType ]      "batch"
    # Step: Set Field [ ReportLine::IndentLevel ]  1
    # Step: Set Field [ ReportLine::DisplayLabel ]
      "Batch # " & Substitute ( JSONGetElement ( $batchJSON ; "batchNo" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ) &
      If ( Lower ( Trim ( Substitute ( JSONGetElement ( $batchJSON ; "allMatched" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ) ) ) = "true" ; "  ✓ match" ; "  ✗ no match" )
    # Step: Set Field [ ReportLine::DateOrEpos ]
      Substitute ( JSONGetElement ( $batchJSON ; "batchDate" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ) & "   " & Substitute ( JSONGetElement ( $batchJSON ; "epos" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )
    # Step: Set Field [ ReportLine::TxnCount ]     JSONGetElement ( $batchJSON ; "txnCount" )
    # Step: Set Field [ ReportLine::Gross ]        JSONGetElement ( $batchJSON ; "gross" )
    # Step: Set Field [ ReportLine::ProcFee ]      JSONGetElement ( $batchJSON ; "procFee" )
    # Step: Set Field [ ReportLine::Net ]          JSONGetElement ( $batchJSON ; "net" )
    # Step: Set Field [ ReportLine::Matched ]
      If ( Lower ( Trim ( Substitute ( JSONGetElement ( $batchJSON ; "allMatched" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ) ) ) = "true" ; 1 ; 0 )

    # Step: Set Variable
    Name:        $sortOrder
    Calculation: $sortOrder + 1

    # Step: Set Variable
    Name:        $k
    Calculation: 0

    # Step: Loop
      # Step: Set Variable
      Name:        $cardJSON
      Calculation: JSONGetElement ( $batchJSON ; "cards[" & $k & "]" )

      # Step: Exit Loop If
      Calculation: IsEmpty ( $cardJSON ) or $cardJSON = "?"

      # Step: New Record/Request

      # Step: Set Field [ ReportLine::RunID ]        $runID
      # Step: Set Field [ ReportLine::SortOrder ]    $sortOrder
      # Step: Set Field [ ReportLine::RowType ]      "card"
      # Step: Set Field [ ReportLine::IndentLevel ]  2
      # Step: Set Field [ ReportLine::DisplayLabel ] Substitute ( JSONGetElement ( $cardJSON ; "cardType" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )
      # Step: Set Field [ ReportLine::TxnCount ]     JSONGetElement ( $cardJSON ; "saleCount" )
      # Step: Set Field [ ReportLine::Gross ]        JSONGetElement ( $cardJSON ; "gross" )
      # Step: Set Field [ ReportLine::ProcFee ]      JSONGetElement ( $cardJSON ; "procFee" )
      # Step: Set Field [ ReportLine::Net ]          JSONGetElement ( $cardJSON ; "net" )
      # Step: Set Field [ ReportLine::Matched ]
        If ( Lower ( Trim ( Substitute ( JSONGetElement ( $cardJSON ; "matched" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ) ) ) = "true" ; 1 ; 0 )
      # CORRECTION 2026-08-05: confirmed live that this always evaluated to
      # 0/false ("✗ no match") even on the golden-fixture batch (25/epos
      # 9910232397, invoice 2627124007) where every card's txnCount and
      # dollar totals matched exactly — independently confirmed by
      # inspecting golden-report-output.json directly, which shows the JS
      # engine's own output as JSON `true` for both "matched" and
      # "allMatched" on this fixture. So the algorithm is right; the plain
      # `= "true"` string comparison against JSONGetElement's output isn't
      # matching for some reason not yet isolated (suspected: some
      # combination of the same stray-whitespace/CR pattern already seen
      # elsewhere in this MBS round-trip, and/or case). Made defensive with
      # Substitute/Trim/Lower rather than chasing the exact cause further —
      # not yet re-confirmed live after this fix.

      # Step: Set Variable
      Name:        $sortOrder
      Calculation: $sortOrder + 1

      # Step: Set Variable
      Name:        $m
      Calculation: 0

      # Step: Loop
        # Step: Set Variable
        Name:        $txnJSON
        Calculation: JSONGetElement ( $cardJSON ; "transactions[" & $m & "]" )

        # Step: Exit Loop If
        Calculation: IsEmpty ( $txnJSON ) or $txnJSON = "?"

        # Step: New Record/Request

        # Step: Set Field [ ReportLine::RunID ]        $runID
        # Step: Set Field [ ReportLine::SortOrder ]    $sortOrder
        # Step: Set Field [ ReportLine::RowType ]      "transaction"
        # Step: Set Field [ ReportLine::IndentLevel ]  3
        # Step: Set Field [ ReportLine::DisplayLabel ]
          Substitute ( JSONGetElement ( $txnJSON ; "transDate" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ) & "   " &
          Substitute ( JSONGetElement ( $txnJSON ; "invoiceNbr" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] ) & "   " &
          Substitute ( JSONGetElement ( $txnJSON ; "product" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )
        # Step: Set Field [ ReportLine::DateOrEpos ]   Substitute ( JSONGetElement ( $txnJSON ; "aviationTail" ) ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )
        # Step: Set Field [ ReportLine::Gross ]        JSONGetElement ( $txnJSON ; "transAmt" )
        # Step: Set Field [ ReportLine::ProcFee ]      JSONGetElement ( $txnJSON ; "chargesFees" )
        # Step: Set Field [ ReportLine::Net ]          JSONGetElement ( $txnJSON ; "customerNet" )
        # Step: Set Field [ ReportLine::GallonsNote ]
          If ( not IsEmpty ( JSONGetElement ( $txnJSON ; "gallons" ) ) ;
               JSONGetElement ( $txnJSON ; "gallons" ) & " gal" ; "" )

        # Step: Set Variable
        Name:        $sortOrder
        Calculation: $sortOrder + 1

        # Step: Set Variable
        Name:        $m
        Calculation: $m + 1
      # Step: End Loop

      # Step: Set Variable
      Name:        $k
      Calculation: $k + 1
    # Step: End Loop

    # Step: Set Variable
    Name:        $j
    Calculation: $j + 1
  # Step: End Loop

  # Step: Set Variable
  Name:        $i
  Calculation: $i + 1
# Step: End Loop
```

---

## Part 3 — export

```
# Step: Set Variable
Name:        $pdfFileID
Calculation: Substitute ( $runID ; [ "/" ; "-" ] ; [ ":" ; "-" ] ; [ " " ; "_" ] )
# Colon maps to "-", not "." — a filename with multiple periods (e.g.
# "..._10.33.21_PM.pdf") was suspected of confusing the save step, so keep
# exactly one period total (the ".pdf" extension).
# $runID (GetAsText ( Get ( CurrentTimeStamp ) )) contains "/" and ":" —
# both illegal in file paths on macOS/Windows. Confirmed live 2026-08-05:
# using $runID directly in $pdfPath produced a mangled filename and the
# save failed ("could not be created on this disk"). Keep $runID itself
# unchanged (it's also the ReportLine::RunID match key) — sanitize only
# this separate copy for the filename.

# Step: Set Variable
Name:        $pdfPath
Calculation: Get ( DesktopPath ) & "CCReimbursement_" & $pdfFileID & ".pdf"
# Testing target is the Desktop.

# Step: Perform Find [ embedded query: ReportLine::RunID == $runID ; Restore ]

# Step: Sort Records [ ReportLine::SortOrder, ascending ; Restore ]

# Step: Save Records as PDF
["Records being browsed" ; Output file: $pdfPath ; "Automatically open file" unchecked ]
```

**Correction history 2026-08-05 — the real bug, and several red herrings
chased before finding it:**

The generated fmxmlsnippet XML's `<PDFOptions source="RecordsBeingBrowsed"/>`
(self-closing, no children) produced error `[5]` "Command is invalid" at
runtime. Adding `PDFSaveType`/`Document`/`Security`/`View` children (copied
from a real Copy-exported sample of this step) got past that error, but
introduced a *new*, more misleading one: "could not be created on this
disk" — because that added `Document` block still had
`<Pages AllPages="False"/>` (self-closing, no range values), an incomplete
page-range spec.

That misleading disk-style error led to a long chase down several **wrong**
theories before the real cause was found — worth recording so it isn't
repeated:
- Suspected the filename itself (multiple periods, `Get(UUID)` for
  uniqueness in case a locked stale file was blocking a retry) — ruled out,
  same error with a guaranteed-unique name.
- Suspected `Get(DesktopPath)`'s path format (it returns a bare
  `/Macintosh HD/Users/name/Desktop/` on this machine, no `filemac:` scheme
  prefix as documented) — tried `filemac:` + stripped leading slash, tried
  stripping `/Macintosh HD` entirely — same error every time.
- Suspected macOS's Desktop-folder write permission (TCC) — tried
  `Get(TemporaryPath)` instead, a location outside that protection — **same
  error even there**, which is what finally ruled out both the path-format
  and permissions theories at once.

**The actual fix:** `Document/Pages` needs `AllPages="True"` *with*
`NumberFrom`/`PageRange` calculations populated (`1`/`1`/`1`), even though
`AllPages="True"` should make those values moot — FileMaker's export always
carries them, and the self-closing `AllPages="False"` (no values at all) is
what error was actually about. Confirmed by asking for a real Copy-exported
sample of the step *after* the user got it working by hand in FileMaker,
comparing it against the fabricated XML, and syncing the difference into
`Build-CCReimbursement-Report.fmxmlsnippet.xml`. **General lesson: when a
FileMaker step's exported XML was fabricated (not copied from a real
working example), and it starts throwing runtime errors whose wording
doesn't match the actual defect, don't chase the error message's literal
suggestion (a disk/permissions error here had nothing to do with the disk)
— get a real Copy-exported sample of the step in its working state and diff
against it.** If this step ever needs rebuilding again, prefer specifying it
by hand in FileMaker (Specify Output File → Specify calculation →
`$pdfPath`, then explicitly set the page range to "All pages" in whatever UI
exposes it) over regenerating its XML from scratch.

That completes one run. Records from prior runs stay in `ReportLine` tagged with
their own `RunID` (nothing gets deleted), so you can keep history or add a
cleanup step later (e.g. delete records where `RunID` is older than N days) once
you've confirmed everything looks right — deliberately left out of this recipe so
nothing destructive runs unattended before you've reviewed it.

---

## Helper note: why the `Substitute` step before `MiddleValues` is required

`MiddleValues`, `GetValue`, and `ValueCount` only ever split text on return
characters — never on an arbitrary delimiter like `|`. `$row`/`$trow` are single
lines with no real returns in them, so calling `MiddleValues ( $row ; N ; 1 )`
directly returns the *entire* row string for N=1 and `""` for every other N.
(Confirmed live 2026-08-03 against real data — this was the actual bug the
first end-to-end test run hit.) `$cols` / `$tcols` fix this by converting the
field separator to `Char(13)` first, so `MiddleValues`/`GetValue` can split on
them normally. If your FileMaker version doesn't have `MiddleValues` (added in
FM 19), use `GetValue ( $cols ; N )` instead — `$cols` already has the fix
baked in.

**Separator choice history** (read this before changing any of the separator
characters below):

1. **v1 — typed `¶` literal**, both as the field-separator substitution target
   and as `ExecuteSQL`'s row separator. Worked in one early manual test, but
   failed after round-tripping through the generated fmxmlsnippet XML
   clipboard paste (confirmed live 2026-08-05) — `GetValue`/`MiddleValues`
   didn't recognize the pasted character as a real Return, so the entire
   multi-row `ExecuteSQL` result collapsed into a single "row".
2. **v2 — `Char(13)` function** for both row and field separators (fixing v1's
   paste-encoding problem). This introduced a *different* bug: `ExecuteSQL`
   independently leaks a stray trailing `Char(13)` into several text columns
   (CC Invoice #, Batch Nbr, Epos Nbr, Trans Date, Product, Trans Id, etc. —
   confirmed live 2026-08-03, and again live 2026-08-05 once this collision
   was understood). Using `Char(13)` as our *own* row separator made every
   leaked artifact CR look like a row boundary, corrupting field alignment.
3. **v3 (current) — `Char(30)` for rows, `Char(31)` for fields.** These ASCII
   control characters never occur in real transaction/invoice text, so there's
   no collision with the leaked-CR artifact. `$reimbRows`/`$txnRows` convert
   `Char(30)` to a real `Char(13)` in one global pass immediately after
   `ExecuteSQL` runs (safe, since `Char(30)` is never an artifact) so
   `GetValue`/`ValueCount` can split rows normally; `$cols`/`$tcols` still
   strip any leaked `Char(13)`/`Char(10)` defensively before converting
   `Char(31)` to `Char(13)` for the field-level split.

This assumes none of the pulled fields contain a literal Return, linefeed,
`Char(30)`, or `Char(31)` — true for every field in both SELECTs above (these
are non-printable control characters that don't occur in normal banking/POS
export text).

---

## Before running against production

- Test on a copy of the file first, or scope both `ExecuteSQL` WHERE clauses to a
  tiny date range for the first run so you're only creating a handful of
  `ReportLine` records to eyeball.
- Open the created `ReportLine` records afterward and compare against
  `report-preview.html` for the same data — the values should match exactly.
- Only after that checks out, build the actual print layout (List View over
  `ReportLine`, sorted by `SortOrder`, conditional formatting keyed on `RowType`/
  `Matched` per the design spec) and wire the schedule.
