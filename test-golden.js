/*
 * Golden-fixture test for ccreimbursement-report.js, built from REAL rows
 * pulled live from the PBSalesForce FileMaker file via ProofKit MCP
 * (execute_filemaker_sql), not synthetic data.
 *
 * Fixture 1 (positive): cRefdocNo 2627124007, cBatchNo 25, cEpos 9910232397,
 * dBatchDate 2026-06-24 - 7 CCReimbursement rows (one per card type) whose
 * cSaleCount/cGross were hand-verified against the matching Transaction
 * rows before this test was written:
 *   MasterCard:        3 txns, $374.92   (99 + 150.92 + 125)
 *   Visa:               3 txns, $246.06   (42 + 169.45 + 34.61)
 *   Avcard CoBrand:      2 txns, $194.29   (107.62 + 86.67)
 *   MasterCard Fleet:    1 txn,  $1389.74
 *   American Express:    1 txn,  $433.99
 *   Avcard:              2 txns, $1168.32  (798.32 + 370)
 *   Visa Purch:          1 txn,  $382.79
 *
 * Fixture 2 (negative control): cRefdocNo 2627056033, cBatchNo 65,
 * cEpos 9910232397, dBatchDate 2026-05-24, American Express, cSaleCount 2,
 * cGross -901.48 - confirmed via SQL that ZERO Transaction rows exist for
 * batch 65 + epos 9910232397 (that batch/epos pair only has the Amex row
 * under batch 25 in the live data, an intentional real-world "the numbers
 * don't reconcile yet" case). This proves the matcher correctly reports
 * "no match" instead of quietly fabricating one.
 */

var CCReport = require("./ccreimbursement-report.js");

var reimbursements = [
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "VISA PUR", saleCount: 1, gross: -382.79, procFee: 8.61, net: -374.18, id: "r1" },
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "VISA", saleCount: 3, gross: -246.06, procFee: 5.55, net: -240.51, id: "r2" },
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "MC FLEET", saleCount: 1, gross: -1389.74, procFee: 38.22, net: -1351.52, id: "r3" },
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "MASTERCRD", saleCount: 3, gross: -374.92, procFee: 11.06, net: -363.86, id: "r4" },
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "AVCARDCOB", saleCount: 2, gross: -194.29, procFee: 0, net: -194.29, id: "r5" },
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "AVCARD", saleCount: 2, gross: -1168.32, procFee: 25.12, net: -1143.2, id: "r6" },
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "AMEX", saleCount: 1, gross: -433.99, procFee: 14.1, net: -419.89, id: "r7" },

  // Negative control: no transactions exist for this batch/epos/card combo.
  { refdocNo: "2627056033", batchNo: "65", epos: "9910232397", batchDate: "2026-05-24", cardType: "AMEX", saleCount: 2, gross: -901.48, procFee: 29.3, net: -872.18, id: "r8" }
];

var transactions = [
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000620", cardType: "American Express", transId: "12283035341", aviationTail: "", product: "Jet Fuel", transAmt: 433.99, chargesFees: 14.1, customerNet: 419.89, gallons: 60 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000621", cardType: "Avcard", transId: "12283035342", aviationTail: "N32FE", product: "Jet Fuel", transAmt: 798.32, chargesFees: 17.16, customerNet: 781.16, gallons: 100 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000624", cardType: "Avcard", transId: "12283035345", aviationTail: "157PW", product: "", transAmt: 370, chargesFees: 7.96, customerNet: 362.04, gallons: "" },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000617", cardType: "Avcard CoBrand", transId: "12283035338", aviationTail: "N24265", product: "Avgas", transAmt: 107.62, chargesFees: 0, customerNet: 107.62, gallons: 14.9 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000625", cardType: "Avcard CoBrand", transId: "12283035346", aviationTail: "N25114", product: "Avgas", transAmt: 86.67, chargesFees: 0, customerNet: 86.67, gallons: 12 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000614", cardType: "MasterCard", transId: "12283035335", aviationTail: "", product: "Avgas", transAmt: 99, chargesFees: 2.92, customerNet: 96.08, gallons: 14.3 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000619", cardType: "MasterCard", transId: "12283035340", aviationTail: "", product: "Avgas", transAmt: 150.91999999999998749, chargesFees: 4.45, customerNet: 146.47, gallons: 21.8 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000623", cardType: "MasterCard", transId: "12283035344", aviationTail: "", product: "", transAmt: 125, chargesFees: 3.69, customerNet: 121.31, gallons: "" },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000618", cardType: "MasterCard Fleet", transId: "12283035339", aviationTail: "", product: "Jet Fuel", transAmt: 1389.74, chargesFees: 38.22, customerNet: 1351.52, gallons: 179 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000615", cardType: "Visa", transId: "12283035336", aviationTail: "", product: "", transAmt: 42, chargesFees: 0.95, customerNet: 41.05, gallons: "" },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000616", cardType: "Visa", transId: "12283035337", aviationTail: "", product: "Avgas", transAmt: 169.45, chargesFees: 3.82, customerNet: 165.63, gallons: 20 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000622", cardType: "Visa", transId: "12283035343", aviationTail: "", product: "Avgas", transAmt: 34.61, chargesFees: 0.78, customerNet: 33.83, gallons: 5 },
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000626", cardType: "Visa Purch", transId: "12283035347", aviationTail: "", product: "Avgas", transAmt: 382.79, chargesFees: 8.61, customerNet: 374.18, gallons: 53 }
];

