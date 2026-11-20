"""Generates the fmxmlsnippet files for the 10/28 queue changes:

  Airport-Cue-Reports.fmxmlsnippet.xml         (replaces the old one: now stamps the period)
  Report-Set-Queue-Period.fmxmlsnippet.xml     (new: one period onto every Staged run)
  Report-Generate-All-PDFs.fmxmlsnippet.xml    (new: generate + save every cued report)
  Report-Generate-PDF-Server-Gallons.fmxmlsnippet.xml
                                               (steps to add to Report - Generate PDF (Server))

Paste each into Script Workspace the same way as before: open the .xml in a text
editor, Cmd+A, Cmd+C, then Cmd+V into an empty script.
"""

from xml.sax.saxutils import escape

OUT = "/Users/bradleyjcranstonjr/Documents/Clients/Purvis Bros/Code/PurvisBrosPDFReport/"


def cdata(s):
    return "<![CDATA[" + s + "]]>"


def comment(text):
    return ('  <Step enable="True" id="89" name="# (comment)">\n'
            '    <Restore state="False"/>\n'
            f'    <Text>{escape(text)}</Text>\n'
            '  </Step>\n')


def setvar(name, calc):
    return ('  <Step enable="True" id="141" name="Set Variable">\n'
            f'    <Value>\n      <Calculation>{cdata(calc)}</Calculation>\n    </Value>\n'
            '    <Repetition>\n      <Calculation><![CDATA[1]]></Calculation>\n    </Repetition>\n'
            f'    <Name>{name}</Name>\n'
            '  </Step>\n')


def setfield(table, field, calc):
    return ('  <Step enable="True" id="76" name="Set Field">\n'
            f'    <Calculation>{cdata(calc)}</Calculation>\n'
            f'    <Field table="{table}" id="0" name="{field}"/>\n'
            '  </Step>\n')


def if_(calc):
    return ('  <Step enable="True" id="68" name="If">\n'
            '    <Restore state="False"/>\n'
            f'    <Calculation>{cdata(calc)}</Calculation>\n'
            '  </Step>\n')


def else_():
    return '  <Step enable="True" id="69" name="Else">\n  </Step>\n'


def endif():
    return '  <Step enable="True" id="70" name="End If">\n  </Step>\n'


def loop():
    return ('  <Step enable="True" id="71" name="Loop">\n'
            '    <Restore state="False"/>\n'
            '    <FlushType value="Always"/>\n'
            '  </Step>\n')


def exitloopif(calc):
    return ('  <Step enable="True" id="72" name="Exit Loop If">\n'
            f'    <Calculation>{cdata(calc)}</Calculation>\n'
            '  </Step>\n')


def endloop():
    return '  <Step enable="True" id="75" name="End Loop">\n  </Step>\n'


def exitscript(calc):
    return ('  <Step enable="True" id="103" name="Exit Script">\n'
            f'    <Calculation>{cdata(calc)}</Calculation>\n'
            '  </Step>\n')


def errorcapture(on=True):
    return ('  <Step enable="True" id="86" name="Set Error Capture">\n'
            f'    <Set state="{"True" if on else "False"}"/>\n'
            '  </Step>\n')


def gotolayout(name):
    return ('  <Step enable="True" id="6" name="Go to Layout">\n'
            '    <LayoutDestination value="SelectedLayout"/>\n'
            f'    <Layout id="0" name="{name}"></Layout>\n'
            '    <Animation value=""/>\n'
            '  </Step>\n')


def newrecord():
    return '  <Step enable="True" id="7" name="New Record/Request">\n  </Step>\n'


def commit():
    return ('  <Step enable="True" id="75" name="Commit Records/Requests">\n'
            '    <NoInteract state="True"/>\n'
            '    <Option state="False"/>\n'
            '    <ESSForceCommit state="False"/>\n'
            '  </Step>\n')


def find(table, field, text):
    return ('  <Step enable="True" id="28" name="Perform Find">\n'
            '    <Restore state="True"/>\n'
            '    <Query>\n'
            '      <RequestRow operation="Include">\n'
            '        <Criteria>\n'
            f'          <Field table="{table}" id="0" name="{field}"/>\n'
            f'          <Text>{escape(text)}</Text>\n'
            '        </Criteria>\n'
            '      </RequestRow>\n'
            '    </Query>\n'
            '  </Step>\n')


