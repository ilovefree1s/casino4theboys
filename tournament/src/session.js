  /* ---------- SESSION RESULT: leave a table and a little tag says what you won or lost there ---------- */
  var Session = (function () {
    var NAV = { menu: 1, lobby: 1, bjmenu: 1, bacmenu: 1, crapsmenu: 1, othermenu: 1, rlmenu: 1, poker: 1, settings: 1 };
    var cur = null, lastName = "", lent = 0, tagT = 0;
    // the table's name: from the row you tapped to sit down
    document.addEventListener("click", function (e) {
      var b = e.target && e.target.closest && e.target.closest("[aria-label$=' — play']");
      if (b) lastName = b.getAttribute("aria-label").replace(/ — play$/, "").split(",")[0];
    }, true);
    /** Which money you're playing with: if that changes while you're at the table, there's no fair number to show. */
    function sig() {
      var chal = ""; try { chal = localStorage.getItem("ftb.vs.chal") || ""; } catch (e) {}
      return Shell.mode + "|" + (typeof TT !== "undefined" && TT.on ? (TT.week || "") + (TT.fun ? "f" : "") : "") + "|" + (chal ? 1 : 0);
    }
    function money() { try { return Shell.getBankroll(); } catch (e) { return null; } }
    /** The money the table itself shows (free play keeps its own stack at each table, so this is the fair number). */
    function shown(scr) {
      var e = document.querySelector("#screen-" + scr + " [id$=-bankroll], #screen-" + scr + " #bankroll, #screen-" + scr + " #ch-bank");
      if (!e) return money();
      var n = parseFloat(String(e.textContent).replace(/[^0-9.\-]/g, ""));
      return isFinite(n) ? n : money();
    }
    // a marker (or a just-for-fun rebuy) put money in your hand that you didn't win
    var tm = Shell.takeMarker;
    Shell.takeMarker = function () { var b0 = money(); var r = tm.apply(this, arguments); var b1 = money(); if (cur && b0 != null && b1 != null) lent += b1 - b0; return r; };
    if (typeof TT !== "undefined" && TT.funRebuy) {
      var fr = TT.funRebuy;
      TT.funRebuy = function () { var b0 = money(); var r = fr.apply(this, arguments); var b1 = money(); if (cur && b0 != null && b1 != null) lent += b1 - b0; return r; };
    }
    var el = document.createElement("div"); el.id = "sess-tag"; document.body.appendChild(el);
    el.addEventListener("click", function () { el.classList.remove("on"); });
    function tag(name, d) {
      el.className = d > 0 ? "up" : "down";
      el.innerHTML = '<span class="g">' + String(name || "THE TABLE").toUpperCase() + '</span><span class="v">' + (d > 0 ? "+$" : "−$") + fmt(Math.abs(d)) + "</span>" +
        '<span class="w">' + (d > 0 ? "WON" : "LOST") + "</span>";
      void el.offsetWidth; el.classList.add("on");
      clearTimeout(tagT); tagT = setTimeout(function () { el.classList.remove("on"); }, 3800);
    }
    var show = Shell.show;
    Shell.show = function (name) {
      var r = show.apply(this, arguments);
      if (!NAV[name] && !cur) {
        // sat down: read the table's money once it has drawn itself
        var c = cur = { name: lastName, scr: name, at: null, sig: sig() }; lent = 0;
        setTimeout(function () { if (cur === c) c.at = shown(name); }, 60);
      } else if (NAV[name] && cur) {
        // got up: let the table finish putting its money back, then tally
        var s = cur; cur = null;
        setTimeout(function () {
          var now = shown(s.scr);
          if (s.at == null || now == null || sig() !== s.sig) return;
          var d = Math.round(now - s.at - lent);
          if (d) tag(s.name, d);
        }, 60);
      }
      return r;
    };
    return { tag: tag };
  })();
