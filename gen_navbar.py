"""
Nav bar for the four working interfaces.

Built from constructs already proven in this file:
  - Rect        : lifted from ReportLine - Report (key 54)
  - Button      : the Dashboard's own button shape, with the Perform Script step
                  swapped for a literal Go to Layout step
  - HideCondition : same form used throughout ReportLine - Report

No new scripts: each button carries its own Go to Layout step, so there is
nothing extra to install or keep named correctly.
"""
import re, io

RECT_TPL = open("/tmp/rect_template.xml", encoding="utf-8").read()

BAR      = "#1B262F"   # same navy as the report header band
PILL     = "#004967"   # the Dashboard's existing button blue
INK      = "#FFFFFF"
DIM      = "#B9C4CC"

BAR_H    = 44
BTN_T, BTN_B = 8, 36

# (layout name, button label)
ITEMS = [
    ("Dashboard",               "Dashboard"),
    ("Airport List",            "Airports"),
    ("Report Queue",            "Report Queue"),
    ("Customer Report Manager", "Airport Detail"),
]

def rgba(h):
    r=int(h[1:3],16)/255*100; g=int(h[3:5],16)/255*100; b=int(h[5:7],16)/255*100
    return f"rgba({r:.4f}%,{g:.4f}%,{b:.4f}%,1)"

KEY=[600]
def nk():
    KEY[0]+=1; return KEY[0]

def rect(top,left,bottom,right,color,hide=None):
    b = RECT_TPL
    b = re.sub(r'<Object type="Rect" key="\d+" LabelKey="0" flags="\d+"',
               f'<Object type="Rect" key="{nk()}" LabelKey="0" flags="{4 if hide else 0}"', b)
    b = re.sub(r'<Bounds top="[\d.]+" left="[\d.]+" bottom="[\d.]+" right="[\d.]+"/>',
               f'<Bounds top="{top:.7f}" left="{left:.7f}" bottom="{bottom:.7f}" right="{right:.7f}"/>', b)
    b = b.replace("rgba(10.5882%,14.902%,19.2157%,1)", rgba(color))
    if hide:
        b = re.sub(r'<Calculation><!\[CDATA\[.*?\]\]></Calculation>',
                   f'<Calculation><![CDATA[{hide}]]></Calculation>', b, flags=re.S)
    else:
        b = re.sub(r'\s*<HideCondition.*?</HideCondition>', '', b, flags=re.S)
    return b

BTN_CSS = """self:normal .self
{{
\tbackground-image: none;
\tbackground-color: rgba(0%,0%,0%,0);
\tborder-top-style: none;
\tborder-right-style: none;
\tborder-bottom-style: none;
\tborder-left-style: none;
\tborder-top-width: 0pt;
\tborder-right-width: 0pt;
\tborder-bottom-width: 0pt;
\tborder-left-width: 0pt;
\tborder-top-right-radius: 4pt 4pt;
\tborder-bottom-right-radius: 4pt 4pt;
\tborder-bottom-left-radius: 4pt 4pt;
\tborder-top-left-radius: 4pt 4pt;
\tborder-image-source: none;
\tfont-family: -fm-font-family(Helvetica Neue,{ps});
\tfont-weight: {weight};
\tfont-size: {size}pt;
\tcolor: {color};
\ttext-align: center;
\t-fm-text-vertical-align: center;
}}"""

