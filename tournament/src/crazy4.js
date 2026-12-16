  /* ============================================================
     CRAZY 4 POKER — one deck. Equal Ante and Super Bonus, Queens Up if you like.
     You and the dealer get five cards each and keep the best four.
     FOLD (Ante and Super Bonus are gone) or PLAY: 1x the Ante, or up to 3x
     with a pair of aces or better. The dealer opens with king high or better:
     if not, the Play wins and the Ante pushes; if so, the better hand wins
     both (a tie pushes). Super Bonus pays on a straight or better whatever the
     dealer has; below a straight it pushes unless the dealer beats you.
     Queens Up pays on a pair of queens or better, even if you fold.
     Pay tables (Wizard of Odds): Super Bonus 200/30/15/2/1.5/1,
     Queens Up table 4 (the one most Las Vegas casinos use) 50/40/7/4/3/2/1.
     ============================================================ */
  var C4E = (function () {
    var SB = [{ key: "aces", name: "4 ACES", pays: 200 }, { key: "quads", name: "4 OF A KIND", pays: 30 }, { key: "sf", name: "STR FLUSH", pays: 15 },
              { key: "trips", name: "3 OF A KIND", pays: 2 }, { key: "flush", name: "FLUSH", pays: 1.5 }, { key: "straight", name: "STRAIGHT", pays: 1 }];
    var QU = [{ key: "quads", name: "4 OF A KIND", pays: 50 }, { key: "sf", name: "STR FLUSH", pays: 40 }, { key: "trips", name: "3 OF A KIND", pays: 7 },
              { key: "flush", name: "FLUSH", pays: 4 }, { key: "straight", name: "STRAIGHT", pays: 3 }, { key: "twopair", name: "TWO PAIR", pays: 2 },
              { key: "qpair", name: "PAIR OF Q+", pays: 1 }];
    var RK = { quads: 7, sf: 6, trips: 5, flush: 4, straight: 3, twopair: 2, pair: 1, high: 0 };
    var FACE = { 14: "ACE", 13: "KING", 12: "QUEEN", 11: "JACK" };
    function v(c) { return c.rank === "A" ? 14 : c.rank === "K" ? 13 : c.rank === "Q" ? 12 : c.rank === "J" ? 11 : parseInt(c.rank, 10); }
    function find(list, k) { for (var i = 0; i < list.length; i++) if (list[i].key === k) return list[i]; return null; }
    function plural(x) { return { 14: "ACES", 13: "KINGS", 12: "QUEENS", 11: "JACKS", 6: "SIXES" }[x] || x + "s"; }
    /** A four-card hand: its kind and a key that sorts it against another (bigger wins). A-2-3-4 is the lowest straight. */
    function four(cs) {
      var vs = cs.map(v).sort(function (a, b) { return b - a; }), cnt = {};
      vs.forEach(function (x) { cnt[x] = (cnt[x] || 0) + 1; });
      var fl = cs.every(function (c) { return c.suit === cs[0].suit; });
      var uniq = Object.keys(cnt).length === 4;
      var st = uniq && (vs[0] - vs[3] === 3 || (vs[0] === 14 && vs[1] === 4 && vs[3] === 2));
      if (st && vs[0] === 14 && vs[1] === 4) vs = [4, 3, 2, 1];
      // the biggest group first, then by rank
      var g = vs.slice().sort(function (a, b) { return (cnt[b] || 0) - (cnt[a] || 0) || b - a; });
      var n = Object.keys(cnt).map(function (k) { return cnt[k]; }).sort(function (a, b) { return b - a; });
      var kind = st && fl ? "sf" : n[0] === 4 ? "quads" : n[0] === 3 ? "trips" : fl ? "flush" : st ? "straight" : n[0] === 2 && n[1] === 2 ? "twopair" : n[0] === 2 ? "pair" : "high";
      var key = st ? [RK[kind]].concat(vs) : [RK[kind]].concat(g);
      var name = kind === "high" ? (FACE[g[0]] || g[0]) + " HIGH" : kind === "pair" ? "PAIR OF " + plural(g[0]) :
        kind === "twopair" ? plural(g[0]) + " & " + plural(g[2]) : kind === "quads" ? "FOUR " + plural(g[0]) :
        { sf: "STRAIGHT FLUSH", trips: "THREE OF A KIND", flush: "FLUSH", straight: "STRAIGHT" }[kind];
      return { kind: kind, name: name, key: key, top: g[0] };
    }
    function cmp(a, b) { for (var i = 0; i < a.key.length; i++) if (a.key[i] !== b.key[i]) return a.key[i] > b.key[i] ? 1 : -1; return 0; }
    /** The best four of five cards; skip is the card left out. */
    function best(cs) {
      var b = null;
      for (var s = 0; s < 5; s++) {
        var h = four(cs.filter(function (c, i) { return i !== s; }));
        h.skip = s;
        if (!b || cmp(h, b) > 0) b = h;
      }
      b.qual = b.kind !== "high" || b.top >= 13;                      // the dealer opens with king high
      b.big = RK[b.kind] > 1 || (b.kind === "pair" && b.top === 14);  // a pair of aces or better may play 3x
      return b;
    }
    function superBonus(h) { return h.kind === "quads" ? find(SB, h.top === 14 ? "aces" : "quads") : find(SB, h.kind); }
    function queensUp(h) { return h.kind === "pair" ? (h.top >= 12 ? find(QU, "qpair") : null) : find(QU, h.kind); }
    return { SB: SB, QU: QU, best: best, cmp: cmp, superBonus: superBonus, queensUp: queensUp };
  })();
  window.C4E = C4E;

  var Crazy4 = (function () {
    var PINK = "#FF4FD8", GOLD = "#FFD24D", DIM = "rgba(245,241,232,.7)";
    var bankroll = FREEPLAY.buyIn, selectedChip = 25;
    // betting | dealing | decide | reveal | result
    var phase = "betting";
    var bets = { ante: 0, sb: 0, qu: 0 }, last = { ante: 0, qu: 0 }, play = 0, folded = false;
    var you = [], dealer = [], dShown = false, yh = null, dh = null;
    var res = { ante: 0, play: 0, sb: 0, qu: 0 };
    var timers = [];
    function t(ms, fn) { timers.push(setTimeout(fn, ms)); }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }
    function total() { return bets.ante + bets.sb + bets.qu; }
    function atRisk() { return phase === "betting" || phase === "result" ? 0 : (folded ? 0 : bets.ante + bets.sb + play) + bets.qu; }
    function net() { return res.ante + res.play + res.sb + res.qu; }
    function syncWallet() {
      if (Shell.mode !== "campaign") return;
      Shell.setBankroll(bankroll);
      Shell.demoteIfBroke();
    }
    function setMessage(text, tone) {
      var m = $("c4-message");
      m.textContent = text;
      m.className = "uth-message" + (tone ? " " + tone : "");
    }
    function signed(x) { var a = Math.abs(x), s = a >= 100000 && typeof shortAmt === "function" ? shortAmt(a) : fmt(a); return (x > 0 ? "+$" : x < 0 ? "−$" : "$") + s; }

    // ---------- render ----------
    function renderTop() {
      $("c4-bankroll").textContent = fmt(bankroll);
      $("c4-risk").textContent = fmt(atRisk());
      if (window.purseWin) {
        var purse = document.querySelector("#screen-crazy4 .purse");
        if (phase === "result") purseWin.net(purse, net(), true);
        else purseWin.clear(purse);
      }
    }
    function row(id, cards, up, h) {
      var el = $(id); el.innerHTML = "";
      if (cards.length) cards.forEach(function (c, i) { var e = cardEl(c, up); if (h && i === h.skip) e.classList.add("c4-out"); el.appendChild(e); });
      else for (var i = 0; i < 5; i++) { var s = document.createElement("div"); s.className = "slot"; el.appendChild(s); }
    }
    function renderCards() {
      row("c4-dealer", dealer, dShown, dShown ? dh : null);
      row("c4-you", you, true, yh);
      var ym = $("c4-you-made"), dm = $("c4-dealer-made");
      ym.textContent = yh ? yh.name : " "; ym.className = "tc-made";
      dm.textContent = dShown && dh ? dh.name + (dh.qual ? "" : " · DOESN'T OPEN") : " ";
      dm.className = "tc-made" + (dShown && dh && !dh.qual ? " dim" : "");
    }
    function pill(x, stake) {
      if (phase !== "result" || !(stake > 0)) return "";
      return '<span class="dj-pill ' + (x > 0 ? "w" : x < 0 ? "l" : "p") + '"><span class="amt">' + (x > 0 ? "+" : x < 0 ? "−" : "") +
        (x ? (Math.abs(x) >= 100000 && typeof shortAmt === "function" ? shortAmt(Math.abs(x)) : fmt(Math.abs(x))) : "PUSH") + "</span></span>";
    }
    function spot(id, cls, cap, val, tap, pl) {
      var host = $(id); host.innerHTML = "";
      var b = document.createElement("button");
      b.type = "button"; b.className = "tc-spot" + (cls ? " " + cls : ""); b.disabled = !tap;
      b.setAttribute("data-spot", id.replace("c4-spot-", ""));
      b.innerHTML = '<span class="ring">' + (val > 0 ? '<span class="placed">' + chipHtml(val, 42) + "</span>" : '<span class="empty">' + (cls.indexOf("raise") >= 0 ? "1-3X" : "TAP") + "</span>") +
        '</span><span class="cap">' + cap + "</span>" + (pl || "");
      if (tap) b.addEventListener("click", function () { place(b.getAttribute("data-spot")); });
      host.appendChild(b);
    }
    function renderSpots() {
      var open = phase === "betting";
      spot("c4-spot-qu", "qu", "QUEENS UP", bets.qu, open, pill(res.qu, bets.qu));
      spot("c4-spot-sb", "sb", "SUPER BONUS", bets.sb, open, pill(res.sb, bets.sb));
      spot("c4-spot-ante", "", "ANTE", bets.ante, open, pill(res.ante, bets.ante));
      spot("c4-spot-play", "raise" + (play > 0 ? " on" : ""), "PLAY", play, false, play > 0 ? pill(res.play, play) : "");
      if (open) chipDrag($("screen-crazy4"), { map: { '.tc-spot[data-spot="ante"]': "ante", '.tc-spot[data-spot="sb"]': "sb", '.tc-spot[data-spot="qu"]': "qu" },
        live: function () { return phase === "betting"; }, chip: function () { return selectedChip; },
        get: function (k) { return bets[k]; },
        // Ante and Super Bonus are always the same: taking chips off one takes them off both
        set: function (k, x) { if (k === "qu") bets.qu = x; else { bets.ante = x; bets.sb = x; } },
        add: function (k, x) { var q = selectedChip; selectedChip = x; try { place(k); } finally { selectedChip = q; } },
        rack: "#c4-rack, #c4-actions", say: setMessage, done: renderAll });
    }
    function renderRack() {
      var host = $("c4-rack"); host.innerHTML = "";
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
    function ready() { return bets.ante > 0; }
    /** What dealing needs: the bets on the felt plus a 1x Play bet. */
    function need() { return total() + bets.ante; }
    function renderActions() {
      var a = $("c4-actions"); a.innerHTML = "";
      if (phase === "betting") {
        a.appendChild(actionBtn("CLEAR", DIM, clearBets, total() <= 0));
        a.appendChild(actionBtn(ready() ? (need() > bankroll ? "NEED $" + fmt(need()) : "DEAL · $" + fmt(total())) : "DEAL", GOLD, deal, !ready() || need() > bankroll));
      } else if (phase === "decide") {
        a.appendChild(actionBtn("FOLD", DIM, fold));
        a.appendChild(actionBtn("1X · $" + fmt(bets.ante), GOLD, function () { doPlay(1); }, bankroll < bets.ante));
        if (yh && yh.big) a.appendChild(actionBtn("3X · $" + fmt(bets.ante * 3), PINK, function () { doPlay(3); }, bankroll < bets.ante * 3));
      } else if (phase === "result") {
        a.appendChild(actionBtn("NEW HAND", GOLD, nextHand));
      }
    }
    (function () {
      function fill(list, host) {
        list.forEach(function (p) {
          var d = document.createElement("div"); d.setAttribute("data-k", p.key);
          d.innerHTML = "<span>" + p.name + "</span><b>" + (p.pays === 1.5 ? "3:2" : fmt(p.pays)) + "</b>";
          $(host).appendChild(d);
        });
      }
      fill(C4E.SB, "c4-sb-rows"); fill(C4E.QU, "c4-qu-rows");
    })();
    function renderPays() {
      var done = phase === "result";
      var sbh = done && yh ? C4E.superBonus(yh) : null, quh = done && bets.qu && yh ? C4E.queensUp(yh) : null;
      var sk = sbh && !folded ? sbh.key : null, qk = quh ? quh.key : null;
      [].forEach.call($("c4-sb-rows").children, function (d) { d.classList.toggle("hit", d.getAttribute("data-k") === sk); });
      [].forEach.call($("c4-qu-rows").children, function (d) { d.classList.toggle("hit", d.getAttribute("data-k") === qk); });
      $("c4-sbpays").classList.toggle("live", bets.sb > 0);
      $("c4-qupays").classList.toggle("live", bets.qu > 0);
    }
    function renderRebuy() {
      $("c4-rebuy").classList.toggle("on", Shell.mode === "testing" && bankroll < 75 && phase === "betting");
    }
    function renderAll() { renderTop(); renderCards(); renderSpots(); renderRack(); renderActions(); renderPays(); renderRebuy(); }

    // ---------- betting ----------
    function place(which) {
      if (phase !== "betting") return;
      var lim = Shell.limits(), left = bankroll - total();
      if (which === "qu") {
        var w = Math.min(selectedChip, left);
        if (w <= 0) { setMessage("That's all your chips"); return; }
        var q = allow(lim, w, bets.qu, true);
        if (q <= 0) { setMessage(refusal(lim, true)); return; }
        bets.qu += q;
      } else {
        // Ante and Super Bonus go down together, the same size
        var want = Math.min(selectedChip, Math.floor(left / 2));
        if (want <= 0) { setMessage("That's all your chips"); return; }
        var ok = allow(lim, want, bets.ante, false);
        if (ok <= 0) { setMessage(refusal(lim, false)); return; }
        bets.ante += ok; bets.sb = bets.ante;
      }
      setMessage(need() > bankroll ? "You need $" + fmt(need()) + " to deal: the Play bet too" : bets.ante > 0 ? "Deal when you're ready · keep $" + fmt(bets.ante) + " to play" : "Put down an Ante · the Super Bonus matches it");
      renderAll();
    }
    function clearBets() {
      if (phase !== "betting") return;
      bets = { ante: 0, sb: 0, qu: 0 };
      setMessage("Place your bets");
      renderAll();
    }

    // ---------- the hand ----------
    function deal() {
      if (phase !== "betting" || !ready() || need() > bankroll) return;
      bankroll -= total(); syncWallet();
      last = { ante: bets.ante, qu: bets.qu };
      var d = buildShoe(1);
      you = []; dealer = []; dShown = false; yh = null; dh = null; play = 0; folded = false;
      res = { ante: 0, play: 0, sb: 0, qu: 0 };
      var y = [d.pop(), d.pop(), d.pop(), d.pop(), d.pop()], dl = [d.pop(), d.pop(), d.pop(), d.pop(), d.pop()];
      phase = "dealing";
      setMessage("Dealing…");
      renderAll();
      [0, 1, 2, 3, 4].forEach(function (k) {
        t(80 + k * 220, function () { you.push(y[k]); renderCards(); });
        t(190 + k * 220, function () { dealer.push(dl[k]); renderCards(); });
      });
      t(80 + 5 * 220 + 100, function () {
        yh = C4E.best(you);
        phase = "decide";
        setMessage(yh.big ? "Pair of aces or better · play up to 3x" : "Play 1x — or fold");
        renderAll();
      });
    }
    function doPlay(x) {
      if (phase !== "decide" || (x === 3 && !yh.big) || bankroll < bets.ante * x) return;
      bankroll -= bets.ante * x; syncWallet();
      play = bets.ante * x;
      phase = "reveal";
      setMessage("Dealer shows…");
      renderAll();
      t(300, reveal);
    }
    function fold() {
      if (phase !== "decide") return;
      folded = true;
      phase = "reveal";
      setMessage(bets.qu ? "Folded — Queens Up still plays" : "Folded");
      renderAll();
      t(300, reveal);
    }
    function reveal() {
      [].forEach.call($("c4-dealer").querySelectorAll(".card"), function (el) { el.classList.add("up"); });
      t(450, function () { dShown = true; dh = C4E.best(dealer); settle(); });
    }
    function settle() {
      var back = 0, a = bets.ante, sb = bets.sb, msg = "";
      var sbh = C4E.superBonus(yh);
      if (folded) { res.ante = -a; res.sb = -sb; msg = "Folded"; }
      else {
        var c = C4E.cmp(yh, dh);
        if (!dh.qual) { res.play = play; back += a + play * 2; msg = "Dealer doesn't open"; }
        else if (c > 0) { res.ante = a; res.play = play; back += (a + play) * 2; msg = yh.name === dh.name ? "Your kicker wins" : yh.name + " beats " + dh.name; }
        else if (c < 0) { res.ante = -a; res.play = -play; msg = yh.name === dh.name ? "Dealer's kicker wins" : dh.name + " beats " + yh.name; }
        else { back += a + play; msg = "Tie · pushes"; }
        // Super Bonus: a straight or better pays whatever the dealer has; below that it only loses when the dealer beats you
        if (sbh) { res.sb = Math.floor(sb * sbh.pays); back += sb + res.sb; }
        else if (dh.qual && c < 0) res.sb = -sb;
        else back += sb;
      }
      if (bets.qu) {
        var qu = C4E.queensUp(yh);
        if (qu) { res.qu = bets.qu * qu.pays; back += bets.qu * (qu.pays + 1); } else res.qu = -bets.qu;
      }
      if (back > 0) { bankroll += back; syncWallet(); }
      var n = net();
      phase = "result";
      if (Shell.mode === "campaign" && bankroll >= Shell.getGoal()) msg = "🏆 GOAL REACHED!";
      setMessage(msg + (n ? " · " + signed(n) : ""), n > 0 ? "win" : n < 0 ? "lose" : "");
      renderAll();
      if (Shell.mode === "campaign" && bankroll >= Shell.getGoal()) Shell.gate(refresh);
    }
    function nextHand() {
      if (phase !== "result") return;
      clearTimers();
      phase = "betting";
      you = []; dealer = []; dShown = false; yh = null; dh = null; play = 0; folded = false;
      res = { ante: 0, play: 0, sb: 0, qu: 0 };
      // the same bets go back down, as far as the purse and the room allow (Ante, Super Bonus and a 1x Play)
      var lim = Shell.limits(), left = bankroll;
      bets.ante = Math.min(allow(lim, last.ante, 0, false), Math.floor(left / 75) * 25); bets.sb = bets.ante; left -= bets.ante * 3;
      bets.qu = bets.ante ? Math.min(allow(lim, last.qu, 0, true), left) : 0;
      setMessage(ready() ? "Same bets — deal, or change them" : "Place your bets");
      renderAll();
      Shell.gate(refresh);
    }
    function refresh() {
      if (Shell.mode === "campaign") bankroll = Shell.getBankroll();
      if (phase === "betting" && total() > bankroll) bets = { ante: 0, sb: 0, qu: 0 };
      renderAll();
    }
    function enter() {
      clearTimers();
      phase = "betting";
      you = []; dealer = []; dShown = false; yh = null; dh = null; play = 0; folded = false;
      res = { ante: 0, play: 0, sb: 0, qu: 0 };
      bets = { ante: 0, sb: 0, qu: 0 }; last = { ante: 0, qu: 0 };
      bankroll = Shell.mode === "campaign" ? Shell.getBankroll() : FREEPLAY.buyIn;
      setMessage("Place your bets");
      renderAll();
      Shell.gate(refresh);
    }
    $("c4-buyin").addEventListener("click", function () {
      if (phase !== "betting" || bankroll >= 75) return;
      freshStack(function (x) { bankroll = x; setMessage("Place your bets"); renderAll(); });
    });
    (function () { var from = document.querySelector("#screen-miniuth .mu-bg"); if (from) $("c4-bg").src = from.src; })();
    $("c4-back").addEventListener("click", function () {
      if (phase !== "betting" && phase !== "result") { setMessage("Finish the hand first", "lose"); return; }
      Shell.show("poker");
    });
    $("pk-crazy4").addEventListener("click", function () { Crazy4.enter(); Shell.show("crazy4"); });
    return {
      busy: function () { return phase !== "betting" && phase !== "result"; },
      credit: function (x) { bankroll += x; syncWallet(); if (phase === "betting" && total() > bankroll) bets = { ante: 0, sb: 0, qu: 0 }; renderAll(); },
      seatOk: function () { return phase === "betting" || phase === "result"; },
      cash: function () { return bankroll; },
      enter: enter
    };
  })();
