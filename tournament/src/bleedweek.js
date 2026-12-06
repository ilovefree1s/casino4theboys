  /* ---------- BLEED WEEK: the horror dressing ----------
     BleedFX.theme(on) dresses the tournament box and board; BleedFX.drip() runs blood down the screen
     with a heartbeat on every hourly bleed; BleedFX.intro() is the one-time BLEED WEEK title. */
  var BleedFX = (function () {
    var HEART = new Audio("data:audio/mpeg;base64,/*HEARTBEAT*/");
    function heartbeat(n) { try { playClip(HEART, n || 1, 820, 0.9); } catch (e) {} }
    function drips(host, count, tall) {
      var box = document.createElement("div"); box.className = "bw-drips";
      box.appendChild(document.createElement("b"));
      for (var i = 0; i < count; i++) {
        var d = document.createElement("i"), w = (tall ? 5 : 3) + Math.random() * (tall ? 9 : 6);
        d.style.setProperty("--w", w.toFixed(1) + "px");
        d.style.setProperty("--x", (i / count * 100 + Math.random() * (90 / count)).toFixed(2) + "%");
        d.style.setProperty("--h", (18 + Math.random() * 72).toFixed(1) + "%");
        d.style.setProperty("--d", (1.1 + Math.random() * 1.8).toFixed(2) + "s");
        box.appendChild(d);
      }
      host.appendChild(box);
      return box;
    }
    /** The hourly bleed: a heartbeat and blood off the top of the screen, gone in a few seconds. */
    function drip() {
      var box = drips(document.body, Math.max(8, Math.round(innerWidth / 34)), false);
      heartbeat(2);
      setTimeout(function () { box.classList.add("gone"); }, 2600);
      setTimeout(function () { box.remove(); }, 3800);
    }
    /** BLEED WEEK, once, like the graffiti piece: blood runs down the wall and leaves the 4 The Boys logo
        painted in it, BLEED WEEK slams on letter by letter with spatter, all over a heartbeat; then the
        rules and ENTER. SKIP (or a tap once it's done) lets you in. */
    function intro(done) {
      if (document.getElementById("bw-intro")) return;
      var ov = document.createElement("div"); ov.id = "bw-intro";
      var W = innerWidth, H = innerHeight, R = Math.min(2, devicePixelRatio || 1);
      var t1 = "BLEED", t2 = "WEEK", k = 0;
      function letters(w) { return w.split("").map(function (ch) { return '<span style="--i:' + (k++) + '">' + ch + "</span>"; }).join(""); }
      ov.innerHTML = '<canvas class="wall"></canvas><canvas class="art"></canvas><canvas class="spat"></canvas>' +
        '<div class="t"><div>' + letters(t1) + "</div><div>" + letters(t2) + "</div></div>" +
        '<div class="end"><div class="s">$' + fmt((window.TT && TT.startCash && TT.startCash()) || 10000) + ' · ONE WALLET · NO MARKERS<br>EVERY HOUR IT BLEEDS 1%<br>STOP PLAYING AND IT BLEEDS FASTER<br>UP TO 2% AN HOUR</div>' +
        '<button type="button" class="go">ENTER</button></div><button type="button" class="skip">SKIP ›</button>';
      document.body.appendChild(ov);
      var closed = false, cv = ov.querySelectorAll("canvas");
      [].forEach.call(cv, function (c) { c.width = W * R; c.height = H * R; c.getContext("2d").setTransform(R, 0, 0, R, 0, 0); });
      var wall = cv[0].getContext("2d"), art = cv[1].getContext("2d"), spat = cv[2].getContext("2d");
      requestAnimationFrame(function () { ov.classList.add("on"); });
      heartbeat(6);

      // the logo in blood: the menu's art, its light turned to red, kept off screen until the blood reaches it
      var logo = document.createElement("canvas"); logo.width = W * R; logo.height = H * R;
      var lg = logo.getContext("2d"), box = { y0: H * 0.3, y1: H * 0.66 }, haveLogo = false;
      var im = new Image();
      im.onload = function () {
        var sc = Math.max(W / im.width, H / im.height), iw = im.width * sc, ih = im.height * sc;
        var x = (W - iw) / 2, y = (H - ih) / 2 + H * 0.02;
        lg.drawImage(im, x * R, y * R, iw * R, ih * R);
        try {
          var d = lg.getImageData(0, 0, logo.width, logo.height), p = d.data;
          for (var i = 0; i < p.length; i += 4) {
            var l = Math.max(p[i], p[i + 1], p[i + 2]) / 255, a = Math.min(1, l * 1.6);
            p[i] = Math.min(255, 70 + l * 260); p[i + 1] = Math.min(255, l * l * 120); p[i + 2] = Math.min(255, l * l * 95); p[i + 3] = a * a * 255;
          }
          lg.putImageData(d, 0, 0);
        } catch (e) {}
        box = { y0: y + ih * 0.2, y1: y + ih * 0.72 };
        haveLogo = true;
      };
      var mm = document.querySelector("#screen-menu .mm-art");
      if (mm && mm.src) im.src = mm.src;

      // the blood: a sheet down from the top with a soft, wavy front, and drips that run on past it
      var ph = [Math.random() * 6, Math.random() * 6, Math.random() * 6], dr = [], nd = Math.max(12, Math.round(W / 24));
      for (var c = 0; c < nd; c++) dr.push({ x: (c + 0.2 + Math.random() * 0.6) * W / nd, w: 3 + Math.random() * 7,
        len: 30 + Math.random() * (Math.random() < 0.3 ? 260 : 110), at: 0.25 + Math.random() * 0.5 });
      var T0 = performance.now(), RUN = 3000, raf = 0;
      function ease(t) { var e = Math.max(0, Math.min(1, t / RUN)); return e < 0.5 ? 2 * e * e : 1 - Math.pow(-2 * e + 2, 2) / 2; }
      function edge(x, t) {
        return -50 + (box.y1 + 80) * ease(t) + Math.sin(x / 41 + ph[0]) * 14 + Math.sin(x / 17 + ph[1]) * 6 + Math.sin(x / 97 + ph[2]) * 20;
      }
      // one drip: flares out of the sheet, narrows a little as it runs, and ends in a round bead
      function drop(g, d, t, e) {
        var grow = Math.max(0, (e - d.at) / (1 - d.at)), l = d.len * (grow < 1 ? grow * grow : 1 + (t - RUN) / 9000);
        if (l < 3) return;
        var x = d.x, y = edge(x, t), w = d.w, wb = Math.sin(d.x) * 2.2, r = w * 0.62;
        g.moveTo(x - w * 1.3, y - 10);
        g.quadraticCurveTo(x - w * 0.5, y - 1, x - w * 0.5, y + Math.min(l, w * 1.6));
        g.quadraticCurveTo(x - w * 0.42 + wb, y + l * 0.55, x - w * 0.4, y + l);
        g.arc(x, y + l, Math.max(r, w * 0.4), Math.PI, 0, true);
        g.quadraticCurveTo(x + w * 0.42 + wb, y + l * 0.55, x + w * 0.5, y + Math.min(l, w * 1.6));
        g.quadraticCurveTo(x + w * 0.5, y - 1, x + w * 1.3, y - 10);
        g.closePath();
      }
      function shape(g, t) {
        g.beginPath(); g.moveTo(0, -10);
        for (var x = 0; x <= W + 4; x += 4) g.lineTo(x, edge(x, t));
        g.lineTo(W, -10); g.closePath();
      }
      function drops(g, t) {
        var e = Math.max(0, Math.min(1, t / RUN));
        dr.forEach(function (d) { g.beginPath(); drop(g, d, t, e); g.fill(); });
      }
      var mask = document.createElement("canvas"); mask.width = W * R; mask.height = H * R;
      var mk = mask.getContext("2d"); mk.setTransform(R, 0, 0, R, 0, 0);
      function frame(now) {
        var t = now - T0;
        wall.clearRect(0, 0, W, H); art.clearRect(0, 0, W, H);
        var fade = Math.max(0, Math.min(1, (t - RUN + 400) / 1800));
        var g = wall.createLinearGradient(0, 0, 0, box.y1 + 200);
        g.addColorStop(0, "rgba(60,2,9," + (0.9 - fade * 0.8) + ")"); g.addColorStop(1, "rgba(140,6,20," + (0.8 - fade * 0.72) + ")");
        // the sheet and its drips as one shape, so nothing overlaps and nothing cuts holes: drawn solid into a mask first
        mk.clearRect(0, 0, W, H); mk.fillStyle = "#000"; shape(mk, t); mk.fill(); drops(mk, t);
        // the blood, cut to that shape, with a wet shine down each drip and on its bead
        wall.save();
        wall.fillStyle = g; wall.fillRect(0, 0, W, H);
        wall.globalCompositeOperation = "destination-in"; wall.drawImage(mask, 0, 0, W, H);
        wall.globalCompositeOperation = "source-atop";
        var e = Math.max(0, Math.min(1, t / RUN)), sh = 0.55 - fade * 0.45;
        dr.forEach(function (d) {
          var grow = Math.max(0, (e - d.at) / (1 - d.at)), l = d.len * (grow < 1 ? grow * grow : 1 + (t - RUN) / 9000);
          if (l < 10) return;
          var y = edge(d.x, t);
          wall.strokeStyle = "rgba(235,60,75," + sh * 0.6 + ")"; wall.lineWidth = Math.max(1, d.w * 0.18); wall.lineCap = "round";
          wall.beginPath(); wall.moveTo(d.x - d.w * 0.22, y + d.w * 1.6); wall.lineTo(d.x - d.w * 0.2, y + l - d.w * 0.3); wall.stroke();
          wall.fillStyle = "rgba(255,110,120," + sh + ")";
          wall.beginPath(); wall.arc(d.x - d.w * 0.18, y + l - d.w * 0.05, Math.max(0.8, d.w * 0.16), 0, 7); wall.fill();
        });
        wall.restore();
        if (haveLogo) {
          art.save(); art.drawImage(logo, 0, 0, W, H);
          art.globalCompositeOperation = "destination-in"; art.drawImage(mask, 0, 0, W, H); art.restore();
        }
        if (t < RUN + 6000 && !closed) raf = requestAnimationFrame(frame);
      }
      raf = requestAnimationFrame(frame);

      // BLEED WEEK: a letter at a time, each with a spatter
      var title = ov.querySelector(".t"), spans = title.querySelectorAll("span");
      function splat(el) {
        var r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        for (var i = 0; i < 16; i++) {
          var a = Math.random() * 6.28, d = r.width * (0.4 + Math.random() * 1.1), s = 0.8 + Math.random() * 3.2;
          spat.fillStyle = "rgba(" + (150 + Math.random() * 70 | 0) + ",8,22," + (0.55 + Math.random() * 0.4) + ")";
          spat.beginPath(); spat.arc(cx + Math.cos(a) * d, cy + Math.sin(a) * d * 0.8, s, 0, 7); spat.fill();
        }
      }
      var timers = [];
      [].forEach.call(spans, function (sp, i) {
        timers.push(setTimeout(function () { sp.classList.add("in"); setTimeout(function () { splat(sp); }, 90); }, 2600 + i * 150));
      });
      timers.push(setTimeout(function () { ov.classList.add("done"); }, 2600 + spans.length * 150 + 600));

      function close() {
        if (closed) return; closed = true;
        timers.forEach(clearTimeout); cancelAnimationFrame(raf);
        ov.classList.remove("on");
        setTimeout(function () { ov.remove(); if (done) done(); }, 520);
      }
      ov.querySelector(".go").addEventListener("click", close);
      ov.querySelector(".skip").addEventListener("click", close);
      ov.addEventListener("click", function () { if (ov.classList.contains("done")) close(); });
    }
    function theme(on) { document.documentElement.classList.toggle("bw", !!on); }
    return { theme: theme, drip: drip, intro: intro, heartbeat: heartbeat };
  })();
  // #bleed on the end of the address plays the Bleed Week opening any time (sound needs a tap first on a phone)
  if (/(^|[#&])bleed\b/.test(location.hash)) {
    addEventListener("load", function () {
      var tip = document.createElement("div");
      tip.textContent = "TAP TO PLAY THE BLEED WEEK INTRO";
      tip.style.cssText = "position:fixed;inset:0;z-index:2147482500;display:flex;align-items:center;justify-content:center;" +
        "background:rgba(0,0,0,.88);color:#FF2A3D;font:800 15px system-ui,sans-serif;letter-spacing:.14em";
      tip.onclick = function () { tip.remove(); BleedFX.intro(); };
      document.body.appendChild(tip);
    });
  }
