import json
import os

# Resolve against this script's own folder. The previous hard-coded path
# ("~/Documents/Clients/Purvis Bros/Code/PurvisBrosPDFReport/") no longer exists, so the
# script could only fail or, worse, write the build somewhere nothing deploys from.
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "")

# Real rows pulled live from PBSalesForce via ProofKit MCP.
# Wayne County Board (AirportID 1), EPOS 9910232025, batch dates 2026-06-22..28.
reimb = [
 ["2627122565","99","9910232025","2026-06-23T00:00:00","BRANDED","1","-114.92","0","-114.92","2030718721"],
 ["2627122565","97","9910232025","2026-06-22T00:00:00","VISA","2","-200.98","4.52","-196.46","2030718720"],
 ["2627122565","97","9910232025","2026-06-22T00:00:00","MULTI","1","-6063.67","203.13","-5860.54","2030718719"],
 ["2627122565","97","9910232025","2026-06-22T00:00:00","MASTERCRD","1","-113.83","3.36","-110.47","2030718718"],
 ["2627122565","97","9910232025","2026-06-22T00:00:00","BRANDED","1","-229.85","0","-229.85","2030718717"],
 ["2627122565","97","9910232025","2026-06-22T00:00:00","AMEX","1","-94.59","3.07","-91.52","2030718716"],
 ["2627124007","01","9910232025","2026-06-24T00:00:00","VISA","3","-141.58","3.18","-138.4","2031594467"],
 ["2627124007","01","9910232025","2026-06-24T00:00:00","MASTERCRD","3","-262.79","7.43","-255.36","2031594466"],
 ["2627124007","01","9910232025","2026-06-24T00:00:00","AMEX","1","-1339.56","43.54","-1296.02","2031594465"],
 ["2627125459","03","9910232025","2026-06-26T00:00:00","AVCARDCOB","2","-735.31","0","-735.31","2032322340"],
 ["2627125459","03","9910232025","2026-06-26T00:00:00","AMEX","1","-677.34","22.01","-655.33","2032322339"],
 ["2627126148","05","9910232025","2026-06-27T00:00:00","MASTERCRD","1","-35",".96","-34.04","2032482819"],
 ["2627126148","05","9910232025","2026-06-27T00:00:00","AVCARD","1","-2167.49","46.6","-2120.89","2032482818"],
]

txn = [
 ["6/21/2026","97","9910232025","000693","Visa","12278036108","","Avgas","72.21","1.62","70.59","10"],
 ["6/21/2026","97","9910232025","000694","American Express","12278036109","","Avgas","94.59","3.07","91.52","13.1"],
 ["6/21/2026","97","9910232025","000695","Visa","12278036110","","Avgas","128.77","2.9","125.87","18.1"],
 ["6/21/2026","97","9910232025","000696","Synchrony Branded","12278036111","","Avgas","229.85","0","229.85","32.8"],
 ["6/21/2026","97","9910232025","000697","MasterCard","12278036112","","Avgas","113.83","3.36","110.47","16"],
 ["6/22/2026","97","9910232025","000698","MultiService","12278036113","N19GR","Jet Fuel","6063.67","203.13","5860.54","570"],
 ["6/23/2026","99","9910232025","000701","Synchrony Branded","12278036114","","Avgas","114.92","0","114.92","16.4"],
 ["6/24/2026","01","9910232025","000704","MasterCard","12283035217","","Avgas","99.6","2.94","96.66","14"],
 ["6/24/2026","01","9910232025","000705","MasterCard","12283035218","","Avgas","89.53","2.46","87.07","12.4"],
 ["6/24/2026","01","9910232025","000706","Visa","12283035219","","Avgas","42.69",".96","41.73","6"],
 ["6/24/2026","01","9910232025","000707","Visa","12283035220","","Avgas","42.69",".96","41.73","6"],
 ["6/24/2026","01","9910232025","000708","Visa","12283035221","","Avgas","56.2","1.26","54.94","7.9"],
 ["6/24/2026","01","9910232025","000709","MasterCard","12283035222","","Avgas","73.66","2.03","71.63","10.2"],
 ["6/24/2026","01","9910232025","000710","American Express","12283035223","","Jet Fuel","1339.56","43.54","1296.02","190"],
 ["6/26/2026","03","9910232025","000713","Avcard CoBrand","12288209761","N22NR","Avgas","424.71","0","424.71","62.9"],
 ["6/26/2026","03","9910232025","000714","Avcard CoBrand","12288209762","N22NR","Avgas","310.6","0","310.6","46"],
 ["6/26/2026","03","9910232025","000715","American Express","12288209763","","Jet Fuel","677.34","22.01","655.33","100"],
 ["6/27/2026","05","9910232025","000718","Avcard","12290445239","N179ER","Jet Fuel","2167.49","46.6","2120.89","320"],
 ["6/27/2026","05","9910232025","000719","MasterCard","12290445240","","","35",".96","34.04",""],
]

