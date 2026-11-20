REPO = "/Users/bradleyjcranstonjr/Documents/Clients/Purvis Bros/Code/PurvisBrosPDFReport/"
calc = open(REPO + "airport-list-webviewer-calc.txt").read().rstrip()

assert "]]>" not in calc, "calc contains a CDATA terminator"

# Styles block copied verbatim from the working dashboard web viewer export.
STYLES = '''<Styles>
<FullCSS>
self:normal .self
{
	background-image: none;
	background-position: 0% 0%;
	background-size: auto;
	background-repeat: repeat repeat;
	background-origin: padding-box;
	background-clip: border-box;
	background-color: rgba(100%,100%,100%,0);
	border-top-color: rgba(90.1961%,90.1961%,90.1961%,1);
	border-right-color: rgba(90.1961%,90.1961%,90.1961%,1);
	border-bottom-color: rgba(90.1961%,90.1961%,90.1961%,1);
	border-left-color: rgba(90.1961%,90.1961%,90.1961%,1);
	border-top-style: solid;
	border-right-style: solid;
	border-bottom-style: solid;
	border-left-style: solid;
	border-top-width: 1pt;
	border-right-width: 1pt;
	border-bottom-width: 1pt;
	border-left-width: 1pt;
	border-top-right-radius: 0pt 0pt;
	border-bottom-right-radius: 0pt 0pt;
	border-bottom-left-radius: 0pt 0pt;
	border-top-left-radius: 0pt 0pt;
	border-image-source: none;
	border-image-slice: 100% 100% 100% 100% fill;
	border-image-width: 1 1 1 1;
	border-image-outset: 0 0 0 0;
	border-image-repeat: stretch stretch;
	outline-width: 0pt;
	outline-style: none;
	outline-color: invert;
	outline-offset: 0pt;
	font-family: -fm-font-family(Helvetica Neue,HelveticaNeue);
	font-weight: normal;
	font-stretch: normal;
	font-style: normal;
	font-variant: normal;
	font-size: 12pt;
	color: rgba(15.6863%,15.6863%,15.6863%,1);
	direction: ltr;
	line-height: 1line;
	block-progression: tb;
	text-align: left;
	text-transform: none;
	text-indent: 0pt;
	box-shadow: none;
	box-sizing: content-box;
	vertical-align: baseline;
	-fm-digit-set: roman;
	-fm-space-before: 0line;
	-fm-space-after: 0line;
	-fm-tab-stops: ;
	-fm-strikethrough: false;
	-fm-underline: none;
	-fm-glyph-variant: ;
	-fm-paragraph-margin-left: 0pt;
	-fm-paragraph-margin-right: 0pt;
	-fm-character-direction: ;
	-fm-use-default-appearance: false;
	-fm-override-with-classic: false;
	-fm-baseline-shift: 0pt;
	-fm-fill-effect: 0;
	-fm-highlight-color: rgba(0%,0%,0%,0);
	-fm-text-vertical-align: top;
	-fm-tategaki: false;
	-fm-rotation: 0;
	-fm-borders-between-reps: false;
	-fm-borders-baseline: false;
	-fm-texty-field: false;
	-fm-box-shadow-persist: none;
}
self:focus .self
{
	border-top-color: rgba(0%,56.8627%,80.7843%,1);
	border-right-color: rgba(0%,56.8627%,80.7843%,1);
	border-bottom-color: rgba(0%,56.8627%,80.7843%,1);
	border-left-color: rgba(0%,56.8627%,80.7843%,1);
	box-shadow: none;
}
self:normal .inner_border
{
	border-top-color: rgba(0%,0%,0%,0);
	border-right-color: rgba(0%,0%,0%,0);
	border-bottom-color: rgba(0%,0%,0%,0);
	border-left-color: rgba(0%,0%,0%,0);
	border-top-style: none;
	border-right-style: none;
	border-bottom-style: none;
	border-left-style: none;
	border-top-width: 0pt;
	border-right-width: 0pt;
	border-bottom-width: 0pt;
	border-left-width: 0pt;
	border-top-right-radius: 0pt 0pt;
	border-bottom-right-radius: 0pt 0pt;
	border-bottom-left-radius: 0pt 0pt;
	border-top-left-radius: 0pt 0pt;
	padding-top: 0;
	padding-right: 0;
	padding-bottom: 0;
	padding-left: 0;
	margin-top: 0pt;
	margin-right: 0pt;
	margin-bottom: 0pt;
	margin-left: 0pt;
	width: auto;
	height: auto;
	top: auto;
	right: auto;
	bottom: auto;
	left: auto;
	position: static;
	box-shadow: none;
	box-sizing: content-box;
}
self:normal .baseline
{
	border-top-color: rgba(0%,0%,0%,0);
	border-right-color: rgba(0%,0%,0%,0);
	border-bottom-color: rgba(0%,0%,0%,0);
	border-left-color: rgba(0%,0%,0%,0);
	border-top-style: none;
	border-right-style: none;
	border-bottom-style: none;
	border-left-style: none;
	border-top-width: 0pt;
	border-right-width: 0pt;
	border-bottom-width: 0pt;
	border-left-width: 0pt;
}
</FullCSS>
<ThemeName>com.filemaker.theme.apex_blue</ThemeName>
				</Styles>'''

