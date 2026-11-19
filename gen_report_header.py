import re

SRC = "ReportLine-Report-ORIGINAL.fmxmlsnippet.xml"
OUT = "ReportLine-Report-WithAirport.fmxmlsnippet.xml"
DELTA = 40           # how far everything moves down to make room for the airport block

s = open(SRC, encoding="utf-8").read()

# ---- pull the two text objects we will use as templates -------------------
blocks = re.split(r'(?=<Object type=)', s)
head, objs = blocks[0], blocks[1:]

def by_key(k):
    for b in objs:
        if re.match(rf'<Object type="\w+" key="{k}"', b):
            return b
    raise KeyError(k)

TPL_LEFT  = by_key(44)   # "BATCH DATE / PRODUCT " - white, left, Face 0
TPL_RIGHT = by_key(47)   # "GROSS AMT"             - white, right, Face 0

# ---- shift every existing object down ------------------------------------
def shift(block, dy):
    def f(m):
        top, left, bot, right = (float(x) for x in m.groups())
        return f'<Bounds top="{top+dy:.7f}" left="{left:.7f}" bottom="{bot+dy:.7f}" right="{right:.7f}"'
    return re.sub(r'<Bounds top="([\d.]+)" left="([\d.]+)" bottom="([\d.]+)" right="([\d.]+)"', f, block)

shifted = [shift(b, DELTA) for b in objs]

# ---- build the new header objects from those templates -------------------
NEXT = [900]
def newkey():
    NEXT[0] += 1
    return NEXT[0]

def make_text(tpl, data, top, left, bottom, right, size, bold=False, merge=False):
    b = tpl
    old_data = re.search(r'<Data>([^<]*)</Data>', b).group(1)
    b = re.sub(r'<Object type="Text" key="\d+"', f'<Object type="Text" key="{newkey()}"', b)
    b = re.sub(r'<Bounds top="[\d.]+" left="[\d.]+" bottom="[\d.]+" right="[\d.]+"',
               f'<Bounds top="{top:.7f}" left="{left:.7f}" bottom="{bottom:.7f}" right="{right:.7f}"', b)
    b = b.replace(f'<Data>{old_data}</Data>', f'<Data>{data}</Data>')
    # font size everywhere
    b = b.replace('<Font-size>9</Font-size>', f'<Font-size>{size}</Font-size>')
    b = b.replace('font-size: 9pt;', f'font-size: {size}pt;')
    b = b.replace('fontHeight="10"', f'fontHeight="{size+1}"')
    if bold:
        b = b.replace('<Face>0</Face>', '<Face>256</Face>')
        b = b.replace('postScript="HelveticaNeue">Helvetica Neue</Font-family>',
                      'postScript="HelveticaNeue-Bold">Helvetica Neue</Font-family>')
        b = b.replace('font-family: -fm-font-family(Helvetica Neue,HelveticaNeue);\n\tfont-weight: normal;',
                      'font-family: -fm-font-family(Helvetica Neue,HelveticaNeue-Bold);\n\tfont-weight: bold;')
        # also declare it in LocalCSS so the theme cannot win it back
        b = b.replace(f'<LocalCSS>\nself:normal .self\n{{\n\tfont-size: {size}pt;',
                      f'<LocalCSS>\nself:normal .self\n{{\n\tfont-family: -fm-font-family(Helvetica Neue,HelveticaNeue-Bold);\n\tfont-weight: bold;\n\tfont-size: {size}pt;')
    if merge:
        b = b.replace('<TextObj flags="2">', '<TextObj flags="10">')
    return b

def esc(t):
    return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

MERGE = lambda v: esc(f"<<{v}>>")

new_header = [
    # airport name, large and bold, top-left
    make_text(TPL_LEFT,  MERGE("$$reportAirport"),  6, 0,   30, 480, 15, bold=True, merge=True),
    # static report title, right
    make_text(TPL_RIGHT, "CC Reimbursement Reconciliation", 9, 480, 26, 767, 10),
    # period / epos / recipients
    make_text(TPL_LEFT,  MERGE("$$reportPeriod"),  31, 0,   45, 300, 9,  merge=True),
    make_text(TPL_LEFT,  MERGE("$$reportEpos"),    31, 300, 45, 540, 8,  merge=True),
    make_text(TPL_RIGHT, MERGE("$$reportRecipients"), 31, 540, 45, 767, 8, merge=True),
]

body = head + "".join(new_header) + "".join(shifted)

# widen the enclosing rectangle to cover the taller header
body = re.sub(r'<Layout enclosingRectTop="[\d.]+" enclosingRectLeft="([\d.]+)" '
              r'enclosingRectBottom="[\d.]+" enclosingRectRight="([\d.]+)">',
              r'<Layout enclosingRectTop="6.0000000" enclosingRectLeft="\1" '
              r'enclosingRectBottom="80.0000000" enclosingRectRight="\2">', body)

open(OUT, "w", encoding="utf-8").write(body)
print("wrote", OUT)
print("objects:", body.count("<Object type="), f"({len(new_header)} new + {len(shifted)} shifted)")
