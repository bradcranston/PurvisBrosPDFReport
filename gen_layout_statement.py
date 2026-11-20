"""Builds the layout-object snippets for the statement polish on "ReportLine - Report".

Source of truth is the live DDR (layout id 16), not the September snippets: the
body row has moved since then (Gross was at left 511, it is now at 532).

  Statement-Header.fmxmlsnippet.xml   white top, title block, navy info band
  Statement-Body.fmxmlsnippet.xml     the body row, re-issued with a Statement
                                      Total style, Gallons in place of
                                      GallonsNote, and the header row hidden
  Statement-Totals.fmxmlsnippet.xml   four total tiles for a Trailing Grand Summary

Usage:  python3 -I gen_layout_statement.py <utf-8 copy of PBSalesForce_fmp12.xml>
(The DDR is UTF-16; convert it first with iconv -f UTF-16 -t UTF-8.)
"""

import re
import sys

OUT = "/Users/bradleyjcranstonjr/Documents/Clients/Purvis Bros/Code/PurvisBrosPDFReport/"

ddr = open(sys.argv[1], encoding="utf-8").read()
start = ddr.index('<Layout width="777" quickFind="True" includeInMenu="True" id="16" name="ReportLine - Report">')
layout = ddr[start:ddr.index("</Layout>", start)]
objects = {}
for m in re.finditer(r'<Object type="\w+" key="(\d+)".*?</Object>\n', layout, re.S):
    objects[int(m.group(1))] = m.group(0)


# DDR-only decoration that a clipboard copy does not carry. Stripped so the
# snippets match what FileMaker itself puts on the clipboard.
def clean(o):
    o = re.sub(r"<DisplayCalculation>.*?</DisplayCalculation>", "", o, flags=re.S)
    o = o.replace(' tableViewVisibility="0"', "")
    return o


NEXT = [2000]


def newkey():
    NEXT[0] += 1
    return NEXT[0]


def rekey(o):
    return re.sub(r'<Object type="(\w+)" key="\d+"', lambda m: f'<Object type="{m.group(1)}" key="{newkey()}"', o, count=1)


def bounds(o, top, left, bottom, right):
    return re.sub(r'<Bounds [^>]*/>',
                  f'<Bounds top="{top:.7f}" left="{left:.7f}" bottom="{bottom:.7f}" right="{right:.7f}"/>', o, count=1)


def rgba(hexc):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 * 100 for i in (0, 2, 4))
    return f"rgba({r:.4f}%,{g:.4f}%,{b:.4f}%,1)"


NAVY, INK, GOLD, GREEN = "#1B3A5C", "#1B2631", "#C9A646", "#0F6E56"
WHITE, LABEL, SLATE = "#FFFFFF", "#A9BCD0", "#6B7280"


# ---------------------------------------------------------------- objects --
def hide(calc):
    return (f'<HideCondition findMode="False">\n<Calculation><![CDATA[{calc}]]></Calculation></HideCondition>\n')


def rect(top, left, bottom, right, fill, radius=0, hide_calc=None):
    o = objects[87]                                  # the invoice-row band
    o = rekey(clean(o))
    o = bounds(o, top, left, bottom, right)
    o = o.replace("background-color: rgba(10.5882%,14.902%,19.2157%,1);",
                  f"background-color: {rgba(fill)};")
    if radius:
        r = (f"&#09;border-top-left-radius: {radius}pt {radius}pt;&#10;"
             f"&#09;border-top-right-radius: {radius}pt {radius}pt;&#10;"
             f"&#09;border-bottom-right-radius: {radius}pt {radius}pt;&#10;"
             f"&#09;border-bottom-left-radius: {radius}pt {radius}pt;&#10;")
        o = o.replace("&#09;border-image-source: none;&#10;", "&#09;border-image-source: none;&#10;" + r, 1)
    o = re.sub(r'<HideCondition.*?</HideCondition>\n?', hide(hide_calc) if hide_calc else "", o, flags=re.S)
    return o


