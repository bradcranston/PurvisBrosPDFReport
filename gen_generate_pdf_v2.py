"""
Rebuild 'Report - Generate PDF' from the LIVE 'Build CCReimbursement Report'.

Only airport-scoping concerns are changed. Everything the working report does --
the $jsError guard, header row, grand total, ProductOrDate split, the Transaction
IS NOT NULL guards that drop the totals record, Commit, Exit Script -- is carried
through untouched.
"""
import re

SRC = "Build-CCReimbursement-Report-LIVE.fmxmlsnippet.xml"
OUT = "Report-Generate-PDF.fmxmlsnippet.xml"

s = open(SRC, encoding="utf-8").read()
head = s[:s.index("<Step ")]
tail_close = "</fmxmlsnippet>\n"
body = s[s.index("<Step "): s.rindex("</fmxmlsnippet>")]
steps = re.findall(r'(<Step .*?\n  </Step>)', body, re.S)
assert len(steps) == 182, len(steps)

def comment(t):
    return ('  <Step enable="True" id="89" name="# (comment)">\n'
            '    <DisableStepCollapsed state="False"/>\n'
            '    <Restore state="False"/>\n'
            f'    <Text>{t}</Text>\n  </Step>')

def setvar(n, c):
    return ('  <Step enable="True" id="141" name="Set Variable">\n'
            '    <DisableStepCollapsed state="False"/>\n    <Value>\n'
            f'      <Calculation><![CDATA[{c}]]></Calculation>\n    </Value>\n'
            '    <Repetition>\n      <Calculation><![CDATA[1]]></Calculation>\n    </Repetition>\n'
            f'    <Name>{n}</Name>\n  </Step>')

def setfield(tbl, fid, fname, calc):
    return ('  <Step enable="True" id="76" name="Set Field">\n'
            '    <DisableStepCollapsed state="False"/>\n'
            f'    <Calculation><![CDATA[{calc}]]></Calculation>\n'
            f'    <Field table="{tbl}" id="{fid}" name="{fname}"/>\n  </Step>')

def gotolayout(lid, name):
    return ('  <Step enable="True" id="6" name="Go to Layout">\n'
            '    <DisableStepCollapsed state="False"/>\n'
            '    <LayoutDestination value="SelectedLayout"/>\n'
            f'    <Layout id="{lid}" name="{name}"/>\n  </Step>')

def findstep(pred):
    for i, st in enumerate(steps):
        if pred(st): return i
    raise LookupError

# ---- A. airport / period / EPOS preamble -----------------------------------
i_start = findstep(lambda st: "<Name>$startDate</Name>" in st)
i_end   = findstep(lambda st: "<Name>$endDate</Name>" in st)
assert i_end == i_start + 1

pre = [
 comment("--- Airport scoping. Parameter {&quot;runID&quot;:&quot;N&quot;} names a ReportRun record; "
         "everything below is derived from it. ---"),
 setvar("$paramRunID", 'JSONGetElement ( Get ( ScriptParameter ) ; "runID" )'),
 setvar("$airportID",  'ExecuteSQL ( "SELECT AirportID FROM ReportRun WHERE RunRecordID = ?" ; "" ; "" ; $paramRunID )'),
 setvar("$airportName",'ExecuteSQL ( "SELECT Name FROM Airport WHERE AirportID = ?" ; "" ; "" ; $airportID )'),
 setvar("$airportSlug",'Substitute ( $airportName ; [ " " ; "_" ] ; [ "/" ; "-" ] ; [ ":" ; "-" ] ; [ "," ; "" ] ; [ "." ; "" ] ; [ Char ( 13 ) ; "" ] ; [ Char ( 10 ) ; "" ] )'),
 setvar("$psRaw",  'ExecuteSQL ( "SELECT PeriodStart FROM ReportRun WHERE RunRecordID = ?" ; "" ; "" ; $paramRunID )'),
 setvar("$peRaw",  'ExecuteSQL ( "SELECT PeriodEnd FROM ReportRun WHERE RunRecordID = ?" ; "" ; "" ; $paramRunID )'),
 setvar("$maxBatch",'ExecuteSQL ( "SELECT MAX(dBatchDate) FROM CCReimbursement" ; "" ; "" )'),
 comment("Never GetAsDate an ISO string: GetAsDate honours the file's date format, so "
         "GetAsDate ( &quot;2026-06-30&quot; ) reads 2026 as a month and errors."),
 setvar("$maxDate",
        'Let ( [ s = Left ( $maxBatch ; 10 ) ] ;\n'
        '  If ( Middle ( s ; 5 ; 1 ) = "-" ;\n'
        '    Date ( Middle ( s ; 6 ; 2 ) ; Middle ( s ; 9 ; 2 ) ; Left ( s ; 4 ) ) ;\n'
        '    Get ( CurrentDate ) )\n)'),
]
ISO = ('Let ( [ s = Left ( ${raw} ; 10 ) ] ;\n'
       '  If ( Length ( s ) = 10 and Middle ( s ; 5 ; 1 ) = "-" ; s ;\n'
       '    Let ( [ d = If ( IsEmpty ( ${raw} ) ; {fallback} ; GetAsDate ( ${raw} ) ) ] ;\n'
       '      Year ( d ) & "-" & Right ( "0" & Month ( d ) ; 2 ) & "-" & Right ( "0" & Day ( d ) ; 2 ) ) )\n)')
steps[i_start] = setvar("$startDate", ISO.format(raw="psRaw", fallback="$maxDate - 6"))
steps[i_end]   = setvar("$endDate",   ISO.format(raw="peRaw", fallback="$maxDate"))

