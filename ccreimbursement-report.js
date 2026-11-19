/*
 * CCReimbursement / Transaction reconciliation report engine.
 *
 * Written in plain ES5 so it drops straight into MBS's JS component
 * (JS.New / JS.AddFunction / JS.CallFunction), which runs on Duktape and
 * is the only MBS JavaScript path that works headless on FileMaker Server
 * (no WebViewer required). This file has ZERO dependencies on window,
 * DOM, fetch, etc. - it is pure data-in / JSON-out.
 *
 * FileMaker-side usage (see the implementation spec doc for full script
 * steps):
 *   1. Load this file's source into a variable (e.g. via a text field or
 *      by reading it from disk with MBS("Text.ReadTextFile"; path)).
 *   2. JS.New a JS environment.
 *   3. JS.Evaluate the environment with this file's source (NOT
 *      JS.AddFunction — this file is a whole script, not a single
 *      function-literal, and it sets `global.buildReconciliationReport`
 *      itself as a side effect) so `buildReconciliationReport` becomes callable.
 *   4. Build the two input arrays (see INPUT SHAPE below) from
 *      ExecuteSQL/loop results and JSON.stringify them into FileMaker
 *      variables.
 *   5. JS.CallFunction( env ; "buildReconciliationReport" ; jsonArgsText )
 *      and JSON-parse the result back into FileMaker.
 *
 * ------------------------------------------------------------------
 * INPUT SHAPE
 * ------------------------------------------------------------------
 * buildReconciliationReport(input) where input = {
 *   reimbursements: [
 *     {
 *       refdocNo:  string   // CCReimbursement::cRefdocNo  -> "CC Invoice #"
 *       batchNo:   string   // CCReimbursement::cBatchNo
 *       epos:      string   // CCReimbursement::cEpos
 *       batchDate: string   // CCReimbursement::dBatchDate, "YYYY-MM-DD" or
 *                           // "YYYY-MM-DDTHH:MM:SS" (FileMaker ISO export)
 *       cardType:  string   // CCReimbursement::nCardType (raw code, e.g. "MASTERCRD")
 *       saleCount: number   // CCReimbursement::cSaleCount (expected txn count)
 *       gross:     number   // CCReimbursement::cGross (stored negative; abs() is the expected dollar total)
 *       procFee:   number   // CCReimbursement::cProcFee
 *       net:       number   // CCReimbursement::cNet
 *       id:        string   // CCReimbursement::transId or any stable row id, used for traceability only
 *     }, ...
 *   ],
 *   transactions: [
 *     {
 *       transDate:    string  // Transaction::Trans Date, "M/D/YYYY"
 *       batchNbr:     string  // Transaction::Batch Nbr
 *       eposNbr:      string  // Transaction::Epos Nbr
 *       invoiceNbr:   string  // Transaction::Invoice Nbr
 *       cardType:     string  // Transaction::Card Type (display name, e.g. "MasterCard")
 *       transId:      string  // Transaction::Trans Id
 *       aviationTail: string  // Transaction::Aviation Tail
 *       product:      string  // Transaction::Product
 *       transAmt:     number  // Transaction::Trans Amt
 *       chargesFees:  number  // Transaction::Charges _ Fees
 *       customerNet:  number  // Transaction::Customer Net
 *       gallons:      number  // Transaction::Gallons
 *     }, ...
 *   ],
 *   invoiceDates: {              // OPTIONAL. refdocNo -> "YYYY-MM-DD", the real
 *     "2627122565": "2026-06-23" // invoice date from CCReimbursementPull::dPostDate.
 *   },                           // Verified one date per invoice: 251 pull rows
 *                                // cover 207 refdocs and NO refdoc carries two
 *                                // different dPostDates, so this map is unambiguous.
 *                                // Passed as its own result set rather than joined
 *                                // onto the reimbursement rows, because 44 of those
 *                                // pull rows are duplicates and a SQL join on
 *                                // cRefdocNo would fan the reimbursement rows out.
 *   options: {
 *     matchWindowDays: number   // default 10, per business rule
 *     centTolerance:   number   // default 0.02, float-rounding slack for $ comparisons
 *   }
 * }
 *
 * ------------------------------------------------------------------
 * OUTPUT SHAPE
 * ------------------------------------------------------------------
 * {
 *   invoices: [                          // "Summary by Batch" tab, level 1
 *     {
 *       refdocNo, invoiceDate,           // the real dPostDate when input.invoiceDates supplies one
 *       invoiceDateSource,               // "posted" when it came from dPostDate, "derived" when it
 *                                        // fell back to max(batchDate)+1. The derivation is only an
 *                                        // observed convention and is demonstrably wrong: of four
 *                                        // invoices checked against live data it got three right and
 *                                        // put 2627122565 on 6/24 when it actually posted 6/23. Any
 *                                        // report showing "derived" should be treated as an estimate.
 *       txnCount, gross, procFee, net,   // sums across the whole invoice
 *       batches: [                       // level 2
 *         {
 *           batchNo, epos, batchDate, allMatched,
 *           cardCount, txnCount, gross, procFee, net,
 *           cards: [                     // level 3
 *             {
 *               cardType, cardTypeRaw, saleCount, gross, procFee, net,
 *               matched, actualCount, actualGross, delta,
 *               transactions: [          // level 4
 *                 { transDate, invoiceNbr, product, aviationTail,
 *                   transAmt, chargesFees, customerNet, gallons, transId }
 *               ]
 *             }, ...
 *           ]
 *         }, ...
 *       ]
 *     }, ...
 *   ],
 *   unmatchedTransactions: [ ... ],      // transactions never claimed by any CCReimbursement row
 *   flatTransactions: [ ... ],           // "Transaction Data" tab: every transaction, matched or not,
 *                                        // each annotated with the refdocNo/batchNo/cardType it landed under (or null)
 *   grandTotal: { txnCount, gross, procFee, net, matchedCount, unmatchedCount }
 * }
 */

