/*
 * Renders golden-report-output.json into an HTML preview that mirrors the
 * attached ErieOttawa fuel report's layout (CC Invoice -> Batch -> Card ->
 * Transaction hierarchy, match/no-match badges, right-aligned $ columns).
 *
 * This HTML file is NOT the final deliverable format - the real report
 * has to be a PDF built server-side with MBS/DynaPDF (see the
 * implementation spec doc). This is only a visual sanity check so we can
 * confirm the grouping/formatting is right before anyone writes a single
 * line of DynaPDF drawing code.
 */
var fs = require("fs");
var report = JSON.parse(fs.readFileSync("./golden-report-output.json", "utf8"));

function money(n) {
  var sign = n < 0 ? "-" : "";
  var abs = Math.abs(n);
  var s = abs.toFixed(2);
  var parts = s.split(".");
  parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return sign + "$" + parts[0] + "." + parts[1];
}

function esc(s) {
  return String(s === null || s === undefined ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
}

var rows = [];
report.invoices.forEach(function (inv) {
  rows.push(
    '<tr class="invoice-row"><td colspan="2">CC Invoice # ' + esc(inv.refdocNo) +
    ' <span class="muted">' + esc(inv.invoiceDate) + '</span></td>' +
    '<td class="num">' + inv.txnCount + '</td>' +
    '<td class="num">' + money(inv.gross) + '</td>' +
    '<td class="num">' + money(inv.procFee) + '</td>' +
    '<td class="num">' + money(inv.net) + '</td></tr>'
  );
  inv.batches.forEach(function (b) {
    rows.push(
      '<tr class="batch-row"><td colspan="2">&nbsp;&nbsp;Batch # ' + esc(b.batchNo) +
      ' <span class="badge ' + (b.allMatched ? 'ok' : 'bad') + '">' + (b.allMatched ? '✓ match' : '✗ no match') + '</span>' +
      '<span class="muted"> ' + esc(b.batchDate) + '</span></td>' +
      '<td class="num">' + esc(b.epos) + '</td>' +
      '<td class="num">' + b.txnCount + '</td>' +
      '<td class="num">' + money(b.gross) + '</td></tr>'
    );
    b.cards.forEach(function (card) {
      rows.push(
        '<tr class="card-row"><td colspan="2">&nbsp;&nbsp;&nbsp;&nbsp;' + esc(card.cardType) +
        ' <span class="badge ' + (card.matched ? 'ok' : 'bad') + '">' + (card.matched ? '✓' : '✗ expected ' + card.saleCount + '/' + money(card.gross)) + '</span></td>' +
        '<td class="num">' + card.saleCount + '</td>' +
        '<td class="num">' + card.actualCount + '</td>' +
        '<td class="num">' + money(card.gross) + '</td>' +
        '<td class="num">' + money(card.procFee) + '</td>' +
        '<td class="num">' + money(card.net) + '</td></tr>'
      );
      card.transactions.forEach(function (t) {
        rows.push(
          '<tr class="txn-row"><td colspan="2">&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;' + esc(t.transDate) + ' &nbsp;' + esc(t.invoiceNbr) + '</td>' +
          '<td class="num muted">' + esc(t.aviationTail || '—') + '</td>' +
          '<td class="muted">' + esc(t.product || '—') + '</td>' +
          '<td class="num">' + money(t.transAmt) + '</td>' +
          '<td class="num">' + money(t.chargesFees) + '</td>' +
          '<td class="num">' + money(t.customerNet) + (t.gallons !== null ? ' <span class="muted">' + t.gallons + ' gal</span>' : '') + '</td></tr>'
        );
      });
    });
  });
});

var html = '<!DOCTYPE html><html><head><meta charset="utf-8"><style>' +
  'body{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;background:#fff;color:#0f172a;margin:24px;font-size:13px;}' +
  'table{border-collapse:collapse;width:100%;}' +
  'th{background:#0f2a4a;color:#fff;text-align:left;padding:6px 8px;font-size:11px;text-transform:uppercase;letter-spacing:.02em;}' +
  'td{padding:4px 8px;border-bottom:1px solid #eef1f5;font-variant-numeric:tabular-nums;}' +
  '.num{text-align:right;font-family:ui-monospace,Menlo,monospace;}' +
  '.invoice-row td{background:#0f2a4a;color:#fff;font-weight:600;}' +
  '.batch-row td{background:#e8eef5;font-weight:600;}' +
  '.card-row td{color:#334155;}' +
  '.txn-row td{color:#64748b;font-size:12px;}' +
  '.muted{color:#94a3b8;font-size:11px;}' +
  '.badge{display:inline-block;padding:1px 6px;border-radius:3px;font-size:10px;margin-left:6px;}' +
  '.badge.ok{background:#dcfce7;color:#166534;}' +
  '.badge.bad{background:#fee2e2;color:#991b1b;}' +
  'h1{font-size:16px;}' +
  '</style></head><body>' +
  '<h1>Summary by Batch — preview (built from live PBSalesForce data)</h1>' +
  '<table><thead><tr><th colspan="2">CC Invoice / Batch / Card / Invoice</th><th>Batch Date / Epos</th><th>Cnt</th><th>Txns</th><th>Gross Amt</th><th>Proc Fee</th><th>Net Amt</th></tr></thead>' +
  '<tbody>' + rows.join("\n") + '</tbody>' +
  '<tfoot><tr class="invoice-row"><td colspan="2">Grand Total</td><td></td><td class="num">' + report.grandTotal.txnCount + '</td>' +
  '<td class="num">' + money(report.grandTotal.gross) + '</td><td class="num">' + money(report.grandTotal.procFee) + '</td><td class="num">' + money(report.grandTotal.net) + '</td></tr></tfoot>' +
  '</table>' +
  '<p class="muted">Matched card rows: ' + report.grandTotal.matchedCount + ' &nbsp;|&nbsp; Unmatched transactions: ' + report.grandTotal.unmatchedCount + '</p>' +
  '</body></html>';

fs.writeFileSync("./report-preview.html", html);
console.log("wrote report-preview.html");