def gotorecord(where, exit_after_last=False):
    return ('  <Step enable="True" id="16" name="Go to Record/Request/Page">\n'
            '    <NoInteract state="True"/>\n'
            + ('    <Exit state="True"/>\n' if exit_after_last else '')
            + f'    <RowPageLocation value="{where}"/>\n'
            '  </Step>\n')


def psos(script, param):
    return ('  <Step enable="True" id="164" name="Perform Script on Server">\n'
            '    <WaitForCompletion state="True"/>\n'
            f'    <Calculation>{cdata(param)}</Calculation>\n'
            f'    <Script id="0" name="{script}"/>\n'
            '  </Step>\n')


def export_field(table, field, path_var):
    return ('  <Step enable="True" id="132" name="Export Field Contents">\n'
            '    <CreateDirectories state="True"/>\n'
            '    <AutoOpen state="False"/>\n'
            '    <CreateEmail state="False"/>\n'
            f'    <UniversalPathList>{path_var}</UniversalPathList>\n'
            f'    <Field table="{table}" id="0" name="{field}"/>\n'
            '  </Step>\n')


def dialog(title, message, buttons):
    b = ""
    for i in range(3):
        if i < len(buttons):
            b += ('      <Button CommitState="True">\n'
                  f'        <Calculation>{cdata(buttons[i])}</Calculation>\n'
                  '      </Button>\n')
        else:
            b += '      <Button CommitState="False"/>\n'
    return ('  <Step enable="True" id="87" name="Show Custom Dialog">\n'
            f'    <Title>\n      <Calculation>{cdata(title)}</Calculation>\n    </Title>\n'
            f'    <Message>\n      <Calculation>{cdata(message)}</Calculation>\n    </Message>\n'
            f'    <Buttons>\n{b}    </Buttons>\n'
            '  </Step>\n')


def openurl(calc):
    return ('  <Step enable="True" id="111" name="Open URL">\n'
            '    <NoInteract state="True"/>\n'
            f'    <Calculation>{cdata(calc)}</Calculation>\n'
            '  </Step>\n')


# Text like "$1,302.74" / "115.90". The statement header and totals band print
# $$ globals as merge text, and merge text ignores the layout's number format,
# so the formatting has to happen here.
def fmt_num(expr, symbol):
    return ('Let ( [\n'
            f'  n = GetAsNumber ( {expr} ) ;\n'
            '  a = Round ( Abs ( n ) ; 2 ) ;\n'
            '  i = Int ( a ) ;\n'
            '  c = Right ( "00" & Round ( ( a - i ) * 100 ; 0 ) ; 2 ) ;\n'
            '  w = If ( i >= 1000000 ;\n'
            '         Int ( i / 1000000 ) & "," & Right ( "000" & Mod ( Int ( i / 1000 ) ; 1000 ) ; 3 ) & "," & Right ( "000" & Mod ( i ; 1000 ) ; 3 ) ;\n'
            '       If ( i >= 1000 ; Int ( i / 1000 ) & "," & Right ( "000" & Mod ( i ; 1000 ) ; 3 ) ; i ) )\n'
            '] ;\n'
            f'  If ( n < 0 ; "-" ; "" ) & "{symbol}" & w & "." & c\n'
            ')')


def write(name, steps):
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<fmxmlsnippet type="FMObjectList">\n'
           + "".join(steps) + '</fmxmlsnippet>\n')
    open(OUT + name, "w", encoding="utf-8").write(xml)
    print(name, len(steps), "steps")


# ISO "YYYY-MM-DD" -> real date. Never GetAsDate: in a US-format file it reads
# 2026 as the month and errors.
def iso_to_date(expr):
    return (f'Let ( s = {expr} ; If ( Length ( s ) < 10 ; "" ;\n'
            '  Date ( Middle ( s ; 6 ; 2 ) ; Middle ( s ; 9 ; 2 ) ; Left ( s ; 4 ) ) ) )')


# Forces the queue web viewer to rebuild: clearing the global and setting it
# back makes the calc re-evaluate. Setting it to the same value is optimised away.
def refresh_queue(keep_expr="ReportRun::gSelectedRunID"):
    return [
        setvar("$keepSel", keep_expr),
        setfield("ReportRun", "gSelectedRunID", '""'),
        setfield("ReportRun", "gSelectedRunID", "$keepSel"),
    ]


