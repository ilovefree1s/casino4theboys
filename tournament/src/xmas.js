  /* ============================================================
     CHRISTMAS WEEK — the dressing (snow on the menu, lights on the tournament
     box) and the daily TREE: 25 wrapped presents, like Mines. Money adds up and
     you bank it when you like; the 3rd coal loses the day's presents; a Grinch
     banks what you've opened and then takes 10% of your wallet. The server
     deals each player's tree and keeps the score, so a reload can't reroll it.
     #xmas on the address opens a practice tree that touches no money.
     ============================================================ */
  var XmasFX = (function () {
    /* Christmas Week on the home screen: a real snowfall over the whole menu (big near flakes, small far
       ones, gusts of wind), snow building up along the bottom, and icicles plus a snow cap on the
       tournament box. Never takes a tap, and stops drawing whenever the menu isn't on screen. */
    var on = false, cv = null, g = null, raf = 0, idle = 0, fl = [], pile = null, W = 0, H = 0, R = 1, last = 0, T0 = 0, cap = null;
    var SPR = null;
    function sprite() {
      SPR = document.createElement("canvas"); SPR.width = SPR.height = 32;
      var s = SPR.getContext("2d"), rg = s.createRadialGradient(16, 16, 0, 16, 16, 16);
      rg.addColorStop(0, "rgba(255,255,255,1)"); rg.addColorStop(0.45, "rgba(255,255,255,.9)"); rg.addColorStop(1, "rgba(255,255,255,0)");
      s.fillStyle = rg; s.fillRect(0, 0, 32, 32);
    }
    function flake(top) {
      var z = Math.random();
      return { x: Math.random() * (W + 160) - 80, y: top ? -10 - Math.random() * 60 : Math.random() * H,
        r: 1.2 + z * z * 4.2 + Math.random() * 1, v: 35 + z * 110 + Math.random() * 30, a: 0.55 + z * 0.45, ph: Math.random() * 6.3, sw: 6 + Math.random() * 18, z: z };
    }
    var COL = 4, MAXP = 26;
    function size() {
      W = innerWidth; H = innerHeight; R = Math.min(2, devicePixelRatio || 1);
      cv.width = W * R; cv.height = H * R; g.setTransform(R, 0, 0, R, 0, 0);
      var n = Math.max(380, Math.min(1100, Math.round(W * H / 520)));
      fl = []; for (var i = 0; i < n; i++) fl.push(flake(false));
      pile = new Float32Array(Math.ceil(W / COL) + 1);
    }
    function showing() { var m = document.getElementById("screen-menu"); return on && !document.hidden && m && m.offsetParent !== null; }
    function frame(now) {
      raf = 0;
      if (!showing()) { idle = setTimeout(function () { idle = 0; if (on && !raf) { last = performance.now(); raf = requestAnimationFrame(frame); } }, 800); return; }
      var t = (now - T0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
      var wind = 25 + Math.sin(t * 0.5) * 35 + Math.sin(t * 1.9) * 14, nc = pile.length;
      g.clearRect(0, 0, W, H);
      for (var i = 0; i < fl.length; i++) {
        var f = fl[i];
        f.y += f.v * dt; f.x += (wind * (0.4 + f.z) + Math.sin(t * 1.2 + f.ph) * f.sw) * dt;
        var c = Math.max(0, Math.min(nc - 1, Math.round(f.x / COL)));
        if (f.y >= H - pile[c]) {
          if (f.x > 0 && f.x < W) pile[c] = Math.min(MAXP * (1 + Math.sin(c * 0.07) * 0.2 + Math.sin(c * 0.19 + 1) * 0.12), pile[c] + f.r * 1.4);
          fl[i] = flake(true); continue;
        }
        if (f.x > W + 90) f.x -= W + 180; else if (f.x < -90) f.x += W + 180;
        g.globalAlpha = f.a; g.drawImage(SPR, f.x - f.r, f.y - f.r, f.r * 2, f.r * 2);
      }
      g.globalAlpha = 1;
      for (var j = 1; j < nc - 1; j++) pile[j] = pile[j] * 0.6 + (pile[j - 1] + pile[j + 1]) * 0.2;
      pile[0] = pile[1]; pile[nc - 1] = pile[nc - 2];
      var gg = g.createLinearGradient(0, H - MAXP * 1.3, 0, H);
      gg.addColorStop(0, "rgba(244,249,255,.95)"); gg.addColorStop(1, "rgba(201,219,242,.95)");
      g.fillStyle = gg; g.beginPath(); g.moveTo(0, H);
      for (var x = 0; x < nc; x++) g.lineTo(x * COL, H - pile[x]);
      g.lineTo(W, H); g.closePath(); g.fill();
      raf = requestAnimationFrame(frame);
    }
    function theme(x) {
      x = !!x;
      if (x === on) return;
      on = x;
      document.documentElement.classList.toggle("xm", on);
      var menu = document.getElementById("screen-menu");
      if (on && !cv) {
        sprite();
        cv = document.createElement("canvas"); cv.className = "xm-snow"; cv.setAttribute("aria-hidden", "true");
        g = cv.getContext("2d");
        (menu || document.body).appendChild(cv);
        size();
        addEventListener("resize", function () { if (cv) size(); });
      }
      // the snow cap on the tournament box
      var lane = document.querySelector("#screen-menu .mm-lane.tourney");
      if (on && lane && !cap) { cap = document.createElement("span"); cap.className = "xm-cap"; cap.setAttribute("aria-hidden", "true"); lane.appendChild(cap); }
      if (cap) cap.hidden = !on;
      if (cv) cv.hidden = !on;
      if (on && !raf) { T0 = last = performance.now(); raf = requestAnimationFrame(frame); }
      if (!on) { if (raf) cancelAnimationFrame(raf); raf = 0; if (idle) clearTimeout(idle); idle = 0; }
    }
    if (/(^|[#&])xmashome\b/.test(location.hash)) addEventListener("load", function () { theme(true); });
    return { theme: theme };
  })();

  var XmasTree = (function () {
    var el = null, st = null, busy = false, demo = false, demoTree = null;
    /* A wrapped present in 3/4 view: box, overhanging lid, ribbon down the front and side, a bow on top. */
    var GIFT_COLORS = { r: ["#E02A3A", "#A9121F", "#7E0C16"], g: ["#22A055", "#167A3E", "#0E5229"], b: ["#3D7BEA", "#2556B8", "#173B80"],
                        gold: ["#F2C23A", "#C9971A", "#93690C"], w: ["#F4EFE4", "#D6CDBB", "#ADA28B"], p: ["#B04BE0", "#8130AE", "#5A1E7C"] };
    function gift(hue, ribbon) {
      var c = GIFT_COLORS[hue] || GIFT_COLORS.r, rb = ribbon || "#FFD24D", rd = ribbon === "#E02A3A" ? "#9E1220" : "#C99A1E";
      return '<svg class="xt-gift" viewBox="0 0 100 100" aria-hidden="true">' +
        '<ellipse cx="50" cy="93" rx="36" ry="5" fill="rgba(0,0,0,.35)"/>' +
        // box: front and right side
        '<path d="M14 42 L66 42 L66 90 L14 90 Z" fill="' + c[0] + '"/>' +
        '<path d="M66 42 L86 32 L86 80 L66 90 Z" fill="' + c[1] + '"/>' +
        '<path d="M14 42 L66 42 L66 47 L14 47 Z" fill="rgba(0,0,0,.22)"/>' +
        // ribbon on the box
        '<path d="M35 42 L45 42 L45 90 L35 90 Z" fill="' + rb + '"/>' +
        '<path d="M73 38.5 L79 35.5 L79 83.5 L73 86.5 Z" fill="' + rd + '"/>' +
        // lid: top, front lip, side lip
        '<path d="M10 33 L70 33 L90 23 L30 23 Z" fill="' + c[0] + '"/>' +
        '<path d="M10 33 L70 33 L70 43 L10 43 Z" fill="' + c[1] + '"/>' +
        '<path d="M70 33 L90 23 L90 33 L70 43 Z" fill="' + c[2] + '"/>' +
        '<path d="M34 33 L46 33 L46 43 L34 43 Z" fill="' + rb + '"/>' +
        '<path d="M74 31 L80 28 L80 38 L74 41 Z" fill="' + rd + '"/>' +
        // ribbon across the lid top, both ways
        '<path d="M34 33 L46 33 L66 23 L54 23 Z" fill="' + rb + '"/>' +
        '<path d="M20 28 L80 28 L76 30 L16 30 Z" fill="' + rb + '" opacity=".95"/>' +
        // bow: two loops, two tails, a knot
        '<path d="M50 27 C38 10, 24 16, 32 25 C36 29, 44 28, 50 27 Z" fill="' + rb + '" stroke="' + rd + '" stroke-width="1.4"/>' +
        '<path d="M50 27 C62 8, 78 14, 69 24 C65 28, 56 28, 50 27 Z" fill="' + rb + '" stroke="' + rd + '" stroke-width="1.4"/>' +
        '<path d="M48 28 L40 38 L45 37 L47 41 Z" fill="' + rd + '"/><path d="M52 28 L60 37 L55 36.5 L54 40 Z" fill="' + rd + '"/>' +
        '<ellipse cx="50" cy="27" rx="5" ry="3.6" fill="' + rd + '"/>' +
        // a little shine on the lid and box
        '<path d="M16 31 L30 25" stroke="rgba(255,255,255,.45)" stroke-width="2" stroke-linecap="round"/>' +
        '<path d="M18 50 L18 80" stroke="rgba(255,255,255,.22)" stroke-width="3" stroke-linecap="round"/>' +
        "</svg>";
    }

    var GRINCH_IMG = "__GRINCH_IMG__";
    /* A lump of coal: a dark, faceted rock with a little shine on its faces. */
    var COAL = '<svg class="xt-lump" viewBox="0 0 64 56" aria-hidden="true">' +
      '<defs><radialGradient id="xtc" cx="38%" cy="30%" r="75%"><stop offset="0" stop-color="#4a4a50"/><stop offset=".45" stop-color="#1c1c20"/><stop offset="1" stop-color="#050506"/></radialGradient></defs>' +
      '<path d="M9 30 L14 15 L27 7 L41 9 L53 17 L58 31 L52 45 L37 51 L20 49 L10 41 Z" fill="url(#xtc)" stroke="#000" stroke-width="1.2" stroke-linejoin="round"/>' +
      '<path d="M14 15 L27 7 L30 20 L19 26 Z" fill="#3a3a40" opacity=".9"/>' +
      '<path d="M27 7 L41 9 L44 21 L30 20 Z" fill="#2c2c32"/>' +
      '<path d="M41 9 L53 17 L50 27 L44 21 Z" fill="#232328"/>' +
      '<path d="M19 26 L30 20 L44 21 L50 27 L45 37 L31 39 L21 36 Z" fill="#17171b"/>' +
      '<path d="M9 30 L19 26 L21 36 L10 41 Z" fill="#202025"/>' +
      '<path d="M21 36 L31 39 L37 51 L20 49 L10 41 Z" fill="#0d0d10"/>' +
      '<path d="M31 39 L45 37 L52 45 L37 51 Z" fill="#111114"/>' +
      '<path d="M50 27 L58 31 L52 45 L45 37 Z" fill="#0b0b0d"/>' +
      '<path d="M17 18 L26 12 L28 17" fill="none" stroke="#9a9aa6" stroke-width="1.6" stroke-linecap="round" opacity=".75"/>' +
      '<path d="M31 12 L39 13" fill="none" stroke="#7d7d88" stroke-width="1.3" stroke-linecap="round" opacity=".6"/>' +
      '<circle cx="24" cy="30" r="1.1" fill="#8c8c98" opacity=".7"/><circle cx="38" cy="27" r=".9" fill="#8c8c98" opacity=".55"/><circle cx="46" cy="33" r=".8" fill="#777" opacity=".5"/>' +
      "</svg>";

    function money(x) { return "$" + fmt(Math.max(0, Math.round(x || 0))); }
    function build() {
      if (el) return;
      el = document.createElement("div");
      el.id = "xt"; el.className = "xt";
      el.innerHTML =
        '<div class="xt-card">' +
          '<div class="xt-top"><div class="xt-ttl">🎄 YOUR TREE <span id="xt-day"></span></div><button type="button" class="xt-x" id="xt-x" aria-label="Close">✕</button></div>' +
          '<div class="xt-how"><b>HOW IT PLAYS</b>' +
            '<span>🎁 Tap a present to open it. Money adds up.</span>' +
            '<span>💰 Bank it whenever you want. Banked money goes in your wallet.</span>' +
            '<span><span class="xt-mini">' + COAL + '</span> Coal: the 3rd one loses everything you opened today.</span>' +
            '<span><img class="xt-mini" src="' + GRINCH_IMG + '" alt=""> The Grinch: you lose what you opened today, and he steals 10% of your wallet.</span>' +
            '<span>🌙 One tree a day. A new one comes at midnight.</span></div>' +
          '<div class="xt-stat"><div><i>OPENED TODAY</i><b id="xt-pend">$0</b></div><div class="xt-odds" id="xt-odds"></div><div class="xt-coal" id="xt-coal"></div></div>' +
          '<div class="xt-grid" id="xt-grid"></div>' +
          '<div class="xt-msg" id="xt-msg"></div>' +
          '<button type="button" class="xt-bank" id="xt-bank">BANK IT</button>' +
        "</div>";
      document.body.appendChild(el);
      el.querySelector("#xt-x").addEventListener("click", close);
      el.querySelector("#xt-bank").addEventListener("click", function () { act("bank"); });
      el.querySelector("#xt-grid").addEventListener("click", function (ev) {
        var b = ev.target.closest(".xt-p");
        if (b && !b.disabled) act("open", +b.getAttribute("data-i"));
      });
    }
    var after = null;
    function close() { if (el) el.classList.remove("on"); if (typeof TT !== "undefined" && TT.treeClosed) TT.treeClosed(); var f = after; after = null; if (f) f(); }
    function cellHtml(c, i, live) {
      var hues = ["r", "g", "b", "gold", "w", "p"], hue = hues[(i * 7 + Math.floor(i / 5) * 3) % 6];
      var rib = hue === "gold" || hue === "w" ? "#E02A3A" : hue === "r" ? "#F4EFE4" : "#FFD24D";
      if (!c || !c.k) return '<button type="button" class="xt-p wrap" data-i="' + i + '"' + (live ? "" : " disabled") + ">" + gift(hue, rib) + "</button>";
      var cls = "xt-p shown " + (c.k === "m" ? "cash" : c.k === "c" ? "coal" : "grinch") + (c.o ? " got" : " miss");
      var face = c.k === "m" ? "$" + (c.a >= 1000 ? (c.a / 1000) + "K" : c.a) : c.k === "c" ? COAL : '<img class="xt-gr" src="' + GRINCH_IMG + '" alt="Grinch">';
      return '<button type="button" class="' + cls + '" data-i="' + i + '" disabled>' + face + "</button>";
    }
    function paint() {
      if (!st) return;
      var live = st.result === "open" && !busy;
      el.querySelector("#xt-day").textContent = demo ? "· PRACTICE" : "";
      el.querySelector("#xt-pend").textContent = money(st.result === "grinched" ? 0 : st.pending);
      var coal = ""; for (var i = 0; i < 3; i++) coal += '<span class="' + (i < st.coal ? "on" : "") + '">' + COAL + "</span>";
      el.querySelector("#xt-coal").innerHTML = coal;
      // the chance the next present is a Grinch: the 2 Grinches among the presents still wrapped
      var shut = st.cells.filter(function (c) { return !c.k; }).length, odds = el.querySelector("#xt-odds");
      if (st.result === "open" && shut > 0) odds.innerHTML = '<img class="xt-mini" src="' + GRINCH_IMG + '" alt=""><b>' + Math.round(200 / shut) + "%</b><i>NEXT TAP</i>";
      else odds.innerHTML = "";
      el.querySelector("#xt-grid").innerHTML = st.cells.map(function (c, i) { return cellHtml(c, i, live); }).join("");
      var bank = el.querySelector("#xt-bank"), msg = el.querySelector("#xt-msg");
      bank.hidden = st.result !== "open";
      bank.disabled = busy || !(st.pending > 0);
      bank.textContent = st.pending > 0 ? "BANK " + money(st.pending) : "BANK IT";
      msg.className = "xt-msg";
      if (st.result === "banked") { msg.textContent = "Banked " + money(st.banked) + ". Come back tomorrow for a new tree."; msg.classList.add("win"); }
      else if (st.result === "coaled") { msg.textContent = "Third coal. Today's presents are gone. New tree tomorrow."; msg.classList.add("lose"); }
      else if (st.result === "grinched") { msg.innerHTML = '<img class="xt-grbig" src="' + GRINCH_IMG + '" alt="">' + "GRINCH! He stole " + money(st.stolen) + " from your wallet" + (st.lost ? ", and the " + money(st.lost) + " you'd opened is gone." : "."); msg.classList.add("lose"); }
      else msg.textContent = st.coal ? (3 - st.coal) + " more coal and today's presents are gone." : "";
    }
    // ---- the practice tree (#xmas): the same rules, played out on this phone, no money ----
    function demoDeal() {
      var kinds = [], pool = [250, 250, 250, 500, 500, 500, 500, 750, 750, 1000, 1000, 1000, 1500, 1500, 2000, 2500];
      for (var i = 0; i < 17; i++) kinds.push("m"); for (i = 0; i < 6; i++) kinds.push("c"); kinds.push("g", "g");
      for (i = kinds.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), x = kinds[i]; kinds[i] = kinds[j]; kinds[j] = x; }
      demoTree = { kinds: kinds, amts: kinds.map(function () { return pool[Math.floor(Math.random() * pool.length)]; }), opened: [], coal: 0, pending: 0, result: "open", banked: 0, stolen: 0, cash: 10000 };
    }
    function demoView() {
      var t = demoTree;
      return { ok: true, coal: t.coal, pending: t.pending, result: t.result, banked: t.banked, stolen: t.stolen, lost: t.lost || 0, cash: t.cash, delta: 0,
        cells: t.kinds.map(function (k, i) { var o = t.opened.indexOf(i) >= 0; return t.result !== "open" || o ? { i: i, k: k, a: t.amts[i], o: o } : { i: i }; }) };
    }
    function demoAct(what, i) {
      var t = demoTree;
      if (what === "open" && t.result === "open" && t.opened.indexOf(i) < 0) {
        t.opened.push(i);
        var k = t.kinds[i];
        if (k === "m") t.pending += t.amts[i];
        else if (k === "c") { t.coal++; if (t.coal >= 3) { t.result = "coaled"; t.pending = 0; } }
        else { t.lost = t.pending; t.pending = 0; t.stolen = Math.floor(t.cash * 0.1); t.cash -= t.stolen; t.result = "grinched"; }
      } else if (what === "bank" && t.result === "open" && t.pending > 0) { t.banked = t.pending; t.cash += t.pending; t.pending = 0; t.result = "banked"; }
      return demoView();
    }
    function act(what, i) {
      if (busy) return;
      if (demo) { st = demoAct(what, i); paint(); return; }
      busy = true; paint();
      TT.tree(what, i).then(function (j) {
        busy = false;
        if (j && j.ok) { st = j; paint(); }
        else { el.querySelector("#xt-msg").textContent = j && j.error === "out" ? "You're out for the week, so no presents." : "Couldn't reach the server. Try again."; paint(); }
      }, function () { busy = false; el.querySelector("#xt-msg").textContent = "Couldn't reach the server. Try again."; paint(); });
    }
    function open(practice, then) {
      build();
      after = then || null;
      demo = !!practice;
      el.classList.add("on");
      if (demo) { demoDeal(); st = demoView(); paint(); return; }
      st = null;
      el.querySelector("#xt-grid").innerHTML = '<div class="xt-load">Unwrapping your tree…</div>';
      el.querySelector("#xt-msg").textContent = "";
      el.querySelector("#xt-bank").hidden = true;
      busy = true;
      TT.tree("look").then(function (j) {
        busy = false;
        if (j && j.ok) { st = j; paint(); }
        else el.querySelector("#xt-grid").innerHTML = '<div class="xt-load">' + (j && j.error === "out" ? "You're out for the week, so no presents." : j && j.error === "not_xmas" ? "The tree opens in Christmas Week." : "Couldn't reach the server. Try again.") + "</div>";
      }, function () { busy = false; el.querySelector("#xt-grid").innerHTML = '<div class="xt-load">Couldn\'t reach the server. Try again.</div>'; });
    }
    if (/(^|[#&])xmas\b/.test(location.hash)) addEventListener("load", function () { XmasFX.theme(true); open(true); });
    return { open: open, close: close, grinch: GRINCH_IMG, coal: COAL };
  })();
