var CCReport = require("./ccreimbursement-report.js");

var reimbursements = [
  { refdocNo: "2627124007", batchNo: "25", epos: "9910232397", batchDate: "2026-06-24", cardType: "MC FLEET", saleCount: 1, gross: -1389.74, procFee: 38.22, net: -1351.52, id: "r3" }
];
var transactions = [
  { transDate: "6/24/2026", batchNbr: "25", eposNbr: "9910232397", invoiceNbr: "000618", cardType: "MasterCard Fleet", transId: "12283035339", aviationTail: "", product: "Jet Fuel", transAmt: 1389.74, chargesFees: 38.22, customerNet: 1351.52, gallons: 179 }
];
var report = CCReport.buildReconciliationReport({ reimbursements: reimbursements, transactions: transactions });
console.log(JSON.stringify(report, null, 2));
console.log("normalize MC FLEET ->", CCReport.normalizeCardType("MC FLEET"));
console.log("normalize MasterCard Fleet ->", CCReport.normalizeCardType("MasterCard Fleet"));
