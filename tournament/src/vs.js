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
    var TABLES = { "bjm-freebet": "blackjack", "bjm-blazing": "blackjack", "bjm-doubledown": "doubledown", "bjm-breakout": "breakout",
                   "pk-uth": "holdem", "pk-headsup": "holdem", "pk-shortdeck": "holdem",
                   "pk-djwild": "djwild", "pk-mini": "miniuth", "pk-suits": "iluvsuits", "pk-shootout": "shootout", "pk-threecard": "threecard", "pk-mstud": "mstud", "pk-crazy4": "crazy4" };
    var NAMES = { "bjm-freebet": "Free Bet Blackjack", "bjm-blazing": "Blazing 777", "bjm-doubledown": "Double Down Madness", "bjm-breakout": "Breakout Blackjack", "pk-uth": "Ultimate Texas Hold'em",
                  "pk-headsup": "Heads Up Hold'em", "pk-shortdeck": "Short Deck UTH",
                  "pk-djwild": "DJ Wild", "pk-mini": "Mini UTH", "pk-suits": "I Luv Suits", "pk-shootout": "Shootout", "pk-threecard": "Three Card Poker", "pk-mstud": "Mississippi Stud", "pk-crazy4": "Crazy 4 Poker" };
    /** The blackjack screens: their hands sit side by side, face up, instead of over the spots. */
    var CARDTABLE = { blackjack: 1, doubledown: 1, breakout: 1 };
    /** Tables that draw their own spots: a ring with the bet's name under it. */
    var RINGS = { breakout: 1, threecard: 1, mstud: 1, crazy4: 1 };
    // ---- CHAT: a drawer on the left edge, folded away until you pull it; it pulses when they say something ----
    var chatLog = [], unread = 0, chatOpen = false;
    var chatEl = el("div"); chatEl.id = "vs-chat";
    chatEl.innerHTML = '<button type="button" class="tab" aria-label="Chat"><span class="ic">💬</span><span class="n"></span></button>' +
      '<div class="panel"><div class="hd"><span class="who"></span><button type="button" class="x" aria-label="Close">✕</button></div>' +
      '<div class="log"></div><form class="in"><input type="text" maxlength="140" placeholder="Say something…" autocomplete="off" enterkeyhint="send">' +
      '<button type="submit">SEND</button></form></div>';
    document.body.appendChild(chatEl);
    // hold the tab half a second to pick it up, then drag it to any edge; it remembers where you left it
    var CPOS = "ftb.vs.chatpos", cpos = { e: "l", p: 0.38 }, dragged = false;
    try { var sv = JSON.parse(localStorage.getItem(CPOS) || "null"); if (sv && /^[lrtb]$/.test(sv.e)) cpos = sv; } catch (e) {}
    function frame() { var w = innerWidth, f = Math.min(432, w), x0 = Math.max(0, (w - f) / 2); return { x0: x0, x1: x0 + f, h: innerHeight }; }
    function chatPlace() {
      var F = frame(), st = chatEl.style;
      chatEl.className = chatEl.className.replace(/\bed-[lrtb]\b/g, "").trim() + " ed-" + cpos.e;
      st.left = st.right = st.top = st.bottom = "";
      var r = chatEl.getBoundingClientRect();
      if (cpos.e === "l" || cpos.e === "r") {
        if (cpos.e === "l") st.left = F.x0 + "px"; else st.left = (F.x1 - r.width) + "px";
        st.top = Math.max(8, Math.min(F.h - r.height - 8, cpos.p * F.h - 32)) + "px";
      } else {
        if (cpos.e === "t") st.top = "0px"; else st.top = (F.h - r.height) + "px";
        st.left = Math.max(F.x0 + 4, Math.min(F.x1 - r.width - 4, F.x0 + cpos.p * (F.x1 - F.x0) - 32)) + "px";
      }
    }
    (function () {
      var tab = chatEl.querySelector(".tab"), holdT = 0, x0 = 0, y0 = 0, live = false;
      tab.addEventListener("pointerdown", function (e) {
        x0 = e.clientX; y0 = e.clientY; live = false; dragged = false;
        clearTimeout(holdT);
        holdT = setTimeout(function () {
          live = true; chatEl.classList.add("drag");
          try { tab.setPointerCapture(e.pointerId); } catch (x) {}
          if (navigator.vibrate) try { navigator.vibrate(15); } catch (x) {}
        }, 500);
      });
      tab.addEventListener("pointermove", function (e) {
        if (!live) { if (Math.abs(e.clientX - x0) + Math.abs(e.clientY - y0) > 10) clearTimeout(holdT); return; }
        e.preventDefault(); dragged = true;
        var r = chatEl.getBoundingClientRect();
        chatEl.style.left = (e.clientX - r.width / 2) + "px"; chatEl.style.top = (e.clientY - r.height / 2) + "px";
        chatEl.style.right = chatEl.style.bottom = "";
      });
      function up(e) {
        clearTimeout(holdT);
        if (!live) return;
        live = false; chatEl.classList.remove("drag");
        // snap to the nearest edge of the app
        var F = frame(), x = e.clientX, y = e.clientY;
        var d = { l: x - F.x0, r: F.x1 - x, t: y, b: F.h - y }, best = "l";
        Object.keys(d).forEach(function (k) { if (d[k] < d[best]) best = k; });
        cpos = { e: best, p: best === "l" || best === "r" ? Math.max(0, Math.min(1, y / F.h)) : Math.max(0, Math.min(1, (x - F.x0) / (F.x1 - F.x0))) };
        try { localStorage.setItem(CPOS, JSON.stringify(cpos)); } catch (x2) {}
        chatPlace();
      }
      tab.addEventListener("pointerup", up); tab.addEventListener("pointercancel", up);
      tab.addEventListener("contextmenu", function (e) { e.preventDefault(); });
      addEventListener("resize", chatPlace);
    })();
    chatEl.querySelector(".tab").onclick = function () { if (dragged) { dragged = false; return; } chatOpen = !chatOpen; if (chatOpen) unread = 0; chatDraw(); if (chatOpen) chatEl.querySelector("input").focus(); };
    chatEl.querySelector(".x").onclick = function () { chatOpen = false; chatDraw(); };
    chatEl.querySelector("form").onsubmit = function (e) {
      e.preventDefault();
      var inp = chatEl.querySelector("input"), m = inp.value.trim().slice(0, 140);
      if (!m || !open()) return;
      send({ t: "chat", m: m }); chatLog.push({ me: true, m: m }); inp.value = ""; chatDraw();
    };
    function chatGot(m) {
      if (!m) return;
      chatLog.push({ me: false, m: String(m).slice(0, 140) });
      if (chatLog.length > 60) chatLog.shift();
      if (!chatOpen) {
        unread++;
        // pulse once more for each new message
        var tab = chatEl.querySelector(".tab"); tab.classList.remove("ping"); void tab.offsetWidth; tab.classList.add("ping");
      }
      chatDraw();
    }
    function chatReset() { chatLog = []; unread = 0; chatOpen = false; chatDraw(); }
    function chatShow() {
      var scr = screenNow(), on = open() && (scr === "lobby" || !!TABLES[table] && scr === TABLES[table]);
      var was = chatEl.classList.contains("on");
      chatEl.classList.toggle("on", on);
      if (on && !was) chatPlace();
    }
    function chatDraw() {
      chatEl.classList.toggle("open", chatOpen);
      setTimeout(chatPlace, 0);
      var n = chatEl.querySelector(".tab .n"); n.textContent = unread ? String(unread) : ""; n.style.display = unread ? "" : "none";
      chatEl.querySelector(".tab").classList.toggle("ping", !!unread);
      if (!room) return;
      chatEl.querySelector(".hd .who").innerHTML = (face(room.other) ? who(room.other, "vsh") : "") + '<span class="t">' + esc(room.other) + "</span>";
      var log = chatEl.querySelector(".log");
      var myName = auth().name;
      // each message carries the sender's photo, like a text thread (once per run of messages from the same person)
      log.innerHTML = chatLog.length ? chatLog.map(function (c, i) {
        var nm = c.me ? myName : room.other, src = face(nm), first = i === 0 || chatLog[i - 1].me !== c.me;
        var pic = first ? (src ? '<img class="av" src="' + src + '" alt="">' : '<span class="av nm">' + esc(String(nm || "?").charAt(0).toUpperCase()) + "</span>") : '<span class="av sp"></span>';
        return '<div class="row' + (c.me ? " me" : "") + '">' + pic + '<div class="msg' + (c.me ? " me" : "") + '">' + esc(c.m) + "</div></div>";
      }).join("")
        : '<div class="none">Say hi to ' + esc(room.other) + "</div>";
      log.scrollTop = log.scrollHeight;
    }
    /** Every screen a vs table opens. */
    var SCREENS = Object.keys(TABLES).map(function (k) { return TABLES[k]; }).filter(function (v, i, a) { return a.indexOf(v) === i; });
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
    var sentAt = 0;
    /** My wallet as my own table shows it (the number in the top bar), so the other seat can see it. */
    function myWallet() {
      var e = document.querySelector(".screen.on [id$=-bankroll]");
      return e && e.textContent.trim() ? e.textContent.trim().replace(/^\$/, "") : "";
    }
    var friendW = "";
    /** Their wallet, as their table shows it. */
    function wal(cls) { return friendW ? '<span class="vs-w' + (cls ? " " + cls : "") + '">$' + esc(friendW) + "</span>" : ""; }
    function send(body) {
      if (!room) return;
      sentAt = Date.now();
      body.table = table;
      var w = myWallet(); if (w) body.w = w;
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


    // ---- CHALLENGE: a side bet between the two seats, on top of sitting together ----
    /* Either seat proposes it from the table sheet: a stake (a share of the SMALLER campaign wallet, so both
       can cover it), a target (first to 2x, 3x or 5x the stake) and a hand limit. On ACCEPT both wallets put
       the stake up, and each player bets from a challenge stack of that size instead of the wallet. Bust
       (can't cover the table minimum) and you lose; reach the target and you win; at the hand limit the
       bigger stack wins (level: both stakes back). The winner's wallet takes both stakes. Leaving forfeits.
       Campaign wallets only: tournament money never moves between players. */
    var chal = null;            // { room, stake, x, n, played, stack, fs (their stack) }
    var CHKEY = "ftb.vs.chal";
    var g0 = Shell.getBankroll, s0 = Shell.setBankroll;
    function walletNow() { return g0.call(Shell); }
    function saveChal() { try { if (chal) localStorage.setItem(CHKEY, JSON.stringify(chal)); else localStorage.removeItem(CHKEY); } catch (e) {} }
    // while a challenge runs, the table bets the challenge stack, not the wallet
    Shell.getBankroll = function () { return chal ? chal.stack : g0.apply(Shell, arguments); };
    Shell.setBankroll = function (v) { if (chal) { chal.stack = Math.max(0, Math.round(v)); saveChal(); return; } return s0.apply(Shell, arguments); };
    ["canTakeMarker", "canOfferMarker"].forEach(function (k) { var f = Shell[k]; Shell[k] = function () { return chal ? false : f.apply(Shell, arguments); }; });
    (function () { var f = Shell.demoteIfBroke; Shell.demoteIfBroke = function () { if (!chal) return f.apply(Shell, arguments); }; })();
    (function () { var f = Shell.gate; Shell.gate = function () { return chal ? false : f.apply(Shell, arguments); }; })();
    var myPhase = "";
    function idle() { return myPhase === "" || myPhase === "betting" || myPhase === "result"; }
    /** Sit back down at the table so it picks up the stack it should be betting (challenge or wallet). */
    function reseat() {
      var b = document.getElementById(table);
      if (b && TABLES[table] && screenNow() === TABLES[table]) b.click();
    }
    function canChallenge() { return open() && room.money === "real" && !TT.on && Shell.mode === "campaign"; }
    var CH = { pct: 25, x: 3, n: 30 };
    function propose() {
      if (!canChallenge()) { toast("Challenges use campaign wallets"); return; }
      send({ t: "chal", pct: CH.pct, x: CH.x, n: CH.n, w: walletNow() });
      toast("Challenge sent to " + room.other); closeSheet();
    }
    function chalBanner(b) {
      var old = document.getElementById("vs-banner"); if (old) old.remove();
      var stake = stakeFor(b.pct, b.w);
      var e = el("div", "", '<span class="t"><b>' + esc(room.other) + "</b> challenges you: <b>$" + fmt(stake) + "</b> each, first to $" + fmt(stake * b.x) +
        " or the bigger stack after " + b.n + ' hands</span><button type="button" class="y">ACCEPT</button><button type="button" class="n">NO</button>');
      e.id = "vs-banner"; document.body.appendChild(e);
      e.querySelector(".y").onclick = function () {
        e.remove();
        if (!canChallenge()) { toast("Challenges use campaign wallets"); send({ t: "chalno" }); return; }
        var s = stakeFor(b.pct, b.w);
        if (s < 25) { toast("Not enough in the wallets for that"); send({ t: "chalno" }); return; }
        send({ t: "chalok", stake: s, x: b.x, n: b.n });
        startChal(s, b.x, b.n);
      };
      e.querySelector(".n").onclick = function () { e.remove(); send({ t: "chalno" }); };
    }
    function stakeFor(pct, theirs) { return Math.floor(Math.min(walletNow(), theirs || 0) * pct / 100 / 25) * 25; }
    function startChal(stake, x, n) {
      if (!idle()) { setTimeout(function () { startChal(stake, x, n); }, 500); return; }
      s0.call(Shell, walletNow() - stake);
      chal = { room: room.room, stake: stake, x: x, n: n, played: 0, stack: stake, fs: stake, roomKey: store.getStr(wkey("room"), "") };
      saveChal(); toast("Challenge on: $" + fmt(stake) + " each"); reseat(); bar();
    }
    /** After each hand (the host calls it): has anyone bust, reached the target, or run out of hands? */
    function judge() {
      if (!chal || !room || !room.host) return;
      if (myPhase !== "result" || !friend || !friend.s || friend.s.p !== "result" || friend.s.r !== chal.played) return;
      var min = (Shell.limits() && Shell.limits().min) || 5, me = chal.stack, them = friend.s.k == null ? chal.fs : friend.s.k;
      var target = chal.stake * chal.x, win = null;
      if (me < min && them < min) win = me === them ? "draw" : me > them ? "host" : "guest";
      else if (me < min) win = "guest";
      else if (them < min) win = "host";
      else if (me >= target || them >= target) win = me === them ? "draw" : me > them ? "host" : "guest";
      else if (chal.played >= chal.n) win = me === them ? "draw" : me > them ? "host" : "guest";
      if (win) { send({ t: "chalend", win: win }); endChal(win); }
    }
    function endChal(win) {
      if (!chal) return;
      var mine = room && room.host ? "host" : "guest", c = chal, pot = c.stake * 2;
      chal = null; saveChal();
      if (c.roomKey) store.setStr(wkey("room"), c.roomKey);
      if (win === "draw") { s0.call(Shell, walletNow() + c.stake); toast("Challenge drawn: your $" + fmt(c.stake) + " back"); }
      else if (win === mine) { s0.call(Shell, walletNow() + pot); toast("You won the challenge! +$" + fmt(pot)); }
      else toast((room ? room.other : "They") + " won the challenge");
      setTimeout(reseat, 600); bar();
    }
    /** The score line under the table's message. */
    function chalLine() {
      if (!chal) return "";
      var them = friend && friend.s && friend.s.k != null ? friend.s.k : chal.fs;
      return "CHALLENGE · you $" + fmt(chal.stack) + " · " + (room ? room.other : "") + " $" + fmt(them) +
        " · first to $" + fmt(chal.stake * chal.x) + " · hand " + Math.min(chal.played, chal.n) + "/" + chal.n;
    }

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
      if (chal) { chal.played++; saveChal(); }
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
      myPhase = s.phase || "";
      if (myPhase === "result") setTimeout(judge, 300);
      var slim = { b: s.bet || 0, n: s.net == null ? null : s.net, p: s.phase || "", v: !!s.show, k: chal ? chal.stack : null, r: chal ? chal.played : null, a: s.spots || null,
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

    // each table draws the other seat's spots its own way (the same spots and chips as mine, smaller)
    var looks = {};
    function look(scr, fn) { looks[scr] = fn; }

    // ---- what comes in ----
    function handle(b) {
      if (b.w) { var was = friendW; friendW = String(b.w).slice(0, 20); if (was !== friendW) setTimeout(seatDraw, 0); }
      // whatever they send says which table they're sitting at
      if (b.table && b.t !== "bye") { if (!friend) friend = { table: b.table, s: null }; else if (friend.table !== b.table) { friend.table = b.table; friend.s = null; } }
      if (b.t === "game") { follow(b.game); seatDraw(); return; }
      if (b.t === "bye") { if (chal) endChal(room.host ? "host" : "guest"); closed(room ? room.other + " left the party" : ""); return; }
      if (b.t === "chal") { if (!chal) chalBanner(b); return; }
      if (b.t === "chalno") { toast(room.other + " said no to the challenge"); return; }
      if (b.t === "chalok") { if (!chal && canChallenge()) startChal(b.stake, b.x, b.n); return; }
      if (b.t === "chalend") { endChal(b.win); return; }
      if (b.t === "chat") { chatGot(b.m); return; }
      if (b.table && b.table !== table && b.t !== "state") return;
      if (b.t === "state") { friend = { table: b.table, s: b.s, at: Date.now() }; if (chal && b.s && b.s.k != null) { chal.fs = b.s.k; saveChal(); } seatDraw(); judge(); }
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
        if (j.status === "closed") { closed(room.other + " left the party"); return; }
        if (was === "invited" && j.status === "open") { toast(room.other + " is in"); if (TABLES[table] && screenNow() === TABLES[table]) moveTo(table); }
        (j.msgs || []).forEach(function (m) { last = Math.max(last, m.id); handle(m.b); });
      }).catch(function () {}).then(function () {
        if (room && room.status !== "closed") pollT = setTimeout(poll, document.hidden ? 3000 : 700);
      });
    }
    function closed(why) {
      var fns = [waits.deal, waits.dealer];
      if (chal) endChal("draw");
      chatReset(); friendW = "";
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
        if (!chalChecked) {
          chalChecked = true;
          var saved = null; try { saved = JSON.parse(localStorage.getItem(CHKEY) || "null"); } catch (e) {}
          if (saved) {
            if (room && room.room === saved.room) chal = saved;
            else { s0.call(Shell, walletNow() + saved.stake); if (saved.roomKey) store.setStr(wkey("room"), saved.roomKey); try { localStorage.removeItem(CHKEY); } catch (e) {} toast("Challenge ended without a result: your $" + fmt(saved.stake) + " is back"); }
          }
        }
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
      if (chal) { send({ t: "chalend", win: room.host ? "guest" : "host" }); endChal(room.host ? "guest" : "host"); }
      send({ t: "bye" });
      call("c4tb_vs_leave", { p_room: r }).catch(function () {});
      closed("You left the party");
    }

    // ---- on screen: the VS button, the invite sheet, the invite banner, the friend's seat ----
    function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
    /** The player's photo (the walk-up faces), when there is one. */
    function face(name) {
      try {
        var F = typeof Walkups !== "undefined" && Walkups.faces ? Walkups.faces() : {}, n = String(name || "").toLowerCase();
        var k = Object.keys(F).filter(function (f) { return f.toLowerCase() === n; })[0];
        return k ? F[k] : "";
      } catch (e) { return ""; }
    }
    /** Who's in the other seat: their photo, or their name if there's no photo. */
    function who(name, cls) {
      var src = face(name);
      return src ? '<img class="vs-face ' + (cls || "") + '" src="' + src + '" alt="' + esc(name) + '">' : '<span class="vs-nm ' + (cls || "") + '">' + esc(name) + "</span>";
    }
    function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
    var btn = el("button", "vs-btn"); btn.type = "button"; btn.id = "vs-btn";
    btn.addEventListener("click", function () { openSheet(); });
    function confirmLeave() { return btn.classList.contains("arm") ? true : (btn.classList.add("arm"), bar(), setTimeout(function () { btn.classList.remove("arm"); bar(); }, 2500), false); }
    var tight = false;
    function bar() {
      chatShow();
      var scr = screenNow(), show = !!TABLES[table] && scr === TABLES[table] || scr === "lobby";
      btn.style.display = show && auth().name ? "" : "none";
      if (!show) return;
      // it lives in the top bar itself, right after SAVE SEAT (or the back button), so it moves with the bar
      var ref = document.querySelector(".screen.on #seat-btn") || document.querySelector(".screen.on [id$=-back]");
      if (ref) {
        var bar0 = ref.parentNode;
        if (btn.parentNode !== bar0) bar0.appendChild(btn);
        if (getComputedStyle(bar0).position === "static") bar0.style.position = "relative";
        // pinned to the bar just right of SAVE SEAT: it scrolls with the bar and takes no room from its buttons
        var rr = ref.getBoundingClientRect(), pr = bar0.getBoundingClientRect();
        btn.style.top = (rr.top - pr.top) + "px"; btn.style.height = rr.height + "px";
        // never wider than the gap before the next button in the bar (a long name gets cut off, not laid over it)
        var nxL = Infinity;
        [].forEach.call(bar0.children, function (c) {
          if (c === btn || c === ref || !c.offsetWidth) return;
          var l = c.getBoundingClientRect().left; if (l >= rr.right - 1 && l < nxL) nxL = l;
        });
        // on a narrow phone the gap is small: sit centred in it, and say just "VS" when the name won't fit
        var gap = nxL < Infinity ? nxL - pr.left - (rr.right - pr.left) : 200, pad = Math.max(3, Math.min(8, (gap - 30) / 2));
        btn.style.left = (rr.right - pr.left + pad) + "px";
        btn.style.maxWidth = nxL < Infinity ? Math.max(30, gap - pad * 2) + "px" : "";
        tight = gap - pad * 2 < 62;
        btn.classList.toggle("tight", tight);
      }
      btn.classList.toggle("live", !!room);
      var lab = !room ? "VS" : btn.classList.contains("arm") ? (tight ? "X" : "LEAVE?") : room.status !== "invited" && face(room.other) ? who(room.other, "vsb") : tight ? "VS" : (room.status === "invited" ? "…" : "") + esc(room.other);
      if (btn._l !== lab) { btn.innerHTML = lab; btn._l = lab; }
      // the table's message line says what we're waiting for
      var w = [waiting(), chalLine()].filter(Boolean).join("\n"), m = document.querySelector(".screen.on [id$=-message]");
      var tag = document.getElementById("vs-wait");
      if (w && m) { if (!tag) { tag = el("div"); tag.id = "vs-wait"; } tag.textContent = w; m.parentNode.insertBefore(tag, m.nextSibling); }
      else if (tag) tag.remove();
    }
    var sheetOn = false, money = "real", chalChecked = false;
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
      if (room) { roomSheet(s, g); return; }
      s.innerHTML = '<div class="vs-card"><div class="hd">VS MODE<button type="button" class="x">✕</button></div>' +
        '<div class="sub">' + (g ? "Invite someone to sit with you at <b>" + esc(g) + "</b>" : "Invite someone to your party. When you sit down at a table, they come with you.") + "</div>" +
        '<div class="money"><button type="button" data-m="real" class="' + (money === "real" ? "on" : "") + '">REAL WALLETS</button>' +
        '<button type="button" data-m="free" class="' + (money === "free" ? "on" : "") + '">FREE PLAY</button></div>' +
        '<div class="list">' + (online.length ? online.map(function (p) {
          return '<div class="row"><span class="nm">' + esc(p.name) + '</span><span class="at">' + esc(where(p.at)) + '</span><button type="button" data-n="' + esc(p.name) + '">INVITE</button></div>';
        }).join("") : '<div class="none">Nobody else is on right now</div>') + "</div>" +
        '<div class="foot">Works at every blackjack and poker table. Free play: practice chips, nothing counts. Real wallets: each of you plays your own campaign wallet.</div></div>';
      s.querySelector(".x").onclick = closeSheet;
      [].forEach.call(s.querySelectorAll("[data-m]"), function (b) { b.onclick = function () { money = b.getAttribute("data-m"); sheet(); }; });
      [].forEach.call(s.querySelectorAll("[data-n]"), function (b) { b.onclick = function () { invite(b.getAttribute("data-n"), money); }; });
    }
    function opt(key, vals, fmtv) {
      return '<div class="opts">' + vals.map(function (v) { return '<button type="button" data-k="' + key + '" data-v="' + v + '" class="' + (CH[key] === v ? "on" : "") + '">' + fmtv(v) + "</button>"; }).join("") + "</div>";
    }
    function roomSheet(s, g) {
      var can = canChallenge() && !chal && room.status === "open";
      var them = friend && friend.s && friend.s.w;
      s.innerHTML = '<div class="vs-card"><div class="hd">' + esc(room.other.toUpperCase()) + '<button type="button" class="x">✕</button></div>' +
        '<div class="sub">' + (room.status === "invited" ? "Waiting for " + esc(room.other) + " to join…" : "Sitting together" + (g ? " at <b>" + esc(g) + "</b>" : "") + " · " + (room.money === "free" ? "free play" : "real wallets")) + "</div>" +
        (chal ? '<div class="sub"><b>' + esc(chalLine()) + "</b></div>" :
         can ? '<div class="lbl">CHALLENGE · a share of the smaller wallet, each</div>' + opt("pct", [10, 25, 50, 100], function (v) { return v + "%"; }) +
               '<div class="lbl">FIRST TO</div>' + opt("x", [2, 3, 5], function (v) { return v + "x"; }) +
               '<div class="lbl">OR THE BIGGER STACK AFTER</div>' + opt("n", [20, 30, 50], function (v) { return v + " hands"; }) +
               '<button type="button" class="go">SEND CHALLENGE</button>'
             : '<div class="sub dim">' + (room.money === "free" ? "Challenges are for real wallets." : TT.on ? "Challenges use campaign wallets, not the tournament." : "") + "</div>") +
        '<button type="button" class="leave">' + (chal ? "LEAVE PARTY (FORFEITS THE CHALLENGE)" : "LEAVE PARTY") + "</button></div>";
      s.querySelector(".x").onclick = closeSheet;
      [].forEach.call(s.querySelectorAll("[data-k]"), function (b) { b.onclick = function () { CH[b.getAttribute("data-k")] = +b.getAttribute("data-v"); sheet(); }; });
      var go = s.querySelector(".go"); if (go) go.onclick = propose;
      var lv = s.querySelector(".leave");
      lv.onclick = function () { if (lv.classList.contains("arm")) { closeSheet(); leave(); } else { lv.classList.add("arm"); lv.textContent = "TAP AGAIN TO LEAVE THE PARTY"; } };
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
      SCREENS.forEach(function (scr) {
        var s = document.getElementById("screen-" + scr);
        if (s) s.classList.toggle("vs-on", open() && TABLES[table] === scr && room.game === table);
      });
    }
    /* ---- two seats, side by side: my spots in the left half, theirs (a copy of the same spots) in the right ----
       Each table's spots, with the bet's name beside every spot that has chips on it. */
    var SPOTS = {
      holdem: function () {
        var hu = table === "pk-headsup";
        return [["uth-badbeat", "bb", hu ? "POCKET BONUS" : "BAD BEAT", "l"], ["uth-trips", "trips", hu ? "TRIPS PLUS" : "TRIPS", "r"],
                ["uth-ante", "ante", "ANTE", "l"], ["uth-blind", "blind", hu ? "ODDS" : "BLIND", "r"], ["uth-play", "play", "PLAY", "r"]];
      },
      djwild: function () {
        return [["dj-badbeat", "bb", "BAD BEAT", "l"], ["dj-trips", "trips", "TRIPS", "r"],
                ["dj-ante", "ante", "ANTE", "l"], ["dj-blind", "blind", "BLIND", "r"], ["dj-play", "play", "PLAY", "r"]];
      },
      miniuth: function () {
        return [["mu-flushplus", "fp", "FLUSH PLUS", "l"], ["mu-bonus", "bonus", "3 CARD", "r"],
                ["mu-ante", "ante", "ANTE", "l"], ["mu-blind", "blind", "BLIND", "r"], ["mu-play", "play", "PLAY", "r"]];
      },
      iluvsuits: function () {
        return [["is-raise", "raise", "RAISE", "r"], ["is-flushrush", "fr", "FLUSH RUSH", "l"], ["is-superrush", "sr", "SUPER RUSH", "r"],
                ["is-ante", "ante", "ANTE", "r"]];
      },
      shootout: function () {
        return [["so-badbeat", "bb", "BAD BEAT", "b"], ["so-poker", "poker", "BET", "b"], ["so-bonus", "bonus", "BONUS", "b"]];
      },
      mstud: function () {
        return [["ms-spot-s3", "s3", ""], ["ms-spot-s4", "s4", ""], ["ms-spot-s5", "s5", ""], ["ms-spot-bonus", "bonus", ""], ["ms-spot-ante", "ante", ""]];
      },
      threecard: function () {
        return [["tc-spot-six", "six", ""], ["tc-spot-pp", "pp", ""], ["tc-spot-ante", "ante", ""], ["tc-spot-play", "play", ""]];
      },
      crazy4: function () {
        return [["c4-spot-qu", "qu", ""], ["c4-spot-sb", "sb", ""], ["c4-spot-ante", "ante", ""], ["c4-spot-play", "play", ""]];
      },
      breakout: function () {
        // its spots carry their own names, so no labels
        return [["bo-spot-player", "player", ""], ["bo-spot-dealer", "dealer", ""], ["bo-spot-breakout", "breakout", ""], ["bo-spot-tie", "tie", ""], ["bo-spot-pair", "pair", ""]];
      },
      doubledown: function () {
        return [["dd-pushspot", "l", "PUSH 22", "b", 32], ["dd-betspot", "m", "BET", "b"], ["dd-pairspot", "r", "PAIR SQUARE", "b", 32]];
      },
      blackjack: function () {
        return [["bj-boyspot", "l", "4 THE BOYS", "b"], ["bj-luxspot", "l", "TRILUX", "b"], ["bj-betspot", "m", "BET", "r"],
                ["bj-push22spot", "r", "PUSH 22", "b"], ["bj-busterspot", "r", "PAIR SQUARE", "b"], ["bj-fortunespot", "f", "FORTUNE", "l"]];
      }
    };
    function spotsBox(scr) {
      var BOX = { blackjack: ".bj-spots, .bj-sidespots", doubledown: "#dd-spots", breakout: ".bo-spots", threecard: ".tc-spots", crazy4: ".c4-spots", mstud: ".ms-spots", holdem: "#uth-spots", djwild: "#dj-spots", miniuth: "#mu-spots", iluvsuits: "#is-spots", shootout: "#so-spots" };
      return document.querySelector("#screen-" + scr + " " + BOX[scr].split(", ").join(", #screen-" + scr + " "));
    }
    function hasChips(el) { var p = el && el.querySelector(".placed"); return !!(p && p.innerHTML && p.style.display !== "none"); }
    /** The bet's name beside each spot that has chips on it. */
    function labels(root, prefix, map) {
      map.forEach(function (m) {
        var el = root.querySelector("#" + prefix + m[0]); if (!el || !m[2]) return;
        var lab = el.querySelector(":scope > .vs-lab");
        if (hasChips(el)) { if (!lab) { lab = document.createElement("span"); lab.className = "vs-lab " + m[3]; lab.textContent = m[2]; el.appendChild(lab); } }
        else if (lab) lab.remove();
      });
    }
    var labelling = false;
    function myLabels() {
      if (labelling) return;
      var scr = screenNow(), box = live(scr) ? spotsBox(scr) : null;
      if (!box) return;
      labelling = true; try { labels(box, "", SPOTS[scr]()); } finally { labelling = false; }
    }
    function live(scr) { return open() && TABLES[table] === scr && room.game === table && screenNow() === scr; }
    // the table redraws its spots all the time: put the names back the moment it does
    var mo = window.MutationObserver ? new MutationObserver(function () { myLabels(); }) : null;
    SCREENS.forEach(function (scr) { var e = document.getElementById("screen-" + scr); if (e && mo) mo.observe(e, { childList: true, subtree: true }); });
    var seatEl = el("div"); seatEl.id = "vs-seat";
    function mini(code, up) {
      if (!up) return '<span class="vs-c back"></span>';
      var r = code.slice(0, -1), s = code.slice(-1), red = s === "h" || s === "d" || s === "♥" || s === "♦";
      var sym = { s: "♠", h: "♥", d: "♦", c: "♣" }[s] || s;
      return '<span class="vs-c' + (red ? " red" : "") + '">' + r + "<i>" + sym + "</i></span>";
    }
    /** A long hand (six cards and up) reads best sorted by suit, high to low inside each suit. */
    var RK = "23456789TJQKA";
    function bySuit(h) {
      if (h.length < 6) return h;
      return h.slice().sort(function (x, y) {
        var sx = x.slice(-1), sy = y.slice(-1);
        if (sx !== sy) return sx < sy ? -1 : 1;
        return RK.indexOf(y.slice(0, -1).replace("10", "T")) - RK.indexOf(x.slice(0, -1).replace("10", "T"));
      });
    }
    /** A real card, as the table draws them (poker: a little smaller than mine). */
    function real(code, up) {
      var r = code.slice(0, -1), su = code.slice(-1);
      var e = cardEl({ rank: r, suit: su, red: su === "♥" || su === "♦", joker: su === "★" }, up);
      // the suit under the rank in the corner too, so it still shows when their cards overlap
      var tl = e.querySelector(".tl"); if (tl && su !== "★") tl.innerHTML = r + '<span class="vs-s">' + su + "</span>";
      return e.outerHTML;
    }
    /** Blackjack: their hand beside mine, drawn the way mine is: their name where mine says YOUR HAND. */
    var handEl = el("div"); handEl.id = "vs-hand"; handEl.className = "bj-hands";
    function handDraw(screen, f) {
      if (screen.id === "screen-doubledown") return ddHandDraw(screen, f);
      if (screen.id === "screen-breakout") return boHandDraw(screen, f);
      var mine = screen.querySelector("#bj-hands");
      if (!mine) { handEl.remove(); return; }
      var par = mine.parentNode; // inside the table, so it takes the table's colours
      handEl.className = "bj-hands";
      if (handEl.parentNode !== par) par.appendChild(handEl);
      if (getComputedStyle(par).position === "static") par.style.position = "relative";
      var hs = f && f.c && f.c.length && f.c[0].length ? f.c : null, net = f && f.n != null ? f.n : null;
      var badge = net == null ? "" : '<span class="vs-net ' + (net > 0 ? "w" : net < 0 ? "l" : "p") + '">' +
        (net > 0 ? "+$" + fmt(net) : net < 0 ? "−$" + fmt(-net) : "push") + "</span>";
      var status = !friend || friend.table !== table ? "not at this table yet" : !hs && !(f && f.b) ? "betting…" : "";
      var slot = (mine.querySelector(".slot") || {}).className || "slot";
      var html;
      if (!hs || hs.length === 1) {
        html = '<div class="bj-hand"><div class="bj-hdr-wrap">' + (face(room.other) ? '<span class="bj-who">' + who(room.other, "vsh") + wal("bj") + "</span>" : '<span class="bj-who">' + esc(room.other) + wal("bj") + "</span>") + '<span class="bj-rule"></span>' +
          '<span class="bj-badge" style="display:flex">' + badge + "</span></div>" +
          '<div class="bj-cardbox"><div class="cards"' + (hs ? "" : ' style="margin-top:8px"') + ">" +
          (hs ? hs[0].map(function (c) { return real(c, true); }).join("") : '<div class="' + slot + '"></div>') + "</div></div>" +
          (status ? '<div class="vs-hs">' + status + "</div>" : "") + "</div>";
      } else {
        // split: their name over the lot, a small title on each hand like mine
        html = '<div class="vs-split-hd"><span class="bj-who">' + (face(room.other) ? who(room.other, "vsh") : esc(room.other)) + wal("bj") + "</span>" + badge + "</div>" +
          hs.map(function (h, i) {
            return '<div class="bj-hand"><div class="bj-hand-title"><span class="nm outline-1">HAND ' + (i + 1) + "</span></div>" +
              '<div class="bj-cardbox"><div class="cards">' + h.map(function (c) { return real(c, true); }).join("") + "</div></div></div>";
          }).join("");
      }
      handEl.innerHTML = html;
      var pr = par.getBoundingClientRect(), mr = mine.getBoundingClientRect();
      handEl.style.left = (mr.right - pr.left) + "px";
      handEl.style.top = (mr.top - pr.top) + "px";
      handEl.style.width = mr.width + "px";
      // if theirs runs taller (splits), my side makes room so nothing below gets covered
      mine.style.minHeight = "";
      var need = handEl.offsetHeight;
      if (need > mine.offsetHeight) mine.style.minHeight = need + "px";
    }
    /** Double Down: one hand, drawn the way the table draws mine, under their name. */
    function ddHandDraw(screen, f) {
      var mine = screen.querySelector("#dd-player"), side = mine && mine.previousElementSibling;
      if (!mine || !side) { handEl.remove(); return; }
      var par = mine.parentNode;
      if (handEl.parentNode !== par) par.appendChild(handEl);
      handEl.className = "vs-ddhand";
      var hs = f && f.c && f.c.length && f.c[0].length ? f.c[0] : null, net = f && f.n != null ? f.n : null;
      var badge = net == null ? "" : '<span class="vs-net ' + (net > 0 ? "w" : net < 0 ? "l" : "p") + '">' +
        (net > 0 ? "+$" + fmt(net) : net < 0 ? "−$" + fmt(-net) : "push") + "</span>";
      var status = !friend || friend.table !== table ? "not at this table yet" : !hs && !(f && f.b) ? "betting…" : "";
      handEl.innerHTML = '<div class="dd-side"><span class="who">' + (face(room.other) ? who(room.other, "vsh") : esc(room.other)) + wal("bj") + '</span><span class="rule"></span>' +
        '<span class="vs-ddbadge">' + badge + "</span></div>" +
        '<div class="dd-mark"><div class="dd-hand">' + (hs ? '<div class="cards">' + hs.map(function (c) { return real(c, true); }).join("") + "</div>"
          : '<div class="dd-slot"></div>') + "</div></div>" + (status ? '<div class="vs-hs">' + status + "</div>" : "");
      var pr = par.getBoundingClientRect(), sr2 = side.getBoundingClientRect();
      handEl.style.left = (sr2.right - pr.left) + "px";
      handEl.style.top = (sr2.top - pr.top) + "px";
      handEl.style.width = sr2.width + "px";
    }
    /** Breakout: their hands under their photo (or name), drawn the way the table draws mine. */
    function boHandDraw(screen, f) {
      var mine = screen.querySelector("#bo-player"), side = mine && mine.previousElementSibling;
      if (!mine || !side) { handEl.remove(); return; }
      var par = mine.parentNode;
      if (handEl.parentNode !== par) par.appendChild(handEl);
      if (getComputedStyle(par).position === "static") par.style.position = "relative";
      handEl.className = "vs-bohand";
      var hs = f && f.c && f.c.length && f.c[0].length ? f.c : null, net = f && f.n != null ? f.n : null;
      var badge = net == null ? "" : '<span class="vs-net ' + (net > 0 ? "w" : net < 0 ? "l" : "p") + '">' +
        (net > 0 ? "+$" + fmt(net) : net < 0 ? "−$" + fmt(-net) : "push") + "</span>";
      var status = !friend || friend.table !== table ? "not at this table yet" : !hs && !(f && f.b) ? "betting…" : "";
      handEl.innerHTML = '<div class="bo-who"><span class="nm">' + (face(room.other) ? who(room.other, "vsh") : esc(room.other)) + wal("bj") + '</span><span class="rule"></span>' + badge + "</div>" +
        '<div class="bo-row you' + (hs && hs.length > 2 ? " many" : "") + '">' + (hs ? hs.map(function (h) {
          return '<div class="bo-hand"><div class="cards">' + h.map(function (c) { return real(c, true); }).join("") + "</div></div>";
        }).join("") : '<div class="bo-hand"><div class="cards"><div class="slot"></div></div></div>') + "</div>" +
        (status ? '<div class="vs-hs">' + status + "</div>" : "");
      var pr = par.getBoundingClientRect(), sr2 = side.getBoundingClientRect();
      handEl.style.left = (sr2.right - pr.left) + "px";
      handEl.style.top = (sr2.top - pr.top) + "px";
      handEl.style.width = sr2.width + "px";
    }
    /** Their half of the table: name and cards on top, then their bets on a copy of my spots. */
    function seatDraw() {
      var scr = screenNow();
      if (!live(scr)) {
        if (seatEl.parentNode) seatEl.remove();
        if (handEl.parentNode) { handEl.remove(); var mh = document.getElementById("bj-hands"); if (mh) mh.style.minHeight = ""; }
        return;
      }
      var screen = document.getElementById("screen-" + scr), box = spotsBox(scr);
      if (!screen || !box) return;
      if (seatEl.parentNode !== screen) screen.appendChild(seatEl);
      if (getComputedStyle(screen).position === "static") screen.style.position = "relative";
      var f = friend && friend.table === table ? friend.s : null, poker = !CARDTABLE[scr], map = SPOTS[scr]();
      if (!poker) { handDraw(screen, f); }
      var head = '<div class="vs-hd">' + who(room.other) + wal();
      if (!friend || friend.table !== table) head += '<span class="vs-st">not at this table yet</span>';
      else {
        if (f && f.c && f.c.length && f.c[0].length)
          head += f.c.map(function (h) { return '<span class="vs-cards' + (poker ? " big" : "") + '">' + bySuit(h).map(function (c) { return poker ? real(c, f.v) : mini(c, true); }).join("") + "</span>"; }).join("");
        if (f && f.n != null) head += '<span class="vs-st"><span class="' + (f.n > 0 ? "w" : f.n < 0 ? "l" : "p") + '">' +
          (f.n > 0 ? "+$" + fmt(f.n) : f.n < 0 ? "−$" + fmt(-f.n) : "push") + "</span></span>";
        else if (!f || !f.b) head += '<span class="vs-st">betting…</span>';
      }
      head += "</div>";
      if (!poker) head = '<div class="vs-hd"></div>';
      // their spots: a copy of mine, with their chips on it
      var copy = box.cloneNode(true);
      [].forEach.call(copy.querySelectorAll("[id]"), function (e) { e.id = "vsf-" + e.id; });
      copy.removeAttribute("id"); copy.classList.add("vs-copy");
      [].forEach.call(copy.querySelectorAll(".vs-lab, .mu-sidepill, .dj-pill, .dd-pill"), function (e) { e.remove(); });
      [].forEach.call(copy.querySelectorAll(".dim, .armed, .off"), function (e) { e.classList.remove("dim", "armed", "off"); });
      var a = (f && f.a) || {}, on = null, off = null;
      // the ring colours: lit with chips on it, faint without (taken from my own spots)
      map.forEach(function (m) { var mine = box.querySelector("#" + m[0] + " .ring, #" + m[0] + " .dia"); if (mine) { if (hasChips(box.querySelector("#" + m[0]))) on = on || mine.style.borderColor; else off = off || mine.style.borderColor; } });
      map.forEach(function (m) {
        var e = copy.querySelector("#vsf-" + m[0]); if (!e) return;
        var v = +a[m[1]] || 0, pl = e.querySelector(".placed"), cap = e.querySelector(".cap"), shape = e.querySelector(".ring, .dia");
        if (poker && !RINGS[scr]) {
          if (v > 0) {
            if (cap) cap.remove();
            if (!pl) { pl = document.createElement("div"); pl.className = "placed"; e.appendChild(pl); }
            pl.style.display = "block"; pl.innerHTML = chipHtml(v, 38);
            if (shape && on) shape.style.borderColor = on;
          } else {
            if (pl) pl.remove();
            if (!cap) { cap = document.createElement("span"); cap.className = "cap"; cap.innerHTML = m[2].replace(" ", "<br>"); e.appendChild(cap); }
            if (shape && off) shape.style.borderColor = off;
          }
        } else if (RINGS[scr]) {
          // these tables draw their own spots: a ring and the bet's name under it
          var rg = e.querySelector(".ring");
          if (rg) rg.innerHTML = v > 0 ? '<span class="placed">' + chipHtml(v, scr !== "breakout" ? 42 : m[1] === "player" || m[1] === "dealer" ? 46 : 38) + "</span>"
            : '<span class="empty">' + (m[1] === "play" ? "PLAY" : /^s[345]$/.test(m[1]) ? "1-3X" : "TAP") + "</span>";
          var sp = e.querySelector(".tc-spot.raise, .ms-spot.raise"); if (sp) sp.classList.toggle("on", v > 0);
        } else if (pl) {
          if (v > 0) { pl.innerHTML = chipHtml(v, m[4] === undefined ? (/betspot$/.test(m[0]) ? undefined : 38) : m[4]); pl.style.display = "block"; }
          else { pl.innerHTML = ""; pl.style.display = "none"; }
        }
      });
      labels(copy, "vsf-", map);
      var sr = screen.getBoundingClientRect(), br = box.getBoundingClientRect();
      seatEl.innerHTML = head;
      seatEl.appendChild(copy);
      seatEl.style.left = (br.right - sr.left) + "px";
      seatEl.style.width = br.width + "px";
      var hh = seatEl.querySelector(".vs-hd").offsetHeight;
      seatEl.style.top = (br.top - sr.top + screen.scrollTop - hh - 4) + "px";
      copy.style.width = br.width + "px"; copy.style.height = br.height + "px";
    }
    setInterval(function () {
      bar(); classes(); seatDraw(); myLabels();
      // sitting at the table together: check in every few seconds so the other seat always knows I'm here
      if (open() && TABLES[table] && screenNow() === TABLES[table] && Date.now() - sentAt > 5000) send({ t: "hi" });
    }, 1000);
    addEventListener("load", function () { setTimeout(ping, 1500); });
    document.addEventListener("visibilitychange", function () { if (!document.hidden) { ping(); if (room) poll(); } });

    return {
      /** True while vs mode is live at the table on this screen. */
      at: at,
      /** This hand is being dealt from the shared deck (draws go through mine() and house()). */
      live: function (scr) { return roundOn && !!shoe && at(scr); },
      gate: gate, mine: mine, house: house, state: state, look: look,
      /** The other seat's last hand, for the dealer to keep drawing while anyone's still in. */
      friendLive: function () { return !!(friend && friend.s && friend.s.p !== "bust"); },
      on: function () { return !!room; }
    };
  })();
