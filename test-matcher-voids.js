// Regression check for the void/refund MATCHER fix.
//
// P66's cSaleCount counts only the legs that move money toward the customer,
// while cGross nets every leg in the batch. A void-and-rebill pair therefore
// arrives as saleCount 1 with gross 0.00 over two transaction legs, so the old
// test -- txnList.length === item.saleCount -- could never hold and the row
// printed "no match" even though the money reconciled to the cent.
//
// Every row below is real: MERCER COUNTY AIRPORT, EPOS 9910232645, period
// 2026-10-28..11-03, read live from PBSalesForce (CCReimbursement rows and
// Transaction legs both). Four shapes, chosen to pin different edges:
//
//   batch 28 VISA    void + rebill          saleCount 1, gross    0.00, 2 legs
//   batch 32 AVCARD  two ordinary sales     saleCount 2, gross 1520.00, 2 legs
//   batch 32 VISA    pure refund, no sale   saleCount 0, gross   99.45, 1 leg
//   batch 38 VISA    two sales + one void   saleCount 2, gross  150.00, 3 legs
//
// Batch 32 carries two card types on one day on purpose: it proves the
// batch+EPOS+cardType key still keeps the Avcard legs out of the Visa row.
var CCReport = require("./ccreimbursement-report.js");

var reimbursements = [
  { refdocNo: "2627633284", batchNo: "28", epos: "9910232645", batchDate: "2026-10-28",
    cardType: "VISA",   saleCount: 1, gross:    0.00, procFee:  6.89, net:     6.89, id: "v1" },
  { refdocNo: "2627643299", batchNo: "32", epos: "9910232645", batchDate: "2026-10-30",
    cardType: "AVCARD", saleCount: 2, gross: -1520.00, procFee: 32.68, net: -1487.32, id: "v2" },
  { refdocNo: "2627643299", batchNo: "32", epos: "9910232645", batchDate: "2026-10-30",
    cardType: "VISA",   saleCount: 0, gross:   99.45, procFee:  0.00, net:    99.45, id: "v3" },
  { refdocNo: "2627661360", batchNo: "38", epos: "9910232645", batchDate: "2026-11-02",
    cardType: "VISA",   saleCount: 2, gross: -150.00, procFee: 13.51, net:  -136.49, id: "v4" }
];

var transactions = [
  { transDate: "10/28/2026", batchNbr: "28", eposNbr: "9910232645", invoiceNbr: "000119", cardType: "Visa",   transId: "12595338420", aviationTail: "",      product: "Avgas",                 transAmt: -306,   chargesFees: 0,     customerNet: -306,    gallons: -40 },
  { transDate: "10/28/2026", batchNbr: "28", eposNbr: "9910232645", invoiceNbr: "000120", cardType: "Visa",   transId: "12595338421", aviationTail: "",      product: "Avgas",                 transAmt:  306,   chargesFees: 6.89,  customerNet:  299.11, gallons:  40 },
  { transDate: "10/30/2026", batchNbr: "32", eposNbr: "9910232645", invoiceNbr: "000128", cardType: "Avcard", transId: "12600860749", aviationTail: "416FX", product: "",                      transAmt:  100,   chargesFees: 2.15,  customerNet:   97.85, gallons: "" },
  { transDate: "10/30/2026", batchNbr: "32", eposNbr: "9910232645", invoiceNbr: "000129", cardType: "Avcard", transId: "12600860750", aviationTail: "560MR", product: "Jet Fuel + Additive",   transAmt: 1420,   chargesFees: 30.53, customerNet: 1389.47, gallons: 200 },
  { transDate: "10/30/2026", batchNbr: "32", eposNbr: "9910232645", invoiceNbr: "000130", cardType: "Visa",   transId: "12600860751", aviationTail: "",      product: "Avgas",                 transAmt: -99.45, chargesFees: 0,     customerNet:  -99.45, gallons: -13 },
  { transDate: "11/2/2026",  batchNbr: "38", eposNbr: "9910232645", invoiceNbr: "000141", cardType: "Visa",   transId: "12607120297", aviationTail: "",      product: "",                      transAmt:  450,   chargesFees: 10.13, customerNet:  439.87, gallons: "" },
  { transDate: "11/2/2026",  batchNbr: "38", eposNbr: "9910232645", invoiceNbr: "000142", cardType: "Visa",   transId: "12607120298", aviationTail: "",      product: "",                      transAmt: -450,   chargesFees: 0,     customerNet: -450,    gallons: "" },
  { transDate: "11/2/2026",  batchNbr: "38", eposNbr: "9910232645", invoiceNbr: "000143", cardType: "Visa",   transId: "12607120299", aviationTail: "",      product: "",                      transAmt:  150,   chargesFees: 3.38,  customerNet:  146.62, gallons: "" }
];

