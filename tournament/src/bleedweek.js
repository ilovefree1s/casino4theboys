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
    /** BLEED WEEK, once: the title drips in over a heartbeat; a tap (or a few seconds) lets you in. */
    function intro(done) {
      if (document.getElementById("bw-intro")) return;
      var ov = document.createElement("div"); ov.id = "bw-intro";
      drips(ov, Math.max(10, Math.round(innerWidth / 30)), true);
      ov.insertAdjacentHTML("beforeend",
        '<div class="t">BLEED<br>WEEK</div>' +
        '<div class="s">$5,000 · ONE WALLET · NO MARKERS<br>EVERY HOUR IT BLEEDS 1%<br>STOP PLAYING AND IT BLEEDS FASTER</div>' +
        '<button type="button" class="go">ENTER</button>');
      document.body.appendChild(ov);
      requestAnimationFrame(function () { ov.classList.add("on"); });
      heartbeat(4);
      var closed = false;
      function close() {
        if (closed) return; closed = true;
        ov.classList.remove("on");
        setTimeout(function () { ov.remove(); if (done) done(); }, 520);
      }
      ov.querySelector(".go").addEventListener("click", close);
      setTimeout(function () { ov.addEventListener("click", close); }, 900);
    }
    function theme(on) { document.documentElement.classList.toggle("bw", !!on); }
    return { theme: theme, drip: drip, intro: intro, heartbeat: heartbeat };
  })();