# =====================================================================
# Airport - Cue Reports
# =====================================================================
cue = [
    comment('Airport - Cue Reports — called from the Airport List web viewer. Parameter: '
            '{"airportIDs":["1","29",...],"start":"YYYY-MM-DD","end":"YYYY-MM-DD"}. Stages one '
            'ReportRun per airport with Status="Staged" and the chosen report period; does not generate PDFs.'),
    comment('10/28/26 bc: period is now picked once on the Airport List and stamped on every run, '
            'instead of being set run by run in the Report Queue.'),
    setvar("$json", "Get ( ScriptParameter )"),
    setvar("$ids", 'JSONListValues ( $json ; "airportIDs" )'),
    setvar("$start", iso_to_date('JSONGetElement ( $json ; "start" )')),
    setvar("$end", iso_to_date('JSONGetElement ( $json ; "end" )')),
    setvar("$i", "0"),
    setvar("$now", "Get ( CurrentTimestamp )"),
    comment('Carry the period back to the Dashboard so the two stay in step for the rest of the '
            'session. Only when both dates came through: a call without them (an older page) leaves '
            'the Dashboard alone.'),
    if_("not IsEmpty ( $start ) and not IsEmpty ( $end )"),
    setfield("TransactionFile", "gStartDate", "$start"),
    setfield("TransactionFile", "gEndDate", "$end"),
    endif(),
    comment("--- Create one staged ReportRun per selected airport ---"),
    gotolayout("ReportRun"),
    loop(),
    exitloopif("$i >= ValueCount ( $ids )"),
    setvar("$i", "$i + 1"),
    setvar("$aid", "GetValue ( $ids ; $i )"),
    comment("Snapshot the active recipients as they stand right now, so a later change to "
            "ReportRecipient does not rewrite history."),
    setvar("$emails", 'ExecuteSQL (\n  "SELECT Email FROM ReportRecipient\n   WHERE AirportID = ? AND Active = \'Y\' ORDER BY Email" ;\n  "" ; Char ( 13 ) ;\n  $aid\n)'),
    newrecord(),
    setfield("ReportRun", "AirportID", "$aid"),
    setfield("ReportRun", "DateGenerated", "$now"),
    setfield("ReportRun", "Status", '"Staged"'),
    setfield("ReportRun", "RecipientsSnapshot", "$emails"),
    setfield("ReportRun", "PDFPath", '""'),
    setfield("ReportRun", "PeriodStart", "$start"),
    setfield("ReportRun", "PeriodEnd", "$end"),
    endloop(),
    comment("--- Return to the list. The layout change commits the last record and forces the web "
            "viewer calculation to re-evaluate, which clears the selection and fills in Last Report. ---"),
    gotolayout("Airport List"),
]
write("Airport-Cue-Reports.fmxmlsnippet.xml", cue)


# =====================================================================
# Report - Set Queue Period
# =====================================================================
qp = [
    comment('Report - Set Queue Period — called by the "Period for all cued" bar in the Report Queue '
            'web viewer. Parameter: {"start":"YYYY-MM-DD","end":"YYYY-MM-DD"}. Writes that period onto '
            'every Staged run. Generated, Error and Cancelled runs are left alone: their period is '
            'part of what was already produced.'),
    comment("Creation Date: 10/28/26  By: bc"),
    errorcapture(True),
    setvar("$start", iso_to_date('JSONGetElement ( Get ( ScriptParameter ) ; "start" )')),
    setvar("$end", iso_to_date('JSONGetElement ( Get ( ScriptParameter ) ; "end" )')),
    if_("IsEmpty ( $start ) or IsEmpty ( $end )"),
    exitscript('"bad parameter: " & Get ( ScriptParameter )'),
    endif(),
    comment("Stays on the Report Queue layout, like Report - Set Preview Period: it is already a "
            "ReportRun layout, so the find works in context without the web viewer blanking."),
    find("ReportRun", "Status", "==Staged"),
    if_("Get ( FoundCount ) = 0"),
    exitscript("0"),
    endif(),
    setvar("$count", "Get ( FoundCount )"),
    gotorecord("First"),
    loop(),
    setfield("ReportRun", "PeriodStart", "$start"),
    setfield("ReportRun", "PeriodEnd", "$end"),
    gotorecord("Next", exit_after_last=True),
    endloop(),
    commit(),
    comment("Same period onto the Dashboard, so it carries back the other way too."),
    setfield("TransactionFile", "gStartDate", "$start"),
    setfield("TransactionFile", "gEndDate", "$end"),
    comment("Rebuild the viewer so every row's period and net total reflect the new dates."),
    *refresh_queue(),
    exitscript("$count"),
]
write("Report-Set-Queue-Period.fmxmlsnippet.xml", qp)


