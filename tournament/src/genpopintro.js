  /* ---------- GEN POP WEEK: the opening ----------
     On purpose, nothing special: a plain off-white screen like a store-brand label. A black bar,
     GEN POP WEEK in plain block letters, STANDARD ISSUE under it. No music, no effects. Then the rules,
     a card at a time (NEXT, or swipe), just as flat. SKIP goes straight to the rules, then lets you in.
     #genpopintro on the address plays it any time. */
  var GenPopIntro = (function () {
    function cards() {
      return [
        { head: "ONE WALLET", art: '<div class="gp-big">$1,000</div>',
          body: "<b>It has to last all week.</b> One wallet for every game. It does not reset at midnight." },
        { head: "ANY GAME", art: '<div class="gp-big">ALL<br>TABLES</div>',
          body: "<b>Play any game you want,</b> and make your money however you like." },
        { head: "SMALL BETS", art: '<div class="gp-row"><span>$5</span><span>–</span><span>$250</span></div>',
          body: "<b>Under $5,000, bets are $5 to $250,</b> and side bets up to $25. There are $5 chips on the rack." },
        { head: "$5,000 AND UP", art: '<div class="gp-row"><span>$25</span><span>–</span><span>$500</span></div>',
          body: "<b>You move to the Basement floor,</b> $25 to $500. Drop back under $5,000 and you're back to the $250 cap." },
        { head: "MARKERS", art: '<div class="gp-tick"><i>MARKER</i><b>$500</b><i>PAY BACK $550</i></div>',
          body: "<b>$500 markers, as many as you need,</b> paid back at $550. Pay one back before you take the next. Whatever's still owed at the end comes off your score." },
        { head: "BROKE IS OUT", art: '<div class="gp-big">$0</div>',
          body: "<b>Go broke while you still owe on a marker and you're out.</b> You can rebuy $1,000 and play for fun, but you can't win. No hot games. <b>Most money at midnight Saturday wins.</b>" }
      ];
    }
    function play(done) {
      if (document.getElementById("gp-intro")) return;
      var ov = document.createElement("div"); ov.id = "gp-intro";
      ov.innerHTML = '<div class="gp-label"><div class="gp-bar"></div><div class="gp-name">GEN POP<br>WEEK</div>' +
        '<div class="gp-sub">4 THE BOYS · STANDARD ISSUE</div><div class="gp-bar thin"></div></div>' +
        '<div class="gp-rules"><div class="gp-card"></div><div class="gp-foot"><div class="gp-dots"></div><button type="button" class="gp-next">NEXT</button></div></div>' +
        '<button type="button" class="gp-skip">SKIP ›</button>';
      document.body.appendChild(ov);
      var closed = false, ruled = false, timers = [];
      requestAnimationFrame(function () { ov.classList.add("on"); });
      timers.push(setTimeout(function () { ov.classList.add("bar"); }, 400));
      timers.push(setTimeout(function () { ov.classList.add("name"); }, 900));
      timers.push(setTimeout(function () { ov.classList.add("sub"); }, 1500));
      timers.push(setTimeout(rules, 3300));
      var CARDS = cards(), at = 0, card = ov.querySelector(".gp-card"), dots = ov.querySelector(".gp-dots"), next = ov.querySelector(".gp-next");
      function show() {
        var c = CARDS[at], lastCard = at === CARDS.length - 1;
        card.className = "gp-card";
        card.innerHTML = '<div class="gp-tag">' + (at + 1) + " OF " + CARDS.length + '</div><h2>' + c.head + '</h2><div class="gp-art">' + c.art + '</div><div class="gp-body">' + c.body + "</div>";
        void card.offsetWidth; card.className = "gp-card in";
        dots.innerHTML = CARDS.map(function (_, i) { return "<i" + (i === at ? ' class="on"' : "") + "></i>"; }).join("");
        next.textContent = lastCard ? "OK" : "NEXT";
      }
      function rules() {
        if (ruled) return; ruled = true;
        timers.forEach(clearTimeout);
        ov.classList.add("ruled");
        show();
      }
      next.onclick = function () { if (at < CARDS.length - 1) { at++; try { playDraw(1); } catch (e) {} show(); } else close(); };
      var sx = null, sy = 0, rl = ov.querySelector(".gp-rules");
      rl.addEventListener("touchstart", function (e) { var t = e.touches[0]; sx = t.clientX; sy = t.clientY; }, { passive: true });
      rl.addEventListener("touchend", function (e) {
        if (sx === null) return;
        var t = e.changedTouches[0], dx = t.clientX - sx, dy = t.clientY - sy; sx = null;
        if (Math.abs(dx) < 45 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
        var turned = false;
        if (dx < 0 && at < CARDS.length - 1) { at++; turned = true; } else if (dx > 0 && at > 0) { at--; turned = true; }
        if (turned) { try { playDraw(1); } catch (err) {} show(); }
      }, { passive: true });
      function close() {
        if (closed) return; closed = true;
        timers.forEach(clearTimeout);
        ov.classList.remove("on");
        setTimeout(function () { ov.remove(); if (done) done(); }, 400);
      }
      ov.querySelector(".gp-skip").addEventListener("click", function () { if (ruled) close(); else rules(); });
    }
    return { play: play };
  })();
  if (/(^|[#&])genpopintro\b/.test(location.hash)) {
    addEventListener("load", function () {
      var tip = document.createElement("div");
      tip.textContent = "TAP TO PLAY THE GEN POP WEEK INTRO";
      tip.style.cssText = "position:fixed;inset:0;z-index:2147482500;display:flex;align-items:center;justify-content:center;" +
        "background:#EDEAE2;color:#111;font:800 15px system-ui,sans-serif;letter-spacing:.14em";
      tip.onclick = function () { tip.remove(); GenPopIntro.play(); };
      document.body.appendChild(tip);
    });
  }
