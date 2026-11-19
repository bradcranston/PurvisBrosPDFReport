// Regression check for the refund/fee sign fix, built from the 17 real
// CCReimbursement rows for MERCER COUNTY AIRPORT, period 2026-10-28..11-03,
// read live from PBSalesForce. Two rows carry a POSITIVE cNet (a $6.89
// fee-only item and a $99.45 refund) -- the rows Math.abs() used to flip.
// Expected statement total after the fix: the $6,154.09 that was deposited.
var CCReport = require("./ccreimbursement-report.js");

var rows = [
  ["2627633284","23","9910236299","2026-10-27","DISCOVER", 1,  -38.50,  1.27,  -37.23],
  ["2627633284","23","9910236299","2026-10-27","MC FLEET", 1, -589.26, 16.20, -573.06],
  ["2627633284","28","9910232645","2026-10-28","VISA",     1,    0.00,  6.89,    6.89], // fee-only
  ["2627642571","25","9910236299","2026-10-28","MC FLEET", 1, -552.69, 15.20, -537.49],
  ["2627642571","25","9910236299","2026-10-28","VISA",     1, -556.14, 12.51, -543.63],
  ["2627642571","30","9910232645","2026-10-29","AMEX",     1, -224.15,  7.28, -216.87],
  ["2627642571","30","9910232645","2026-10-29","VISA",     1, -367.97,  8.28, -359.69],
  ["2627643299","27","9910236299","2026-10-29","MC FLEET", 1, -387.09, 10.64, -376.45],
  ["2627643299","32","9910232645","2026-10-30","AVCARD",   2,-1520.00, 32.68,-1487.32],
  ["2627643299","32","9910232645","2026-10-30","VISA",     0,   99.45,  0.00,   99.45], // refund
  ["2627644539","29","9910236299","2026-10-30","VISA",     2, -174.40,  3.93, -170.47],
  ["2627644539","34","9910232645","2026-10-31","MULTI",    1, -100.00,  3.35,  -96.65],
  ["2627644539","34","9910232645","2026-10-31","VISA",     1, -153.00,  3.44, -149.56],
  ["2627652582","31","9910236299","2026-10-31","MC FLEET", 1, -870.78, 23.95, -846.83],
  ["2627652582","36","9910232645","2026-11-01","MASTERCRD",1, -215.00,  6.34, -208.66],
  ["2627661360","38","9910232645","2026-11-02","VISA",     2, -150.00, 13.51, -136.49],
  ["2627662576","40","9910232645","2026-11-03","VISA",     1, -532.00, 11.97, -520.03]
];

var reimbursements = rows.map(function (r, i) {
  return { refdocNo: r[0], batchNo: r[1], epos: r[2], batchDate: r[3], cardType: r[4],
           saleCount: r[5], gross: r[6], procFee: r[7], net: r[8], id: "m" + i };
});

var report = CCReport.buildReconciliationReport({ reimbursements: reimbursements, transactions: [] });
var gt = report.grandTotal;

// The deposit is the signed sum of cNet, flipped into statement orientation.
var signedNet = rows.reduce(function (a, r) { return a + r[8]; }, 0);
var expected = Math.round(-signedNet * 100) / 100;

function check(label, actual, want) {
  var ok = Math.abs(actual - want) < 0.005;
  console.log((ok ? "  PASS  " : "  FAIL  ") + label.padEnd(34) +
              actual.toFixed(2).padStart(10) + "   expected " + want.toFixed(2));
  return ok;
}

console.log("\nMercer County Airport  10/28/2026 - 11/3/2026\n");
var ok = true;
ok = check("Gross",  gt.gross,  6331.53) && ok;
ok = check("Proc fees", gt.procFee, 177.44) && ok;
ok = check("Net (= bank deposit)", gt.net, expected) && ok;
ok = check("Net identity gross - fees", gt.gross - gt.procFee, gt.net) && ok;
ok = check("Not the old abs() total", gt.net, 6154.09) && ok;

console.log("\n  previously printed: 6366.77   overstated by " +
            (6366.77 - gt.net).toFixed(2) + "\n");
process.exit(ok ? 0 : 1);