def text(data, top, left, bottom, right, size, color, bold=False, align="left", spacing=0):
    """A text object. Merge text (<<$$var>>) gets TextObj flags 10, plain text 2,
    matching what FileMaker wrote for the existing header objects."""
    o = rekey(clean(objects[82]))                    # <<$$reportAirport>>, 15pt bold white
    o = bounds(o, top, left, bottom, right)
    esc = data.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    o = o.replace("&lt;&lt;$$reportAirport&gt;&gt;", esc)
    o = o.replace('<TextObj flags="10">', f'<TextObj flags="{10 if "<<" in data else 2}">')
    face = "HelveticaNeue-Bold" if bold else "HelveticaNeue"
    css = (f"self:normal .self&#10;{{&#10;"
           f"&#09;font-family: -fm-font-family(Helvetica Neue,{face});&#10;"
           f"&#09;font-weight: {'bold' if bold else 'normal'};&#10;"
           f"&#09;font-size: {size}pt;&#10;"
           f"&#09;color: {rgba(color)};&#10;"
           f"&#09;text-align: {align};&#10;"
           + (f"&#09;letter-spacing: {spacing}pt;&#10;" if spacing else "")
           + "}&#10;")
    o = re.sub(r"<LocalCSS>.*?</LocalCSS>", f"<LocalCSS>{css}</LocalCSS>", o, count=1, flags=re.S)
    o = o.replace('fontHeight="16"', f'fontHeight="{int(size) + 1}"')
    o = re.sub(r'postScript="[^"]*">Helvetica Neue', f'postScript="{face}">Helvetica Neue', o)
    o = o.replace("<Font-size>15</Font-size>", f"<Font-size>{size:g}</Font-size>")
    o = o.replace("<Face>256</Face>", f"<Face>{256 if bold else 0}</Face>")
    o = o.replace("<Color>#FFFFFF</Color>", f"<Color>{color}</Color>")
    return o


def write(name, objs):
    tops, lefts, bots, rights = [], [], [], []
    for o in objs:
        b = re.search(r'<Bounds top="([\d.]+)" left="([\d.]+)" bottom="([\d.]+)" right="([\d.]+)"', o)
        t, l, bo, r = map(float, b.groups())
        tops.append(t); lefts.append(l); bots.append(bo); rights.append(r)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<fmxmlsnippet type="LayoutObjectList">\n'
           f'<Layout enclosingRectTop="{min(tops):.7f}" enclosingRectLeft="{min(lefts):.7f}" '
           f'enclosingRectBottom="{max(bots):.7f}" enclosingRectRight="{max(rights):.7f}">\n'
           + "".join(objs) + "</Layout>\n</fmxmlsnippet>\n")
    open(OUT + name, "w", encoding="utf-8").write(xml)
    print(name, len(objs), "objects")


# ================================================================ HEADER ===
# The header part is filled navy, which is why the old header text is white.
# A white panel over its top turns that into the client's look: white
# letterhead, navy info band, navy column-heading bar. Arrange > Send to Back on
# the white panel after pasting, or it will cover the two logos.
W, L, R = 777, 21, 755
hdr = [
    rect(0, 0, 128, W, WHITE),
    # side panels narrow the column-heading bar to the band's width
    rect(128, 0, 146, L, WHITE),
    rect(128, R, 146, W, WHITE),
    # title block between the logos
    text("PURVIS BROTHERS, INC.", 18, 136, 38, 616, 16, NAVY, bold=True, align="center"),
    text("321 Mars Valencia Rd.  •  Mars, PA 16046", 40, 136, 52, 616, 8.5, SLATE, align="center"),
    text("FUEL CARD TRANSACTION STATEMENT", 54, 136, 66, 616, 8, SLATE, align="center", spacing=1.2),
    # navy rule under the letterhead
    rect(74, L, 76, R, NAVY),
    # info band
    rect(82, L, 124, R, NAVY, radius=5),
    # Widths are set by the longest real values: a 49-character airport name at
    # 11pt, "10/14/2026   to   10/20/2026" and "September 30, 2026" at 9pt.
    text("CUSTOMER", 87, 31, 96, 370, 6.5, LABEL, spacing=1),
    text("<<$$reportAirport>>", 96, 31, 110, 375, 11, WHITE, bold=True),
    text("<<$$reportEpos>>", 110, 31, 120, 375, 7.5, LABEL),
    text("STATEMENT NO.", 87, 380, 96, 480, 6.5, LABEL, spacing=1),
    text("<<$$reportStatementNo>>", 98, 380, 110, 480, 9, WHITE, bold=True),
    text("PERIOD", 87, 485, 96, 640, 6.5, LABEL, spacing=1),
    text("<<$$reportPeriod>>", 98, 485, 110, 640, 9, WHITE, bold=True),
    text("GENERATED", 87, 645, 96, 745, 6.5, LABEL, align="right", spacing=1),
    text("<<$$reportGenerated>>", 98, 645, 110, 745, 9, WHITE, bold=True, align="right"),
]
write("Statement-Header.fmxmlsnippet.xml", hdr)


# ================================================================== BODY ===
GT = 'ReportLine::RowType = "grandtotal"'


