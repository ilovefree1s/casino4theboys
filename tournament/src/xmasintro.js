  /* ---------- CHRISTMAS WEEK: the opening ----------
     Like Graffiti Week's: the piece, then the rules a card at a time.
     The piece: a blizzard fills the screen while sleigh bells ring in, the 4 The Boys logo frosts over,
     CHRISTMAS WEEK drops in a letter at a time (each one kicks up a puff of snow); then the snow piles up
     from the bottom, burying everything, until the whole screen is white.
     The rules: on the snow, a card at a time (NEXT, or swipe), about the tree of presents every day.
     SKIP during the piece goes straight to the rules; SKIP on the rules lets you in.
     Bells: real recordings, VCSL sleigh bells (CC0). #xmasintro on the address plays it any time. */
  var XmasIntro = (function () {
    var BELLS = new Audio("data:audio/mpeg;base64,/*BELLS*/");
    var BURY = 4.7, BURIED = 8.6;       // seconds: the pile starts rising, the screen is white
    function cards(cash) {
      var T = typeof XmasTree !== "undefined" ? XmasTree : null;
      var gifts = T ? ["r", "g", "gold", "b", "p"].map(function (h, i) { return '<span class="xi-g" style="--d:' + (i * 0.08) + 's">' + T.gift(h, i % 2 ? "#FFD24D" : "#E02A3A") + "</span>"; }).join("") : "🎁🎁🎁";
      var coal = T ? [0, 1, 2].map(function (i) { return '<span class="xi-c" style="--d:' + (i * 0.25) + 's">' + T.coal + "</span>"; }).join("") : "⚫⚫⚫";
      var grinch = T ? '<img class="xi-gr" src="' + T.grinch + '" alt="">' : "";
      return [
        { head: "ONE WALLET", art: '<div class="xi-cash">$' + fmt(cash) + "</div>",
          body: "<b>Every game plays from the same $" + fmt(cash) + ".</b> It has to last all week. No markers, no rebuys." },
        { head: "A TREE EVERY DAY", art: '<div class="xi-gifts">' + gifts + "</div>",
          body: "<b>Every day you get a tree of 25 presents.</b> Tap them open one at a time. The money adds up, and you <b>BANK</b> it whenever you like." },
        { head: "WATCH FOR COAL", art: '<div class="xi-coal">' + coal + "</div>",
          body: "<b>The 3rd lump of coal</b> loses everything you opened that day. Bank before your luck runs out." },
        { head: "THE GRINCH", art: grinch,
          body: "<b>Find him and everything you opened that day is gone,</b> he steals 10% of your wallet, and the tree's done." },
        { head: "EVERY MIDNIGHT", art: '<div class="xi-clock">12:00</div>',
          body: "<b>A new tree every midnight.</b> Miss a day and that tree's gone. Broke isn't out: open your tree to win money back. <b>Most money at midnight Saturday wins.</b>" }
      ];
    }
    function play(done) {
      if (document.getElementById("xm-intro")) return;
      var ov = document.createElement("div"); ov.id = "xm-intro";
      var W = innerWidth, H = innerHeight, R = Math.min(2, devicePixelRatio || 1);
      var t1 = "CHRISTMAS", t2 = "WEEK", k = 0;
      function letters(w) { return w.split("").map(function (ch) { return '<span style="--i:' + (k++) + '">' + ch + "</span>"; }).join(""); }
      var cash = (window.TT && TT.startCash && TT.startCash()) || 10000;
      ov.innerHTML = '<canvas class="art"></canvas>' +
        '<div class="t"><div class="a">' + letters(t1) + '</div><div class="b">' + letters(t2) + "</div></div>" +
        '<canvas class="snow"></canvas>' +
        '<div class="xi-rules"><div class="xi-card"></div><div class="xi-foot"><div class="xi-dots"></div><button type="button" class="xi-next">NEXT</button></div></div>' +
        '<button type="button" class="skip">SKIP ›</button>';
      document.body.appendChild(ov);
      var closed = false, cv = ov.querySelectorAll("canvas");
      [].forEach.call(cv, function (c) { c.width = W * R; c.height = H * R; c.getContext("2d").setTransform(R, 0, 0, R, 0, 0); });
      var art = cv[0].getContext("2d"), sn = cv[1].getContext("2d");
      requestAnimationFrame(function () { ov.classList.add("on"); });

      // the bells
      var bell = null;
      try {
        if (typeof SOUND === "undefined" || SOUND.sfx > 0) {
          bell = BELLS.cloneNode(); bell.volume = Math.min(1, typeof SOUND === "undefined" ? 0.9 : SOUND.sfx * 0.95);
          var pr = bell.play(); if (pr && pr.catch) pr.catch(function () {});
        }
      } catch (e) {}

      // the logo, frosted: the menu's art with its light turned to ice
      var logo = null, im = new Image();
      im.onload = function () {
        var c = document.createElement("canvas"); c.width = W * R; c.height = H * R;
        var g = c.getContext("2d"), sc = Math.max(W / im.width, H / im.height), iw = im.width * sc, ih = im.height * sc;
        g.drawImage(im, (W - iw) / 2 * R, ((H - ih) / 2 + H * 0.02) * R, iw * R, ih * R);
        try {
          var d = g.getImageData(0, 0, c.width, c.height), p = d.data;
          for (var i = 0; i < p.length; i += 4) {
            var l = Math.max(p[i], p[i + 1], p[i + 2]) / 255, a = Math.min(1, l * 1.5);
            p[i] = 170 + l * 85; p[i + 1] = 205 + l * 50; p[i + 2] = 255; p[i + 3] = a * a * 235;
          }
          g.putImageData(d, 0, 0);
        } catch (e) {}
        logo = c;
      };
      var mm = document.querySelector("#screen-menu .mm-art");
      if (mm && mm.src) im.src = mm.src;

      // a soft round flake, drawn once and stamped everywhere
      var SPR = document.createElement("canvas"); SPR.width = SPR.height = 32;
      var sg = SPR.getContext("2d"), rg = sg.createRadialGradient(16, 16, 0, 16, 16, 16);
      rg.addColorStop(0, "rgba(255,255,255,1)"); rg.addColorStop(0.45, "rgba(255,255,255,.9)"); rg.addColorStop(1, "rgba(255,255,255,0)");
      sg.fillStyle = rg; sg.fillRect(0, 0, 32, 32);
      // the same flake with a cold blue edge, so it still shows against the snow once the screen is white
      var SPB = document.createElement("canvas"); SPB.width = SPB.height = 32;
      sg = SPB.getContext("2d"); rg = sg.createRadialGradient(16, 16, 0, 16, 16, 16);
      rg.addColorStop(0, "rgba(198,214,238,.9)"); rg.addColorStop(0.5, "rgba(190,208,236,.6)"); rg.addColorStop(1, "rgba(190,208,236,0)");
      sg.fillStyle = rg; sg.fillRect(0, 0, 32, 32);

      // the blizzard: far flakes small and slow, near ones big and fast, all pushed by gusts of wind
      var N = Math.max(900, Math.min(2200, Math.round(W * H / 260))), fl = [];
      function flake(top) {
        var z = Math.random(), z3 = z * z * z;
        return { x: Math.random() * (W + 200) - 100, y: top ? -10 - Math.random() * H * 0.3 : Math.random() * H,
          r: 1.2 + z * z * 5 + z3 * 6 + Math.random() * 1.4, v: 40 + z * 150 + Math.random() * 40, a: 0.5 + z * 0.5,
          ph: Math.random() * 6.3, sw: 8 + Math.random() * 22, z: z };
      }
      for (var i = 0; i < N; i++) fl.push(flake(false));
      // the snow piling up along the bottom: a height per 4px column, smoothed so it reads as drifts.
      // Then it keeps rising, lumpy and uneven, until it buries the whole screen.
      var COL = 4, nc = Math.ceil(W / COL) + 1, pile = new Float32Array(nc), MAXP = Math.max(44, H * 0.1);
      var ph1 = Math.random() * 6, ph2 = Math.random() * 6;
      var puffs = [];
      function puff(x, y, n) {
        for (var i = 0; i < n; i++) {
          var a = Math.random() * 6.28, s = 40 + Math.random() * 140;
          puffs.push({ x: x, y: y, vx: Math.cos(a) * s, vy: Math.sin(a) * s * 0.6 - 60, r: 1 + Math.random() * 3, life: 0.7 + Math.random() * 0.6, t: 0 });
        }
      }
      var T0 = performance.now(), last = T0, raf = 0, white = false, ruled = false;
      function frame(now) {
        if (closed) return;
        var t = (now - T0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
        var heavy = Math.min(1, 0.35 + t / 1.2), wind = 40 + Math.sin(t * 0.7) * 50 + Math.sin(t * 2.3) * 22;
        // how high the snow has piled: a drift at first, then it climbs the screen
        var b = Math.max(0, Math.min(1, (t - BURY) / (BURIED - BURY))), rise = b * b * (3 - 2 * b) * (H + MAXP * 2.2);
        art.clearRect(0, 0, W, H);
        if (logo && !white) { var la = Math.max(0, Math.min(1, (t - 0.9) / 1.6)); art.globalAlpha = la * 0.9; art.drawImage(logo, 0, 0, W, H); art.globalAlpha = 1; }
        sn.clearRect(0, 0, W, H);
        var spr = white ? SPB : SPR;
        for (var i = 0; i < fl.length; i++) {
          var f = fl[i];
          if (i / fl.length > (white ? 0.18 : heavy)) continue;   // once it's white, a gentle fall over the rules
          f.y += f.v * (white ? 0.45 : 1) * dt; f.x += (wind * (white ? 0.25 : 1) * (0.4 + f.z) + Math.sin(t * 1.3 + f.ph) * f.sw) * dt;
          var c = Math.max(0, Math.min(nc - 1, Math.round(f.x / COL))), floor = white ? H + 20 : H - pile[c];
          if (f.y >= floor) {
            if (!white && f.x > 0 && f.x < W) pile[c] = Math.min(MAXP * (1 + Math.sin(c * 0.07) * 0.18 + Math.sin(c * 0.19 + 1) * 0.1) + rise, pile[c] + f.r * 1.1);
            fl[i] = flake(true); continue;
          }
          if (f.x > W + 110) f.x -= W + 220; else if (f.x < -110) f.x += W + 220;
          var fr = white ? f.r * 0.55 : f.r; sn.globalAlpha = f.a * (white ? 0.8 : 1); sn.drawImage(spr, f.x - fr, f.y - fr, fr * 2, fr * 2);
        }
        sn.globalAlpha = 1;
        if (!white) {
          // the rising snow: never below its own lumpy line, so it climbs evenly but never flat
          if (rise > 0) for (var j = 0; j < nc; j++) {
            var lump = Math.sin(j * 0.05 + ph1 + t * 0.6) * 22 + Math.sin(j * 0.13 + ph2 - t * 0.9) * 10 + Math.sin(j * 0.31 + t * 1.7) * 4;
            pile[j] = Math.max(pile[j], rise + lump * Math.min(1, b * 4));
          }
          for (var p = 0; p < 2; p++) for (var q = 1; q < nc - 1; q++) pile[q] = pile[q] * 0.6 + (pile[q - 1] + pile[q + 1]) * 0.2;
          pile[0] = pile[1]; pile[nc - 1] = pile[nc - 2];
          var top = H; for (var u = 0; u < nc; u++) top = Math.min(top, H - pile[u]);
          var gg = sn.createLinearGradient(0, Math.max(-40, top - 10), 0, Math.max(top + 60, H));
          gg.addColorStop(0, "#FFFFFF"); gg.addColorStop(0.08, "#EEF4FC"); gg.addColorStop(1, "#D3E1F3");
          sn.fillStyle = gg; sn.beginPath(); sn.moveTo(0, H);
          for (var x = 0; x < nc; x++) sn.lineTo(x * COL, H - pile[x]);
          sn.lineTo(W, H); sn.closePath(); sn.fill();
          // a blue shadow just under the crest, so the rising edge reads as snow, not paint
          sn.save(); sn.beginPath(); sn.moveTo(0, H);
          for (x = 0; x < nc; x++) sn.lineTo(x * COL, H - pile[x]);
          sn.lineTo(W, H); sn.closePath(); sn.clip();
          sn.strokeStyle = "rgba(120,150,200,.35)"; sn.lineWidth = 7; sn.beginPath();
          for (x = 0; x < nc; x++) sn[x ? "lineTo" : "moveTo"](x * COL, H - pile[x] + 6);
          sn.stroke(); sn.restore();
          if (top <= -20) rules();
        }
        // the snow kicked up by each letter landing
        for (var q2 = puffs.length - 1; q2 >= 0; q2--) {
          var o = puffs[q2]; o.t += dt;
          if (o.t > o.life) { puffs.splice(q2, 1); continue; }
          o.vy += 220 * dt; o.x += o.vx * dt; o.y += o.vy * dt;
          sn.globalAlpha = 1 - o.t / o.life; sn.drawImage(SPR, o.x - o.r, o.y - o.r, o.r * 2, o.r * 2);
        }
        sn.globalAlpha = 1;
        raf = requestAnimationFrame(frame);
      }
      raf = requestAnimationFrame(frame);

      // CHRISTMAS WEEK: a letter at a time, each landing in a puff of snow
      var spans = ov.querySelectorAll(".t span"), timers = [];
      [].forEach.call(spans, function (sp, i) {
        timers.push(setTimeout(function () {
          sp.classList.add("in");
          timers.push(setTimeout(function () {
            var r = sp.getBoundingClientRect(); puff(r.left + r.width / 2, r.top + r.height * 0.15, 14);
          }, 260));
        }, 2600 + i * 150));
      });

      // ---- the rules, on the snow ----
      var CARDS = cards(cash), at = 0, card = ov.querySelector(".xi-card"), dots = ov.querySelector(".xi-dots"), next = ov.querySelector(".xi-next");
      function show() {
        var c = CARDS[at], lastCard = at === CARDS.length - 1;
        card.className = "xi-card";
        card.innerHTML = '<div class="xi-tag">' + (at + 1) + " OF " + CARDS.length + '</div><h2>' + c.head + '</h2><div class="xi-art">' + c.art + '</div><div class="xi-body">' + c.body + "</div>";
        void card.offsetWidth; card.className = "xi-card in";
        dots.innerHTML = CARDS.map(function (_, i) { return "<i" + (i === at ? ' class="on"' : "") + "></i>"; }).join("");
        next.textContent = lastCard ? "LET'S GO" : "NEXT";
        next.classList.toggle("go", lastCard);
      }
      function rules() {
        if (ruled) return; ruled = true;
        white = true; ov.classList.add("white", "ruled");
        timers.forEach(clearTimeout);
        if (bell) fade(bell);
        show();
      }
      next.onclick = function () { if (at < CARDS.length - 1) { at++; try { playDraw(1); } catch (e) {} show(); } else close(); };
      var sx = null, sy = 0, rl = ov.querySelector(".xi-rules");
      rl.addEventListener("touchstart", function (e) { var t = e.touches[0]; sx = t.clientX; sy = t.clientY; }, { passive: true });
      rl.addEventListener("touchend", function (e) {
        if (sx === null) return;
        var t = e.changedTouches[0], dx = t.clientX - sx, dy = t.clientY - sy; sx = null;
        if (Math.abs(dx) < 45 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
        var turned = false;
        if (dx < 0 && at < CARDS.length - 1) { at++; turned = true; } else if (dx > 0 && at > 0) { at--; turned = true; }
        if (turned) { try { playDraw(1); } catch (err) {} show(); }
      }, { passive: true });

      function fade(b) {
        var v0 = b.volume, n = 0, fi = setInterval(function () {
          n++; try { b.volume = Math.max(0, v0 * (1 - n / 10)); } catch (e) {}
          if (n >= 10) { clearInterval(fi); try { b.pause(); } catch (e) {} }
        }, 40);
      }
      function close() {
        if (closed) return; closed = true;
        timers.forEach(clearTimeout); cancelAnimationFrame(raf);
        if (bell && !ruled) fade(bell);
        ov.classList.remove("on");
        setTimeout(function () { ov.remove(); if (done) done(); }, 520);
      }
      // SKIP: during the piece, straight to the rules; on the rules, in
      ov.querySelector(".skip").addEventListener("click", function () { if (ruled) close(); else rules(); });
    }
    return { play: play };
  })();
  // #xmasintro on the end of the address plays the Christmas Week opening any time (sound needs a tap first on a phone)
  if (/(^|[#&])xmasintro\b/.test(location.hash)) {
    addEventListener("load", function () {
      var tip = document.createElement("div");
      tip.textContent = "TAP TO PLAY THE CHRISTMAS WEEK INTRO";
      tip.style.cssText = "position:fixed;inset:0;z-index:2147482500;display:flex;align-items:center;justify-content:center;" +
        "background:rgba(4,10,24,.92);color:#FF3B4E;font:800 15px system-ui,sans-serif;letter-spacing:.14em";
      tip.onclick = function () { tip.remove(); XmasIntro.play(); };
      document.body.appendChild(tip);
    });
  }
