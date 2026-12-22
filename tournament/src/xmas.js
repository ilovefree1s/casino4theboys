  /* ============================================================
     CHRISTMAS WEEK — the dressing (snow on the menu, lights on the tournament
     box) and the daily TREE: 25 wrapped presents, like Mines. Money adds up and
     you bank it when you like; the 3rd coal loses the day's presents; a Grinch
     banks what you've opened and then takes 10% of your wallet. The server
     deals each player's tree and keeps the score, so a reload can't reroll it.
     #xmas on the address opens a practice tree that touches no money.
     ============================================================ */
  /* ---- the sign in Christmas lights: "Casino Games" and "4 THE BOYS" bent out of green wire and strung with
     glass bulbs (big C9s on the bottom line, minis on the script), each with its socket, hot core, highlight
     and glow. They shimmer, the odd one blinks, and a sparkle runs across every few seconds.
     The letter shapes are traced at build time (xmaslights_gen.py) into __LIGHTS__. */
  var XmasSign = (function () {
    var D = __LIGHTS__;
    var COLORS = [[255, 46, 52], [40, 230, 96], [52, 130, 255], [255, 140, 26], [255, 214, 58], [255, 255, 255]];
    var ORDER = [0, 1, 4, 2, 3, 0, 1, 2, 4, 3];
    var cv = null, g = null, raf = 0, idle = 0, on = false, R = 2, sc = 1, T0 = 0, lastDraw = 0, spr = null, bl = [], nextSweep = 3;
    var SIZE = [{ l: 5, w: 3.1 }, { l: 8.2, w: 5.4 }];
    function shade(c, k) { return "rgb(" + Math.round(c[0] * k) + "," + Math.round(c[1] * k) + "," + Math.round(c[2] * k) + ")"; }
    function mix(c, m) { return "rgb(" + Math.round(c[0] + (255 - c[0]) * m) + "," + Math.round(c[1] + (255 - c[1]) * m) + "," + Math.round(c[2] + (255 - c[2]) * m) + ")"; }
    function glass(x, w, l) {
      x.beginPath(); x.moveTo(-0.24 * w, -0.27 * l);
      x.bezierCurveTo(-0.66 * w, -0.4 * l, -0.58 * w, -0.74 * l, 0, -l);
      x.bezierCurveTo(0.58 * w, -0.74 * l, 0.66 * w, -0.4 * l, 0.24 * w, -0.27 * l); x.closePath();
    }
    /* one bulb pointing up, base at the bottom middle: lit or unlit, and its glow */
    function bulb(c, sz, lit) {
      var k = R * sc * 2, w = sz.w, l = sz.l, pw = Math.ceil((w + 2) * k), ph = Math.ceil((l + 2) * k);
      var cnv = document.createElement("canvas"); cnv.width = pw; cnv.height = ph;
      var x = cnv.getContext("2d"); x.scale(k, k); x.translate((w + 2) / 2, l + 1);
      // the glass
      glass(x, w, l);
      var gr = x.createRadialGradient(-0.08 * w, -0.5 * l, 0, 0, -0.5 * l, 0.62 * l);
      if (lit) { gr.addColorStop(0, mix(c, 0.85)); gr.addColorStop(0.28, mix(c, 0.35)); gr.addColorStop(0.7, shade(c, 1)); gr.addColorStop(1, shade(c, 0.62)); }
      else { gr.addColorStop(0, shade(c, 0.5)); gr.addColorStop(0.6, shade(c, 0.32)); gr.addColorStop(1, shade(c, 0.18)); }
      x.fillStyle = gr; x.fill();
      x.lineWidth = Math.max(0.25, w * 0.05); x.strokeStyle = lit ? shade(c, 0.55) : "rgba(0,0,0,.5)"; x.stroke();
      // the shine down one side
      x.beginPath(); x.ellipse(-0.2 * w, -0.55 * l, 0.07 * w, 0.2 * l, 0.25, 0, 6.3);
      x.fillStyle = lit ? "rgba(255,255,255,.85)" : "rgba(255,255,255,.32)"; x.fill();
      // the socket: green plastic with two ridges
      var sw = 0.58 * w, sh = 0.32 * l, sg = x.createLinearGradient(-sw / 2, 0, sw / 2, 0);
      sg.addColorStop(0, "#08301A"); sg.addColorStop(0.4, "#2E8A4C"); sg.addColorStop(1, "#06261A");
      x.fillStyle = sg; x.beginPath(); x.roundRect ? x.roundRect(-sw / 2, -sh, sw, sh, sw * 0.18) : x.rect(-sw / 2, -sh, sw, sh); x.fill();
      x.strokeStyle = "rgba(0,0,0,.45)"; x.lineWidth = Math.max(0.2, l * 0.025);
      x.beginPath(); x.moveTo(-sw / 2, -sh * 0.38); x.lineTo(sw / 2, -sh * 0.38); x.moveTo(-sw / 2, -sh * 0.7); x.lineTo(sw / 2, -sh * 0.7); x.stroke();
      return { c: cnv, w: w + 2, h: l + 2 };
    }
    function glow(c, sz) {
      var r = sz.l * 1.45, k = R * sc, n = Math.ceil(r * 2 * k);
      var cnv = document.createElement("canvas"); cnv.width = cnv.height = n;
      var x = cnv.getContext("2d"), gr = x.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
      gr.addColorStop(0, "rgba(" + c[0] + "," + c[1] + "," + c[2] + ",.5)"); gr.addColorStop(0.35, "rgba(" + c[0] + "," + c[1] + "," + c[2] + ",.2)");
      gr.addColorStop(1, "rgba(" + c[0] + "," + c[1] + "," + c[2] + ",0)");
      x.fillStyle = gr; x.fillRect(0, 0, n, n);
      return { c: cnv, r: r };
    }
    function build() {
      spr = COLORS.map(function (c) { return SIZE.map(function (sz) { return { on: bulb(c, sz, true), off: bulb(c, sz, false), gl: glow(c, sz) }; }); });
      bl = D.bulbs.map(function (b, i) {
        var side = i % 2 ? 1 : -1, col = ORDER[i % ORDER.length];
        if (b[3] === 0 && i % 7 === 3) col = 5;   // a warm white here and there on the script
        return { x: b[0], y: b[1], a: side * (0.12 + Math.random() * 0.22), ln: b[3], col: col,
          ph: Math.random() * 6.3, sp: 1.2 + Math.random() * 1.6, off: 0 };
      });
    }
    function size() {
      var r = cv.getBoundingClientRect(); if (!r.width) return false;
      R = Math.min(3, devicePixelRatio || 1); sc = r.width / D.w;
      cv.width = Math.round(r.width * R); cv.height = Math.round(r.width * D.h / D.w * R);
      build(); return true;
    }
    function showing() { var m = document.getElementById("screen-menu"); return on && !document.hidden && m && m.offsetParent !== null; }
    function frame(now) {
      raf = 0;
      if (!showing()) { idle = setTimeout(function () { idle = 0; if (on && !raf) raf = requestAnimationFrame(frame); }, 800); return; }
      raf = requestAnimationFrame(frame);
      if (now - lastDraw < 30) return;          // about 30 a second is plenty for lights
      var dt = Math.min(0.1, (now - (lastDraw || now)) / 1000); lastDraw = now;
      if (!spr && !size()) return;
      var t = (now - T0) / 1000, k = R * sc;
      g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height);
      g.setTransform(k, 0, 0, k, 0, 0);
      // the wire
      g.lineCap = g.lineJoin = "round";
      D.wires.forEach(function (w) {
        g.beginPath(); g.moveTo(w[0], w[1]); for (var i = 2; i < w.length; i += 2) g.lineTo(w[i], w[i + 1]);
        g.strokeStyle = "#0C3A1C"; g.lineWidth = 1.7; g.stroke();
        g.strokeStyle = "rgba(70,150,90,.55)"; g.lineWidth = 0.5; g.stroke();
      });
      // a sparkle runs left to right every few seconds
      if (t > nextSweep + 1.6) nextSweep = t + 4 + Math.random() * 3;
      var sweepX = t >= nextSweep ? (t - nextSweep) / 1.2 * (D.w + 80) - 40 : -999;
      var lv = [];
      for (var i = 0; i < bl.length; i++) {
        var b = bl[i];
        if (b.off > 0) b.off -= dt; else if (Math.random() < dt * 0.02) b.off = 0.12 + Math.random() * 0.35;
        var v = b.off > 0 ? 0.08 : 0.78 + 0.22 * Math.sin(t * b.sp + b.ph);
        var dx = b.x - sweepX; if (dx > -26 && dx < 26) v = Math.min(1.35, v + 0.6 * (1 - Math.abs(dx) / 26));
        lv.push(v);
      }
      // glows first, added together, so the letters bloom
      g.globalCompositeOperation = "lighter";
      for (i = 0; i < bl.length; i++) {
        b = bl[i]; var G = spr[b.col][b.ln].gl, gx = b.x + Math.cos(b.a - Math.PI / 2) * SIZE[b.ln].l * 0.55, gy = b.y + Math.sin(b.a - Math.PI / 2) * SIZE[b.ln].l * 0.55;
        g.globalAlpha = Math.min(1, lv[i] * lv[i] * 0.8);
        g.drawImage(G.c, gx - G.r, gy - G.r, G.r * 2, G.r * 2);
      }
      g.globalCompositeOperation = "source-over";
      // then each bulb: the dark glass, with the lit glass over it as bright as it is right now
      for (i = 0; i < bl.length; i++) {
        b = bl[i]; var S = spr[b.col][b.ln];
        g.setTransform(k, 0, 0, k, 0, 0); g.translate(b.x, b.y); g.rotate(b.a);
        g.globalAlpha = 1; g.drawImage(S.off.c, -S.off.w / 2, -S.off.h + 1 + SIZE[b.ln].l * 0.22, S.off.w, S.off.h);
        g.globalAlpha = Math.min(1, lv[i]); g.drawImage(S.on.c, -S.on.w / 2, -S.on.h + 1 + SIZE[b.ln].l * 0.22, S.on.w, S.on.h);
      }
      g.globalAlpha = 1; g.setTransform(1, 0, 0, 1, 0, 0);
    }
    function theme(x) {
      on = !!x;
      var sign = document.querySelector("#screen-menu .mm-sign");
      if (!sign) return;
      if (on && !cv) {
        cv = document.createElement("canvas"); cv.className = "xm-lights"; cv.setAttribute("role", "img"); cv.setAttribute("aria-label", "Casino Games 4 The Boys");
        g = cv.getContext("2d"); sign.appendChild(cv);
        addEventListener("resize", function () { if (cv && on) { spr = null; } });
      }
      if (cv) cv.hidden = !on;
      if (on && !raf) { T0 = performance.now(); lastDraw = 0; spr = null; raf = requestAnimationFrame(frame); }
      if (!on) { if (raf) cancelAnimationFrame(raf); raf = 0; if (idle) clearTimeout(idle); idle = 0; }
    }
    return { theme: theme };
  })();

  var XmasFX = (function () {
    /* Christmas Week on the home screen, "fresh powder by moonlight": a cold blue night with the moon
       behind the boxes, snow falling with depth (far flakes small and sharp, near ones big and soft),
       real-looking snow resting on top of every box, clear icicles under the tournament box, and a lit
       drift along the bottom. Never takes a tap; the snowfall stops drawing when the menu is off screen. */
    var NS = "http://www.w3.org/2000/svg";
    var on = false, cv = null, g = null, raf = 0, idle = 0, fl = [], W = 0, H = 0, R = 1, last = 0, T0 = 0;
    var sky = null, moon = null, deck = null, drift = null, defs = null, ro = null, mo = null, laid = "";
    var SPR = null, BOK = null;
    function sprites() {
      SPR = document.createElement("canvas"); SPR.width = SPR.height = 32;
      var s = SPR.getContext("2d"), rg = s.createRadialGradient(16, 16, 0, 16, 16, 16);
      rg.addColorStop(0, "rgba(255,255,255,1)"); rg.addColorStop(0.5, "rgba(255,255,255,.9)"); rg.addColorStop(1, "rgba(255,255,255,0)");
      s.fillStyle = rg; s.fillRect(0, 0, 32, 32);
      // an out-of-focus flake right in front of the lens
      BOK = document.createElement("canvas"); BOK.width = BOK.height = 64;
      s = BOK.getContext("2d"); rg = s.createRadialGradient(32, 32, 0, 32, 32, 32);
      rg.addColorStop(0, "rgba(255,255,255,.55)"); rg.addColorStop(0.55, "rgba(255,255,255,.4)"); rg.addColorStop(0.8, "rgba(255,255,255,.12)"); rg.addColorStop(1, "rgba(255,255,255,0)");
      s.fillStyle = rg; s.fillRect(0, 0, 64, 64);
    }
    function flake(top) {
      var near = Math.random() < 0.035, z = Math.random();
      if (near) return { x: Math.random() * W, y: top ? -40 : Math.random() * H, r: 7 + Math.random() * 14, v: 150 + Math.random() * 80, a: 0.35 + Math.random() * 0.3,
        ph: Math.random() * 6.3, sw: 20 + Math.random() * 20, z: 1.4, near: true };
      return { x: Math.random() * (W + 160) - 80, y: top ? -10 - Math.random() * 60 : Math.random() * H,
        r: 0.6 + z * z * 2.6 + Math.random() * 0.5, v: 25 + z * 90 + Math.random() * 20, a: 0.4 + z * 0.55, ph: Math.random() * 6.3, sw: 6 + Math.random() * 16, z: z };
    }
    function size() {
      W = innerWidth; H = innerHeight; R = Math.min(2, devicePixelRatio || 1);
      cv.width = W * R; cv.height = H * R; g.setTransform(R, 0, 0, R, 0, 0);
      var n = Math.max(260, Math.min(700, Math.round(W * H / 800)));
      fl = []; for (var i = 0; i < n; i++) fl.push(flake(false));
    }
    function showing() { var m = document.getElementById("screen-menu"); return on && !document.hidden && m && m.offsetParent !== null; }
    function frame(now) {
      raf = 0;
      if (!showing()) { idle = setTimeout(function () { idle = 0; if (on && !raf) { last = performance.now(); raf = requestAnimationFrame(frame); } }, 800); return; }
      var t = (now - T0) / 1000, dt = Math.min(0.05, (now - last) / 1000); last = now;
      var wind = 18 + Math.sin(t * 0.45) * 26 + Math.sin(t * 1.7) * 10;
      g.clearRect(0, 0, W, H);
      for (var i = 0; i < fl.length; i++) {
        var f = fl[i];
        f.y += f.v * dt; f.x += (wind * (0.4 + f.z) + Math.sin(t * 1.1 + f.ph) * f.sw) * dt;
        if (f.y > H + f.r) { fl[i] = flake(true); continue; }
        if (f.x > W + 90) f.x -= W + 180; else if (f.x < -90) f.x += W + 180;
        g.globalAlpha = f.a;
        if (f.near) g.drawImage(BOK, f.x - f.r, f.y - f.r, f.r * 2, f.r * 2);
        else g.drawImage(SPR, f.x - f.r, f.y - f.r, f.r * 2, f.r * 2);
      }
      g.globalAlpha = 1;
      raf = requestAnimationFrame(frame);
    }

    // ---- the settled snow ----
    function el(tag, attrs) { var e = document.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }
    function makeDefs() {
      var s = el("svg", { width: 0, height: 0, "aria-hidden": "true" }); s.style.position = "absolute";
      s.innerHTML = '<defs>' +
        // a bumpy surface lit from the upper left, with the odd glint
        '<filter id="xmSnowLit" x="-10%" y="-40%" width="120%" height="180%">' +
          '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="4" result="n"/>' +
          '<feDisplacementMap in="SourceGraphic" in2="n" scale="3" xChannelSelector="R" yChannelSelector="G" result="rough"/>' +
          '<feGaussianBlur in="rough" stdDeviation="1.4" result="b"/>' +
          '<feDiffuseLighting in="b" surfaceScale="3.2" lighting-color="#ffffff" diffuseConstant="1.05" result="lit"><feDistantLight azimuth="235" elevation="52"/></feDiffuseLighting>' +
          '<feComposite in="lit" in2="rough" operator="in" result="litc"/>' +
          '<feTurbulence type="fractalNoise" baseFrequency="2.6" numOctaves="1" seed="9" result="gl"/>' +
          '<feColorMatrix in="gl" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 9 -7.6" result="spark"/>' +
          '<feComposite in="spark" in2="rough" operator="in" result="sp"/>' +
          '<feBlend in="litc" in2="rough" mode="multiply" result="m"/>' +
          '<feMerge><feMergeNode in="m"/><feMergeNode in="sp"/></feMerge>' +
        '</filter>' +
        '<linearGradient id="xmSnowG" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".6" stop-color="#EAF1FC"/><stop offset="1" stop-color="#AFC2DE"/></linearGradient>' +
        '<linearGradient id="xmIceG" x1="0" x2="1"><stop offset="0" stop-color="#E9F6FF" stop-opacity=".95"/><stop offset=".35" stop-color="#FFFFFF" stop-opacity=".9"/><stop offset=".6" stop-color="#A9D4F5" stop-opacity=".55"/><stop offset="1" stop-color="#7FB6E6" stop-opacity=".75"/></linearGradient>' +
        '</defs>';
      return s;
    }
    function rng(seed) { var s = seed % 2147483647 || 7; return function () { s = (s * 16807) % 2147483647; return s / 2147483647; }; }
    // snow resting on a box: thick in the middle, slumping round the rounded corners, a soft front lip with lumps hanging over
    function cap(x0, y0, bw, thick, seed) {
      var rnd = rng(seed), pad = 6, w = bw + pad * 2, base = thick * 1.35, h = base + 16, rad = 14, N = 60, pts = [], i;
      var s = el("svg", { width: w, height: h, viewBox: "0 0 " + w + " " + h, "aria-hidden": "true" });
      s.style.cssText = "position:absolute;left:" + (x0 - pad) + "px;top:" + (y0 - base) + "px;overflow:visible";
      for (i = 0; i <= N; i++) {
        var t = i / N, edge = Math.min(t, 1 - t) * bw;
        var hgt = thick * (0.55 + 0.45 * Math.sin(t * Math.PI)) * Math.min(1, edge / (rad * 1.6) + 0.15);
        hgt += Math.sin(t * 23 + seed) * thick * 0.08 + Math.sin(t * 61 + seed * 2) * thick * 0.04;
        pts.push([pad + t * bw, base - hgt]);
      }
      var d = "M" + (pad - 3) + "," + (base + rad * 0.5) + " Q" + (pad - 2) + "," + (base - 2) + " " + pts[0][0] + "," + pts[0][1];
      for (i = 1; i < pts.length; i++) d += " L" + pts[i][0].toFixed(1) + "," + pts[i][1].toFixed(1);
      d += " Q" + (w - pad + 2) + "," + (base - 2) + " " + (w - pad + 3) + "," + (base + rad * 0.5);
      for (i = N; i >= 0; i--) {
        var tt = i / N, droop = 2.5, ed = Math.min(tt, 1 - tt) * bw;
        if (rnd() < 0.09) droop += 3 + rnd() * 5;
        d += " L" + (pad + tt * bw).toFixed(1) + "," + (base + droop + (ed < rad ? (rad - ed) * 0.45 : 0)).toFixed(1);
      }
      d += " Z";
      s.innerHTML = '<path d="' + d + '" fill="rgba(6,14,34,.5)" transform="translate(0,2.5)" style="filter:blur(2px)"/>' +
        '<path d="' + d + '" fill="url(#xmSnowG)" filter="url(#xmSnowLit)"/>';
      return s;
    }
    // clear ice hanging off a box's bottom edge, a highlight down each, a drop forming on the longest
    function icicles(x0, y0, bw, n, seed) {
      var rnd = rng(seed), w = bw - 20, s = el("svg", { width: w, height: 60, viewBox: "0 0 " + w + " 60", "aria-hidden": "true" }), h = "";
      s.style.cssText = "position:absolute;left:" + (x0 + 10) + "px;top:" + (y0 - 2) + "px;overflow:visible";
      for (var i = 0; i < n; i++) {
        var x = 6 + (i + rnd() * 0.6) * (w - 12) / n, len = 6 + Math.pow(rnd(), 2) * 34, b = 2.2 + rnd() * 3.2 + len * 0.05;
        h += '<path d="M' + (x - b) + ',0 C' + (x - b * 0.8) + ',' + len * 0.35 + ' ' + (x - b * 0.25) + ',' + len * 0.75 + ' ' + x + ',' + len +
             ' C' + (x + b * 0.2) + ',' + len * 0.75 + ' ' + (x + b * 0.7) + ',' + len * 0.35 + ' ' + (x + b) + ',0 Z" fill="url(#xmIceG)" stroke="rgba(190,225,255,.55)" stroke-width=".5"/>' +
             '<path d="M' + (x - b * 0.45) + ',1.5 L' + (x - b * 0.12) + ',' + len * 0.7 + '" stroke="rgba(255,255,255,.9)" stroke-width="' + Math.max(0.5, b * 0.22) + '" stroke-linecap="round"/>';
        if (len > 28) h += '<ellipse cx="' + x + '" cy="' + (len + 2.6) + '" rx="1.4" ry="1.9" fill="rgba(200,232,255,.85)"/>';
      }
      h += '<path d="M0,0 H' + w + ' V2.5 Q' + w / 2 + ',4.5 0,2.5 Z" fill="rgba(225,242,255,.85)"/>';
      s.innerHTML = h; return s;
    }
    function makeDrift() {
      var w = 1200, hg = 50, s = el("svg", { viewBox: "0 0 " + w + " " + (hg + 20), preserveAspectRatio: "none", "aria-hidden": "true" }), d = "M0," + (hg + 20);
      for (var i = 0; i <= 60; i++) d += " L" + (i / 60 * w).toFixed(1) + "," + (10 + hg * (0.35 + 0.25 * Math.sin(i / 60 * 5.2 + 1) + 0.12 * Math.sin(i / 60 * 13))).toFixed(1);
      d += " L" + w + "," + (hg + 20) + " Z";
      s.innerHTML = '<path d="' + d + '" fill="rgba(10,24,60,.55)" transform="translate(0,-3)" style="filter:blur(4px)"/><path d="' + d + '" fill="url(#xmSnowG)" filter="url(#xmSnowLit)"/>';
      s.setAttribute("class", "xm-drift");
      return s;
    }
    // lay the snow on whatever boxes are showing, where they are now (again whenever one opens, closes or moves)
    function layout() {
      if (!on || !deck) return;
      var col = deck.parentNode, cr = col.getBoundingClientRect();
      var list = [].slice.call(col.querySelectorAll(".mm-sign, .mm-rail > .mm-lane")).filter(function (e) { return e.offsetParent !== null && e.offsetHeight > 10; });
      var key = list.map(function (e) { var r = e.getBoundingClientRect(); return Math.round(r.left - cr.left) + "," + Math.round(r.top - cr.top) + "," + Math.round(r.width) + "," + Math.round(r.height); }).join("|");
      if (key === laid) return; laid = key;
      deck.textContent = "";
      var ice = null;
      list.forEach(function (e, i) {
        var r = e.getBoundingClientRect(), x = r.left - cr.left, y = r.top - cr.top;
        var sign = e.classList.contains("mm-sign"), tour = e.classList.contains("tourney");
        deck.appendChild(cap(x, y, r.width, sign ? 22 : tour ? 20 : 13, 11 + i * 7));
        if (tour) ice = icicles(x, y + r.height, r.width, 22, 5);
      });
      if (ice) deck.appendChild(ice);   // in front of the snow on the box below, so it hangs clear
    }
    function theme(x) {
      x = !!x;
      if (x === on) return;
      on = x;
      document.documentElement.classList.toggle("xm", on);
      var menu = document.getElementById("screen-menu"), col = menu && menu.querySelector(".mm-col");
      if (on && !cv && menu && col) {
        sprites();
        defs = makeDefs(); menu.appendChild(defs);
        // the night: a blue sky over the chips, the moon low behind the boxes
        sky = document.createElement("div"); sky.className = "xm-sky"; sky.setAttribute("aria-hidden", "true");
        moon = document.createElement("div"); moon.className = "xm-moon"; moon.setAttribute("aria-hidden", "true");
        menu.insertBefore(sky, col); menu.insertBefore(moon, col);
        drift = makeDrift(); menu.insertBefore(drift, col);
        deck = document.createElement("div"); deck.className = "xm-deck"; deck.setAttribute("aria-hidden", "true"); col.appendChild(deck);
        cv = document.createElement("canvas"); cv.className = "xm-snow"; cv.setAttribute("aria-hidden", "true");
        g = cv.getContext("2d"); menu.appendChild(cv);
        size();
        addEventListener("resize", function () { if (cv) size(); laid = ""; layout(); });
        if (window.ResizeObserver) { ro = new ResizeObserver(function () { layout(); }); ro.observe(col); }
        if (window.MutationObserver) { mo = new MutationObserver(function () { requestAnimationFrame(layout); }); mo.observe(col, { subtree: true, attributes: true, attributeFilter: ["class", "hidden", "style"], childList: true }); }
      }
      [cv, sky, moon, drift, deck].forEach(function (e) { if (e) { if (on) e.removeAttribute("hidden"); else e.setAttribute("hidden", ""); } });
      if (on) { laid = ""; requestAnimationFrame(layout); setTimeout(layout, 600); }
      XmasSign.theme(on);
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
      // the chance the next present is a Grinch: the Grinches among the presents still wrapped
      // (2 a tree through Tuesday 22 December, 1 from the 23rd; the practice tree has 1)
      var gN = demo || String(st.day || "") > "2026-12-22" ? 1 : 2;
      var shut = st.cells.filter(function (c) { return !c.k; }).length, odds = el.querySelector("#xt-odds");
      if (st.result === "open" && shut > 0) odds.innerHTML = '<img class="xt-mini" src="' + GRINCH_IMG + '" alt=""><b>' + Math.round(gN * 100 / shut) + "%</b><i>NEXT TAP</i>";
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
      for (var i = 0; i < 18; i++) kinds.push("m"); for (i = 0; i < 6; i++) kinds.push("c"); kinds.push("g");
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
    return { open: open, close: close, grinch: GRINCH_IMG, coal: COAL, gift: gift };
  })();