def add_grandtotal_format(o, color=WHITE, size=10):
    """Appends a Statement Total item to a field's conditional formatting.
    flags="3" is what FileMaker wrote for the existing items that set both a
    weight and a colour."""
    items = re.findall(r'<Item id="(\d+)"', o)
    nid = max(map(int, items)) + 1 if items else 0
    css = (f"self:normal .self&#10;{{&#10;&#09;font-weight: bold;&#10;&#09;font-size: {size}pt;&#10;"
           f"&#09;color: {rgba(color)};&#10;}}&#10;self:normal .icon&#10;{{&#10;&#09;-fm-icon-color: rgba(0%,0%,0%,0);&#10;}}&#10;")
    item = (f'<Item id="{nid}" flags="3">\n<Condition op="0">\n<Calculation><![CDATA[{GT}]]></Calculation>'
            f'<RangeBegin></RangeBegin>\n<RangeEnd></RangeEnd>\n</Condition>\n<Format>\n<Styles>\n'
            f'<LocalCSS>\n{css}</LocalCSS>\n</Styles>\n</Format>\n</Item>\n')
    return o.replace("</ConditionalFormatting>", item + "</ConditionalFormatting>", 1)


def set_hide(o, calc):
    if "<HideCondition" in o:
        return re.sub(r'<HideCondition findMode="False">\s*<Calculation><!\[CDATA\[.*?\]\]></Calculation></HideCondition>',
                      hide(calc).rstrip("\n"), o, flags=re.S)
    return o.replace("</FieldObj>\n", "</FieldObj>\n" + hide(calc), 1)


HEADER_ROW = 'ReportLine::RowType = "header"'
HEADER_OK = f'( {HEADER_ROW} and PatternCount ( ReportLine::DisplayLabel ; "ERROR" ) = 0 )'

body = []
# Statement Total row: full-width band plus gold/green cells under Net and Gallons,
# drawn first so they sit behind the fields. Hidden on every other row.
body.append(rect(150, L, 166, R, NAVY, hide_calc=f"not ( {GT} )"))
body.append(rect(150, 652, 166, 710, GOLD, hide_calc=f"not ( {GT} )"))
body.append(rect(150, 710, 166, R, GREEN, hide_calc=f"not ( {GT} )"))
body.append(clean(objects[87]))                     # existing invoice band, unchanged

for k in (88, 89, 90, 91, 92, 106, 93, 107, 94, 95, 96, 97):
    o = clean(objects[k])
    if k == 88:      # lbl0: the indent-0 label, which is what prints the header row
        o = set_hide(o, f"ReportLine::IndentLevel <> 0 or {HEADER_OK}")
    if k in (92, 106):   # DateOrEpos / ProductOrDate carry the header row's dates
        o = set_hide(o, HEADER_ROW)
    if k == 107:     # TXNS count: now also shown on the Statement Total
        o = set_hide(o, f'not ( ReportLine::RowType = "batch" or ReportLine::RowType = "invoice" or {GT} )')
    if k == 96:      # Net prints dark on the gold cell, like the client's tile
        o = add_grandtotal_format(o, color=INK)
    else:
        o = add_grandtotal_format(o)
    if k == 97:      # GallonsNote (text, "24.099 gal") -> Gallons (number)
        o = o.replace('name="gallonsNote"', 'name="gallons"')
        o = o.replace("<Name>ReportLine::GallonsNote</Name>", "<Name>ReportLine::Gallons</Name>")
        o = re.sub(r'<Field name="GallonsNote" id="\d+"', '<Field name="Gallons" id="25"', o)
        o = bounds(o, 152, 710, 164, 752)
    body.append(o)
write("Statement-Body.fmxmlsnippet.xml", body)


# ================================================================ TOTALS ===
# Coordinates assume the Trailing Grand Summary starts right under the body
# (about 168). If they land in the body instead, they would print on every row:
# drag the still-selected group down into the new part before clicking away.
T = 176
tile_w = (R - L - 3 * 10) / 4
tiles = [text("STATEMENT TOTALS", T, L, T + 10, 300, 7, SLATE, spacing=1.5)]
for i, (lbl, var, fill, fg, lc) in enumerate([
        ("GROSS AMOUNT", "<<$$reportGross>>", NAVY, WHITE, LABEL),
        ("PROCESSING FEE", "<<$$reportProcFee>>", NAVY, WHITE, LABEL),
        ("NET AMOUNT", "<<$$reportNet>>", GOLD, INK, INK),
        ("TOTAL GALLONS", "<<$$reportGallons>>", GREEN, WHITE, "#CDE7DF")]):
    x = L + i * (tile_w + 10)
    tiles.append(rect(T + 14, x, T + 58, x + tile_w, fill, radius=6))
    tiles.append(text(lbl, T + 21, x + 10, T + 30, x + tile_w - 10, 6.5, lc, spacing=1))
    tiles.append(text(var, T + 32, x + 10, T + 52, x + tile_w - 10, 16, fg, bold=True))
write("Statement-Totals.fmxmlsnippet.xml", tiles)
