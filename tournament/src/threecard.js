  /* ============================================================
     THREE CARD POKER — one deck, the classic. Ante and/or Pair Plus, and the
     6 Card Bonus if you like. You and the dealer get three cards each.
     With an Ante down you FOLD (the Ante's gone) or PLAY (a Play bet the size
     of the Ante). The dealer needs Queen high: if not, the Ante pays 1 to 1 and
     the Play pushes; if so, the better hand wins both (a tie pushes).
     Ante Bonus on a straight or better whatever the dealer has (not on a fold).
     Pair Plus pays off your three cards alone; the 6 Card Bonus off the best
     five of your three and the dealer's three. Both play even if you fold.
     Pay tables (Wizard of Odds): Ante Bonus 5/4/1 (3.37%), Pair Plus 40/30/6/3/1
     (7.28%), 6 Card Bonus 1000/200/100/20/15/10/7 (8.56%, checked by enumeration).
     Play Q-6-4 or better. Campaign, Play Testing and the tournament.
     ============================================================ */
  var TCE = (function () {
    var PP = [{ key: "sf", name: "STRAIGHT FLUSH", pays: 40 }, { key: "trips", name: "3 OF A KIND", pays: 30 }, { key: "straight", name: "STRAIGHT", pays: 6 },
              { key: "flush", name: "FLUSH", pays: 3 }, { key: "pair", name: "PAIR", pays: 1 }];
    var AB = [{ key: "sf", name: "STRAIGHT FLUSH", pays: 5 }, { key: "trips", name: "3 OF A KIND", pays: 4 }, { key: "straight", name: "STRAIGHT", pays: 1 }];
    var SIX = [{ key: "royal", name: "ROYAL", pays: 1000 }, { key: "sf", name: "STR FLUSH", pays: 200 }, { key: "quads", name: "4 OF A KIND", pays: 100 },
               { key: "full", name: "FULL HOUSE", pays: 20 }, { key: "flush", name: "FLUSH", pays: 15 }, { key: "straight", name: "STRAIGHT", pays: 10 },
               { key: "trips", name: "3 OF A KIND", pays: 7 }];
    var NAME = { sf: "STRAIGHT FLUSH", trips: "THREE OF A KIND", straight: "STRAIGHT", flush: "FLUSH", pair: "PAIR", high: "HIGH" };
    var RK = { sf: 5, trips: 4, straight: 3, flush: 2, pair: 1, high: 0 };
    var FACE = { 14: "ACE", 13: "KING", 12: "QUEEN", 11: "JACK" };
    function v(c) { return c.rank === "A" ? 14 : c.rank === "K" ? 13 : c.rank === "Q" ? 12 : c.rank === "J" ? 11 : parseInt(c.rank, 10); }
    function find(list, k) { for (var i = 0; i < list.length; i++) if (list[i].key === k) return list[i]; return null; }
    /** A three-card hand: its kind and a key that sorts it against another (bigger wins). A-2-3 is the lowest straight. */
    function three(cs) {
      var vs = cs.map(v).sort(function (a, b) { return b - a; });
      var fl = cs[0].suit === cs[1].suit && cs[1].suit === cs[2].suit;
      var st = vs[0] !== vs[1] && vs[1] !== vs[2] && (vs[0] - vs[2] === 2 || (vs[0] === 14 && vs[1] === 3 && vs[2] === 2));
      if (st && vs[0] === 14 && vs[1] === 3) vs = [3, 2, 1];
      var kind = st && fl ? "sf" : vs[0] === vs[2] ? "trips" : st ? "straight" : fl ? "flush" : (vs[0] === vs[1] || vs[1] === vs[2]) ? "pair" : "high";
      if (kind === "pair" && vs[1] === vs[2]) vs = [vs[1], vs[2], vs[0]];        // the pair first, then the kicker
      return { kind: kind, name: kind === "high" ? (FACE[vs[0]] || vs[0]) + " HIGH" : kind === "pair" ? "PAIR OF " + plural(vs[0]) : NAME[kind],
               key: [RK[kind]].concat(vs), qual: kind !== "high" || vs[0] >= 12 };
    }
    function plural(x) { return { 14: "ACES", 13: "KINGS", 12: "QUEENS", 11: "JACKS", 6: "SIXES" }[x] || x + "s"; }
    function cmp(a, b) { for (var i = 0; i < a.key.length; i++) if (a.key[i] !== b.key[i]) return a.key[i] > b.key[i] ? 1 : -1; return 0; }
    /** Five cards on the 6 Card Bonus table, or null. */
    function five(cs) {
      var vs = cs.map(v), cnt = {};
      vs.forEach(function (x) { cnt[x] = (cnt[x] || 0) + 1; });
      var n = Object.keys(cnt).map(function (k) { return cnt[k]; }).sort(function (a, b) { return b - a; });
      var fl = cs.every(function (c) { return c.suit === cs[0].suit; });
      var s = vs.slice().sort(function (a, b) { return a - b; }), st = n.length === 5 && (s[4] - s[0] === 4 || (s[4] === 14 && s[0] === 2 && s[3] === 5));
      if (st && fl) return find(SIX, s[0] === 10 ? "royal" : "sf");
      if (n[0] === 4) return find(SIX, "quads");
      if (n[0] === 3 && n[1] === 2) return find(SIX, "full");
      if (fl) return find(SIX, "flush");
      if (st) return find(SIX, "straight");
      if (n[0] === 3) return find(SIX, "trips");
      return null;
    }
    /** The best of the six cards' five-card hands. */
    function six(cs) {
      var best = null;
      for (var skip = 0; skip < 6; skip++) {
        var h = five(cs.filter(function (c, i) { return i !== skip; }));
        if (h && (!best || h.pays > best.pays)) best = h;
      }
      return best;
    }
    return { PP: PP, AB: AB, SIX: SIX, three: three, cmp: cmp, six: six, find: find };
  })();
  window.TCE = TCE;

  var ThreeCard = (function () {
    var BLUE = "#4DA6FF", GOLD = "#FFD24D", DIM = "rgba(245,241,232,.7)";
    var bankroll = FREEPLAY.buyIn, selectedChip = 25;
    // betting | dealing | decide | reveal | result
    var phase = "betting";
    var bets = { ante: 0, pp: 0, six: 0 }, last = { ante: 0, pp: 0, six: 0 }, play = 0, folded = false;
    var you = [], dealer = [], dShown = false, yh = null, dh = null, sixHit = null;
    var res = { ante: 0, play: 0, bonus: 0, pp: 0, six: 0 };
    var timers = [];
    function t(ms, fn) { timers.push(setTimeout(fn, ms)); }
    function clearTimers() { timers.forEach(clearTimeout); timers = []; }
    function total() { return bets.ante + bets.pp + bets.six; }
    function atRisk() { return phase === "betting" || phase === "result" ? 0 : (folded ? 0 : bets.ante + play) + bets.pp + bets.six; }
    function net() { return res.ante + res.play + res.bonus + res.pp + res.six; }
    function syncWallet() {
      if (Shell.mode !== "campaign") return;
      Shell.setBankroll(bankroll);
      Shell.demoteIfBroke();
    }
    function setMessage(text, tone) {
      var m = $("tc-message");
      m.textContent = text;
      m.className = "uth-message" + (tone ? " " + tone : "");
    }
    function signed(x) { var a = Math.abs(x), s = a >= 100000 && typeof shortAmt === "function" ? shortAmt(a) : fmt(a); return (x > 0 ? "+$" : x < 0 ? "−$" : "$") + s; }

    // ---------- render ----------
    function renderTop() {
      $("tc-bankroll").textContent = fmt(bankroll);
      $("tc-risk").textContent = fmt(atRisk());
      if (window.purseWin) {
        var purse = document.querySelector("#screen-threecard .purse");
        if (phase === "result") purseWin.net(purse, net(), true);
        else purseWin.clear(purse);
      }
    }
    function row(id, cards, up) {
      var h = $(id); h.innerHTML = "";
      if (cards.length) cards.forEach(function (c) { h.appendChild(cardEl(c, up)); });
      else for (var i = 0; i < 3; i++) { var s = document.createElement("div"); s.className = "slot"; h.appendChild(s); }
    }
    function renderCards() {
      row("tc-dealer", dealer, dShown);
      row("tc-you", you, true);
      var ym = $("tc-you-made"), dm = $("tc-dealer-made");
      ym.textContent = yh ? yh.name : " "; ym.className = "tc-made";
      dm.textContent = dShown && dh ? dh.name + (dh.qual ? "" : " · DOESN'T QUALIFY") : " ";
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
      b.setAttribute("data-spot", id.replace("tc-spot-", ""));
      b.innerHTML = '<span class="ring">' + (val > 0 ? '<span class="placed">' + chipHtml(val, 42) + "</span>" : '<span class="empty">' + (cls.indexOf("raise") >= 0 ? "PLAY" : "TAP") + "</span>") +
        '</span><span class="cap">' + cap + "</span>" + (pl || "");
      if (tap) b.addEventListener("click", function () { place(b.getAttribute("data-spot")); });
      host.appendChild(b);
    }
    function renderSpots() {
      var open = phase === "betting";
      spot("tc-spot-six", "six", "6 CARD", bets.six, open, pill(res.six, bets.six));
      spot("tc-spot-pp", "pp", "PAIR PLUS", bets.pp, open, pill(res.pp, bets.pp));
      spot("tc-spot-ante", "", "ANTE", bets.ante, open, pill(res.ante + res.bonus, bets.ante));
      spot("tc-spot-play", "raise" + (play > 0 ? " on" : ""), "PLAY", play, false, play > 0 ? pill(res.play, play) : "");
      if (open) chipDrag($("screen-threecard"), { map: { '.tc-spot[data-spot="ante"]': "ante", '.tc-spot[data-spot="pp"]': "pp", '.tc-spot[data-spot="six"]': "six" },
        live: function () { return phase === "betting"; }, chip: function () { return selectedChip; },
        get: function (k) { return bets[k]; }, set: function (k, x) { bets[k] = x; },
        add: function (k, x) { var q = selectedChip; selectedChip = x; try { place(k); } finally { selectedChip = q; } },
        rack: "#tc-rack, #tc-actions", say: setMessage, done: renderAll });
    }
    function renderRack() {
      var host = $("tc-rack"); host.innerHTML = "";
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
    function ready() { return bets.ante > 0 || bets.pp > 0; }
    /** What dealing needs: the bets on the felt plus a Play bet the size of the Ante. */
    function need() { return total() + bets.ante; }
    function renderActions() {
      var a = $("tc-actions"); a.innerHTML = "";
      if (phase === "betting") {
        a.appendChild(actionBtn("CLEAR", DIM, clearBets, total() <= 0));
        a.appendChild(actionBtn(ready() ? (need() > bankroll ? "NEED $" + fmt(need()) : "DEAL · $" + fmt(total())) : "DEAL", GOLD, deal, !ready() || need() > bankroll));
      } else if (phase === "decide") {
        a.appendChild(actionBtn("FOLD", DIM, fold));
        a.appendChild(actionBtn(bankroll >= bets.ante ? "PLAY · $" + fmt(bets.ante) : "PLAY · NEED $" + fmt(bets.ante), GOLD, doPlay, bankroll < bets.ante));
      } else if (phase === "result") {
        a.appendChild(actionBtn("NEW HAND", GOLD, nextHand));
      }
    }
    function renderSixLine() {
      var el = $("tc-sixline");
      el.className = "pg-bonusline";
      if (phase !== "result" || !bets.six) { el.textContent = ""; return; }
      if (sixHit) el.textContent = "6 CARD BONUS · " + sixHit.name + " · " + signed(res.six);
      else { el.textContent = "6 CARD BONUS · NOTHING THIS TIME"; el.classList.add("miss"); }
    }
    (function () {
      function fill(list, host) {
        list.forEach(function (p) {
          var d = document.createElement("div"); d.setAttribute("data-k", p.key);
          d.innerHTML = "<span>" + p.name + "</span><b>" + fmt(p.pays) + "</b>";
          $(host).appendChild(d);
        });
      }
      fill(TCE.PP, "tc-pp-rows"); fill(TCE.AB, "tc-ab-rows"); fill(TCE.SIX, "tc-six-rows");
    })();
    function renderPays() {
      var done = phase === "result";
      var pk = done && bets.pp && yh ? yh.kind : null, ak = done && !folded && bets.ante && yh ? yh.kind : null, sk = done && bets.six && sixHit ? sixHit.key : null;
      [].forEach.call($("tc-pp-rows").children, function (d) { d.classList.toggle("hit", d.getAttribute("data-k") === pk); });
      [].forEach.call($("tc-ab-rows").children, function (d) { d.classList.toggle("hit", d.getAttribute("data-k") === ak); });
      [].forEach.call($("tc-six-rows").children, function (d) { d.classList.toggle("hit", d.getAttribute("data-k") === sk); });
      $("tc-pppays").classList.toggle("live", bets.pp > 0 || bets.ante > 0);
      $("tc-sixpays").classList.toggle("live", bets.six > 0);
    }
    function renderRebuy() {
      $("tc-rebuy").classList.toggle("on", Shell.mode === "testing" && bankroll < 25 && phase === "betting");
    }
    function renderAll() { renderTop(); renderCards(); renderSpots(); renderRack(); renderActions(); renderSixLine(); renderPays(); renderRebuy(); }

    // ---------- betting ----------
    function place(which) {
      if (phase !== "betting") return;
      var lim = Shell.limits(), isSide = which !== "ante";
      var want = Math.min(selectedChip, bankroll - total());
      if (want <= 0) { setMessage("That's all your chips"); return; }
      var ok = allow(lim, want, bets[which], isSide);
      if (ok <= 0) { setMessage(refusal(lim, isSide)); return; }
      bets[which] += ok;
      setMessage(need() > bankroll ? "You need $" + fmt(need()) + " to deal: the Play bet too" : bets.ante > 0 ? "Deal when you're ready · keep $" + fmt(bets.ante) + " to play" : ready() ? "Deal when you're ready" : "Put down an Ante or Pair Plus");
      renderAll();
    }
    function clearBets() {
      if (phase !== "betting") return;
      bets = { ante: 0, pp: 0, six: 0 };
      setMessage("Place your bets");
      renderAll();
    }

    // ---------- the hand ----------
    function deal() {
      if (phase !== "betting" || !ready() || need() > bankroll) return;
      bankroll -= total(); syncWallet();
      last = { ante: bets.ante, pp: bets.pp, six: bets.six };
      var d = buildShoe(1);
      you = []; dealer = []; dShown = false; yh = null; dh = null; sixHit = null; play = 0; folded = false;
      res = { ante: 0, play: 0, bonus: 0, pp: 0, six: 0 };
      var y = [d.pop(), d.pop(), d.pop()], dl = [d.pop(), d.pop(), d.pop()];
      phase = "dealing";
      setMessage("Dealing…");
      renderAll();
      [0, 1, 2].forEach(function (k) {
        t(80 + k * 260, function () { you.push(y[k]); renderCards(); });
        t(210 + k * 260, function () { dealer.push(dl[k]); renderCards(); });
      });
      t(80 + 3 * 260 + 100, function () {
        yh = TCE.three(you);
        if (bets.ante > 0) { phase = "decide"; setMessage("Play for $" + fmt(bets.ante) + " — or fold"); renderAll(); }
        else { phase = "reveal"; renderAll(); t(350, reveal); }
      });
    }
    function doPlay() {
      if (phase !== "decide" || bankroll < bets.ante) return;
      bankroll -= bets.ante; syncWallet();
      play = bets.ante;
      phase = "reveal";
      setMessage("Dealer shows…");
      renderAll();
      t(300, reveal);
    }
    function fold() {
      if (phase !== "decide") return;
      folded = true;
      phase = "reveal";
      setMessage(bets.pp || bets.six ? "Folded — your side bets still play" : "Folded");
      renderAll();
      t(300, reveal);
    }
    function reveal() {
      [].forEach.call($("tc-dealer").querySelectorAll(".card"), function (el) { el.classList.add("up"); });
      t(450, function () { dShown = true; dh = TCE.three(dealer); settle(); });
    }
    function settle() {
      var back = 0, a = bets.ante, msg = "";
      if (a > 0) {
        if (folded) { res.ante = -a; msg = "Folded"; }
        else {
          var ab = TCE.find(TCE.AB, yh.kind);
          if (ab) { res.bonus = a * ab.pays; back += a * ab.pays; }
          if (!dh.qual) { res.ante = a; res.play = 0; back += a * 2 + play; msg = "Dealer doesn't qualify · Ante pays"; }
          else {
            var c = TCE.cmp(yh, dh);
            if (c > 0) { res.ante = a; res.play = play; back += (a + play) * 2; msg = yh.name + " beats " + dh.name; }
            else if (c < 0) { res.ante = -a; res.play = -play; msg = dh.name + " beats " + yh.name; }
            else { back += a + play; msg = "Tie · pushes"; }
          }
          if (ab) msg += " · Ante Bonus!";
        }
      }
      if (bets.pp) {
        var pp = TCE.find(TCE.PP, yh.kind);
        if (pp) { res.pp = bets.pp * pp.pays; back += bets.pp * (pp.pays + 1); } else res.pp = -bets.pp;
        if (!a) msg = pp ? "Pair Plus · " + pp.name + "!" : "Pair Plus · no pair";
      }
      if (bets.six) {
        sixHit = TCE.six(you.concat(dealer));
        if (sixHit) { res.six = bets.six * sixHit.pays; back += bets.six * (sixHit.pays + 1); } else res.six = -bets.six;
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
      you = []; dealer = []; dShown = false; yh = null; dh = null; sixHit = null; play = 0; folded = false;
      res = { ante: 0, play: 0, bonus: 0, pp: 0, six: 0 };
      // the same bets go back down, as far as the purse and the room allow
      var lim = Shell.limits(), left = bankroll;
      bets.ante = Math.min(allow(lim, last.ante, 0, false), Math.floor(left / 50) * 25); left -= bets.ante * 2;
      bets.pp = Math.min(allow(lim, last.pp, 0, true), left); left -= bets.pp;
      bets.six = ready() ? Math.min(allow(lim, last.six, 0, true), left) : 0;
      setMessage(ready() ? "Same bets — deal, or change them" : "Place your bets");
      renderAll();
      Shell.gate(refresh);
    }
    function refresh() {
      if (Shell.mode === "campaign") bankroll = Shell.getBankroll();
      if (phase === "betting" && total() > bankroll) bets = { ante: 0, pp: 0, six: 0 };
      renderAll();
    }
    function enter() {
      clearTimers();
      phase = "betting";
      you = []; dealer = []; dShown = false; yh = null; dh = null; sixHit = null; play = 0; folded = false;
      res = { ante: 0, play: 0, bonus: 0, pp: 0, six: 0 };
      bets = { ante: 0, pp: 0, six: 0 }; last = { ante: 0, pp: 0, six: 0 };
      bankroll = Shell.mode === "campaign" ? Shell.getBankroll() : FREEPLAY.buyIn;
      setMessage("Place your bets");
      renderAll();
      Shell.gate(refresh);
    }
    $("tc-buyin").addEventListener("click", function () {
      if (phase !== "betting" || bankroll >= 25) return;
      freshStack(function (x) { bankroll = x; setMessage("Place your bets"); renderAll(); });
    });
    (function () { var from = document.querySelector("#screen-miniuth .mu-bg"); if (from) $("tc-bg").src = from.src; })();
    $("tc-back").addEventListener("click", function () {
      if (phase !== "betting" && phase !== "result") { setMessage("Finish the hand first", "lose"); return; }
      Shell.show("poker");
    });
    $("pk-threecard").addEventListener("click", function () { ThreeCard.enter(); Shell.show("threecard"); });
    return {
      busy: function () { return phase !== "betting" && phase !== "result"; },
      credit: function (x) { bankroll += x; syncWallet(); if (phase === "betting" && total() > bankroll) bets = { ante: 0, pp: 0, six: 0 }; renderAll(); },
      seatOk: function () { return phase === "betting" || phase === "result"; },
      cash: function () { return bankroll; },
      enter: enter
    };
  })();