# =====================================================================
# Report - Generate All PDFs
# =====================================================================
ga = [
    comment('Report - Generate All PDFs — called by "Generate all" in the Report Queue web viewer. '
            'Parameter: {"runIDs":["93","94",...]}; with no list it takes every Staged run. Each run '
            'is generated on the server by the same worker the single Generate PDF button uses, then '
            'saved without a dialog into one folder on the Desktop, which is opened at the end.'),
    comment("Creation Date: 10/28/26  By: bc"),
    errorcapture(True),
    setvar("$ids", 'JSONListValues ( Get ( ScriptParameter ) ; "runIDs" )'),
    if_('IsEmpty ( $ids ) or Left ( $ids ; 1 ) = "?"'),
    setvar("$ids", 'ExecuteSQL ( "SELECT RunRecordID FROM ReportRun WHERE Status = ? ORDER BY RunRecordID" ; "" ; Char ( 13 ) ; "Staged" )'),
    endif(),
    comment("ExecuteSQL leaves a trailing return, and in this file sometimes a stray Char(10)."),
    setvar("$ids", 'Let ( c = Substitute ( $ids ; Char ( 10 ) ; "" ) ;\n  If ( Right ( c ; 1 ) = Char ( 13 ) ; Left ( c ; Length ( c ) - 1 ) ; c ) )'),
    setvar("$count", "ValueCount ( $ids )"),
    if_("$count = 0"),
    dialog('"Nothing to generate"', '"There are no cued reports in the queue."', ['"OK"']),
    exitscript('""'),
    endif(),
    comment("One folder per batch, stamped with today's date and time so a second batch on the same "
            "day never overwrites the first. Desktop because the workstation has no MBS for a folder "
            "picker, and the folder is opened at the end so nobody has to go looking for it."),
    setvar("$stamp", 'Let ( [ d = Get ( CurrentDate ) ; t = Get ( CurrentTime ) ] ;\n'
                     '  Year ( d ) & "-" & Right ( "0" & Month ( d ) ; 2 ) & "-" & Right ( "0" & Day ( d ) ; 2 )\n'
                     '  & " " & Right ( "0" & Hour ( t ) ; 2 ) & Right ( "0" & Minute ( t ) ; 2 ) )'),
    setvar("$folder", 'Get ( DesktopPath ) & "Fuel Card Statements " & $stamp & "/"'),
    dialog('"Generate " & $count & " reports?"',
           '"Each report is built on the server and saved to your Desktop in" & Char ( 13 ) &\n'
           '"Fuel Card Statements " & $stamp & Char ( 13 ) & Char ( 13 ) &\n'
           '"This takes a few seconds per report. The folder opens when it is done."',
           ['"Generate"', '"Cancel"']),
    if_("Get ( LastMessageChoice ) <> 1"),
    exitscript('""'),
    endif(),
    setvar("$i", "0"),
    setvar("$ok", "0"),
    setvar("$failed", '""'),
    loop(),
    exitloopif("$i >= $count"),
    setvar("$i", "$i + 1"),
    setvar("$runID", "GetValue ( $ids ; $i )"),
    setvar("$airport", 'ExecuteSQL ( "SELECT a.Name FROM Airport a, ReportRun r WHERE a.AirportID = r.AirportID AND r.RunRecordID = ?" ; "" ; "" ; $runID )'),
    comment("Wait for completion: the worker writes Status and the PDF container back onto the "
            "ReportRun, and neither can be read until it returns. Empty result = success."),
    psos("Report - Generate PDF (Server)", 'JSONSetElement ( "{}" ; "runID" ; $runID ; JSONString )'),
    setvar("$serverResult", "Get ( ScriptResult )"),
    if_("IsEmpty ( $serverResult )"),
    find("ReportRun", "RunRecordID", "==$runID"),
    if_("Get ( FoundCount ) = 1 and not IsEmpty ( ReportRun::PDFFile )"),
    comment("The container already carries the airport_period_runid.pdf name the server gave it."),
    setvar("$path", '$folder & GetContainerAttribute ( ReportRun::PDFFile ; "filename" )'),
    export_field("ReportRun", "PDFFile", "$path"),
    if_("Get ( LastError ) = 0"),
    setvar("$ok", "$ok + 1"),
    else_(),
    setvar("$failed", '$failed & "• " & $airport & ": could not save (error " & Get ( LastError ) & ")" & Char ( 13 )'),
    endif(),
    else_(),
    setvar("$failed", '$failed & "• " & $airport & ": no PDF came back from the server" & Char ( 13 )'),
    endif(),
    else_(),
    setvar("$failed", '$failed & "• " & $airport & ": " & Left ( $serverResult ; 120 ) & Char ( 13 )'),
    endif(),
    endloop(),
    comment("Back to the whole queue, and rebuild the viewer so every row shows its new Status."),
    find("ReportRun", "RunRecordID", "*"),
    *refresh_queue(),
    if_("$ok > 0"),
    openurl("ConvertFromFileMakerPath ( $folder ; URLPath )"),
    endif(),
    dialog('If ( IsEmpty ( $failed ) ; "All " & $ok & " reports generated" ; $ok & " of " & $count & " reports generated" )',
           'If ( IsEmpty ( $failed ) ;\n'
           '  "Saved to your Desktop in Fuel Card Statements " & $stamp & "." ;\n'
           '  "These did not finish:" & Char ( 13 ) & $failed & Char ( 13 ) &\n'
           '  "They stay in the queue with Status = Error, so they can be fixed and run again on their own." )',
           ['"OK"']),
    exitscript("$ok"),
]
write("Report-Generate-All-PDFs.fmxmlsnippet.xml", ga)