var report = CCReport.buildReconciliationReport({ reimbursements: reimbursements, transactions: transactions });

var failures = [];
function assert(cond, msg) { if (!cond) failures.push(msg); }

assert(report.invoices.length === 2, "expected 2 invoices, got " + report.invoices.length);

var inv1 = report.invoices.filter(function (i) { return i.refdocNo === "2627124007"; })[0];
assert(!!inv1, "invoice 2627124007 missing");
if (inv1) {
  assert(inv1.batches.length === 1, "expected 1 batch in invoice 2627124007, got " + inv1.batches.length);
  var b = inv1.batches[0];
  assert(b.cards.length === 7, "expected 7 card rows, got " + b.cards.length);
  assert(b.allMatched === true, "expected batch 25/9910232397 to be fully matched, allMatched=" + b.allMatched);
  assert(b.txnCount === 13, "expected 13 total txns in batch, got " + b.txnCount);
  assert(Math.abs(b.gross - 4190.11) < 0.01, "expected batch gross 4190.11, got " + b.gross);
  assert(inv1.invoiceDate === "2026-06-25", "expected invoiceDate 2026-06-25 (batchDate+1), got " + inv1.invoiceDate);
  assert(inv1.invoiceDateSource === "derived", "no invoiceDates supplied, so source should be derived, got " + inv1.invoiceDateSource);

  var byCard = {};
  b.cards.forEach(function (c) { byCard[c.cardType] = c; });
  assert(byCard["MasterCard"].matched && byCard["MasterCard"].actualCount === 3 && Math.abs(byCard["MasterCard"].actualGross - 374.92) < 0.01, "MasterCard mismatch: " + JSON.stringify(byCard["MasterCard"]));
  assert(byCard["Visa"].matched && byCard["Visa"].actualCount === 3 && Math.abs(byCard["Visa"].actualGross - 246.06) < 0.01, "Visa mismatch: " + JSON.stringify(byCard["Visa"]));
  assert(byCard["Avcard CoBrand"].matched && byCard["Avcard CoBrand"].actualCount === 2, "Avcard CoBrand mismatch: " + JSON.stringify(byCard["Avcard CoBrand"]));
  assert(byCard["MasterCard Fleet"].matched && byCard["MasterCard Fleet"].actualCount === 1, "MasterCard Fleet mismatch");
  assert(byCard["American Express"].matched && byCard["American Express"].actualCount === 1, "Amex mismatch");
  assert(byCard["Avcard"].matched && byCard["Avcard"].actualCount === 2, "Avcard mismatch");
  assert(byCard["Visa Purch"].matched && byCard["Visa Purch"].actualCount === 1, "Visa Purch mismatch");
}

var inv2 = report.invoices.filter(function (i) { return i.refdocNo === "2627056033"; })[0];
assert(!!inv2, "invoice 2627056033 missing");
if (inv2) {
  var b2 = inv2.batches[0];
  var card2 = b2.cards[0];
  assert(card2.matched === false, "expected negative-control card to be UNmatched, got matched=" + card2.matched);
  assert(card2.actualCount === 0, "expected 0 actual transactions for negative control, got " + card2.actualCount);
}

assert(report.grandTotal.txnCount === 13, "grand total txnCount expected 13, got " + report.grandTotal.txnCount);
assert(report.grandTotal.unmatchedCount === 0, "expected 0 unmatched transactions (all 13 claimed), got " + report.grandTotal.unmatchedCount);
assert(report.grandTotal.matchedCount === 7, "expected 7 matched card rows, got " + report.grandTotal.matchedCount);