post = [
 comment("--- EPOS numbers for this airport. EffectiveEpos already strips the trailing &quot;A&quot;. ---"),
 setvar("$eposCR",
        'Let ( [\n'
        '  raw = ExecuteSQL ( "SELECT EffectiveEpos FROM Customer WHERE AirportID = ?" ; "" ; Char ( 13 ) ; $airportID ) ;\n'
        '  c   = Substitute ( raw ; Char ( 10 ) ; "" )\n'
        '] ;\n'
        '  If ( Right ( c ; 1 ) = Char ( 13 ) ; Left ( c ; Length ( c ) - 1 ) ; c )\n)'),
 setvar("$eposIn", 'If ( IsEmpty ( $eposCR ) ; "\'\'" ; "\'" & Substitute ( $eposCR ; Char ( 13 ) ; "\',\'" ) & "\'" )'),
]
steps[i_start:i_start] = pre
i_end += len(pre)
steps[i_end+1:i_end+1] = post

# ---- B/C. scope both SQL pulls to this airport's EPOS -----------------------
i = findstep(lambda st: "cRefdocNo" in st and "FROM CCReimbursement" in st)
before = steps[i]
steps[i] = before.replace('WHERE dBatchDate BETWEEN ? AND ?" ;',
                          'WHERE cEpos IN (" & $eposIn & ") AND dBatchDate BETWEEN ? AND ?" ;')
assert steps[i] != before, "reimbursement WHERE not rewritten"

i = findstep(lambda st: 'Charges _ Fees' in st and 'FROM \\"Transaction\\"' in st)
before = steps[i]
steps[i] = before.replace(
    'WHERE \\"Batch Nbr\\" IS NOT NULL AND \\"Epos Nbr\\" IS NOT NULL AND \\"Trans Date\\" IS NOT NULL" ;',
    'WHERE \\"Epos Nbr\\" IN (" & $eposIn & ")\n     AND \\"Batch Nbr\\" IS NOT NULL AND \\"Epos Nbr\\" IS NOT NULL AND \\"Trans Date\\" IS NOT NULL" ;')
assert steps[i] != before, "transaction WHERE not rewritten"

# ---- D. airport-scoped output path -----------------------------------------
i = findstep(lambda st: "<Name>$path</Name>" in st)
steps[i] = setvar("$path",
    'Get ( DesktopPath ) & $airportSlug & "_" & $startDate & "_to_" & $endDate & "_" & Substitute ( $runID ; [ "/" ; "-" ] ; [ ":" ; "-" ] ; [ " " ; "_" ] ) & ".pdf"')

# ---- E. header globals + report layout + write-back -------------------------
i_pdf = findstep(lambda st: 'name="Save Records as PDF"' in st)
steps[i_pdf:i_pdf] = [
 comment("--- Header values for the report layout. $$ globals because a layout cannot see a "
         "script's local variables; the header renders them as &lt;&lt;$$reportAirport&gt;&gt; merge text. ---"),
 setvar("$recipsRaw", 'ExecuteSQL ( "SELECT RecipientsSnapshot FROM ReportRun WHERE RunRecordID = ?" ; "" ; "" ; $paramRunID )'),
 setvar("$$reportAirport", "$airportName"),
 setvar("$$reportPeriod",
        'Let ( [ s = $startDate ; e = $endDate ] ;\n'
        '  GetAsNumber ( Middle ( s ; 6 ; 2 ) ) & "/" & GetAsNumber ( Middle ( s ; 9 ; 2 ) ) & "/" & Left ( s ; 4 )\n'
        '  & "   to   " &\n'
        '  GetAsNumber ( Middle ( e ; 6 ; 2 ) ) & "/" & GetAsNumber ( Middle ( e ; 9 ; 2 ) ) & "/" & Left ( e ; 4 )\n)'),
 setvar("$$reportEpos", 'If ( IsEmpty ( $eposCR ) ; "" ; "EPOS   " & Substitute ( $eposCR ; Char ( 13 ) ; ",   " ) )'),
 setvar("$$reportRecipients",
        'Let ( [ r = If ( Right ( $recipsRaw ; 1 ) = Char ( 13 ) ; Left ( $recipsRaw ; Length ( $recipsRaw ) - 1 ) ; $recipsRaw ) ] ;\n'
        '  Substitute ( r ; Char ( 13 ) ; ",  " )\n)'),
 comment("--- Render through the formatted report layout, not the data-entry one ---"),
 gotolayout(16, "ReportLine - Report"),
]

i_exit = findstep(lambda st: 'name="Exit Script"' in st)
steps[i_exit:i_exit] = [
 comment("--- Record the result on the ReportRun so the queue shows it as generated ---"),
 gotolayout(36, "ReportRun"),
 ('  <Step enable="True" id="28" name="Perform Find">\n'
  '    <DisableStepCollapsed state="False"/>\n    <Restore state="True"/>\n    <Query>\n'
  '      <RequestRow operation="Include">\n        <Criteria>\n'
  '          <Field table="ReportRun" id="31" name="RunRecordID"/>\n'
  '          <Text>==$paramRunID</Text>\n        </Criteria>\n'
  '      </RequestRow>\n    </Query>\n  </Step>'),
 setfield("ReportRun", 34, "PDFPath", "$path"),
 setfield("ReportRun", 35, "Status", 'If ( IsEmpty ( $jsError ) ; "Generated" ; "Error" )'),
 setfield("ReportRun", 33, "DateGenerated", "Get ( CurrentTimestamp )"),
 gotolayout(39, "Report Queue"),
]

out = head + "\n".join(steps) + "\n" + tail_close
open(OUT, "w", encoding="utf-8").write(out)
print("wrote", OUT)
print("steps:", out.count("<Step "), f"(was 182, added {out.count('<Step ') - 182})")