var invoiceDates = [
  { refdocNo: "2627633284", invoiceDate: "2026-10-29" },
  { refdocNo: "2627643299", invoiceDate: "2026-10-31" },
  { refdocNo: "2627661360", invoiceDate: "2026-11-03" }
];

var report = CCReport.buildReconciliationReport({
  reimbursements: reimbursements, transactions: transactions, invoiceDates: invoiceDates
});

// Flatten every card row out of invoice -> batch -> card.
var cards = {};
for (var i = 0; i < report.invoices.length; i++) {
  var batches = report.invoices[i].batches;
  for (var b = 0; b < batches.length; b++) {
    for (var c = 0; c < batches[b].cards.length; c++) {
      var row = batches[b].cards[c];
      cards[row.batchNo + "|" + row.cardType] = row;
    }
  }
}

var failures = 0;
function eq(label, actual, want) {
  var ok = (typeof want === "number")
    ? Math.abs(actual - want) < 0.005
    : actual === want;
  if (!ok) failures++;
  console.log("  " + (ok ? "PASS  " : "FAIL  ") + label.padEnd(44) +
              String(actual).padStart(12) + "   expected " + String(want));
}

// Each case: key, label, expected gross/fee/net, leg count, invoice numbers.
var cases = [
  ["28|Visa",   "batch 28 VISA  void + rebill",     0.00,  6.89,   -6.89, 2, "000119,000120"],
  ["32|Avcard", "batch 32 AVCARD  two sales",    1520.00, 32.68, 1487.32, 2, "000128,000129"],
  ["32|Visa",   "batch 32 VISA  refund only",     -99.45,  0.00,  -99.45, 1, "000130"],
  ["38|Visa",   "batch 38 VISA  two sales + void", 150.00, 13.51,  136.49, 3, "000141,000142,000143"]
];

console.log("\nVoid / refund matcher -- Mercer County Airport, EPOS 9910232645\n");

for (var k = 0; k < cases.length; k++) {
  var cs = cases[k];
  var row = cards[cs[0]];
  console.log(cs[1]);
  if (!row) { console.log("  FAIL  row missing from the report"); failures++; continue; }

  eq("matched",      row.matched,     true);
  eq("gross",        row.gross,       cs[2]);
  eq("procFee",      row.procFee,     cs[3]);
  eq("net",          row.net,         cs[4]);
  eq("legs taken",   row.actualCount, cs[5]);
  eq("delta",        row.delta,       0);
  eq("actualGross == gross", row.actualGross, cs[2]);

  var invs = row.transactions.map(function (t) { return t.invoiceNbr; }).sort().join(",");
  eq("legs", invs, cs[6]);

  // The claim this whole test exists to make: the RAW leg count disagrees with
  // saleCount on three of these four rows, which is exactly what used to fail
  // them. Only the all-positive AVCARD control agrees.
  var rawAgrees = row.actualCount === row.saleCount;
  console.log("        raw leg count " + row.actualCount + " vs saleCount " +
              row.saleCount + " -> " +
              (rawAgrees ? "agrees (control row)" : "DISAGREES: old matcher printed 'no match'"));
  console.log("");
}

// Totals must still obey net = gross - procFee, and must not have moved.
var gt = report.grandTotal;
console.log("Grand total");
eq("gross",                  gt.gross,   1570.55);
eq("procFee",                gt.procFee,    53.08);
eq("net",                    gt.net,      1517.47);
eq("net identity",           gt.gross - gt.procFee, gt.net);
eq("matched card rows",      gt.matchedCount, 4);
eq("unmatched card rows",    gt.unmatchedCount, 0);
eq("transactions accounted", gt.txnCount, 8);
eq("transactions left over", report.unmatchedTransactions.length, 0);

console.log(failures === 0
  ? "\nALL TESTS PASSED (" + (cases.length * 8 + 8) + " assertions)\n"
  : "\n" + failures + " ASSERTION(S) FAILED\n");
process.exit(failures === 0 ? 0 : 1);