BTN_FULL = """self:normal .self
{{
\tbackground-image: none;
\tbackground-position: 0% 0%;
\tbackground-size: auto;
\tbackground-repeat: repeat repeat;
\tbackground-origin: padding-box;
\tbackground-clip: border-box;
\tbackground-color: rgba(0%,0%,0%,0);
\tborder-top-color: rgba(100%,100%,100%,0);
\tborder-right-color: rgba(100%,100%,100%,0);
\tborder-bottom-color: rgba(100%,100%,100%,0);
\tborder-left-color: rgba(100%,100%,100%,0);
\tborder-top-style: none;
\tborder-right-style: none;
\tborder-bottom-style: none;
\tborder-left-style: none;
\tborder-top-width: 0pt;
\tborder-right-width: 0pt;
\tborder-bottom-width: 0pt;
\tborder-left-width: 0pt;
\tborder-top-right-radius: 4pt 4pt;
\tborder-bottom-right-radius: 4pt 4pt;
\tborder-bottom-left-radius: 4pt 4pt;
\tborder-top-left-radius: 4pt 4pt;
\tborder-image-source: none;
\tborder-image-slice: 100% 100% 100% 100% fill;
\tborder-image-width: 1 1 1 1;
\tborder-image-outset: 0 0 0 0;
\tborder-image-repeat: stretch stretch;
\toutline-width: 0pt;
\toutline-style: none;
\toutline-color: invert;
\toutline-offset: 0pt;
\tfont-family: -fm-font-family(Helvetica Neue,{ps});
\tfont-weight: {weight};
\tfont-stretch: normal;
\tfont-style: normal;
\tfont-variant: normal;
\tfont-size: {size}pt;
\tcolor: {color};
\tdirection: ltr;
\tline-height: 1line;
\tblock-progression: tb;
\ttext-align: center;
\ttext-transform: none;
\ttext-indent: 0pt;
\tbox-shadow: none;
\tbox-sizing: content-box;
\tvertical-align: baseline;
\t-fm-digit-set: roman;
\t-fm-space-before: 0line;
\t-fm-space-after: 0line;
\t-fm-tab-stops: ;
\t-fm-strikethrough: false;
\t-fm-underline: none;
\t-fm-glyph-variant: ;
\t-fm-paragraph-margin-left: 0pt;
\t-fm-paragraph-margin-right: 0pt;
\t-fm-character-direction: ;
\t-fm-use-default-appearance: false;
\t-fm-override-with-classic: false;
\t-fm-baseline-shift: 0pt;
\t-fm-fill-effect: 0;
\t-fm-highlight-color: rgba(0%,0%,0%,0);
\t-fm-text-vertical-align: center;
\t-fm-tategaki: false;
\t-fm-rotation: 0;
\t-fm-borders-between-reps: false;
\t-fm-borders-baseline: false;
\t-fm-texty-field: false;
\t-fm-box-shadow-persist: none;
}}
self:normal .inner_border
{{
\tpadding-top: 0.25em;
\tpadding-right: 0.5em;
\tpadding-bottom: 0.25em;
\tpadding-left: 0.5em;
}}
self:normal .text
{{
\twidth: 100%;
\theight: 100%;
\tbox-sizing: border-box;
}}
self:normal .icon
{{
\t-fm-icon-color: rgba(100%,100%,100%,1);
\t-fm-icon-padding: 0.5em;
}}"""