EXT = '''<ExtendedAttributes
					fontHeight="14"
					graphicFormat="0">
<NumFormat
						charStyle="0"
						currencySymbol=""
						decimalDigits="0"
						decimalPoint="0"
						falseString=""
						flags="0"
						negativeColor="#0"
						negativeStyle="0"
						thousandsSep="0"
						trueString=""></NumFormat>
<DateFormat
						charStyle="0"
						dayStyle="0"
						format="0"
						monthStyle="0"
						separator="0">
<DateElement>0</DateElement>
<DateElement>0</DateElement>
<DateElement>0</DateElement>
<DateElement>0</DateElement>
<DateElementSep index="0"></DateElementSep>
<DateElementSep index="1"></DateElementSep>
<DateElementSep index="2"></DateElementSep>
<DateElementSep index="3"></DateElementSep>
<DateElementSep index="4"></DateElementSep>
</DateFormat>
<TimeFormat
						amString=""
						ampmString=""
						charStyle="0"
						flags="0"
						hourStyle="0"
						minsecStyle="0"
						pmString=""
						separator="0"></TimeFormat>
<CharacterStyle
						mask="32695">
<Font-family
							codeSet="Other"
							fontId="0"
							postScript="HelveticaNeue">Helvetica Neue</Font-family>
<Font-size>16</Font-size>
<Face>0</Face>
<Color>#282828</Color>
</CharacterStyle>
</ExtendedAttributes>'''

L, T, Rt, B = 10, 10, 1210, 830

xml = f'''<fmxmlsnippet
	type="LayoutObjectList">
<Layout
		enclosingRectBottom="{B}.0000000"
		enclosingRectLeft="{L}.0000000"
		enclosingRectRight="{Rt}.0000000"
		enclosingRectTop="{T}.0000000">
<Object
			LabelKey="0"
			flags="0"
			key="1"
			name="wvAirportList"
			rotation="0"
			type="ExternalObject">
<Bounds
				bottom="{B}.0000000"
				left="{L}.0000000"
				right="{Rt}.0000000"
				top="{T}.0000000"></Bounds>
<ExternalObj
				externalFlagSet="65"
				typeID="WEBV"
				typeIndex="0">
{EXT}
{STYLES}
<Calculation
					index="0"><![CDATA[{calc}]]></Calculation>
			</ExternalObj>
</Object>
</Layout>
</fmxmlsnippet>
'''

out = REPO + "AirportList-Layout.fmxmlsnippet.xml"
open(out, "w").write(xml)
print("wrote", out)
print("chars:", len(xml), "| calc chars:", len(calc))