/*
 * Fixture 3: invoice dates supplied from CCReimbursementPull::dPostDate.
 *
 * Both of this fixture's invoices were checked live, and for both of them the
 * old max(batchDate)+1 rule happens to agree with the real posted date:
 *   2627124007  batchDate 2026-06-24  derived 6/25  dPostDate 2026-06-25
 *   2627056033  batchDate 2026-05-24  derived 5/25  dPostDate 2026-05-25
 * That agreement is exactly why these two cannot prove anything on their own --
 * the assertions would pass whether or not the map was ever read. The real
 * disagreement lives on a refdoc that is not in this fixture (2627122565:
 * derived 6/24, actually posted 6/23), so precedence is proved below with an
 * obviously impossible sentinel date instead. A passing sentinel means the map
 * won; nothing else could produce that value.
 */
var reportWithDates = CCReport.buildReconciliationReport({
  reimbursements: reimbursements,
  transactions: transactions,
  invoiceDates: { "2627124007": "2026-06-25", "2627056033": "2026-05-25" }
});

var d1 = reportWithDates.invoices.filter(function (i) { return i.refdocNo === "2627124007"; })[0];
var d2 = reportWithDates.invoices.filter(function (i) { return i.refdocNo === "2627056033"; })[0];
assert(d1 && d1.invoiceDate === "2026-06-25", "posted date 2026-06-25 not applied, got " + (d1 && d1.invoiceDate));
assert(d1 && d1.invoiceDateSource === "posted", "expected source posted, got " + (d1 && d1.invoiceDateSource));
assert(d2 && d2.invoiceDate === "2026-05-25", "posted date 2026-05-25 not applied, got " + (d2 && d2.invoiceDate));
assert(d2 && d2.invoiceDateSource === "posted", "expected source posted, got " + (d2 && d2.invoiceDateSource));

// Precedence: a sentinel no derivation could ever produce. This is the
// assertion that actually catches the map being ignored.
var reportSentinel = CCReport.buildReconciliationReport({
  reimbursements: reimbursements,
  transactions: transactions,
  invoiceDates: { "2627124007": "2099-12-31" }
});
var s1 = reportSentinel.invoices.filter(function (i) { return i.refdocNo === "2627124007"; })[0];
assert(s1 && s1.invoiceDate === "2099-12-31", "supplied date must win over the derivation, got " + (s1 && s1.invoiceDate));

// The array form, which is what the FileMaker script actually sends.
var reportArray = CCReport.buildReconciliationReport({
  reimbursements: reimbursements,
  transactions: transactions,
  invoiceDates: [
    { refdocNo: "2627124007", invoiceDate: "2099-12-31" },
    { refdocNo: "2627056033", invoiceDate: "2026-05-25T00:00:00" }
  ]
});
var a1 = reportArray.invoices.filter(function (i) { return i.refdocNo === "2627124007"; })[0];
var a2 = reportArray.invoices.filter(function (i) { return i.refdocNo === "2627056033"; })[0];
assert(a1 && a1.invoiceDate === "2099-12-31", "array form not honoured, got " + (a1 && a1.invoiceDate));
assert(a1 && a1.invoiceDateSource === "posted", "array form should mark posted, got " + (a1 && a1.invoiceDateSource));
assert(a2 && a2.invoiceDate === "2026-05-25", "array form should trim the timestamp, got " + (a2 && a2.invoiceDate));

// A timestamp-shaped value must be accepted too: dPostDate comes out of
// FileMaker as "2026-05-25T00:00:00", not a bare date.
var reportTs = CCReport.buildReconciliationReport({
  reimbursements: reimbursements,
  transactions: transactions,
  invoiceDates: { "2627056033": "2026-05-25T00:00:00" }
});
var t2 = reportTs.invoices.filter(function (i) { return i.refdocNo === "2627056033"; })[0];
assert(t2 && t2.invoiceDate === "2026-05-25", "timestamp form should be trimmed to a date, got " + (t2 && t2.invoiceDate));

// A refdoc absent from the map must still fall back rather than blanking out.
var f1 = reportTs.invoices.filter(function (i) { return i.refdocNo === "2627124007"; })[0];
assert(f1 && f1.invoiceDate === "2026-06-25", "missing entry should fall back to the derivation, got " + (f1 && f1.invoiceDate));
assert(f1 && f1.invoiceDateSource === "derived", "missing entry should be flagged derived, got " + (f1 && f1.invoiceDateSource));

if (failures.length === 0) {
  console.log("ALL TESTS PASSED (" + 25 + " assertions across 3 fixtures)");
} else {
  console.log("FAILURES:");
  failures.forEach(function (f) { console.log(" - " + f); });
  process.exit(1);
}

// Dump the full report so it can be piped into the HTML preview builder.
require("fs").writeFileSync("./golden-report-output.json", JSON.stringify(report, null, 2));
console.log("Wrote golden-report-output.json");
