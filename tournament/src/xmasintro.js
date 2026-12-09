  /* ---------- CHRISTMAS WEEK: the opening ----------
     A blizzard fills the whole screen while sleigh bells ring in, the 4 The Boys logo frosts over,
     CHRISTMAS WEEK drops in a letter at a time (each one kicks up a puff of snow), the snow piles up
     along the bottom, then the rules and ENTER. SKIP (or a tap once it's done) lets you in.
     Bells: real recordings, VCSL sleigh bells (CC0). #xmasintro on the address plays it any time. */
  var XmasIntro = (function () {
    var BELLS = new Audio("data:audio/mpeg;base64,/*BELLS*/");
    function play(done) {
      if (document.getElementById("xm-intro")) return;
      var ov = document.createElement("div"); ov.id = "xm-intro";
      var W = innerWidth, H = innerHeight, R = Math.min(2, devicePixelRatio || 1);
      var t1 = "CHRISTMAS", t2 = "WEEK", k = 0;
      function letters(w) { return w.split("").map(function (ch) { return '<span style="--i:' + (k++) + '">' + ch + "</span>"; }).join(""); }
      var cash = (window.TT && TT.startCash && TT.startCash()) || 10000;
      ov.innerHTML = '<canvas class="art"></canvas><canvas class="snow"></canvas>' +
        '<div class="t"><div class="a">' + letters(t1) + '</div><div class="b">' + letters(t2) + "</div></div>" +
        '<div class="end"><div class="s">$' + fmt(cash) + " · ONE WALLET · NO REBUYS<br>A TREE OF 25 PRESENTS EVERY DAY<br>3 COAL · THE DAY'S PRESENTS ARE GONE<br>GRINCH · THEY'RE GONE + 10% OF WALLET</div>" +
        '<button type="button" class="go">ENTER</button></div><button type="button" class="skip">SKIP ›</button>';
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

      // the blizzard: far flakes small and slow, near ones big and fast, all pushed by gusts of wind
      var N = Math.max(900, Math.min(2200, Math.round(W * H / 260))), fl = [];
      function flake(top) {
        var z = Math.random(), z3 = z * z * z;
        return { x: Math.random() * (W + 200) - 100, y: top ? -10 - Math.random() * H * 0.3 : Math.random() * H,
          r: 1.2 + z * z * 5 + z3 * 6 + Math.random() * 1.4, v: 40 + z * 150 + Math.random() * 40, a: 0.5 + z * 0.5,
          ph: Math.random() * 6.3, sw: 8 + Math.random() * 22, z: z };
      }
      for (var i = 0; i < N; i++) fl.push(flake(false));
      // snow piling up along the bottom: a height per 4px column, smoothed so it reads as drifts
      var COL = 4, nc = Math.ceil(W / COL) + 1, pile = new Float32Array(nc), MAXP = Math.max(44, H * 0.1);
      var puffs = [];
      function puff(x, y, n) {
        for (var i = 0; i < n; i++) {
          var a = Math.random() * 6.28, s = 40 + Math.random() * 140;
          puffs.push({ x: x, y: y, vx: Math.cos(a) * s, vy: Math.sin(a) * s * 0.6 - 60, r: 1 + Math.random() * 3, life: 0.7 + Math.random() * 0.6, t: 0 });
        }
      }
      var T0 = performance.now(), last = T0, raf = 0;
      function frame(now) {
        if (closed) return;
        var t = (now - T0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
        // the storm builds for a second and a half, then stays heavy
        var heavy = Math.min(1, 0.35 + t / 1.2), wind = 40 + Math.sin(t * 0.7) * 50 + Math.sin(t * 2.3) * 22;
        art.clearRect(0, 0, W, H);
        if (logo) { var la = Math.max(0, Math.min(1, (t - 0.9) / 1.6)); art.globalAlpha = la * 0.9; art.drawImage(logo, 0, 0, W, H); art.globalAlpha = 1; }
        sn.clearRect(0, 0, W, H);
        for (var i = 0; i < fl.length; i++) {
          var f = fl[i];
          if (i / fl.length > heavy) continue;
          f.y += f.v * dt; f.x += (wind * (0.4 + f.z) + Math.sin(t * 1.3 + f.ph) * f.sw) * dt;
          var c = Math.max(0, Math.min(nc - 1, Math.round(f.x / COL))), floor = H - pile[c];
          if (f.y >= floor) {
            // it lands: the near flakes build the drift
            if (f.x > 0 && f.x < W) { pile[c] = Math.min(MAXP * (1 + Math.sin(c * 0.07) * 0.18 + Math.sin(c * 0.19 + 1) * 0.1), pile[c] + f.r * 1.1); }
            fl[i] = flake(true); continue;
          }
          if (f.x > W + 110) f.x -= W + 220; else if (f.x < -110) f.x += W + 220;
          sn.globalAlpha = f.a; sn.drawImage(SPR, f.x - f.r, f.y - f.r, f.r * 2, f.r * 2);
        }
        sn.globalAlpha = 1;
        // let the drift settle: each column eases toward its neighbours
        for (var p = 0; p < 2; p++) for (var j = 1; j < nc - 1; j++) pile[j] = pile[j] * 0.6 + (pile[j - 1] + pile[j + 1]) * 0.2;
        pile[0] = pile[1]; pile[nc - 1] = pile[nc - 2];
        var gg = sn.createLinearGradient(0, H - MAXP, 0, H);
        gg.addColorStop(0, "#F4F9FF"); gg.addColorStop(1, "#C9DBF2");
        sn.fillStyle = gg; sn.beginPath(); sn.moveTo(0, H);
        for (var x = 0; x < nc; x++) sn.lineTo(x * COL, H - pile[x]);
        sn.lineTo(W, H); sn.closePath(); sn.fill();
        // the snow kicked up by each letter landing
        for (var q = puffs.length - 1; q >= 0; q--) {
          var u = puffs[q]; u.t += dt;
          if (u.t > u.life) { puffs.splice(q, 1); continue; }
          u.vy += 220 * dt; u.x += u.vx * dt; u.y += u.vy * dt;
          sn.globalAlpha = 1 - u.t / u.life; sn.drawImage(SPR, u.x - u.r, u.y - u.r, u.r * 2, u.r * 2);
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
      timers.push(setTimeout(function () { ov.classList.add("done"); }, 2600 + spans.length * 150 + 700));

      function close() {
        if (closed) return; closed = true;
        timers.forEach(clearTimeout); cancelAnimationFrame(raf);
        if (bell) {
          // the bells fade out rather than cut off
          var b = bell, v0 = b.volume, n = 0, fi = setInterval(function () {
            n++; try { b.volume = Math.max(0, v0 * (1 - n / 10)); } catch (e) {}
            if (n >= 10) { clearInterval(fi); try { b.pause(); } catch (e) {} }
          }, 40);
        }
        ov.classList.remove("on");
        setTimeout(function () { ov.remove(); if (done) done(); }, 520);
      }
      ov.querySelector(".go").addEventListener("click", close);
      ov.querySelector(".skip").addEventListener("click", close);
      ov.addEventListener("click", function () { if (ov.classList.contains("done")) close(); });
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