# =====================================================================
# Report - Generate PDF (Server): gallons + statement totals
# These are inserts into the existing script, not a whole script.
# =====================================================================
gal = 'Let ( g = JSONGetElement ( {src} ; "gallons" ) ; If ( IsEmpty ( g ) or g = "null" or g = "?" ; "" ; Round ( g ; 2 ) ) )'
srv = [
    comment("=== PASTE 1 of 4: after Set Field [ ReportLine::Net ] in the Level 1 invoice block ==="),
    setfield("ReportLine", "Gallons", gal.format(src="$invoiceJSON")),
    comment("=== PASTE 2 of 4: after Set Field [ ReportLine::Matched; $batchMatched ] in the Level 2 batch block ==="),
    setfield("ReportLine", "Gallons", gal.format(src="$batchJSON")),
    comment("=== PASTE 3 of 4: after Set Field [ ReportLine::Matched; $cardMatched ] in the Level 3 card block ==="),
    setfield("ReportLine", "Gallons", gal.format(src="$cardJSON")),
    comment("=== PASTE 3b: in the Level 4 transaction block, after Set Field [ ReportLine::GallonsNote ] "
            "(GallonsNote can then be removed from the layout) ==="),
    setfield("ReportLine", "Gallons", gal.format(src="$txnJSON")),
    comment("=== PASTE 4 of 4: in the grand total block, after Set Field [ ReportLine::Net ] — "
            "and change that row's DisplayLabel to plain \"Statement Total\" ==="),
    setfield("ReportLine", "Gallons", 'Round ( JSONGetElement ( $report ; "grandTotal.gallons" ) ; 2 )'),
    comment("=== PASTE 5: right after Set Variable [ $$reportRecipients ] — statement header and totals band. "
            "Globals because a layout cannot see local variables. ==="),
    setvar("$$reportGross", fmt_num('JSONGetElement ( $report ; "grandTotal.gross" )', "$")),
    setvar("$$reportProcFee", fmt_num('JSONGetElement ( $report ; "grandTotal.procFee" )', "$")),
    setvar("$$reportNet", fmt_num('JSONGetElement ( $report ; "grandTotal.net" )', "$")),
    setvar("$$reportGallons", fmt_num('JSONGetElement ( $report ; "grandTotal.gallons" )', "") + ' & " gal"'),
    setvar("$$reportTxnCount", 'JSONGetElement ( $report ; "grandTotal.txnCount" )'),
    setvar("$$reportGenerated", 'Let ( d = Get ( CurrentDate ) ;\n  MonthName ( d ) & " " & Day ( d ) & ", " & Year ( d ) )'),
    setvar("$$reportStatementNo", 'Let ( d = Get ( CurrentDate ) ;\n  "STMT-" & Year ( d ) & Right ( "0" & Month ( d ) ; 2 ) & Right ( "0" & Day ( d ) ; 2 ) & "-" & $paramRunID )'),
]
write("Report-Generate-PDF-Server-Gallons.fmxmlsnippet.xml", srv)