(function (global) {
  "use strict";

  var CARD_TYPE_MAP = {
    "DISCOVER": "Discover",
    "MASTERCRD": "MasterCard",
    "MASTERCARD": "MasterCard",
    "VISA": "Visa",
    "AMEX": "American Express",
    "AMERICANEXPRESS": "American Express",
    "VISA PUR": "Visa Purch",
    "VISAPUR": "Visa Purch",
    "VISA PURCH": "Visa Purch",
    "VISA FLT": "Visa Fleet",
    "VISAFLT": "Visa Fleet",
    "MULTI": "MultiService",
    "MULTISERVICE": "MultiService",
    "AVCARD": "Avcard",
    "AVCARDCOB": "Avcard CoBrand",
    "AVCARD COBRAND": "Avcard CoBrand",
    "MC FLEET": "MasterCard Fleet",
    "MCFLEET": "MasterCard Fleet",
    "BRANDED": "Synchrony Branded",
    "SYNCHRONY BRANDED": "Synchrony Branded",
    "WEX P66": "WEX P66",
    "MASTERCARD PURCH": "MasterCard Purch",
    "MC PURCH": "MasterCard Purch",
    // Identity entries so already-correct Transaction::Card Type display
    "MASTERCARD FLEET": "MasterCard Fleet"
  };

  // Normalizes a card-type code/label to a canonical display name so
  // CCReimbursement::nCardType ("MASTERCRD") and Transaction::Card Type
  // ("MasterCard") can be compared reliably regardless of which side the
  // value came from. Known codes go through CARD_TYPE_MAP. Anything
  // unmapped falls back to a conservative title-case that only rewrites
  // words that are ENTIRELY uppercase (raw reimbursement codes like
  // "MASTERCRD") - mixed-case input (already-correct display names like
  // "MasterCard Fleet") is left exactly as-is, so an unmapped Transaction
  // card type never gets mangled ("MasterCard" must never become
  // "Mastercard").
  function normalizeCardType(raw) {
    if (!raw) return "";
    var trimmed = String(raw).trim();
    var key = trimmed.toUpperCase();
    if (CARD_TYPE_MAP[key]) return CARD_TYPE_MAP[key];
    var words = trimmed.split(/\s+/);
    for (var i = 0; i < words.length; i++) {
      var word = words[i];
      if (word.length > 0 && word === word.toUpperCase()) {
        words[i] = word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
      }
      // else: leave already-mixed-case words untouched.
    }
    return words.join(" ");
  }

  // Parses "YYYY-MM-DD", "YYYY-MM-DDTHH:MM:SS", or "M/D/YYYY" into a
  // day-granularity integer (days since epoch) so date-window math is
  // just integer subtraction - no timezone/DST surprises.
  function parseDateToDayNumber(s) {
    if (!s) return null;
    s = String(s).trim();
    var y, m, d;
    var isoMatch = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (isoMatch) {
      y = parseInt(isoMatch[1], 10);
      m = parseInt(isoMatch[2], 10);
      d = parseInt(isoMatch[3], 10);
    } else {
      var usMatch = s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/);
      if (!usMatch) return null;
      m = parseInt(usMatch[1], 10);
      d = parseInt(usMatch[2], 10);
      y = parseInt(usMatch[3], 10);
    }
    // Days-since-epoch via a simple proleptic Gregorian calc (UTC, no DST).
    var a = Math.floor((14 - m) / 12);
    var y2 = y + 4800 - a;
    var m2 = m + 12 * a - 3;
    var jdn = d + Math.floor((153 * m2 + 2) / 5) + 365 * y2 + Math.floor(y2 / 4) - Math.floor(y2 / 100) + Math.floor(y2 / 400) - 32045;
    return jdn;
  }

  function toNumber(v) {
    if (v === null || v === undefined || v === "") return 0;
    var n = parseFloat(v);
    return isNaN(n) ? 0 : n;
  }

  // Rounds to the nearest cent to kill float-representation noise like
  // 148.41999999999998749 before it leaks into displayed totals.
  function roundCents(n) {
    return Math.round(n * 100) / 100;
  }

  // Counts only the legs that move money TOWARD the customer. P66's
  // cSaleCount counts exactly these, while cGross nets every leg in the
  // batch -- so a void-and-rebill pair (-306.00 then +306.00) is reported as
  // saleCount 1 with gross 0.00. Comparing the raw leg count to saleCount
  // could therefore never hold for a batch containing a void or refund, and
  // every such batch printed "no match" while its money reconciled exactly.
  function countPositiveAmts(amts) {
    var n = 0;
    for (var i = 0; i < amts.length; i++) if (amts[i] > 0) n++;
    return n;
  }

  // Gallons arrive with three decimals (24.099), so they keep three here and
  // are only cut to two when printed. Rounding to two at every level would let
  // the rounding drift and the grand total stop agreeing with its rows.
  function roundGallons(n) {
    return Math.round(n * 1000) / 1000;
  }

  function pad6(s) {
    s = String(s === null || s === undefined ? "" : s).trim();
    while (s.length < 6 && /^[0-9]*$/.test(s)) s = "0" + s;
    return s;
  }

  function addDays(dayNumber, days) {
    return dayNumber + days;
  }

  /**
   * Core matcher. Builds a candidate pool keyed by batchNbr|eposNbr|cardType,
   * then for each CCReimbursement row (processed in dBatchDate order so the
   * earliest cycle claims its transactions first) tries:
   *   Phase 1 - exact same-day match: candidates whose transDate equals the
   *             reimbursement's batchDate exactly. If the count and sum line
   *             up with cSaleCount/cGross, take them - this is the common
   *             case (see golden fixture: cRefdocNo 2627124007).
   *   Phase 2 - windowed fallback: if phase 1 didn't fully reconcile, widen
   *             to any unclaimed candidate within matchWindowDays of
   *             batchDate, closest-date-first, taking up to saleCount of them.
   * Any transaction never claimed is reported separately so mismatches are
   * visible rather than silently dropped - the report is a reconciliation
   * tool, so "no match found" has to surface, not disappear.
   */
  function buildReconciliationReport(input) {
    input = input || {};
    var reimbursements = input.reimbursements || [];
    var transactions = input.transactions || [];
    // Accepts either { refdocNo: date } or [ { refdocNo, invoiceDate }, ... ].
    // The array form exists for the FileMaker side: that script builds every
    // other payload by appending objects to a JSON array in a loop, and a map
    // would mean keying JSONSetElement on a refdoc like "2627124007", where a
    // bare numeric-looking key is asking for trouble from FileMaker's JSON path
    // parser. Same data either way; the engine normalises to a lookup here.
    var invoiceDates = {};
    (function (src) {
      if (!src) return;
      if (Object.prototype.toString.call(src) === "[object Array]") {
        for (var q = 0; q < src.length; q++) {
          var e = src[q];
          if (e && e.refdocNo) invoiceDates[String(e.refdocNo).trim()] = e.invoiceDate;
        }
      } else {
        for (var key in src) {
          if (Object.prototype.hasOwnProperty.call(src, key)) invoiceDates[String(key).trim()] = src[key];
        }
      }
    })(input.invoiceDates);
    var options = input.options || {};
    var windowDays = options.matchWindowDays || 10;
    var centTolerance = options.centTolerance || 0.02;

    // ---- Prep transactions: normalize + index by join key ----
    var pool = []; // parallel array of {tx, claimed}
    var poolByKey = {};
    for (var i = 0; i < transactions.length; i++) {
      var tx = transactions[i];
      var norm = normalizeCardType(tx.cardType);
      var rec = {
        tx: tx,
        claimed: false,
        dayNum: parseDateToDayNumber(tx.transDate),
        normCardType: norm
      };
      var key = String(tx.batchNbr).trim() + "|" + String(tx.eposNbr).trim() + "|" + norm;
      if (!poolByKey[key]) poolByKey[key] = [];
      poolByKey[key].push(rec);
      pool.push(rec);
    }

    // ---- Prep reimbursements: normalize + sort by batchDate ascending ----
    // CCReimbursement stores the DIRECTION of the money, not its magnitude. A
    // sale is negative (Purvis owes the airport); a refund, chargeback or
    // fee-only item is positive (it comes back off what is owed). The
    // statement prints a sale as a positive credit, so gross and net are
    // NEGATED here rather than passed through Math.abs(). abs() turned every
    // refund into a credit, so instead of subtracting it the statement added
    // it -- each one landing at twice its value. Mercer County Airport's
    // 10/28-11/3/2026 statement printed $6,366.77 against a $6,154.09 deposit:
    // exactly 2 x ($6.89 fee-only + $99.45 refund).
    //
    // procFee is a positive deduction in both orientations, so it keeps its own
    // sign. The source satisfies cNet = cGross + cProcFee, so negating gross and
    // net leaves the printed identity net = gross - procFee intact.
    //
    // Written as (0 - x) rather than (-x) so a zero gross stays +0 and never
    // reaches the statement as "-0".
    var reimList = [];
    for (var j = 0; j < reimbursements.length; j++) {
      var r = reimbursements[j];
      reimList.push({
        src: r,
        normCardType: normalizeCardType(r.cardType),
        dayNum: parseDateToDayNumber(r.batchDate),
        grossSigned: roundCents(0 - toNumber(r.gross)),
        procFeeSigned: roundCents(toNumber(r.procFee)),
        netSigned: roundCents(0 - toNumber(r.net)),
        saleCount: toNumber(r.saleCount)
      });
    }
    reimList.sort(function (a, b) { return (a.dayNum || 0) - (b.dayNum || 0); });

    var cardRows = [];

    for (var k = 0; k < reimList.length; k++) {
      var item = reimList[k];
      var key2 = String(item.src.batchNo).trim() + "|" + String(item.src.epos).trim() + "|" + item.normCardType;
      var candidates = poolByKey[key2] || [];

      // Phase 1: exact same-day candidates, unclaimed.
      var sameDayUnclaimed = [];
      for (var c1 = 0; c1 < candidates.length; c1++) {
        if (!candidates[c1].claimed && candidates[c1].dayNum === item.dayNum) {
          sameDayUnclaimed.push(candidates[c1]);
        }
      }

      var chosen = [];
      var sameDayAmts = [];
      var sameDaySum = 0;
      for (var s = 0; s < sameDayUnclaimed.length; s++) {
        var amt1 = toNumber(sameDayUnclaimed[s].tx.transAmt);
        sameDayAmts.push(amt1);
        sameDaySum += amt1;
      }
      // The sum is the authority: cGross nets every leg in the batch, so the
      // whole same-day set must add up to it. The positive-leg count is
      // corroboration for the case where the sum drifts a cent.
      var sameDaySumOk = Math.abs(roundCents(sameDaySum) - item.grossSigned) <= centTolerance;
      var sameDayCountOk = countPositiveAmts(sameDayAmts) === item.saleCount;

      if (sameDayUnclaimed.length > 0 && (sameDaySumOk || sameDayCountOk)) {
        chosen = sameDayUnclaimed;
      } else {
        // Phase 2: widen to the +/- windowDays window, closest date first.
        //
        // Candidates are already keyed to this exact batch + EPOS + card type,
        // so the window only absorbs drift between the batch date and the
        // transaction dates. Batch numbers RECYCLE (EPOS 9910232025 carries a
        // batch 05 on both 2026-08-18 and 2026-10-09), so this window is the
        // only thing keeping two periods' legs apart. Never widen it to make a
        // stubborn batch reconcile.
        //
        // Legs are taken a whole day at a time rather than up to saleCount of
        // them. A void-and-rebill pair sits on one day and nets to zero inside
        // the batch; a count-limited prefix could take one half of the pair and
        // leave its full value in the sum. Days are added only until the set
        // reconciles, so the narrow window stays narrow in practice too.
        var byDay = {};
        var dayOrder = [];
        for (var c2 = 0; c2 < candidates.length; c2++) {
          var cand = candidates[c2];
          if (cand.claimed) continue;
          if (cand.dayNum === null || item.dayNum === null) continue;
          var diff = Math.abs(cand.dayNum - item.dayNum);
          if (diff > windowDays) continue;
          if (!byDay[cand.dayNum]) {
            byDay[cand.dayNum] = [];
            dayOrder.push({ dayNum: cand.dayNum, diff: diff });
          }
          byDay[cand.dayNum].push(cand);
        }
        dayOrder.sort(function (a, b) { return a.diff - b.diff; });

        for (var d = 0; d < dayOrder.length; d++) {
          // Stop as soon as there is nothing more to gain: either the legs
          // already add up to cGross, or every positive leg saleCount promised
          // has been found and another day could only overshoot.
          if (chosen.length > 0) {
            var soFar = [];
            for (var q = 0; q < chosen.length; q++) soFar.push(toNumber(chosen[q].tx.transAmt));
            var sumSoFar = 0;
            for (var q2 = 0; q2 < soFar.length; q2++) sumSoFar += soFar[q2];
            if (Math.abs(roundCents(sumSoFar) - item.grossSigned) <= centTolerance) break;
            if (item.saleCount > 0 && countPositiveAmts(soFar) >= item.saleCount) break;
          }
          var group = byDay[dayOrder[d].dayNum];
          for (var g = 0; g < group.length; g++) chosen.push(group[g]);
        }

        // If the window held nothing, fall back to whatever exact-day set we had.
        if (chosen.length === 0 && sameDayUnclaimed.length > 0) chosen = sameDayUnclaimed;
      }

      var actualSum = 0;
      var cardGallons = 0;
      var txnList = [];
      var txnAmts = [];
      for (var x = 0; x < chosen.length; x++) {
        chosen[x].claimed = true;
        var t = chosen[x].tx;
        txnAmts.push(toNumber(t.transAmt));
        actualSum += toNumber(t.transAmt);
        cardGallons += toNumber(t.gallons);
        txnList.push({
          transDate: t.transDate,
          invoiceNbr: pad6(t.invoiceNbr),
          product: t.product || "",
          aviationTail: t.aviationTail || "",
          transAmt: roundCents(toNumber(t.transAmt)),
          chargesFees: roundCents(toNumber(t.chargesFees)),
          customerNet: roundCents(toNumber(t.customerNet)),
          gallons: t.gallons === "" || t.gallons === null || t.gallons === undefined ? null : toNumber(t.gallons),
          transId: t.transId || ""
        });
      }
      actualSum = roundCents(actualSum);

      // Count the POSITIVE legs, not every leg: see countPositiveAmts above.
      var matched = countPositiveAmts(txnAmts) === item.saleCount &&
        Math.abs(actualSum - item.grossSigned) <= centTolerance;

      cardRows.push({
        refdocNo: String(item.src.refdocNo),
        batchNo: String(item.src.batchNo),
        epos: String(item.src.epos),
        batchDate: item.src.batchDate,
        batchDayNum: item.dayNum,
        cardType: item.normCardType,
        cardTypeRaw: item.src.cardType,
        saleCount: item.saleCount,
        gross: item.grossSigned,
        procFee: item.procFeeSigned,
        net: item.netSigned,
        matched: matched,
        actualCount: txnList.length,
        actualGross: actualSum,
        delta: roundCents(actualSum - item.grossSigned),
        // Summed from the matched transactions: CCReimbursement carries no gallons.
        gallons: roundGallons(cardGallons),
        transactions: txnList
      });
    }

    // ---- Roll up: invoice (refdocNo) -> batch (batchNo+epos) -> card ----
    var invoiceMap = {};
    var invoiceOrder = [];
    for (var ci = 0; ci < cardRows.length; ci++) {
      var cr = cardRows[ci];
      if (!invoiceMap[cr.refdocNo]) {
        invoiceMap[cr.refdocNo] = { refdocNo: cr.refdocNo, batchMap: {}, batchOrder: [], maxDayNum: null };
        invoiceOrder.push(cr.refdocNo);
      }
      var inv = invoiceMap[cr.refdocNo];
      if (inv.maxDayNum === null || (cr.batchDayNum !== null && cr.batchDayNum > inv.maxDayNum)) {
        inv.maxDayNum = cr.batchDayNum;
      }
      var batchKey = cr.batchNo + "|" + cr.epos;
      if (!inv.batchMap[batchKey]) {
        inv.batchMap[batchKey] = {
          batchNo: cr.batchNo, epos: cr.epos, batchDate: cr.batchDate, cards: []
        };
        inv.batchOrder.push(batchKey);
      }
      inv.batchMap[batchKey].cards.push(cr);
    }

    function dayNumToISO(dn) {
      if (dn === null || dn === undefined) return null;
      // Inverse of the Julian-day calc in parseDateToDayNumber.
      var a = dn + 32044;
      var b = Math.floor((4 * a + 3) / 146097);
      var c = a - Math.floor((146097 * b) / 4);
      var d2 = Math.floor((4 * c + 3) / 1461);
      var e = c - Math.floor((1461 * d2) / 4);
      var m2 = Math.floor((5 * e + 2) / 153);
      var day = e - Math.floor((153 * m2 + 2) / 5) + 1;
      var month = m2 + 3 - 12 * Math.floor(m2 / 10);
      var year = 100 * b + d2 - 4800 + Math.floor(m2 / 10);
      var mm = (month < 10 ? "0" : "") + month;
      var dd = (day < 10 ? "0" : "") + day;
      return year + "-" + mm + "-" + dd;
    }

    var invoices = [];
    for (var io = 0; io < invoiceOrder.length; io++) {
      var refdoc = invoiceOrder[io];
      var invSrc = invoiceMap[refdoc];
      var batches = [];
      var invTxnCount = 0, invGross = 0, invProcFee = 0, invNet = 0, invGallons = 0;
      for (var bo = 0; bo < invSrc.batchOrder.length; bo++) {
        var b = invSrc.batchMap[invSrc.batchOrder[bo]];
        var batchTxnCount = 0, batchGross = 0, batchProcFee = 0, batchNet = 0, batchGallons = 0, batchAllMatched = true;
        for (var bc = 0; bc < b.cards.length; bc++) {
          var card = b.cards[bc];
          batchTxnCount += card.actualCount;
          batchGross = roundCents(batchGross + card.gross);
          batchProcFee = roundCents(batchProcFee + card.procFee);
          batchNet = roundCents(batchNet + card.net);
          batchGallons = roundGallons(batchGallons + card.gallons);
          if (!card.matched) batchAllMatched = false;
        }
        batches.push({
          batchNo: b.batchNo, epos: b.epos, batchDate: b.batchDate,
          allMatched: batchAllMatched, cardCount: b.cards.length,
          txnCount: batchTxnCount, gross: batchGross, procFee: batchProcFee, net: batchNet,
          gallons: batchGallons,
          cards: b.cards
        });
        invTxnCount += batchTxnCount;
        invGross = roundCents(invGross + batchGross);
        invProcFee = roundCents(invProcFee + batchProcFee);
        invNet = roundCents(invNet + batchNet);
        invGallons = roundGallons(invGallons + batchGallons);
      }
      // Prefer the real posted date. The max(batchDate)+1 rule below is only an
      // observed convention: checked against live data it agreed on three of four
      // invoices and was a day late on the fourth, so it is a fallback, not a
      // source of truth. In the normal path it never fires -- the period filter
      // selects refdocs *from* CCReimbursementPull, so every invoice in the result
      // set has a dPostDate by construction. invoiceDateSource records which was
      // used so a wrong date can never look like a confirmed one.
      var postedDate = invoiceDates[refdoc];
      var invoiceDate, invoiceDateSource;
      if (postedDate) {
        invoiceDate = String(postedDate).slice(0, 10);
        invoiceDateSource = "posted";
      } else {
        invoiceDate = invSrc.maxDayNum !== null ? dayNumToISO(addDays(invSrc.maxDayNum, 1)) : null;
        invoiceDateSource = "derived";
      }
      invoices.push({
        refdocNo: refdoc, invoiceDate: invoiceDate, invoiceDateSource: invoiceDateSource,
        txnCount: invTxnCount, gross: invGross, procFee: invProcFee, net: invNet,
        gallons: invGallons,
        batches: batches
      });
    }

    // ---- Unmatched transactions (never claimed by any reimbursement row) ----
    var unmatchedTransactions = [];
    var flatTransactions = [];
    for (var p = 0; p < pool.length; p++) {
      var pr = pool[p];
      var flatRow = {
        transDate: pr.tx.transDate,
        batchNbr: pr.tx.batchNbr,
        eposNbr: pr.tx.eposNbr,
        invoiceNbr: pad6(pr.tx.invoiceNbr),
        cardType: pr.normCardType,
        product: pr.tx.product || "",
        aviationTail: pr.tx.aviationTail || "",
        transAmt: roundCents(toNumber(pr.tx.transAmt)),
        chargesFees: roundCents(toNumber(pr.tx.chargesFees)),
        customerNet: roundCents(toNumber(pr.tx.customerNet)),
        gallons: pr.tx.gallons === "" || pr.tx.gallons === null || pr.tx.gallons === undefined ? null : toNumber(pr.tx.gallons),
        matched: pr.claimed
      };
      flatTransactions.push(flatRow);
      if (!pr.claimed) unmatchedTransactions.push(flatRow);
    }

    var grandTotal = { txnCount: 0, gross: 0, procFee: 0, net: 0, gallons: 0, matchedCount: 0, unmatchedCount: unmatchedTransactions.length };
    for (var gi = 0; gi < invoices.length; gi++) {
      grandTotal.txnCount += invoices[gi].txnCount;
      grandTotal.gross = roundCents(grandTotal.gross + invoices[gi].gross);
      grandTotal.procFee = roundCents(grandTotal.procFee + invoices[gi].procFee);
      grandTotal.net = roundCents(grandTotal.net + invoices[gi].net);
      grandTotal.gallons = roundGallons(grandTotal.gallons + invoices[gi].gallons);
    }
    for (var mi = 0; mi < cardRows.length; mi++) {
      if (cardRows[mi].matched) grandTotal.matchedCount++;
    }

    return {
      invoices: invoices,
      unmatchedTransactions: unmatchedTransactions,
      flatTransactions: flatTransactions,
      grandTotal: grandTotal
    };
  }

  var api = {
    buildReconciliationReport: buildReconciliationReport,
    normalizeCardType: normalizeCardType,
    parseDateToDayNumber: parseDateToDayNumber
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  if (typeof global !== "undefined") {
    global.buildReconciliationReport = buildReconciliationReport;
    global.CCReport = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
