  /* ============================================================
     MISSISSIPPI STUD — one deck. Put up an ante; you get two cards and three
     more go face down on the board. Before each board card turns over (3rd,
     4th and 5th street) you FOLD (everything bet so far is gone) or bet 1x, 2x
     or 3x the ante. Then your five cards are paid off the table below, every
     bet the same: Jacks or better wins, a pair of 6s through 10s pushes, less
     loses. There is no dealer hand to beat.
     Standard pay table (Wizard of Odds): 4.91% house edge. The 3 Card Bonus side bet pays off the
     three board cards alone, fold or not: 40/30/6/3/1 (7.28%).
     Campaign, Play Testing and the tournament.
     ============================================================ */
  var MSE = (function () {
    var PAYS = [{ key: "royal", name: "ROYAL FLUSH", sh: "ROYAL", pays: 500 }, { key: "sf", name: "STRAIGHT FLUSH", sh: "STR FLUSH", pays: 100 }, { key: "quads", name: "4 OF A KIND", sh: "4 OF A KIND", pays: 40 },
                { key: "full", name: "FULL HOUSE", sh: "FULL HOUSE", pays: 10 }, { key: "flush", name: "FLUSH", sh: "FLUSH", pays: 6 }, { key: "straight", name: "STRAIGHT", sh: "STRAIGHT", pays: 4 },
                { key: "trips", name: "3 OF A KIND", sh: "3 OF A KIND", pays: 3 }, { key: "two", name: "TWO PAIR", sh: "TWO PAIR", pays: 2 }, { key: "jacks", name: "JACKS OR BETTER", sh: "JACKS+", pays: 1 },
                { key: "mid", name: "6s TO 10s", sh: "6s – 10s", pays: 0 }];
    // the 3 Card Bonus: the three board cards alone (the most common table: 7.28%)
    var BONUS = [{ key: "sf", name: "STR FLUSH", pays: 40 }, { key: "trips", name: "3 OF A KIND", pays: 30 }, { key: "straight", name: "STRAIGHT", pays: 6 },
                 { key: "flush", name: "FLUSH", pays: 3 }, { key: "pair", name: "PAIR", pays: 1 }];
    function v(c) { return c.rank === "A" ? 14 : c.rank === "K" ? 13 : c.rank === "Q" ? 12 : c.rank === "J" ? 11 : parseInt(c.rank, 10); }
    function find(k) { for (var i = 0; i < PAYS.length; i++) if (PAYS[i].key === k) return PAYS[i]; return null; }
    /** What five cards make on the pay table, or null (a loser). The ace plays high or low in a straight. */
    function hand(cs) {
      var vs = cs.map(v), cnt = {};
      vs.forEach(function (x) { cnt[x] = (cnt[x] || 0) + 1; });
      var n = Object.keys(cnt).map(function (k) { return cnt[k]; }).sort(function (a, b) { return b - a; });
      var fl = cs.every(function (c) { return c.suit === cs[0].suit; });
      var s = vs.slice().sort(function (a, b) { return a - b; }), st = false;
      if (n.length === 5) st = s[4] - s[0] === 4 || (s[4] === 14 && s[0] === 2 && s[3] === 5);
      if (st && fl) return find(s[0] === 10 ? "royal" : "sf");
      if (n[0] === 4) return find("quads");
      if (n[0] === 3 && n[1] === 2) return find("full");
      if (fl) return find("flush");
      if (st) return find("straight");
      if (n[0] === 3) return find("trips");
      if (n[0] === 2 && n[1] === 2) return find("two");
      if (n[0] === 2) { for (var k in cnt) if (cnt[k] === 2) return find(+k >= 11 ? "jacks" : +k >= 6 ? "mid" : "x"); }
      return null;
    }
    /** The three board cards on the 3 Card Bonus table, or null. A-2-3 is a straight. */
    function bonus(cs) {
      var vs = cs.map(v).sort(function (a, b) { return a - b; });
      var fl = cs[0].suit === cs[1].suit && cs[1].suit === cs[2].suit;
      var st = vs[0] !== vs[1] && vs[1] !== vs[2] && (vs[2] - vs[0] === 2 || (vs[2] === 14 && vs[0] === 2 && vs[1] === 3));
      var k = st && fl ? "sf" : vs[0] === vs[2] ? "trips" : st ? "straight" : fl ? "flush" : (vs[0] === vs[1] || vs[1] === vs[2]) ? "pair" : null;
      for (var i = 0; k && i < BONUS.length; i++) if (BONUS[i].key === k) return BONUS[i];
      return null;
    }
    return { PAYS: PAYS, BONUS: BONUS, hand: hand, bonus: bonus };
  })();
  window.MSE = MSE;

  var MissStud = (function () {
    var AMBER = "#F2A93B", GOLD = "#FFD24D", DIM = "rgba(245,241,232,.7)";
    var bankroll = FREEPLAY.buyIn, selectedChip = 25;
    // betting | dealing | decide | flip | result
    var phase = "betting";
    var ante = 0, lastAnte = 0, side = 0, lastSide = 0, st = [0, 0, 0], street = 0, folded = false, bHit = null, bNet = 0;
    var hole = [], board = [], shown = 0, made = null, net = 0;
    var timers = [];
    var NAMES = ["3RD", "4TH", "5TH"];
    function t(ms, fn) { timers.push(setTimeout(fn, ms)); }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }
    function staked() { return ante + st[0] + st[1] + st[2]; }
    function total() { return ante + side; }
    /** What dealing needs: the ante and side bet, plus 1X on each of the three streets. */
    function need() { return total() + ante * 3; }
    function atRisk() { return phase === "betting" || phase === "result" ? 0 : (folded ? 0 : staked()) + side; }
    function syncWallet() {
      if (Shell.mode !== "campaign") return;
      Shell.setBankroll(bankroll);
      Shell.demoteIfBroke();
    }
    function setMessage(text, tone) {
      var m = $("ms-message");
      m.textContent = text;
      m.className = "uth-message" + (tone ? " " + tone : "");
    }
    function signed(x) { var a = Math.abs(x), s = a >= 100000 && typeof shortAmt === "function" ? shortAmt(a) : fmt(a); return (x > 0 ? "+$" : x < 0 ? "−$" : "$") + s; }

    // ---------- render ----------
    function renderTop() {
      $("ms-bankroll").textContent = fmt(bankroll);
      $("ms-risk").textContent = fmt(atRisk());
      if (window.purseWin) {
        var purse = document.querySelector("#screen-mstud .purse");
        if (phase === "result") purseWin.net(purse, net + bNet, true);
        else purseWin.clear(purse);
      }
    }
    function renderCards() {
      var bo = $("ms-board"), ho = $("ms-hole");
      bo.innerHTML = ""; ho.innerHTML = "";
      for (var i = 0; i < 3; i++) {
        var col = document.createElement("div"), cap = document.createElement("div");
        col.className = "ms-st"; cap.className = "cap";
        if (board[i]) col.appendChild(cardEl(board[i], i < shown));
        else { var s = document.createElement("div"); s.className = "slot"; col.appendChild(s); }
        // under each board card: the street bet that rode on it
        var b = st[i];
        cap.innerHTML = "<b>" + NAMES[i] + " STREET</b>" + (b > 0 ? "$" + fmt(b) + " · " + (b / ante) + "X" : phase === "decide" && i === street ? "BET OR FOLD" : "&nbsp;");
        if (phase === "decide" && i === street) cap.classList.add("on");
        col.appendChild(cap);
        bo.appendChild(col);
      }
      if (hole.length) hole.forEach(function (c) { ho.appendChild(cardEl(c, true)); });
      else for (i = 0; i < 2; i++) { var sl = document.createElement("div"); sl.className = "slot"; ho.appendChild(sl); }
    }
    function pill(x, stake) {
      if (phase !== "result" || !(stake > 0)) return "";
      return '<span class="dj-pill ' + (x > 0 ? "w" : x < 0 ? "l" : "p") + '"><span class="amt">' + (x > 0 ? "+" : x < 0 ? "−" : "") +
        (x ? (Math.abs(x) >= 100000 && typeof shortAmt === "function" ? shortAmt(Math.abs(x)) : fmt(Math.abs(x))) : "PUSH") + "</span></span>";
    }
    /** What one bet of [b] came to: every bet is paid the same off the five-card hand. */
    function outcome(b) { return folded ? -b : made ? (made.pays > 0 ? b * made.pays : 0) : -b; }
    function spot(id, cls, cap, val, tap, pl) {
      var host = $(id); host.innerHTML = "";
      var b = document.createElement("button");
      b.type = "button"; b.className = "ms-spot" + (cls ? " " + cls : ""); b.disabled = !tap;
      b.setAttribute("data-spot", id.replace("ms-spot-", ""));
      b.innerHTML = '<span class="ring">' + (val > 0 ? '<span class="placed">' + chipHtml(val, 42) + "</span>" : '<span class="empty">' + (cls.indexOf("raise") >= 0 ? "1-3X" : "TAP") + "</span>") +
        '</span><span class="cap">' + cap + "</span>" + (pl || "");
      if (tap) b.addEventListener("click", function () { place(b.getAttribute("data-spot")); });
      host.appendChild(b);
    }
    function renderSpots() {
      var open = phase === "betting";
      spot("ms-spot-ante", "ante", "ANTE", ante, open, pill(outcome(ante), ante));
      spot("ms-spot-bonus", "bonus", "3 CARD", side, open, pill(bNet, side));
      for (var i = 0; i < 3; i++)
        spot("ms-spot-s" + (i + 3), "raise" + (st[i] > 0 ? " on" : ""), NAMES[i], st[i], false, st[i] > 0 ? pill(outcome(st[i]), st[i]) : "");
      if (open) chipDrag($("screen-mstud"), { map: { '.ms-spot[data-spot="ante"]': "ante", '.ms-spot[data-spot="bonus"]': "bonus" },
        live: function () { return phase === "betting"; }, chip: function () { return selectedChip; },
        get: function (k) { return k === "bonus" ? side : ante; }, set: function (k, x) { if (k === "bonus") side = x; else ante = x; },
        add: function (k, x) { var q = selectedChip; selectedChip = x; try { place(k); } finally { selectedChip = q; } },
        rack: "#ms-rack, #ms-actions", say: setMessage, done: renderAll });
    }
    function renderRack() {
      var host = $("ms-rack"); host.innerHTML = "";
      if (phase !== "betting") return;
      var rack = document.createElement("div");
      rack.className = "uth-rack";
      selectedChip = clampChip(selectedChip, bankroll);
      chipsFor(bankroll, Shell.limits()).forEach(function (x) {
        var cb = document.createElement("button");
        cb.className = "chip-btn" + (selectedChip === x ? " sel" : "");
        cb.innerHTML = chipFace(x);
        cb.addEventListener("click", function () { selectedChip = x; renderRack(); });
        rack.appendChild(cb);
      });
      host.appendChild(rack);
    }
    function actionBtn(text, color, fn, off) {
      var b = document.createElement("button");
      b.className = "uth-btn";
      b.style.borderColor = color; b.style.color = color;
      b.textContent = text; b.disabled = !!off;
      b.addEventListener("click", fn);
      return b;
    }
    function renderActions() {
      var a = $("ms-actions"); a.innerHTML = "";
      if (phase === "betting") {
        a.appendChild(actionBtn("CLEAR", DIM, clearBets, total() <= 0));
        a.appendChild(actionBtn(ante > 0 ? (need() > bankroll ? "NEED $" + fmt(need()) : "DEAL · $" + fmt(total())) : "DEAL", GOLD, deal, ante <= 0 || need() > bankroll));
      } else if (phase === "decide") {
        a.appendChild(actionBtn("FOLD", DIM, fold));
        [1, 2, 3].forEach(function (m) {
          a.appendChild(actionBtn(m + "X · $" + fmt(ante * m), m === 3 ? GOLD : AMBER, function () { bet(m); }, !canBet(m)));
        });
      } else if (phase === "result") {
        a.appendChild(actionBtn("NEW HAND", GOLD, nextHand));
      }
    }
    (function () {
      MSE.PAYS.forEach(function (p) {
        var d = document.createElement("div"); d.setAttribute("data-k", p.key);
        d.innerHTML = "<span>" + p.sh + "</span><b>" + (p.pays ? fmt(p.pays) : "PUSH") + "</b>";
        $("ms-pays-rows").appendChild(d);
      });
      MSE.BONUS.forEach(function (p) {
        var d = document.createElement("div"); d.setAttribute("data-k", p.key);
        d.innerHTML = "<span>" + p.name + "</span><b>" + fmt(p.pays) + "</b>";
        $("ms-bonus-rows").appendChild(d);
      });
    })();
    function renderPays() {
      var k = phase === "result" && !folded && made ? made.key : null;
      [].forEach.call($("ms-pays-rows").children, function (d) { d.classList.toggle("hit", d.getAttribute("data-k") === k); });
      $("ms-pays").classList.toggle("live", ante > 0);
      var bk = phase === "result" && side && bHit ? bHit.key : null;
      [].forEach.call($("ms-bonus-rows").children, function (d) { d.classList.toggle("hit", d.getAttribute("data-k") === bk); });
      $("ms-bonuspays").classList.toggle("live", side > 0);
    }
    function renderRebuy() {
      $("ms-rebuy").classList.toggle("on", Shell.mode === "testing" && bankroll < 25 && phase === "betting");
    }
    function renderAll() { renderTop(); renderCards(); renderSpots(); renderRack(); renderActions(); renderPays(); renderRebuy(); }

    // ---------- betting ----------
    function place(which) {
      if (phase !== "betting") return;
      var lim = Shell.limits(), isSide = which === "bonus";
      var want = Math.min(selectedChip, bankroll - total());
      if (want <= 0) { setMessage("That's all your chips"); return; }
      var ok = allow(lim, want, isSide ? side : ante, isSide);
      if (ok <= 0) { setMessage(refusal(lim, isSide)); return; }
      if (isSide) side += ok; else ante += ok;
      setMessage(ante <= 0 ? "Put down an ante too" : need() > bankroll ? "You need $" + fmt(need()) + " to deal: 1X on every street" : "Keep $" + fmt(ante * 9) + " to bet 3X every street");
      renderAll();
    }
    function clearBets() {
      if (phase !== "betting") return;
      ante = 0; side = 0;
      setMessage("Place your ante");
      renderAll();
    }

    // ---------- the hand ----------
    function deal() {
      if (phase !== "betting" || ante <= 0 || need() > bankroll) return;
      bankroll -= total(); syncWallet();
      lastAnte = ante; lastSide = side; bHit = null; bNet = 0;
      var d = buildShoe(1);
      hole = []; board = []; shown = 0; st = [0, 0, 0]; street = 0; folded = false; made = null; net = 0;
      var h = [d.pop(), d.pop()], bo = [d.pop(), d.pop(), d.pop()];
      phase = "dealing";
      setMessage("Dealing…");
      renderAll();
      [0, 1].forEach(function (k) { t(80 + k * 140, function () { hole.push(h[k]); renderCards(); }); });
      [0, 1, 2].forEach(function (k) { t(360 + k * 120, function () { board.push(bo[k]); renderCards(); }); });
      t(360 + 3 * 120 + 120, function () {
        phase = "decide";
        setMessage("3rd street · bet 1X to 3X, or fold");
        renderAll();
      });
    }
    function flipNext(then) {
      var el = $("ms-board").children[shown] && $("ms-board").children[shown].querySelector(".card");
      if (el) el.classList.add("up");
      t(420, function () { shown++; then(); });
    }
    /** A street bet of m X is only allowed if it still leaves 1X for every street after it. */
    function canBet(m) { return bankroll - ante * m >= ante * (2 - street); }
    function bet(m) {
      var cost = ante * m;
      if (phase !== "decide" || !canBet(m)) return;
      bankroll -= cost; syncWallet();
      st[street] = cost;
      phase = "flip";
      renderAll();
      flipNext(function () {
        street++;
        if (street < 3) {
          phase = "decide";
          setMessage(NAMES[street].charAt(0) + NAMES[street].slice(1).toLowerCase() + " street · bet 1X to 3X, or fold");
          renderAll();
        } else t(250, settle);
      });
    }
    function fold() {
      if (phase !== "decide") return;
      folded = true;
      phase = "flip";
      setMessage("Folded");
      renderAll();
      (function rest() { if (shown >= 3) return t(250, settle); flipNext(function () { renderCards(); t(120, rest); }); })();
    }
    function settle() {
      var total = staked();
      if (!folded) made = MSE.hand(hole.concat(board));
      var back = 0;
      if (folded) net = -total;
      else if (made && made.pays > 0) { net = total * made.pays; back = total * (made.pays + 1); }
      else if (made) { net = 0; back = total; }
      else net = -total;
      if (side) {
        bHit = MSE.bonus(board);
        if (bHit) { bNet = side * bHit.pays; back += side * (bHit.pays + 1); } else bNet = -side;
      }
      if (back > 0) { bankroll += back; syncWallet(); }
      var msg = folded ? "Folded · " + signed(net)
        : made && made.pays > 0 ? made.name + "! " + signed(net)
        : made ? "Pair of 6s to 10s · push"
        : "No Jacks or better · " + signed(net);
      phase = "result";
      if (Shell.mode === "campaign" && bankroll >= Shell.getGoal()) msg = "🏆 GOAL REACHED!";
      if (side) msg += " · 3 Card " + (bHit ? bHit.name + " " + signed(bNet) : "missed");
      setMessage(msg, net + bNet > 0 ? "win" : net + bNet < 0 ? "lose" : "");
      renderAll();
      if (Shell.mode === "campaign" && bankroll >= Shell.getGoal()) Shell.gate(refresh);
    }
    function nextHand() {
      if (phase !== "result") return;
      clearTimers();
      phase = "betting";
      hole = []; board = []; shown = 0; st = [0, 0, 0]; street = 0; folded = false; made = null; net = 0;
      // the same ante goes back down, as far as the purse and the room allow
      ante = Math.min(allow(Shell.limits(), lastAnte, 0, false), Math.floor(bankroll / 100) * 25);
      side = ante > 0 ? Math.min(allow(Shell.limits(), lastSide, 0, true), bankroll - ante * 4) : 0; bHit = null; bNet = 0;
      if (side < 0) side = 0;
      setMessage(ante > 0 ? "Same ante — deal, or change it" : "Place your ante");
      renderAll();
      Shell.gate(refresh);
    }
    function refresh() {
      if (Shell.mode === "campaign") bankroll = Shell.getBankroll();
      if (phase === "betting" && total() > bankroll) { ante = 0; side = 0; }
      renderAll();
    }
    function enter() {
      clearTimers();
      phase = "betting";
      hole = []; board = []; shown = 0; st = [0, 0, 0]; street = 0; folded = false; made = null; net = 0;
      ante = 0; lastAnte = 0; side = 0; lastSide = 0; bHit = null; bNet = 0;
      bankroll = Shell.mode === "campaign" ? Shell.getBankroll() : FREEPLAY.buyIn;
      setMessage("Place your ante");
      renderAll();
      Shell.gate(refresh);
    }
    $("ms-buyin").addEventListener("click", function () {
      if (phase !== "betting" || bankroll >= 25) return;
      freshStack(function (x) { bankroll = x; setMessage("Place your ante"); renderAll(); });
    });
    (function () { var from = document.querySelector("#screen-miniuth .mu-bg"); if (from) $("ms-bg").src = from.src; })();
    $("ms-back").addEventListener("click", function () {
      if (phase !== "betting" && phase !== "result") { setMessage("Finish the hand first", "lose"); return; }
      Shell.show("poker");
    });
    $("pk-mstud").addEventListener("click", function () { MissStud.enter(); Shell.show("mstud"); });
    return {
      busy: function () { return phase !== "betting" && phase !== "result"; },
      credit: function (x) { bankroll += x; syncWallet(); if (phase === "betting" && total() > bankroll) { ante = 0; side = 0; } renderAll(); },
      seatOk: function () { return phase === "betting" || phase === "result"; },
      cash: function () { return bankroll; },
      enter: enter
    };
  })();