def button(label, target, top, left, bottom, right, size=11, bold=False, color=INK):
    ps  = "HelveticaNeue-Bold" if bold else "HelveticaNeue"
    wt  = "bold" if bold else "normal"
    face= "256" if bold else "0"
    css_local = BTN_CSS.format(ps=ps, weight=wt, size=size, color=rgba(color))
    css_full  = BTN_FULL.format(ps=ps, weight=wt, size=size, color=rgba(color))
    step = ('<Step enable="True" id="6" name="Go to Layout">\n'
            '          <DisableStepCollapsed state="False"/>\n'
            '          <LayoutDestination value="SelectedLayout"/>\n'
            f'          <Layout id="0" name="{target}"></Layout>\n'
            '          <Animation value=""/>\n'
            '        </Step>')
    return f'''<Object type="Button" key="{nk()}" LabelKey="0" flags="65544" rotation="0">
      <Bounds top="{top:.7f}" left="{left:.7f}" bottom="{bottom:.7f}" right="{right:.7f}"/>
      <TextObj flags="2">
        <ExtendedAttributes fontHeight="{size+3}" graphicFormat="0">
          <NumFormat flags="0" charStyle="0" negativeStyle="0" currencySymbol="" thousandsSep="0" decimalPoint="0" negativeColor="#0" decimalDigits="0" trueString="" falseString=""/>
          <DateFormat format="0" charStyle="0" monthStyle="0" dayStyle="0" separator="0">
            <DateElement>0</DateElement>
            <DateElement>0</DateElement>
            <DateElement>0</DateElement>
            <DateElement>0</DateElement>
            <DateElementSep index="0"/>
            <DateElementSep index="1"/>
            <DateElementSep index="2"/>
            <DateElementSep index="3"/>
            <DateElementSep index="4"/>
          </DateFormat>
          <TimeFormat flags="0" charStyle="0" hourStyle="0" minsecStyle="0" separator="0" amString="" pmString="" ampmString=""/>
          <CharacterStyle mask="32695">
            <Font-family codeSet="Other" fontId="0" postScript="{ps}">Helvetica Neue</Font-family>
            <Font-size>{size}</Font-size>
            <Face>{face}</Face>
            <Color>{color}</Color>
          </CharacterStyle>
        </ExtendedAttributes>
        <Styles>
          <LocalCSS>
{css_local}
</LocalCSS>
          <FullCSS>
{css_full}
</FullCSS>
          <ThemeName>com.filemaker.theme.apex_blue</ThemeName>
        </Styles>
        <CharacterStyleVector>
          <Style>
            <Data>{label}</Data>
            <CharacterStyle mask="32695">
              <Font-family codeSet="Other" fontId="0" postScript="{ps}">Helvetica Neue</Font-family>
              <Font-size>{size}</Font-size>
              <Face>{face}</Face>
              <Color>{color}</Color>
            </CharacterStyle>
          </Style>
        </CharacterStyleVector>
        <ParagraphStyleVector>
          <Style>
            <Data>{label}</Data>
            <ParagraphStyle mask="0">
</ParagraphStyle>
          </Style>
        </ParagraphStyleVector>
      </TextObj>
      <ButtonObj buttonFlags="0" displayType="0" iconSize="16">
        {step}
      </ButtonObj>
    </Object>'''

def build(width, outfile):
    KEY[0] = 600
    objs = []
    # 1. bar background (drawn first so everything sits on top of it)
    objs.append(rect(0, 0, BAR_H, width, BAR))
    # 2. active pills, hidden unless we are on that layout
    x = 210
    pills = []
    for target, label in ITEMS:
        w = 62 + len(label) * 6
        pills.append((target, label, x, x + w))
        x += w + 6
    for target, label, l, r in pills:
        objs.append(rect(BTN_T, l, BTN_B, r, PILL,
                         hide=f'Get ( LayoutName ) ≠ "{target}"'))
    # 3. wordmark
    objs.append(button("Purvis Bros", "Dashboard", 10, 16, 34, 190, size=14, bold=True))
    # 4. nav buttons on top of the pills
    for target, label, l, r in pills:
        objs.append(button(label, target, BTN_T, l, BTN_B, r, size=11))

    out = io.StringIO()
    out.write('<?xml version="1.0" encoding="UTF-8"?>\n<fmxmlsnippet type="LayoutObjectList">\n')
    out.write(f'  <Layout enclosingRectTop="0.0000000" enclosingRectLeft="0.0000000" '
              f'enclosingRectBottom="{BAR_H}.0000000" enclosingRectRight="{width}.0000000">\n')
    out.write("\n    ".join("    " + o if not o.startswith("<Object type=\"Rect\"") else o for o in objs))
    out.write("\n  </Layout>\n</fmxmlsnippet>\n")
    open(outfile, "w", encoding="utf-8").write(out.getvalue())
    return len(objs), len(out.getvalue())

for w, f in [(1024, "Nav-1024.fmxmlsnippet.xml"),
             (1200, "Nav-1200.fmxmlsnippet.xml"),
             (829,  "Nav-829.fmxmlsnippet.xml")]:
    n, c = build(w, f)
    print(f"{f:<32} width={w:<6} objects={n}  chars={c}")