runs = [
 ["1","50","2026-08-27T16:45:45","Staged","","",""],
 ["20","1","2026-08-27T16:45:45","Staged","","2026-06-22T00:00:00","2026-06-28T00:00:00"],
 ["6","29","2026-08-27T16:45:45","Staged","","",""],
 ["99","1","2026-08-20T09:00:00","Generated","/Reports/Wayne_2026-06-15.pdf","2026-06-15T00:00:00","2026-06-21T00:00:00"],
]
recipCounts = [["1","2"],["50","2"],["29","4"]]
airports = [["1","WAYNE COUNTY BOARD"],["50","Ashland County Airport Authority"],["29","CLARION COUNTY AIRPORT AUTHORITY"]]

# Real CCReimbursementPull::dPostDate values, read live via ProofKit MCP.
# 2627122565 is the one that matters: the old max(batchDate)+1 rule put it on
# 6/24, but it actually posted 6/23. The other three happen to agree.
invoiceDates = [
 ["2627122565","2026-06-23T00:00:00"],
 ["2627124007","2026-06-25T00:00:00"],
 ["2627125459","2026-06-27T00:00:00"],
 ["2627126148","2026-06-28T00:00:00"],
]

sel = {
  "runID": "20", "epos": ["9910232025"], "invoiceDates": invoiceDates,
  "recipients": ["airport@wayneohio.org", "jgeren@wayneohio.org"],
  "periodStartISO": "2026-06-22", "periodEndISO": "2026-06-28",
  "periodFromRun": True,
  "reimbursements": reimb, "transactions": txn,
}

# The queue LIST totals, mirroring the web viewer calc's
#   SELECT cEpos, cRefdocNo, SUM(cNet), SUM(cSaleCount) ... GROUP BY cEpos, cRefdocNo
# Derived from the same `reimb` fixture rows so the preview's list column and its
# detail panel are driven by one set of numbers and cannot disagree.
_tot = {}
for row in reimb:
    key = (row[2], row[0])                      # cEpos, cRefdocNo
    net, sales = _tot.get(key, (0.0, 0))
    _tot[key] = (round(net + float(row[8]), 2), sales + int(row[5]))
invTotals = [[e, ref, "%.2f" % n, str(s)] for (e, ref), (n, s) in sorted(_tot.items())]

airportEpos = [["1", "9910232025"]]             # AirportID -> Customer::EffectiveEpos
totalsFrom = "2026-06-01"                       # list shows "-" for periods before this

payload = json.dumps({
    "runs": runs, "airports": airports, "recipCounts": recipCounts,
    "invDates": invoiceDates, "invTotals": invTotals, "airportEpos": airportEpos,
    "totalsFrom": totalsFrom, "sel": sel,
}, ensure_ascii=False)

html = open(REPO + "report-queue.html", encoding="utf-8").read()
recon = open(REPO + "ccreimbursement-report.js", encoding="utf-8").read()

assert "/*RECON_JS*/" in html
assert "</script>" not in recon, "module contains a script terminator"
html = html.replace("/*RECON_JS*/", recon)

marker = ('/*DATA_JSON*/{"runs":[],"airports":[],"recipCounts":[],"invDates":[],'
          '"invTotals":[],"airportEpos":[],"totalsFrom":"","sel":{}}/*END_DATA_JSON*/')
assert marker in html
open(REPO + "report-queue.preview.html", "w", encoding="utf-8").write(html.replace(marker, payload))

# and the deployable template: module inlined, data marker intact
open(REPO + "report-queue.build.html", "w", encoding="utf-8").write(html)

print("template with module :", len(html), "chars")
print("preview              :", len(html) - len(marker) + len(payload), "chars")
print("payload              :", len(payload), "chars")
