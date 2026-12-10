  /* ---------- VS MODE: two players, one table ----------
     Invite someone (from a table, or from the lobby to your party); the two of you sit at the same table.
     One dealer, one shoe: when you've both bet and hit DEAL, the host's phone picks the shuffle and both
     phones deal from that same deck. The dealer's cards and the board come off one third of it and each
     seat's own cards off its own third, so neither player's hits or folds change the other's cards and
     both phones always show the same dealer. The dealer waits until you've both finished.
     The server only carries messages (c4tb_vs_* in Supabase); each phone plays its own hand with its
     own money (the host picks real wallets or free play). Two seats. Your friend's seat shows their bets,
     their cards (face down at the poker tables until the showdown) and how the hand came out. */
  var VS = (function () {
    // table button -> the screen it opens; the tables vs mode works at so far
    var TABLES = { "bjm-freebet": "blackjack", "bjm-blazing": "blackjack",
                   "pk-uth": "holdem", "pk-headsup": "holdem", "pk-shortdeck": "holdem" };
    var NAMES = { "bjm-freebet": "Free Bet Blackjack", "bjm-blazing": "Blazing 777", "pk-uth": "Ultimate Texas Hold'em",
                  "pk-headsup": "Heads Up Hold'em", "pk-shortdeck": "Short Deck UTH" };
    var room = null;            // { room, status, game, money, host, other }
    var table = "";             // the table button I last sat down at
    var last = 0, pollT = 0, pingT = 0, online = [], invites = [], seenInv = {};
    var friend = null;          // the other seat's latest state
    var myReady = false, friendReady = false, myDone = false, friendDone = false;
    var waits = {};             // kind -> fn to run when that gate opens
    var pass = {};              // kind -> the gate is open for one call
    var shoe = null;            // this round's shared deck: { cards, h, s: [i0, i1] }
    var roundOn = false;        // a hand dealt from the shared deck is in play
    var lastSent = "", stateT = 0, pendingState = null;

    function auth() { return TT.vsAuth ? TT.vsAuth() : { name: "", token: "" }; }
    function call(fn, args) {
      var a = auth(); if (!a.name || !TT.rpc) return Promise.reject(new Error("noname"));
      args.p_name = a.name; args.p_token = a.token;
      return TT.rpc(fn, args);
    }
    function screenNow() { var on = document.querySelector(".screen.on"); return on ? on.id.replace("screen-", "") : ""; }
    function open() { return !!room && room.status === "open"; }
    /** Vs mode is live at this table right now: the room's open, it's set at this table, and I'm sitting at it. */
    function at(scr) { return open() && room.game === table && TABLES[table] === scr && screenNow() === scr; }
    function send(body) {
      if (!room) return;
      body.table = table;
      call("c4tb_vs_send", { p_room: room.room, p_body: body }).catch(function () {});
    }

    // ---- the shared deck ----
    function rng(seed) {   // mulberry32
      var a = seed >>> 0;
      return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    }
    function startRound(seed, build) {
      // the same cards in the same order on both phones, whatever order this phone's builder made them in
      var cards = build().slice().sort(function (x, y) { var a = x.rank + x.suit, b = y.rank + y.suit; return a < b ? -1 : a > b ? 1 : 0; });
      var r = rng(seed);
      for (var i = cards.length - 1; i > 0; i--) { var j = Math.floor(r() * (i + 1)), tmp = cards[i]; cards[i] = cards[j]; cards[j] = tmp; }
      var third = Math.floor(cards.length / 3);
      shoe = { cards: cards, h: 0, s: [third, third * 2] };
    }
    function seat() { return room && room.host ? 0 : 1; }
    /** A card for my own hand. */
    function mine() { var k = seat(), c = shoe.cards[shoe.s[k]++]; return c; }
    /** A card for the dealer or the board. */
    function house() { return shoe.cards[shoe.h++]; }

    // ---- the gates: DEAL waits for both bets, the dealer waits for both players ----
    var builder = null;
    function tryDeal() {
      if (!waits.deal || !myReady) return;
      if (room.host) {
        if (!friendReady) return;
        var seed = (Math.random() * 4294967296) >>> 0;
        send({ t: "deal", seed: seed });
        go(seed);
      }
    }
    function go(seed) {
      myReady = false; friendReady = false; myDone = false; friendDone = false;
      startRound(seed, builder); roundOn = true;
      var fn = waits.deal; waits.deal = null; pass.deal = true;
      bar();
      if (fn) fn();
    }
    function tryDealer() {
      if (!waits.dealer || !myDone || !friendDone) return;
      var fn = waits.dealer; waits.dealer = null; pass.dealer = true; bar();
      fn();
    }
    /**
     * At a vs table, hold [fn] until the other seat is there too ("deal": both have bet; "dealer": both have
     * finished deciding). Returns true when it's holding (the table returns and fn runs later); false to go on.
     * [build] (deal only) makes this table's full deck.
     */
    function gate(kind, fn, build) {
      if (!at(TABLES[table] || "")) return false;
      if (pass[kind]) { pass[kind] = false; return false; }
      waits[kind] = fn;
      if (kind === "deal") { roundOn = false; builder = build; myReady = true; send({ t: "ready" }); tryDeal(); }
      else { myDone = true; send({ t: "done" }); tryDealer(); }
      bar();
      return true;
    }
    /** The wait line under the table's own message. */
    function waiting() {
      if (!room) return "";
      if (waits.deal) return friend && friend.table === table ? "Waiting for " + room.other + " to bet…" : "Waiting for " + room.other + " to sit down…";
      if (waits.dealer) return "Waiting for " + room.other + " to play…";
      return "";
    }

    // ---- my seat, as the other phone sees it ----
    /** s: { cards: [[card...]], bet, net, phase, show } (show: let them see my cards face up). */
    function state(s) {
      if (!at(TABLES[table] || "")) return;
      var slim = { b: s.bet || 0, n: s.net == null ? null : s.net, p: s.phase || "", v: !!s.show,
        c: (s.cards || []).map(function (h) { return h.map(function (c) { return c.rank + c.suit; }); }) };
      var j = JSON.stringify(slim);
      if (j === lastSent) return;
      pendingState = slim;
      if (stateT) return;
      stateT = setTimeout(function () {
        stateT = 0; var p = pendingState; pendingState = null;
        lastSent = JSON.stringify(p);
        send({ t: "state", s: p });
      }, 250);
    }

    // ---- what comes in ----
    function handle(b) {
      if (b.t === "game") { follow(b.game); return; }
      if (b.t === "bye") { closed(room ? room.other + " left the table" : ""); return; }
      if (b.table && b.table !== table && b.t !== "state") return;
      if (b.t === "state") { friend = { table: b.table, s: b.s, at: Date.now() }; seatDraw(); }
      else if (b.t === "ready") { friendReady = true; tryDeal(); }
      else if (b.t === "deal") { if (!room.host && waits.deal) go(b.seed); }
      else if (b.t === "done") { friendDone = true; tryDealer(); }
      else if (b.t === "hi") { friend = friend || { table: b.table, s: null }; friend.table = b.table; seatDraw(); }
      bar();
    }
    function poll() {
      clearTimeout(pollT);
      if (!room || room.status === "closed") return;
      call("c4tb_vs_poll", { p_room: room.room, p_after: last }).then(function (j) {
        if (!j || !j.ok) { if (j && j.error === "gone") closed(""); return; }
        var was = room.status;
        room.status = j.status; room.game = j.game; room.money = j.money;
        if (j.status === "closed") { closed(room.other + " left the table"); return; }
        if (was === "invited" && j.status === "open") { toast(room.other + " is in"); if (TABLES[table] && screenNow() === TABLES[table]) moveTo(table); }
        (j.msgs || []).forEach(function (m) { last = Math.max(last, m.id); handle(m.b); });
      }).catch(function () {}).then(function () {
        if (room && room.status !== "closed") pollT = setTimeout(poll, document.hidden ? 3000 : 700);
      });
    }
    function closed(why) {
      var fns = [waits.deal, waits.dealer];
      room = null; friend = null; roundOn = false; shoe = null; waits = {}; pass = {}; myReady = friendReady = myDone = friendDone = false;
      clearTimeout(pollT);
      if (why) toast(why);
      seatDraw(); bar(); classes();
      // anything left waiting on the other seat goes ahead on its own
      fns.forEach(function (fn) { if (fn) try { fn(); } catch (e) {} });
    }

    // ---- moving between tables together ----
    /** The host sat down at a vs table: tell the other seat to come along. */
    function moveTo(game) {
      if (!open() || !room.host || !TABLES[game]) return;
      room.game = game;
      send({ t: "game", game: game });
    }
    /** Both seats play the same kind of money: free play, or each player's own wallet. */
    function moneyMode(m) {
      if (m === "free") { if (Shell.mode !== "testing" || TT.on) { Shell.mode = "testing"; TT.on = false; } }
      else if (Shell.mode !== "campaign") { Shell.mode = "campaign"; TT.on = false; }
    }
    /** Sit down where the host is (the right money: free play, or my own wallet). */
    function follow(game) {
      if (!room || !TABLES[game]) return;
      room.game = game;
      if (table === game && screenNow() === TABLES[game]) { send({ t: "hi" }); return; }
      moneyMode(room.money);
      var b = document.getElementById(game);
      if (b) { table = game; b.click(); toast("Sitting down at " + NAMES[game] + " with " + room.other); }
      setTimeout(function () { send({ t: "hi" }); classes(); }, 400);
    }
    // whichever table button gets pressed is the table I'm at
    document.addEventListener("click", function (e) {
      var b = e.target && e.target.closest ? e.target.closest("[id^=pk-],[id^=bjm-]") : null;
      if (!b || !TABLES[b.id] && !/^(pk|bjm)-/.test(b.id)) return;
      table = b.id;
      if (open() && TABLES[b.id]) moneyMode(room.money);
      setTimeout(function () {
        if (open() && room.host && TABLES[table]) moveTo(table);
        if (open()) send({ t: "hi" });
        classes(); bar();
      }, 300);
    }, true);

    // ---- presence and invites ----
    function ping() {
      clearTimeout(pingT);
      var a = auth();
      if (!a.name || document.hidden) { pingT = setTimeout(ping, 8000); return; }
      call("c4tb_vs_ping", { p_at: screenNow() }).then(function (j) {
        if (!j || !j.ok) return;
        online = j.online || [];
        invites = (j.invites || []).filter(function (r) { return r.status === "invited"; });
        invites.forEach(function (r) { if (!seenInv[r.room]) { seenInv[r.room] = 1; banner(r); } });
        if (j.mine && (!room || room.room !== j.mine.room) && j.mine.status === "open") { room = j.mine; last = 0; poll(); classes(); }
        if (sheetOn) sheet();
      }).catch(function () {}).then(function () { pingT = setTimeout(ping, sheetOn ? 3000 : 8000); });
    }
    function invite(name, money) {
      var g = TABLES[table] && screenNow() === TABLES[table] ? table : "";
      call("c4tb_vs_invite", { p_to: name, p_game: g, p_money: money }).then(function (j) {
        if (!j || !j.ok) { toast("Couldn't invite " + name); return; }
        room = j; last = 0; friend = null; poll();
        toast("Invited " + name + (g ? " to " + NAMES[g] : " to your party"));
        if (g && (money === "free") !== (Shell.mode === "testing")) {
          moneyMode(money);
          var tb = document.getElementById(g); if (tb) tb.click();
        }
        closeSheet(); bar();
      }).catch(function () { toast("No connection"); });
    }
    function answer(r, yes) {
      var el = document.getElementById("vs-banner"); if (el) el.remove();
      call("c4tb_vs_answer", { p_room: r.room, p_yes: !!yes }).then(function (j) {
        if (!yes || !j || !j.ok) { if (yes) toast("That invite's gone"); return; }
        room = j; last = 0; friend = null; poll();
        if (TABLES[j.game]) follow(j.game);
        else toast("In " + j.other + "'s party · they pick the table");
        bar(); classes();
      }).catch(function () { toast("No connection"); });
    }
    function leave() {
      if (!room) return;
      var r = room.room;
      send({ t: "bye" });
      call("c4tb_vs_leave", { p_room: r }).catch(function () {});
      closed("You left the table");
    }

    // ---- on screen: the VS button, the invite sheet, the invite banner, the friend's seat ----
    function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
    function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
    var btn = el("button", "vs-btn"); btn.type = "button"; btn.id = "vs-btn";
    btn.addEventListener("click", function () { if (room) { if (confirmLeave()) leave(); } else openSheet(); });
    function confirmLeave() { return btn.classList.contains("arm") ? true : (btn.classList.add("arm"), bar(), setTimeout(function () { btn.classList.remove("arm"); bar(); }, 2500), false); }
    function bar() {
      var scr = screenNow(), show = !!TABLES[table] && scr === TABLES[table] || scr === "lobby";
      if (!btn.parentNode) document.body.appendChild(btn);
      btn.style.display = show && auth().name ? "" : "none";
      if (!show) return;
      // sit in the top bar, just right of SAVE SEAT
      var ref = document.querySelector(".screen.on #seat-btn") || document.querySelector(".screen.on [id$=-back]");
      if (ref) { var r = ref.getBoundingClientRect(); btn.style.top = r.top + "px"; btn.style.height = r.height + "px"; btn.style.left = (r.right + 8) + "px"; }
      btn.classList.toggle("live", !!room);
      btn.innerHTML = !room ? "VS" : btn.classList.contains("arm") ? "LEAVE?" : (room.status === "invited" ? "…" : "") + esc(room.other);
      // the table's message line says what we're waiting for
      var w = waiting(), m = document.querySelector(".screen.on #bj-message, .screen.on #uth-message");
      var tag = document.getElementById("vs-wait");
      if (w && m) { if (!tag) { tag = el("div"); tag.id = "vs-wait"; } tag.textContent = w; m.parentNode.insertBefore(tag, m.nextSibling); }
      else if (tag) tag.remove();
    }
    var sheetOn = false, money = "real";
    function openSheet() {
      if (!auth().name) { toast("Pick your name in the tournament first"); return; }
      money = Shell.mode === "testing" ? "free" : "real";
      sheetOn = true; sheet(); ping();
    }
    function closeSheet() { sheetOn = false; var s = document.getElementById("vs-sheet"); if (s) s.remove(); }
    function sheet() {
      var s = document.getElementById("vs-sheet");
      if (!s) { s = el("div"); s.id = "vs-sheet"; document.body.appendChild(s); s.addEventListener("click", function (e) { if (e.target === s) closeSheet(); }); }
      var g = TABLES[table] && screenNow() === TABLES[table] ? NAMES[table] : "";
      s.innerHTML = '<div class="card"><div class="hd">VS MODE<button type="button" class="x">✕</button></div>' +
        '<div class="sub">' + (g ? "Invite someone to sit with you at <b>" + esc(g) + "</b>" : "Invite someone to your party. When you sit down at a table, they come with you.") + "</div>" +
        '<div class="money"><button type="button" data-m="real" class="' + (money === "real" ? "on" : "") + '">REAL WALLETS</button>' +
        '<button type="button" data-m="free" class="' + (money === "free" ? "on" : "") + '">FREE PLAY</button></div>' +
        '<div class="list">' + (online.length ? online.map(function (p) {
          return '<div class="row"><span class="nm">' + esc(p.name) + '</span><span class="at">' + esc(where(p.at)) + '</span><button type="button" data-n="' + esc(p.name) + '">INVITE</button></div>';
        }).join("") : '<div class="none">Nobody else is on right now</div>') + "</div>" +
        '<div class="foot">Works at Free Bet, Blazing 777, UTH, Heads Up and Short Deck. More tables soon.</div></div>';
      s.querySelector(".x").onclick = closeSheet;
      [].forEach.call(s.querySelectorAll("[data-m]"), function (b) { b.onclick = function () { money = b.getAttribute("data-m"); sheet(); }; });
      [].forEach.call(s.querySelectorAll("[data-n]"), function (b) { b.onclick = function () { invite(b.getAttribute("data-n"), money); }; });
    }
    function where(at) {
      return at === "menu" ? "on the menu" : at === "lobby" ? "in the lobby" : at === "blackjack" ? "at blackjack"
        : at === "holdem" ? "at hold'em" : at ? "at a table" : "";
    }
    function banner(r) {
      var old = document.getElementById("vs-banner"); if (old) old.remove();
      var b = el("div", "", '<span class="t"><b>' + esc(r.other) + "</b> wants you at " + esc(NAMES[r.game] || "their party") +
        ' · ' + (r.money === "free" ? "free play" : "real wallets") + '</span><button type="button" class="y">JOIN</button><button type="button" class="n">NO</button>');
      b.id = "vs-banner"; document.body.appendChild(b);
      b.querySelector(".y").onclick = function () { answer(r, true); };
      b.querySelector(".n").onclick = function () { answer(r, false); };
      setTimeout(function () { if (b.parentNode) b.remove(); }, 60000);
    }
    function toast(text) {
      var t = el("div", "vs-toast", esc(text)); document.body.appendChild(t);
      setTimeout(function () { t.classList.add("off"); }, 2600);
      setTimeout(function () { t.remove(); }, 3200);
    }
    /** The vs class on the table's screen hides its pay tables to make room for the second seat. */
    function classes() {
      ["blackjack", "holdem"].forEach(function (scr) {
        var s = document.getElementById("screen-" + scr);
        if (s) s.classList.toggle("vs-on", open() && TABLES[table] === scr && room.game === table);
      });
    }
    var seatEl = el("div"); seatEl.id = "vs-seat";
    function mini(code, up) {
      if (!up) return '<span class="vs-c back"></span>';
      var r = code.slice(0, -1), s = code.slice(-1), red = s === "h" || s === "d" || s === "♥" || s === "♦";
      var sym = { s: "♠", h: "♥", d: "♦", c: "♣" }[s] || s;
      return '<span class="vs-c' + (red ? " red" : "") + '">' + r + "<i>" + sym + "</i></span>";
    }
    /** Draw the other seat where the table's pay tables were. */
    function seatDraw() {
      var scr = screenNow(), live = open() && TABLES[table] === scr && room.game === table;
      if (!live) { if (seatEl.parentNode) seatEl.remove(); return; }
      // it sits right where the (hidden) pay table is, so nothing on the felt moves
      var anchor = document.querySelector(scr === "blackjack" ? "#screen-blackjack .bj-paytable, #screen-blackjack .b7-trilux" : "#screen-holdem .uth-row.uth-sides .uth-pays");
      if (!anchor) return;
      var ar = anchor.getBoundingClientRect();
      if (seatEl.parentNode !== document.body) document.body.appendChild(seatEl);
      seatEl.style.left = Math.max(4, ar.left) + "px"; seatEl.style.width = Math.max(112, ar.width) + "px";
      var f = friend && friend.table === table ? friend.s : null;
      var poker = scr !== "blackjack";
      var html = '<div class="vs-nm">' + esc(room.other) + "</div>";
      if (!friend || friend.table !== table) html += '<div class="vs-st">not at this table yet</div>';
      else if (!f || !f.c || !f.c.length || !f.c[0].length) html += '<div class="vs-st">' + (f && f.b ? "bet $" + fmt(f.b) : "betting…") + "</div>";
      else {
        html += f.c.map(function (h) { return '<div class="vs-cards">' + h.map(function (c) { return mini(c, !poker || f.v); }).join("") + "</div>"; }).join("");
        html += '<div class="vs-st">bet $' + fmt(f.b || 0) + (f.n != null ? ' <span class="' + (f.n > 0 ? "w" : f.n < 0 ? "l" : "p") + '">' +
          (f.n > 0 ? "+$" + fmt(f.n) : f.n < 0 ? "−$" + fmt(-f.n) : "push") + "</span>" : "") + "</div>";
      }
      seatEl.innerHTML = html;
      // its bottom lines up with the pay table's, so it grows upward into open felt, never down onto the buttons
      seatEl.style.top = Math.max(60, ar.bottom - seatEl.offsetHeight) + "px";
    }
    setInterval(function () { bar(); classes(); seatDraw(); }, 1000);
    addEventListener("load", function () { setTimeout(ping, 1500); });
    document.addEventListener("visibilitychange", function () { if (!document.hidden) { ping(); if (room) poll(); } });

    return {
      /** True while vs mode is live at the table on this screen. */
      at: at,
      /** This hand is being dealt from the shared deck (draws go through mine() and house()). */
      live: function (scr) { return roundOn && !!shoe && at(scr); },
      gate: gate, mine: mine, house: house, state: state,
      /** The other seat's last hand, for the dealer to keep drawing while anyone's still in. */
      friendLive: function () { return !!(friend && friend.s && friend.s.p !== "bust"); },
      on: function () { return !!room; }
    };
  })();
