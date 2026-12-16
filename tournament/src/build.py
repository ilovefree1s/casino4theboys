"""Builds index.html: the original game plus the tournament.

python3 src/build.py <original.html> <out.html> [supabase_url] [anon_key]
"""
import sys, json, pathlib, re

src, out = sys.argv[1], sys.argv[2]
url = sys.argv[3] if len(sys.argv) > 3 else ""
key = sys.argv[4] if len(sys.argv) > 4 else ""
here = pathlib.Path(__file__).parent
# the version on the front-page sign: bump it with each update that goes out
VERSION = "3.26"   # bump with each update: 2.02, 2.03, ...
h = open(src, encoding="utf-8").read()
SEAT = __import__("os").environ.get("SEAT", "1") != "0"      # seat save and the moved fullscreen button: built in only when asked for, until it ships

def sub(old, new, count=1):
    global h
    n = h.count(old)
    if n != count:
        raise SystemExit(f"expected {count} of {old[:70]!r}, found {n}")
    h = h.replace(old, new)

# ---- the app icon: browser tab, and the black bar colour on Android ----
sub('<link rel="manifest" href="manifest.webmanifest">',
    '<link rel="manifest" href="manifest.webmanifest">\n'
    '<link rel="icon" type="image/png" href="favicon.png">\n'
    '<meta name="theme-color" content="#000000">')

# ---- the install tags belong in <head>: the page came from an artifact,
# whose wrapper left them in <body>, and Chrome will not install from there ----
import re as _re
head_tags = []
for pat in [r'<title>[^<]*</title>\n', r'<meta name="(?:viewport|apple-mobile-web-app-[a-z-]+|mobile-web-app-capable|theme-color)"[^>]*>\n',
            r'<link rel="(?:apple-touch-icon|manifest|icon)"[^>]*>\n']:
    for m in _re.findall(pat, h[:20000]):
        head_tags.append(m)
        h = h.replace(m, "", 1)
h = h.replace('<meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">', "", 1)
sub("</head><body>", "".join(head_tags) +
    "<script>if ('serviceWorker' in navigator && /^https:/.test(location.protocol)) "
    "navigator.serviceWorker.register('sw.js').catch(function () {});</script>\n</head><body>")

# ---- styles, before the menu markup ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "tourney.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")

# ---- the lane on the front page, above the campaign ----
sub("      <!-- the run -->\n",
    """      <!-- the week-long contest -->
      <div class="mm-lane tourney" style="--c:#FF7A3D">
        <i class="edge"></i>
        <div class="mm-hdr"><span class="nm">TOURNAMENT</span><span class="tag" id="tt-tag">THIS WEEK</span><span class="tt-place" id="tt-place" hidden><b id="tt-place-n"></b><i>PLACE</i></span></div>
        <div class="tt-hots" id="tt-hots" hidden></div>
        <div class="tt-line" id="tt-line">CONNECTING…</div>
        <div class="tt-bled" id="tt-bled" hidden><i>BLED OUT</i><b></b></div>
        <div class="tt-stats" id="tt-stats" hidden>
          <div class="l"><span class="dy"><i>DAY</i><b id="tt-st-day"></b></span><span class="td"><i id="tt-st-k"></i><b id="tt-st-v"></b></span></div>
          <div class="bx"><i id="tt-st-bk"></i><b id="tt-st-bv"></b></div>
        </div>
        <div class="tt-wins" id="tt-lane-days" hidden></div>
        <div class="tt-btns">
          <button type="button" id="tt-play">PLAY</button>
          <button type="button" id="tt-boardbtn">BOARD<i class="tt-dot" hidden></i></button>
        </div>
        <button type="button" class="tt-tree" id="tt-tree" hidden>🎁 OPEN TODAY'S TREE</button>
      </div>
      <!-- the run -->
""")

# ---- play testing folds down to its header; a tap opens it ----
sub('<div class="mm-lane testing" style="--c:#9BE3FB">\n        <i class="edge"></i>\n        <div class="mm-hdr">',
    '<div class="mm-lane testing" id="mm-testing" style="--c:#9BE3FB">\n        <i class="edge"></i>\n'
    '        <div class="mm-hdr" id="mm-testing-hdr" role="button" tabindex="0" aria-expanded="false" aria-controls="mm-games">')
sub('<span class="tag" id="mm-buyin">$20,000 IN CHIPS</span>',
    '<span class="tag" id="mm-buyin">$20,000 IN CHIPS</span><span class="chev" aria-hidden="true">▸</span>')
sub("  paintMenu();\n  /* ---------- sound",
    "  (function () {\n"
    "    var lane = $(\"mm-testing\"), hdr = $(\"mm-testing-hdr\");\n"
    "    function flip() {\n"
    "      var open = lane.classList.toggle(\"open\");\n"
    "      hdr.setAttribute(\"aria-expanded\", open ? \"true\" : \"false\");\n"
    "      if (open) setTimeout(function () { lane.scrollIntoView({ behavior: \"smooth\", block: \"nearest\" }); }, 30);\n"
    "    }\n"
    "    hdr.addEventListener(\"click\", flip);\n"
    "    hdr.addEventListener(\"keydown\", function (e) { if (e.key === \"Enter\" || e.key === \" \") { e.preventDefault(); flip(); } });\n"
    "  })();\n"
    "  paintMenu();\n  /* ---------- sound")

# ---- money wheel: the newest hit on the left, older ones pushed right ----
sub("      r.innerHTML = history.slice(-16).map(function (k) {\n        var S = SYM[k];\n        return '<b style=\"",
    "      r.innerHTML = history.slice(-16).reverse().map(function (k, i) {\n        var S = SYM[k];\n        return '<b' + (i === 0 ? ' class=\"new\"' : '') + ' style=\"")
sub("  .wh-strip b { width: 18px;",
    "  .wh-strip b.new { box-shadow: 0 0 0 2px rgba(245,241,232,.92), 0 0 0 3.5px #141018; }\n  .wh-strip b { width: 18px;")

# ---- plinko's back button shared its id with poker's, so it went nowhere ----
sub('<button class="wayout" id="pk-back" aria-label="Back to other games">',
    '<button class="wayout" id="plk-back" aria-label="Back to other games">')
sub('$("pk-back").addEventListener("click", function () { Plinko.leave(); Shell.show("othermenu"); });',
    '$("plk-back").addEventListener("click", function () { Plinko.leave(); Shell.show("othermenu"); });')

# ---- the front page: chip rain behind glass, the sign in its own gold box ----
sub('  <div class="mm-col">\n    <div class="mm-name">Casino Games</div>\n    <div class="mm-casino">4 THE BOYS</div>\n',
    '  <canvas id="cr-rain" aria-hidden="true"></canvas><div class="cr-vignette"></div>\n'
    '  <div class="mm-col">\n    <div class="mm-sign" data-ver="v' + VERSION + '">\n      <div class="mm-name">Casino Games<span class="mm-ver" id="mm-ver">v' + VERSION + '</span></div>\n'
    '      <div class="mm-casino">4 THE BOYS</div>\n    </div>\n')
sub("  paintMenu();\n  /* ---------- sound",
    (here / "chiprain.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- tournament: the marker is on offer once you are down $4,000 ($1,000 or less) ----
sub("      return this.mode === \"campaign\" && this.getBankroll() < MARKER_OFFER_BELOW && this.canTakeMarker();",
    "      if (TT.on) return this.getBankroll() <= TT_MARKER_AT && this.canTakeMarker();\n"
    "      return this.mode === \"campaign\" && this.getBankroll() < MARKER_OFFER_BELOW && this.canTakeMarker();")
sub("  var MARKER_OFFER_BELOW = 2500;",
    "  var MARKER_OFFER_BELOW = 2500;\n  var TT_MARKER_AT = 1000;   // tournament: down $4,000 from the $5,000 start")

# ---- the phone's Back steps back a page instead of closing the game ----
sub("  paintMenu();\n  /* ---------- sound",
    (here / "backbutton.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- the tables' top line: the tournament says so, rather than "CAMPAIGN · GOAL $∞" ----
sub('sub.textContent = "CAMPAIGN · GOAL $" + fmt(Shell.getGoal());', 'sub.textContent = goalLine();', 2)
sub("? 'CAMPAIGN · GOAL $' + fmt(Shell.getGoal()) + ' · <span", "? goalLine() + ' · <span")
sub("  var Shell = {\n",
    "  function goalLine() {\n"
    "    if (TT.on) { var f = TT.frame ? TT.frame() : null; return \"TOURNAMENT · WEEK \" + ((f && f.week_no) || 1); }\n"
    "    return \"CAMPAIGN · GOAL $\" + fmt(Shell.getGoal());\n"
    "  }\n"
    "  var Shell = {\n")

# ---- Lightning Roulette: an unstruck straight-up pays LIGHTNING_STRAIGHT to 1, not 35 ----
sub("      return (bet.pockets.length === 1 && worn) ? stake * (worn + 1) : stake * (bet.pays + 1);",
    "      if (bet.pockets.length === 1) return stake * ((worn || LIGHTNING_STRAIGHT) + 1);\n"
    "      return stake * (bet.pays + 1);")
sub("    var STRIKE_MULTS = [[50, 38], [100, 30], [200, 15], [300, 9], [400, 5], [500, 3]];",
    "    var STRIKE_MULTS = [[50, 38], [100, 30], [200, 15], [300, 9], [400, 5], [500, 3]];\n"
    "    // what a straight-up pays when it isn't struck: the lightning is paid for out of this\n"
    "    var LIGHTNING_STRAIGHT = 30;")
sub('lightning: ["⚡ LIGHTNING", "STRUCK STRAIGHT UP PAYS 50X TO 500X", "#FFD24D"],',
    'lightning: ["⚡ LIGHTNING", "STRUCK STRAIGHT UP PAYS 50X TO 500X · OTHERS 30 TO 1", "#FFD24D"],')

# ---- overlays ----
sub('<!-- ================= OVERLAYS ================= -->\n',
    '<!-- ================= OVERLAYS ================= -->\n' + (here / "tourney.html").read_text())

# ---- the shell: the tournament's own wallet ----
sub("  var Shell = {\n",
    "  /* Where the tournament keeps score. The anon key is meant to be public. */\n"
    f"  var TT_CONFIG = {{ url: {json.dumps(url)}, key: {json.dumps(key)} }};\n"
    "  var TT = { closed: false, week: \"\", small: false, fun: false };\n"
    "  (function () {\n"
    "    var on = false;\n"
    "    Object.defineProperty(TT, \"on\", { enumerable: true, get: function () { return on; }, set: function (v) { on = !!v; ttRules(); } });\n"
    "  })();\n"
    "  /** The marker for the week being played: a Small Stack week lends $500 and wants $550 back. */\n"
    "  function ttRules() {\n"
    "    var sm = TT.on && TT.small, bl = TT.on && TT.rb, f = (sm || bl) && TT.frame ? TT.frame() : null;\n"
    "    if (bl) {   // Bleed Week: a rebuy is a fresh stack, nothing to pay back, only when you're broke\n"
    "      MARKER_AMOUNT = (f && +f.marker_cash) || 10000; MARKER_INTEREST = -1; TT_MARKER_AT = 4; return;\n"
    "    }\n"
    "    MARKER_AMOUNT = sm ? ((f && f.marker_cash) || 500) : 5000;\n"
    "    MARKER_INTEREST = sm ? (((f && f.marker_owed) || 550) - MARKER_AMOUNT) / MARKER_AMOUNT : 0.5;\n"
    "    TT_MARKER_AT = sm ? 250 : 1000;\n"
    "  }\n"
    "  function wkey(name) { return TT.on ? TT.key(name) : \"ftb.\" + name; }\n"
    "  var Shell = {\n")
sub('getBankroll: function () { return wholeDollars(store.get("ftb.bankroll", CAMPAIGN_START)); },',
    'getBankroll: function () { return wholeDollars(store.get(wkey("bankroll"), CAMPAIGN_START)); },')
sub('setBankroll: function (v) { store.set("ftb.bankroll", wholeDollars(v)); },',
    'setBankroll: function (v) {\n'
    '      if (TT.on && TT.closed) return;\n'
    '      if (TT.on) TT.track(wholeDollars(v) - this.getBankroll());\n'
    '      store.set(wkey("bankroll"), wholeDollars(v));\n'
    '      if (TT.on) TT.changed();\n'
    '    },')
sub('getGoal: function () { return store.get("ftb.goal", CAMPAIGN_GOAL); },',
    'getGoal: function () { return TT.on ? Infinity : store.get("ftb.goal", CAMPAIGN_GOAL); },')
sub('setGoal: function (v) { store.set("ftb.goal", v); },',
    'setGoal: function (v) { if (!TT.on) store.set("ftb.goal", v); },')
sub('var key = store.getStr("ftb.room", "BASEMENT");',
    'var key = store.getStr(wkey("room"), "BASEMENT");')
sub('getDebt: function () { return store.get("ftb.debt", 0); },',
    'getDebt: function () { return store.get(wkey("debt"), 0); },')
sub('setDebt: function (v) { store.set("ftb.debt", v); },',
    'setDebt: function (v) {\n'
    '      if (TT.on && TT.closed) return;\n'
    '      store.set(wkey("debt"), v);\n'
    '      if (TT.on) TT.changed();\n'
    '    },')
sub('store.setStr("ftb.room", room.key);', 'store.setStr(wkey("room"), room.key);')
sub('store.setStr("ftb.room", ROOMS[i].key);', 'store.setStr(wkey("room"), ROOMS[i].key);')
sub('store.setStr("ftb.room", ROOMS[0].key);', 'store.setStr(wkey("room"), ROOMS[0].key);')

# markers: three a week in the tournament, counted whether paid back or not
sub("    canTakeMarker: function () {\n",
    "    canTakeMarker: function () {\n"
    "      if (TT.on && (TT.closed || TT.isOut() || TT.points)) return false;\n")
sub("      if (!this.canTakeMarker()) return;\n      this.setBankroll(this.getBankroll() + MARKER_AMOUNT);\n",
    "      if (!this.canTakeMarker()) return;\n      TT.quiet = true;\n      this.setBankroll(this.getBankroll() + MARKER_AMOUNT);\n      TT.quiet = false;\n")
sub("      this.setDebt(this.getDebt() + MARKER_AMOUNT * (1 + MARKER_INTEREST));\n    },",
    "      this.setDebt(this.getDebt() + MARKER_AMOUNT * (1 + MARKER_INTEREST));\n"
    "      if (TT.on) TT.signMarker();\n    },")
sub("      if (!this.canPayMarker()) return;\n      this.setBankroll(this.getBankroll() - this.getDebt());\n",
    "      if (!this.canPayMarker()) return;\n      TT.quiet = true;\n      this.setBankroll(this.getBankroll() - this.getDebt());\n      TT.quiet = false;\n")
sub("    restartCampaign: function () {\n",
    "    restartCampaign: function () {\n      if (TT.on) return;\n")

# the lobby and the menu
sub("      if (mode) this.mode = mode;\n      var scr = $(\"screen-lobby\");\n",
    "      if (mode) { this.mode = mode; TT.on = false; }\n      var scr = $(\"screen-lobby\");\n"
    "      scr.classList.toggle(\"tourney\", TT.on);\n")
sub("    showMenu: function () { paintMenu(); this.show(\"menu\"); },",
    "    showMenu: function () { TT.on = false; paintMenu(); this.show(\"menu\"); },")
sub('b.addEventListener("click", function () { Shell.mode = "testing"; g.go(); });',
    'b.addEventListener("click", function () { Shell.mode = "testing"; TT.on = false; g.go(); });')
sub('$("mm-other").addEventListener("click", function () { Shell.mode = "testing"; Shell.show("othermenu"); });',
    '$("mm-other").addEventListener("click", function () { Shell.mode = "testing"; TT.on = false; Shell.show("othermenu"); });')
sub("    Shell.mode = \"campaign\";\n    Shell.showFloor();",
    "    Shell.mode = \"campaign\";\n    TT.on = false;\n    Shell.showFloor();")

# busting: a marker while there are any left this week, then out
sub("""        var owed = self.getDebt(), credit = self.canTakeMarker();
""", """        var owed = self.getDebt(), credit = self.canTakeMarker();
        if (TT.on && TT.points) {
          // points week: a busted game is a free rebuy, back to a fresh $10,000
          $("ov-gameover-sub").textContent = "This game's $10,000 is gone. Rebuy and start this game over. The loss doesn't count.";
          $("ov-loan").textContent = "REBUY · FRESH $10,000";
          $("ov-loan-terms").textContent = "free · unlimited · only what you have at midnight counts";
          $("ov-gameover").classList.add("on");
          $("ov-loan").onclick = function () {
            $("ov-gameover").classList.remove("on");
            TT.rebuy();
            if (onDone) onDone();
          };
          return true;
        }
        if (TT.on) {
          var unpaid = TT.unpaid(), max = TT.max();
          if (!credit) TT.knockOut();
          $("ov-gameover-sub").textContent = credit
            ? "The purse is gone. " + (unpaid ? "You're holding " + unpaid + " of " + max + " unpaid markers." : "The house will cover you.")
            : "Broke with " + max + " unpaid markers. You're out for the week.";
          $("ov-loan").textContent = credit
            ? "SIGN MARKER · " + (unpaid + 1) + " OF " + max + " UNPAID"
            : "SEE THE BOARD";
          $("ov-loan-terms").textContent = credit
            ? "$" + fmt(MARKER_AMOUNT * (1 + MARKER_INTEREST)) + " to clear · go broke holding " + max + " unpaid and you're out"
            : "final score " + TT.money(b - owed);
          $("ov-gameover").classList.add("on");
          $("ov-loan").onclick = function () {
            if (credit) self.takeMarker();
            $("ov-gameover").classList.remove("on");
            self.showMenu();
            if (!credit) TT.showBoard();
            if (onDone) onDone();
          };
          return true;
        }
""")

# the lobby's money line, in the tournament
sub("""  function paintRun(id) {
    var bank = Shell.getBankroll(), goal = Shell.getGoal();
    var host = $(id);
""", """  function paintRun(id) {
    var bank = Shell.getBankroll(), goal = Shell.getGoal();
    var host = $(id);
    if (TT.on && TT.points) {
      var fp = TT.frame() || {};
      host.querySelector(".k").textContent = "WEEK " + (fp.week_no || 1) + " · " +
        (fp.day_no === 7 ? "FINAL DAY" : "DAY " + (fp.day_no || 1));
      host.querySelector(".v").textContent = "$10,000";
      host.querySelector(".g").textContent = "A GAME · POINTS";
      return;
    }
    if (TT.on) {
      var f = TT.frame() || {}, owed = Shell.getDebt();
      host.querySelector(".k").textContent = "WEEK " + (f.week_no || 1) + " · " +
        (f.day_no === 7 ? "FINAL DAY" : "DAY " + (f.day_no || 1));
      host.querySelector(".v").textContent = "$" + fmt(bank);
      host.querySelector(".g").textContent = (owed > 0 ? "OWES $" + fmt(owed) + " · " : "") +
        "UNPAID MARKERS " + TT.unpaid() + "/" + TT.max();
      return;
    }
    host.querySelector(".k").textContent = "CAMPAIGN";
""")

# ---- markers at the felt on every raise you are short for ----
# Mini UTH only lent on the river; preflop and flop just greyed the raise out.
sub("""        a.appendChild(actionBtn("CHECK", DIM, check));
        a.appendChild(actionBtn(MU.PLAY[phase] + "X  " + fmt(playCost()), GOLD, raise,
          bankroll < playCost()));""",
"""        a.appendChild(actionBtn("CHECK", DIM, check));
        if (Shell.mode === "campaign" && bankroll < playCost() && Shell.canTakeMarker()) {
          a.appendChild(actionBtn("MARKER +5,000", BRASS, function () {
            Shell.takeMarker();
            bankroll = Shell.getBankroll();
            setMessage("Marker taken — play on");
            renderAll();
          }));
        } else {
          a.appendChild(actionBtn(MU.PLAY[phase] + "X  " + fmt(playCost()), GOLD, raise,
            bankroll < playCost()));
        }""")
# Hold'em lent only when short of every raise; now when short of the big one.
sub('if (Shell.mode === "campaign" && !playChoices().length && Shell.canTakeMarker()) {',
    'if (Shell.mode === "campaign" && playChoices().length < PLAY_OPTIONS[street()].length && Shell.canTakeMarker()) {')

# ---- KIRBY: three-card guts with a dummy hand, the sixth poker table ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "kirby.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "kirby.html").read_text() + '<!-- ================= SETTINGS ================= -->')
sub("""        <span class="pk-txt"><span class="nm">I LUV SUITS</span><span class="l1">SEVEN CARDS · LONGEST FLUSH</span><span class="l2">1X · 2X · 3X</span></span>
        <span class="pk-play">PLAY</span>
      </button>""",
"""        <span class="pk-txt"><span class="nm">I LUV SUITS</span><span class="l1">SEVEN CARDS · LONGEST FLUSH</span><span class="l2">1X · 2X · 3X</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-kirby" style="--c:#FF9A3D" aria-label="Kirby — play">
        <img src="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjM0IDIgMTE2IDExOCI+CjxkZWZzPjxsaW5lYXJHcmFkaWVudCBpZD0iZyIgeDE9IjAiIHkxPSIwIiB4Mj0iMCIgeTI9IjEiPjxzdG9wIG9mZnNldD0iMCIgc3RvcC1jb2xvcj0iI0ZGQjI1RSIvPjxzdG9wIG9mZnNldD0iMSIgc3RvcC1jb2xvcj0iI0UwNkExMiIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPgo8ZyB0cmFuc2Zvcm09InRyYW5zbGF0ZSg5MiA2NikiPgo8ZyB0cmFuc2Zvcm09InJvdGF0ZSgtMjApIHRyYW5zbGF0ZSgtMjIgLTQwKSI+PHJlY3Qgd2lkdGg9IjQ0IiBoZWlnaHQ9IjY0IiByeD0iNiIgZmlsbD0iI0ZBRjZFQyIgc3Ryb2tlPSIjMDAwIiBzdHJva2Utb3BhY2l0eT0iLjM1Ii8+PHRleHQgeD0iNyIgeT0iMTciIGZvbnQtZmFtaWx5PSJHZW9yZ2lhLHNlcmlmIiBmb250LXNpemU9IjE0IiBmb250LXdlaWdodD0iNzAwIiBmaWxsPSIjMWExYTFhIj5LPC90ZXh0Pjx0ZXh0IHg9IjIyIiB5PSI0NCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1zaXplPSIyMiIgZmlsbD0iIzFhMWExYSI+JiM5ODI0OzwvdGV4dD48L2c+CjxnIHRyYW5zZm9ybT0icm90YXRlKDIwKSB0cmFuc2xhdGUoLTIyIC00MCkiPjxyZWN0IHdpZHRoPSI0NCIgaGVpZ2h0PSI2NCIgcng9IjYiIGZpbGw9IiNGQUY2RUMiIHN0cm9rZT0iIzAwMCIgc3Ryb2tlLW9wYWNpdHk9Ii4zNSIvPjx0ZXh0IHg9IjciIHk9IjE3IiBmb250LWZhbWlseT0iR2VvcmdpYSxzZXJpZiIgZm9udC1zaXplPSIxNCIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iI0M4MTAyRSI+SzwvdGV4dD48dGV4dCB4PSIyMiIgeT0iNDQiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGZvbnQtc2l6ZT0iMjIiIGZpbGw9IiNDODEwMkUiPiYjOTgyOTs8L3RleHQ+PC9nPgo8ZyB0cmFuc2Zvcm09InRyYW5zbGF0ZSgtMjIgLTQ0KSI+PHJlY3Qgd2lkdGg9IjQ0IiBoZWlnaHQ9IjY0IiByeD0iNiIgZmlsbD0idXJsKCNnKSIgc3Ryb2tlPSIjMDAwIiBzdHJva2Utb3BhY2l0eT0iLjQiLz48cmVjdCB4PSI1IiB5PSI1IiB3aWR0aD0iMzQiIGhlaWdodD0iNTQiIHJ4PSI0IiBmaWxsPSJub25lIiBzdHJva2U9IiNGRkYzRTAiIHN0cm9rZS1vcGFjaXR5PSIuNyIgc3Ryb2tlLXdpZHRoPSIxLjUiLz48dGV4dCB4PSIyMiIgeT0iNDIiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGZvbnQtZmFtaWx5PSJHZW9yZ2lhLHNlcmlmIiBmb250LXNpemU9IjI2IiBmb250LXdlaWdodD0iNzAwIiBmaWxsPSIjRkZGM0UwIj4/PC90ZXh0PjwvZz4KPC9nPjwvc3ZnPg==" alt="">
        <span class="pk-txt"><span class="nm">KIRBY</span><span class="l1">THREE CARDS · HOLD OR DROP</span><span class="l2">BEAT KIRBY · TAKE THE POT</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub('<div class="pk-head"><b>POKER</b><span id="pk-sign">FIVE TABLES</span></div>',
    '<div class="pk-head"><b>POKER</b><span id="pk-sign">SIX TABLES</span></div>')
sub("  paintMenu();\n  /* ---------- sound",
    (here / "kirby.js").read_text() + "  paintMenu();\n  /* ---------- sound")

sub('{ nm: "POKER",     sub: "5",', '{ nm: "POKER",     sub: "6",')

sub('{ nm: "POKER",     sub: "6",', '{ nm: "POKER",     sub: "7",')   # the Play Testing panel lists Pai Gow too
# ---- PAI GOW POKER: seven cards set into two hands. Campaign and Play Testing only; the tournament hides it ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "paigow.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "paigow.html").read_text() + '<!-- ================= SETTINGS ================= -->')
sub("""        <span class="pk-txt"><span class="nm">KIRBY</span><span class="l1">THREE CARDS · HOLD OR DROP</span><span class="l2">BEAT KIRBY · TAKE THE POT</span></span>
        <span class="pk-play">PLAY</span>
      </button>""",
"""        <span class="pk-txt"><span class="nm">KIRBY</span><span class="l1">THREE CARDS · HOLD OR DROP</span><span class="l2">BEAT KIRBY · TAKE THE POT</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-paigow" style="--c:#E24B5B" aria-label="Pai Gow Poker — play">
        <img src="data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "pk-paigow.webp").read_bytes()).decode() + """" alt="">
        <span class="pk-txt"><span class="nm">PAI GOW</span><span class="l1">FACE UP · SET TWO HANDS</span><span class="l2">NO COMMISSION · JOKER IN THE DECK</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "paigow.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# the slot's lettering
sub("</head><body>", '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Teko:wght@500;600;700&display=swap">\n</head><body>')

# ---- CHAIN REACTION: the disc golf slot, on the Play Testing panel only ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "chain.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "chain.html").read_text() + '<!-- ================= SETTINGS ================= -->')
sub("""          <span class="l2">CASH OUT WHEN YOU LIKE</span>
        </span>
        <span class="play">PLAY</span>
      </button>
    </div>""",
"""          <span class="l2">CASH OUT WHEN YOU LIKE</span>
        </span>
        <span class="play">PLAY</span>
      </button>
      <button class="cm-plate" id="om-chain" style="--c:#6BF08A; display:none" aria-label="Chain Reaction slot, play testing only">
        <span class="art"><svg viewBox="0 0 102 78" xmlns="http://www.w3.org/2000/svg"><defs><radialGradient id="omcbg" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="#16402A"/><stop offset="1" stop-color="#04100A"/></radialGradient><radialGradient id="omcg" cx=".4" cy=".3" r=".75"><stop offset="0" stop-color="#FFF7CF"/><stop offset=".45" stop-color="#FFD255"/><stop offset="1" stop-color="#A86F0C"/></radialGradient><linearGradient id="omcf" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFE7A1"/><stop offset=".5" stop-color="#8A6A1F"/><stop offset="1" stop-color="#F4D27C"/></linearGradient></defs><rect width="102" height="78" fill="url(#omcbg)"/><rect x="7" y="13" width="88" height="52" rx="8" fill="#06100B" stroke="url(#omcf)" stroke-width="2.5"/><rect x="12" y="18" width="24" height="42" rx="4" fill="#123222"/><rect x="39" y="18" width="24" height="42" rx="4" fill="#123222"/><rect x="66" y="18" width="24" height="42" rx="4" fill="#123222"/><ellipse cx="24" cy="40" rx="10" ry="5.5" fill="#E8457F"/><ellipse cx="24" cy="38" rx="10" ry="5.5" fill="#FF7FAF"/><circle cx="51" cy="39" r="10" fill="url(#omcg)" stroke="#6E4A06" stroke-width="1"/><text x="51" y="42.5" text-anchor="middle" font-family="Arial Black, Arial" font-weight="900" font-size="8" fill="#5A3A00">ACE</text><path d="M78 27 l7 10 h-4 l6 9 h-18 l6 -9 h-4z" fill="#2E9E57"/><rect x="76.5" y="46" width="3" height="5" fill="#7A5232"/><path d="M10 39 h82" stroke="#FFD866" stroke-width="1.5" opacity=".8"/></svg></span>
        <span class="txt">
          <span class="nm">CHAIN REACTION</span>
          <span class="l1">DISC GOLF · HOLD &amp; SPIN · 25 LINES</span>
          <span class="l2">PLAY TESTING ONLY · FILL 15 FOR THE ACE</span>
        </span>
        <span class="play">PLAY</span>
      </button>
    </div>""")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "chain.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- HIGH OR LOW: nine piles, call each card higher or lower. Campaign and Play Testing; the tournament hides it ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "highlow.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "highlow.html").read_text() + '<!-- ================= SETTINGS ================= -->')
_HLART = ('<svg viewBox="0 0 102 78" xmlns="http://www.w3.org/2000/svg"><defs><radialGradient id="omhlbg" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="#0E2A40"/><stop offset="1" stop-color="#030A12"/></radialGradient></defs>'
          '<rect width="102" height="78" fill="url(#omhlbg)"/>'
          '<g transform="translate(14 14) rotate(-10)"><rect width="30" height="44" rx="4" fill="#FAF6EC" stroke="#000" stroke-opacity=".4"/><text x="5" y="13" font-family="Georgia,serif" font-weight="700" font-size="11" fill="#C8102E">7</text><text x="15" y="31" text-anchor="middle" font-size="15" fill="#C8102E">&#9829;</text></g>'
          '<g transform="translate(58 12) rotate(9)"><rect width="30" height="44" rx="4" fill="#0A0507" stroke="#35C8FF" stroke-width="1.5"/><text x="15" y="29" text-anchor="middle" font-family="Arial Black,Arial" font-weight="900" font-size="16" fill="#35C8FF">?</text></g>'
          '<path d="M51 26 l7 9 h-4.5 v9 h-5 v-9 H44Z" fill="#57E06A"/><path d="M51 70 l7 -9 h-4.5 v-9 h-5 v9 H44Z" fill="#FF6B6B"/></svg>')
sub("""          <span class="l2">CASH OUT WHEN YOU LIKE</span>
        </span>
        <span class="play">PLAY</span>
      </button>
      <button class="cm-plate" id="om-chain\"""", """          <span class="l2">CASH OUT WHEN YOU LIKE</span>
        </span>
        <span class="play">PLAY</span>
      </button>
      <button class="cm-plate" id="om-highlow" style="--c:#35C8FF" aria-label="High or Low — play">
        <span class="art">""" + _HLART + """</span>
        <span class="txt">
          <span class="nm">HIGH OR LOW</span>
          <span class="l1">NINE PILES · CALL EVERY CARD</span>
          <span class="l2">PAID FROM 12 RIGHT · TIE BET ON ANY FLIP</span>
        </span>
        <span class="play">PLAY</span>
      </button>
      <button class="cm-plate" id="om-chain\"""")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "highlow.js").read_text() + "  paintMenu();\n  /* ---------- sound")


# ---- 3 SHOT POKER: two cards, three shots, raise or fold. Campaign and Play Testing; the tournament hides it ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "threeshot.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "threeshot.html").read_text() + '<!-- ================= SETTINGS ================= -->')
sub("""        <span class="pk-txt"><span class="nm">PAI GOW</span><span class="l1">FACE UP · SET TWO HANDS</span><span class="l2">NO COMMISSION · JOKER IN THE DECK</span></span>
        <span class="pk-play">PLAY</span>
      </button>""",
"""        <span class="pk-txt"><span class="nm">PAI GOW</span><span class="l1">FACE UP · SET TWO HANDS</span><span class="l2">NO COMMISSION · JOKER IN THE DECK</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-threeshot" style="--c:#29E0C0" aria-label="3 Shot Poker — play">
        <img src="data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "pk-threeshot.webp").read_bytes()).decode() + """" alt="">
        <span class="pk-txt"><span class="nm">3 SHOT POKER</span><span class="l1">TWO CARDS · THREE SHOTS</span><span class="l2">RAISE OR FOLD · 5 SHOT BONUS</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub('{ nm: "POKER",     sub: "7",', '{ nm: "POKER",     sub: "8",')
sub("  paintMenu();\n  /* ---------- sound",
    (here / "threeshot.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- BREAKOUT BLACKJACK: back the player or the dealer. Campaign and Play Testing; the tournament hides it ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "breakout.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "breakout.html").read_text() + '<!-- ================= SETTINGS ================= -->')
_BOART = (here / "breakout-art.svg").read_text()   # the same neon-outline look as the other three blackjack tables
sub("""          <span class="l2">PUSH 22 · PAIR SQUARE</span>
        </span>
        <span class="play">PLAY</span>
      </button>""", """          <span class="l2">PUSH 22 · PAIR SQUARE</span>
        </span>
        <span class="play">PLAY</span>
      </button>
      <button class="bjm-plate" id="bjm-breakout" style="--c:#FF8A1F" aria-label="Breakout Blackjack — play">
        <span class="art">""" + _BOART + """</span>
        <span class="txt">
          <span class="nm">BREAKOUT</span>
          <span class="l1">BACK PLAYER OR DEALER</span>
          <span class="l2">BUST BONUS · SUPER TIE</span>
        </span>
        <span class="play">PLAY</span>
      </button>""")
sub('{ nm: "BLACKJACK", sub: "3",', '{ nm: "BLACKJACK", sub: "4",')
sub('<span class="sub">THREE WAYS TO PLAY IT</span>', '<span class="sub" id="bjm-sub">THREE WAYS TO PLAY IT</span>')
sub("  paintMenu();\n  /* ---------- sound",
    (here / "breakout.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- the OTHER GAMES bar in the lobby gets a picture like the rest: half money wheel, half mines ----
sub("""    { key: "other", c: "#F2EEE6", name: "OTHER GAMES", tables: 5,
      meta: "KENO · MONEY WHEEL · SIC BO · PLINKO · MINES", plain: true,
      art: "data:image/svg+xml;utf8," + encodeURIComponent(KENO_ART),""",
"""    { key: "other", c: "#F2EEE6", name: "OTHER GAMES", tables: 6,
      meta: "KENO · WHEEL · MINES · HIGH OR LOW & MORE",
      art: "data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "other_games.webp").read_bytes()).decode() + """",""")
sub("  .mm-other { margin-top: 12px; height: 64px; }",
    "  .mm-other { margin-top: 12px; height: 64px; }\n  .st-tab[aria-label=\"OTHER GAMES\"] img { border-radius: 9px; object-fit: cover; height: 62px; width: 104px; margin-left: 4px;\n"
    "    -webkit-mask-image: radial-gradient(120% 120% at 50% 50%, #000 55%, transparent 100%); mask-image: radial-gradient(120% 120% at 50% 50%, #000 55%, transparent 100%); }")

sub('    $("st-hero").src = r.art;', '    $("st-hero").src = r.art;\n    $("st-hero").classList.toggle("oth", r.key === "other");   // the picture with square edges: faded in')
sub("  .mm-other { margin-top: 12px; height: 64px; }\n", "  .mm-other { margin-top: 12px; height: 64px; }\n  #st-hero.oth { border-radius: 14px; -webkit-mask-image: radial-gradient(100% 100% at 50% 50%, #000 50%, transparent 100%); mask-image: radial-gradient(100% 100% at 50% 50%, #000 50%, transparent 100%); }\n")

# ---- the Play Testing panel's OTHER GAMES bar: the wheel on one side, mines on the other, the name in the middle ----
_b64 = lambda f: __import__("base64").b64encode((here / "art" / f).read_bytes()).decode()
sub('<button class="st-tab plain mm-other" id="mm-other" type="button" aria-label="OTHER GAMES, free play" style="--c:#F2EEE6"><i></i><b>OTHER GAMES</b>',
    '<button class="st-tab mm-other" id="mm-other" type="button" aria-label="OTHER GAMES, free play" style="--c:#F2EEE6"><i></i>'
    '<img class="mm-oa l" alt="" src="data:image/webp;base64,' + _b64("other_wheel.webp") + '"><b>OTHER GAMES</b>'
    '<img class="mm-oa r" alt="" src="data:image/webp;base64,' + _b64("other_mines.webp") + '">')
sub("  #st-hero.oth {", "  .mm-other { padding: 0; gap: 0; }\n  .mm-other b { flex: 1; text-align: center; white-space: nowrap; }\n"
    "  .mm-other .mm-oa { width: 78px; height: 100%; object-fit: cover; opacity: 1; flex: none; }\n"
    "  .mm-other .mm-oa.l { -webkit-mask-image: linear-gradient(90deg, #000 55%, transparent); mask-image: linear-gradient(90deg, #000 55%, transparent); }\n"
    "  .mm-other .mm-oa.r { -webkit-mask-image: linear-gradient(270deg, #000 55%, transparent); mask-image: linear-gradient(270deg, #000 55%, transparent); }\n  #st-hero.oth {")

# ---- Plinko: 4TB pays a touch more. The two 0.3x bins next to the middle pay 0.32x: back 99.7%, was 98.7% ----
sub("      BOYS: [175, 25, 4, 2, 1, 0.3, 0.2, 0.2, 0.3, 1, 2, 4, 25, 175]",
    "      BOYS: [175, 25, 4, 2, 1, 0.32, 0.2, 0.2, 0.32, 1, 2, 4, 25, 175]")

# ---- Plinko 4TB: a free ball that lands in a gold bin again draws another multiplier, and they stack (capped at 10,000x).
#      The draw is weighted lower so the board still pays back about 99.8% ----
sub("    var RAIN_MULTS = [[2, 394], [3, 200], [5, 150], [10, 120], [25, 80], [50, 38], [100, 18]];",
    "    var RAIN_MULTS = [[2, 448], [3, 220], [5, 150], [10, 110], [25, 45], [50, 18], [100, 9]];")
sub("""      if (ball.rain === 0 && isRainBin(ball.risk, bin)) {
        var m0 = rainMult(); lastPaid = false; msgText = "4TB! " + m0 + "X ON A FREE BALL";""",
    """      if (isRainBin(ball.risk, bin)) {
        var m0 = rainMult(), again = ball.rain > 0;
        m0 = Math.min(10000, (again ? ball.rain : 1) * m0);
        lastPaid = false; msgText = again ? "4TB AGAIN! NOW " + m0 + "X ON A FREE BALL" : "4TB! " + m0 + "X ON A FREE BALL";""")

# ---- Plinko: a bin under 1x shows one decimal (0.32 pays 0.32, shows 0.3) ----
sub('    function label(m) { return m + "x"; }', '    function shown(m) { return m < 1 ? String(Math.round(m * 10) / 10) : String(m); }\n    function label(m) { return shown(m) + "x"; }')
sub('gold = isRainBin(risk, k), lb = String(m[k]);', 'gold = isRainBin(risk, k), lb = shown(m[k]);')

# ---- Destroyer: no "shake below · cross to fire" text on the tray line ----
sub('      if (guide) guide.textContent = "shake below · cross to fire";', '      if (guide) guide.style.display = "none";')

# ---- Destroyer: the shots are little missiles (blacked out once fired), and no "Fire — 4 shots in the rack" line ----
sub("""        shots += '<span class="pip' + (i < lives ? "" : " spent") + '"></span>';""",
    """        shots += '<span class="pip msl' + (i < lives ? "" : " spent") + '"><svg viewBox="0 0 10 26"><path d="M5 0 C8 3 8 7 8 9 L8 19 L10 23 L10 26 L7 23 L3 23 L0 26 L0 23 L2 19 L2 9 C2 7 2 3 5 0Z"/><rect x="2" y="9" width="6" height="2"/></svg></span>';""")
sub('      setMessage("Fire — " + DZ.LIVES + " shots in the rack");\n      renderAll();', '      setMessage("");\n      renderAll();')
sub("  .dz-status .pip.spent { background: rgba(255,255,255,.2); }",
    "  .dz-status .pip.spent { background: rgba(255,255,255,.2); }\n"
    "  .dz-status .pip.msl { width: 9px; height: 22px; border-radius: 0; background: none; box-shadow: none; display: inline-block; }\n"
    "  .dz-status .pip.msl svg { width: 100%; height: 100%; display: block; overflow: visible; }\n"
    "  .dz-status .pip.msl path { fill: #FFD24D; filter: drop-shadow(0 0 3px rgba(255,210,77,.6)); }\n"
    "  .dz-status .pip.msl rect { fill: #FF3B4D; }\n"
    "  .dz-status .pip.msl.spent path { fill: #111; stroke: rgba(255,255,255,.25); stroke-width: .8; filter: none; }\n"
    "  .dz-status .pip.msl.spent rect { fill: #222; }")

# ---- the loading screen: first thing in the page, so it shows while the rest of the game comes down ----
_bootHtml = (here / "boot.html").read_text().replace("/*BOOTLOGO*/", __import__("base64").b64encode((here / "art" / "boot_logo.webp").read_bytes()).decode())
sub("</head><body>", "</head><body>\n" + _bootHtml + "\n")

# ---- Destroyer: the 3 missiles you can still buy sit in a little RESERVES box beside the shots ----
sub('      <div class="dz-board" id="dz-board"></div>',
    '      <div class="dz-boardwrap"><div class="dz-board" id="dz-board"></div><span class="dz-res"><b>RESERVES</b><span id="dz-res"></span></span></div>')
sub('      setMessage("Out of shells — one more missile?");', '      setMessage(""); $("dz-resmsg").textContent = "Out of shells\\nBuy 1 from reserves?";')
sub('        <span class="lbl">SHOTS</span><span id="dz-shots"></span>', '        <span class="dz-resmsg" id="dz-resmsg"></span>\n        <span class="lbl">SHOTS</span><span id="dz-shots"></span>')
sub('    function renderStatus() {\n', '    function renderStatus() {\n      if (phase !== "offer" && $("dz-resmsg")) $("dz-resmsg").textContent = "";\n      $("dz-tray").classList.toggle("locked", phase === "offer");   // out of missiles: no rolling till one is bought\n')
sub('    var tray = null;\n    function ensureTray() {', '    var tray = null;\n    // locked tray: a touch on the dice goes nowhere\n    $("dz-tray").addEventListener("pointerdown", function (e) { if ($("dz-tray").classList.contains("locked")) { e.stopPropagation(); e.preventDefault(); } }, true);\n    function ensureTray() {')
sub('      $("dz-shots").innerHTML = shots;\n',
    """      $("dz-shots").innerHTML = shots;
      var res = "";
      for (var r = 0; r < 3; r++) res += '<span class="pip msl' + (r < 3 - missilesBought ? "" : " spent") + '"><svg viewBox="0 0 10 26"><path d="M5 0 C8 3 8 7 8 9 L8 19 L10 23 L10 26 L7 23 L3 23 L0 26 L0 23 L2 19 L2 9 C2 7 2 3 5 0Z"/><rect x="2" y="9" width="6" height="2"/></svg></span>';
      $("dz-res").innerHTML = res;
""")
sub("  .dz-status .pip.msl.spent rect { fill: #222; }",
    "  .dz-status .pip.msl.spent rect { fill: #222; }\n"
    "  .dz-boardwrap { position: relative; width: 100%; max-width: 380px; }\n"
    "  .dz-boardwrap .dz-res { position: absolute; left: 7.4%; top: 90.2%; transform: translate(-50%, -50%); z-index: 2; }\n"
    "  #dz-tray.locked .dt-field { pointer-events: none; opacity: .4; filter: grayscale(.6); transition: opacity .25s; }\n"
    "  .dz-status { position: relative; width: 100%; box-sizing: border-box; justify-content: flex-end; padding-right: 6px; }\n"
    "  .dz-resmsg { position: absolute; left: 4px; top: 50%; transform: translateY(-50%); white-space: pre-line; text-align: left;\n"
    "    font-style: italic; font-weight: 600; font-size: 12.5px; line-height: 1.25; color: rgba(245,241,232,.92); }\n"
    "  .dz-res { position: relative; display: inline-flex; align-items: center; padding: 9px 4px 3px; border: 1px solid rgba(232,193,105,.55); border-radius: 6px; background: rgba(0,0,0,.3); }\n"
    "  .dz-res b { position: absolute; top: -6px; left: 50%; transform: translateX(-50%); padding: 0 3px; background: #14030B; font: 900 7px/1 system-ui, sans-serif; letter-spacing: .14em; color: #E8C169; white-space: nowrap; }\n"
    "  .dz-res .pip.msl { display: inline-block; width: 7px; height: 17px; margin: 0 1.5px; vertical-align: middle; }\n"
    "  .dz-res .pip.msl svg { width: 100%; height: 100%; display: block; overflow: visible; }\n"
    "  .dz-res .pip.msl path { fill: #FFD24D; filter: drop-shadow(0 0 3px rgba(255,210,77,.6)); }\n"
    "  .dz-res .pip.msl rect { fill: #FF3B4D; }\n"
    "  .dz-res .pip.msl.spent path { fill: #111; stroke: rgba(255,255,255,.25); stroke-width: .8; filter: none; }\n"
    "  .dz-res .pip.msl.spent rect { fill: #222; }")

# ---- Destroyer: a miss is a missile falling out of the sky into the water, then a splash ----
sub("""    function impact(row, col) {
      // A settle that lands after the hand is over — a stray flick during the
      // pause — must not fire a phantom shot or settle the hand twice.
      if (phase !== "targeting" || lives <= 0) return;""", """    var fxBusy = false;
    /** The roll homes in: the row lights up square by square from column 1, the column from A up,
        both meeting on the called square, then [done]. */
    function sweepTo(row, col, done, onShip) {
      var host = $("dz-board"), r = host.getBoundingClientRect(), STEP = 215;
      var w = CELL_W / 100 * r.width, h = CELL_H / 100 * r.height;
      function lightAt(rr, cc, last) {
        var x = r.left + cellPct(cc + 0.5, "x") / 100 * r.width, y = r.top + cellPct(rr + 0.5, "y") / 100 * r.height;
        var e = document.createElement("div");
        e.className = "dz-sweep" + (last ? " lock" : "");
        e.style.cssText = "left:" + (x - w / 2) + "px;top:" + (y - h / 2) + "px;width:" + w + "px;height:" + h + "px";
        document.body.appendChild(e);
        setTimeout(function () { e.remove(); }, last ? 1600 : 1300);
      }
      var steps = Math.max(col + 1, row + 1);
      // the lock-on: three quick beeps and a held one, the held one landing as the square locks
      if (onShip) setTimeout(function () { playClip(DZ_LOCK, 1, 0, 0.22); }, Math.max(0, (steps - 1) * STEP - 270));   // only a ship gets locked on to
      for (var i = 0; i < steps; i++) (function (k) {
        setTimeout(function () {
          var last = k === steps - 1;
          if (k <= col && !(k === col && !last)) lightAt(row, k, k === col);           // along the row, from column 1
          var rr = k;                                                                  // down the column, from A at the top
          if (rr < row) lightAt(rr, col, false);
          if (last && k > col) lightAt(row, col, true);
        }, k * STEP);
      })(i);
      setTimeout(done, (steps - 1) * STEP + 450);
    }
    // real recordings (from Zero-K's sound library): the missile coming in, then water or a hit
    var DZ_WHOOSH = new Audio("data:audio/mpeg;base64,""" + __import__("base64").b64encode((here / "sfx" / "dz_whoosh.mp3").read_bytes()).decode() + """"),
        DZ_SPLASH = new Audio("data:audio/mpeg;base64,""" + __import__("base64").b64encode((here / "sfx" / "dz_splash.mp3").read_bytes()).decode() + """"),
        DZ_LOCK = new Audio("data:audio/mpeg;base64,""" + __import__("base64").b64encode((here / "sfx" / "dz_lock.mp3").read_bytes()).decode() + """"),
        DZ_BOOM = new Audio("data:audio/mpeg;base64,""" + __import__("base64").b64encode((here / "sfx" / "dz_boom.mp3").read_bytes()).decode() + """");
    /** A missile drops onto the cell from above and splashes; [hit] fires at the moment it lands. */
    function missileFx(row, col, hit, boom) {
      var host = $("dz-board"), r = host.getBoundingClientRect();
      var x = r.left + cellPct(col + 0.5, "x") / 100 * r.width, y = r.top + cellPct(row + 0.5, "y") / 100 * r.height;
      var cw = CELL_W / 100 * r.width;
      var fx = document.createElement("div");
      fx.className = "dz-mfx" + (boom ? " boom" : "");
      fx.style.cssText = "left:" + x + "px;top:" + y + "px;--cw:" + cw + "px;--fall:" + Math.round(y + cw * 1.2) + "px";
      fx.innerHTML = '<i class="m"><svg viewBox="0 0 20 60"><defs><linearGradient id="dzmg" x1="0" x2="1"><stop offset="0" stop-color="#7d8696"/><stop offset=".45" stop-color="#e9edf3"/><stop offset="1" stop-color="#59616f"/></linearGradient></defs>' +
        '<path d="M10 60 C15 54 15 48 15 44 L15 12 L19 6 L19 0 L14 4 L6 4 L1 0 L1 6 L5 12 L5 44 C5 48 5 54 10 60Z" fill="url(#dzmg)" stroke="#2a2f38" stroke-width="1"/>' +
        '<rect x="5" y="40" width="10" height="3" fill="#FF3B4D"/><path d="M6 2 L10 -18 L14 2Z" fill="#FFB43A" opacity=".9"/><path d="M7.5 1 L10 -10 L12.5 1Z" fill="#fff6c8"/></svg></i>' +
        (boom ? '<i class="flash"></i><i class="fire"></i><i class="fire f2"></i><i class="smoke"></i><i class="smoke s2"></i>' +
          Array.from({ length: 12 }, function (_, i) { var a = i / 12 * 6.283 + Math.random() * .4; return '<i class="spark" style="--dx:' + (Math.cos(a) * (0.7 + Math.random() * 0.5)).toFixed(2) + ';--dy:' + (Math.sin(a) * (0.7 + Math.random() * 0.5)).toFixed(2) + '"></i>'; }).join("")
        : '<i class="ring"></i><i class="ring r2"></i><i class="col"></i>') +
        Array.from({ length: boom ? 0 : 10 }, function (_, i) { var a = i / 10 * 6.283; return '<i class="drop" style="--dx:' + (Math.cos(a) * (0.55 + Math.random() * 0.35)).toFixed(2) + ';--dy:' + (Math.sin(a) * (0.45 + Math.random() * 0.3) - 0.35).toFixed(2) + '"></i>'; }).join("");
      document.body.appendChild(fx);
      playClip(DZ_WHOOSH, 1, 0, 0.3);
      setTimeout(function () { playClip(boom ? DZ_BOOM : DZ_SPLASH, 1, 0, boom ? 0.55 : 0.5); fx.classList.add("splash"); hit(); }, 600);
      if (boom) setTimeout(function () { var b = document.querySelector("#screen-destroyer .dz-board"); if (b) { b.classList.remove("dz-shake"); void b.offsetWidth; b.classList.add("dz-shake"); } }, 600);
      setTimeout(function () { fx.remove(); }, boom ? 2000 : 1800);
    }
    function impact(row, col) {
      // A settle that lands after the hand is over — a stray flick during the
      // pause — must not fire a phantom shot or settle the hand twice.
      if (phase !== "targeting" || lives <= 0 || fxBusy) return;
      var cellQ = row * DZ.GRID + col;
      var onQ = fleet.some(function (ship) { return ship.indexOf(cellQ) >= 0; });
      if (!arguments[2] && (!onQ || !hitSet[cellQ])) {
        fxBusy = true;
        lastRoll = [row, col]; renderBoard();
        sweepTo(row, col, function () { missileFx(row, col, function () { fxBusy = false; impact(row, col, true); }, onQ); }, onQ);
        return;
      }""")
sub("  .dz-status .pip.msl.spent rect { fill: #222; }",
    "  .dz-status .pip.msl.spent rect { fill: #222; }\n"
    "  .dz-sweep { position: fixed; z-index: 39; pointer-events: none; border-radius: 6px; background: rgba(255,210,77,.55); box-shadow: 0 0 14px rgba(255,210,77,.85), inset 0 0 0 2px #FFE27A;\n"
    "    animation: dzSweep 1.3s ease-out forwards; }\n"
    "  .dz-sweep.lock { background: rgba(255,210,77,.7); box-shadow: 0 0 22px rgba(255,210,77,1), inset 0 0 0 3px #fff6c8; animation: dzLock 1.6s ease-out forwards; }\n"
    "  @keyframes dzSweep { 0% { opacity: 1; } 100% { opacity: 0; } }\n"
    "  @keyframes dzLock { 0% { opacity: 1; transform: scale(1.12); } 25% { transform: scale(1); } 100% { opacity: 0; } }\n"
    "  .dz-mfx { position: fixed; width: 0; height: 0; z-index: 40; pointer-events: none; }\n"
    "  .dz-mfx .m { position: absolute; left: calc(var(--cw) * -.2); top: calc(var(--cw) * -1.2); width: calc(var(--cw) * .4); height: calc(var(--cw) * 1.2); transform-origin: 50% 100%;\n"
    "    animation: dzMDrop .6s cubic-bezier(.45,0,.95,.75) both; filter: drop-shadow(0 6px 6px rgba(0,0,0,.55)); }\n"
    "  .dz-mfx .m svg { width: 100%; height: 100%; display: block; overflow: visible; }\n"
    "  @keyframes dzMDrop { from { transform: translateY(calc(-1 * var(--fall))) scale(1.5); } to { transform: translateY(0) scale(.6); } }\n"
    "  .dz-mfx.splash .m { display: none; }\n"
    "  .dz-mfx .ring { position: absolute; left: 0; top: 0; width: var(--cw); height: var(--cw); margin: calc(var(--cw) * -.5); border-radius: 50%; box-shadow: 0 0 10px rgba(180,225,255,.8);\n"
    "    border: 3px solid rgba(220,240,255,.95); opacity: 0; transform: scale(.1); }\n"
    "  .dz-mfx.splash .ring { animation: dzRing .8s ease-out forwards; }\n"
    "  .dz-mfx.splash .ring.r2 { animation-delay: .14s; border-width: 2px; }\n"
    "  @keyframes dzRing { 0% { opacity: 1; transform: scale(.15); } 100% { opacity: 0; transform: scale(1.35); } }\n"
    "  .dz-mfx .col { position: absolute; left: calc(var(--cw) * -.16); bottom: 0; width: calc(var(--cw) * .32); height: 0; border-radius: 50% 50% 20% 20%;\n"
    "    background: linear-gradient(to top, rgba(170,215,255,.95), rgba(255,255,255,.9) 70%, rgba(255,255,255,0)); opacity: 0; }\n"
    "  .dz-mfx.splash .col { animation: dzCol .6s ease-out forwards; }\n"
    "  @keyframes dzCol { 0% { opacity: 1; height: 0; } 40% { opacity: 1; height: calc(var(--cw) * .9); } 100% { opacity: 0; height: calc(var(--cw) * .5); } }\n"
    "  .dz-mfx.boom .m { animation-duration: .6s; }\n"
    "  .dz-mfx .flash { position: absolute; left: 0; top: 0; width: calc(var(--cw) * 2.4); height: calc(var(--cw) * 2.4); margin: calc(var(--cw) * -1.2); border-radius: 50%; opacity: 0;\n"
    "    background: radial-gradient(circle, #fff 0, #fff6c8 18%, rgba(255,180,58,.75) 38%, rgba(255,64,40,0) 70%); }\n"
    "  .dz-mfx.splash .flash { animation: dzFlash .45s ease-out forwards; }\n"
    "  @keyframes dzFlash { 0% { opacity: 1; transform: scale(.2); } 30% { opacity: 1; transform: scale(1); } 100% { opacity: 0; transform: scale(1.15); } }\n"
    "  .dz-mfx .fire { position: absolute; left: 0; top: 0; width: var(--cw); height: var(--cw); margin: calc(var(--cw) * -.5); border-radius: 50%; opacity: 0;\n"
    "    background: radial-gradient(circle at 50% 55%, #fff3b0 0, #FFB43A 30%, #FF4D1A 55%, rgba(120,20,10,0) 72%); filter: blur(1px); }\n"
    "  .dz-mfx.splash .fire { animation: dzFire .9s ease-out forwards; }\n"
    "  .dz-mfx.splash .fire.f2 { animation-delay: .08s; left: calc(var(--cw) * .18); top: calc(var(--cw) * -.12); width: calc(var(--cw) * .7); height: calc(var(--cw) * .7); margin: calc(var(--cw) * -.35); }\n"
    "  @keyframes dzFire { 0% { opacity: 1; transform: scale(.2); } 35% { opacity: 1; transform: scale(1.25); } 100% { opacity: 0; transform: scale(1.5) translateY(-30%); } }\n"
    "  .dz-mfx .smoke { position: absolute; left: 0; top: 0; width: calc(var(--cw) * 1.1); height: calc(var(--cw) * 1.1); margin: calc(var(--cw) * -.55); border-radius: 50%; opacity: 0;\n"
    "    background: radial-gradient(circle, rgba(40,40,46,.85) 0, rgba(40,40,46,.5) 45%, rgba(40,40,46,0) 70%); }\n"
    "  .dz-mfx.splash .smoke { animation: dzSmoke 1.4s ease-out .2s forwards; }\n"
    "  .dz-mfx.splash .smoke.s2 { animation-delay: .35s; left: calc(var(--cw) * -.2); }\n"
    "  @keyframes dzSmoke { 0% { opacity: 0; transform: scale(.4); } 25% { opacity: .9; } 100% { opacity: 0; transform: scale(1.6) translateY(-70%); } }\n"
    "  .dz-mfx .spark { position: absolute; left: -2.5px; top: -2.5px; width: 5px; height: 5px; border-radius: 50%; background: #FFE27A; box-shadow: 0 0 6px #FF8A1F; opacity: 0; }\n"
    "  .dz-mfx.splash .spark { animation: dzSpark .7s cubic-bezier(.15,.7,.4,1) forwards; }\n"
    "  @keyframes dzSpark { 0% { opacity: 1; transform: translate(0,0); } 100% { opacity: 0; transform: translate(calc(var(--dx) * var(--cw)), calc(var(--dy) * var(--cw) + var(--cw) * .3)); } }\n"
    "  .dz-shake { animation: dzShake .35s ease-out; }\n"
    "  @keyframes dzShake { 20% { transform: translate(-4px, 2px); } 40% { transform: translate(4px, -2px); } 60% { transform: translate(-3px, 1px); } 80% { transform: translate(2px, -1px); } }\n"
    "  .dz-mfx .drop { position: absolute; left: -4px; top: -4px; width: 8px; height: 8px; border-radius: 50%; background: #e6f4ff; opacity: 0; }\n"
    "  .dz-mfx.splash .drop { animation: dzDrop .75s cubic-bezier(.2,.7,.4,1) forwards; }\n"
    "  @keyframes dzDrop { 0% { opacity: 1; transform: translate(0,0) scale(1.2); } 70% { opacity: 1; } 100% { opacity: 0; transform: translate(calc(var(--dx) * var(--cw)), calc(var(--dy) * var(--cw) + var(--cw) * .35)) scale(.4); } }")

# ---- blackjack split: the split-off card waits on its own until the hand before it is finished ----
sub("""      t(450, function () { hands[i].cards.push(draw()); renderHands(); });
      t(900, function () { hands[i + 1].cards.push(draw()); renderHands(); });
      t(1200, function () {
        if (aces) {
          // Split aces receive one card each and stand — unless that card is
          // another ace, which the player may split again.
          [i, i + 1].forEach(function (idx) {
            if (!canResplit(hands[idx])) hands[idx].done = true;
          });
          advance();""", """      t(450, function () { hands[i].cards.push(draw()); renderHands(); });
      t(800, function () {
        if (aces) {
          // Split aces receive one card each and stand — unless that card is
          // another ace, which the player may split again. The other ace gets its card when its turn comes.
          if (!canResplit(hands[i])) hands[i].done = true;
          advance();""")
sub("""      if (next >= 0) {
        active = next;
        phase = "player";
        if (hands.length > 1) setMessage("Your move — hand " + (next + 1));""", """      if (next >= 0 && hands[next].cards.length === 1) {
        // a split hand still holding one card: deal its second now that its turn has come
        active = next;
        phase = "dealing";
        renderAll();
        t(450, function () {
          var h = hands[next];
          h.cards.push(draw());
          if (h.aceSplit && !canResplit(h)) h.done = true;
          renderHands();
          t(350, advance);
        });
        return;
      }
      if (next >= 0) {
        active = next;
        phase = "player";
        if (hands.length > 1) setMessage("Your move — hand " + (next + 1));""")

# ---- Destroyer: rows lettered A..F from the top down (they used to run up from the bottom) ----
sub('"FEDCBA".split("").forEach(function (ch, i) { s += dzOctagon(93, ROW_CY[i], 72, ch); });',
    '"ABCDEF".split("").forEach(function (ch, i) { s += dzOctagon(93, ROW_CY[i], 72, ch); });')
sub("onSettle: function (vals) { impact(DZ.GRID - vals[0], vals[1] - 1); }",
    "onSettle: function (vals) { impact(vals[0] - 1, vals[1] - 1); }")
sub("? String.fromCharCode(65 + (DZ.GRID - 1 - lastRoll[0])) + (lastRoll[1] + 1) : \"——\";",
    "? String.fromCharCode(65 + lastRoll[0]) + (lastRoll[1] + 1) : \"——\";")

# ---- Kirby: the other seats' cards are dealt and turned without a sound; only yours and the Kirby make one ----
sub('<div class="kb-seats" id="kb-seats"></div>', '<div class="kb-seats" id="kb-seats" data-cardsnd="off"></div>')

# ---- blackjack: a side bet from the other table never follows you over (Push 22 was riding, unseen, on Blazing 7s) ----
sub("""      variant = v === "blazing" ? "blazing" : "freebet";
      bankroll = Shell.mode === "campaign" ? Shell.getBankroll() : FREEPLAY.buyIn;
      bet = 0; potBet = 0; potStake = 0; freeCoins = 0; chipHist = [];""", """      variant = v === "blazing" ? "blazing" : "freebet";
      bankroll = Shell.mode === "campaign" ? Shell.getBankroll() : FREEPLAY.buyIn;
      bet = 0; potBet = 0; potStake = 0; freeCoins = 0; chipHist = [];
      push22SideBet = 0; push22SideStake = 0; push22SideWin = null;
      lastBet = 0; lastPotBet = 0; lastTrilux = 0; lastPush22Side = 0; lastSuperBuster = 0;""")
sub("""      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);
      bankroll -= bet + potBet + triluxBet + push22SideBet + superBusterBet;""", """      // only the side bets this table has a circle for can ride
      if (variant === "blazing") push22SideBet = 0; else { triluxBet = 0; superBusterBet = 0; }
      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);
      bankroll -= bet + potBet + triluxBet + push22SideBet + superBusterBet;""")

# ---- SMALL STACK WEEK: $1,000 all week, $5 chips, $5-$250 (side $25) under $5,000, one $500 marker ----
sub("      this.setDebt(this.getDebt() + MARKER_AMOUNT * (1 + MARKER_INTEREST));\n      if (TT.on) TT.signMarker();",
    "      this.setDebt(Math.round(this.getDebt() + MARKER_AMOUNT * (1 + MARKER_INTEREST)));\n      if (TT.on) TT.signMarker();")
sub("      if (TT.on && (TT.closed || TT.isOut() || TT.points)) return false;\n",
    "      if (TT.on && (TT.closed || TT.isOut() || TT.points)) return false;\n"
    "      if (TT.on && TT.rb && TT.markers() >= TT.max()) return false;                     // Bleed: its rebuys\n"
    "      if (TT.on && TT.small && this.getDebt() > 0) return false;                         // Gen Pop: as many markers as you like, one at a time\n"
    "      if (TT.on && TT.xmas) return false;                                                  // Christmas: no markers, no rebuys\n"
    "      if (TT.on && TT.rb && this.getBankroll() >= 5) return false;                       // Bleed: a rebuy is only for the broke\n")
sub("  var FREE_LIMITS = {", "  var SMALL_LIMITS = { min: 5, max: 250, sideMax: 25, badBeatMax: 5, enforced: true };\n  var FREE_LIMITS = {")
sub("""    limits: function () {
      if (this.mode !== "campaign") return FREE_LIMITS;""", """    limits: function () {
      if (this.mode !== "campaign") return FREE_LIMITS;
      if (TT.on && TT.small && this.getBankroll() < 5000) return SMALL_LIMITS;   // Small Stack: the Basement opens at $5,000""")
sub("""      $("lb-roomname").textContent = r.name.toUpperCase();
      $("lb-roomlimits").textContent = roomSign(r) + " · " + roomSideSign(r);""", """      $("lb-roomname").textContent = r.name.toUpperCase();
      $("lb-roomlimits").textContent = roomSign(r) + " · " + roomSideSign(r);
      $("lb-takemarker").textContent = "+" + fmt(MARKER_AMOUNT);
      if (TT.on && TT.small && this.getBankroll() < 5000) {
        $("lb-roomname").textContent = "GEN POP";
        $("lb-roomlimits").textContent = "$5 – $250 · SIDE $25";
      }""")
# the $5 chip: red and white
sub("""    "chips": [
      {
        "v": 25,""", """    "chips": [
      {
        "v": 5,
        "label": "5",
        "body": "#c4161c",
        "a": "#ffffff",
        "b": "#5c0a0d",
        "face": "#4a0d10",
        "ink": "#f5f1e8",
        "spotLight": 0.3
      },
      {
        "v": 25,""")
# roulette's painted rack: the $5 takes the first place
# broke: under $5 in a Small Stack week; after the marker, out, and a $1,000 rebuy just for fun
sub("""      var b = this.getBankroll(), g = this.getGoal();
      if (b < 25) {""", """      var b = this.getBankroll(), g = this.getGoal();
      if (b < 5) {""")   # $5 chips come out under $1,000, so you are only broke under $5
sub("""        if (TT.on && TT.points) {
          // points week: a busted game is a free rebuy, back to a fresh $10,000""", """        if (TT.on && (TT.small || TT.rb) && (TT.fun || !credit)) {
          var first = !TT.fun, sc = (TT.frame() && TT.frame().start_cash) || 1000;
          if (first) TT.knockOut();
          $("ov-gameover-sub").textContent = first
            ? (TT.rb && TT.max() ? "Broke, and all " + TT.max() + " rebuys are used." : TT.small ? "Broke, and you still owe on your marker." : TT.max() ? "Broke, and your marker's used." : "Broke.") + " Your week is over: final score " + TT.money(b - owed) + "."
            : "Broke again. This is just for fun, so here's another $" + fmt(sc) + ".";
          $("ov-loan").textContent = "REBUY $" + fmt(sc) + " · JUST FOR FUN";
          $("ov-loan-terms").textContent = "keep playing any game · it won't count and you can't win";
          $("ov-gameover").classList.add("on");
          $("ov-loan").onclick = function () {
            $("ov-gameover").classList.remove("on");
            TT.funRebuy();
            if (onDone) onDone();
          };
          return true;
        }
        if (TT.on && TT.points) {
          // points week: a busted game is a free rebuy, back to a fresh $10,000""")
sub("""          $("ov-loan").onclick = function () {
            if (credit) self.takeMarker();
            $("ov-gameover").classList.remove("on");
            self.showMenu();""", """          $("ov-loan").onclick = function () {
            if (credit) self.takeMarker();
            $("ov-gameover").classList.remove("on");
            if (credit && TT.small) { if (onDone) onDone(); return; }   // Small Stack: the marker's in, keep playing right here
            self.showMenu();""")
sub("""          $("ov-loan").textContent = credit
            ? "SIGN MARKER · " + (unpaid + 1) + " OF " + max + " UNPAID"
            : "SEE THE BOARD";""", """          $("ov-loan").textContent = credit
            ? (TT.small ? "SIGN YOUR $" + fmt(MARKER_AMOUNT) + " MARKER" : "SIGN MARKER · " + (unpaid + 1) + " OF " + max + " UNPAID")
            : "SEE THE BOARD";""")
sub("""            ? "$" + fmt(MARKER_AMOUNT * (1 + MARKER_INTEREST)) + " to clear · go broke holding " + max + " unpaid and you're out"
            : "final score " + TT.money(b - owed);""", """            ? (TT.small ? "$" + fmt(Math.round(MARKER_AMOUNT * (1 + MARKER_INTEREST))) + " to pay back · pay it back before the next one"
                        : "$" + fmt(MARKER_AMOUNT * (1 + MARKER_INTEREST)) + " to clear · go broke holding " + max + " unpaid and you're out")
            : "final score " + TT.money(b - owed);""")
# the felt's marker buttons say what this week's marker lends
h = h.replace('"MARKER +5,000"', '"MARKER +" + fmt(MARKER_AMOUNT)')
# the lobby's money line: playing for fun says so
sub("""      host.querySelector(".g").textContent = (owed > 0 ? "OWES $" + fmt(owed) + " · " : "") +
        "UNPAID MARKERS " + TT.unpaid() + "/" + TT.max();""", """      host.querySelector(".g").textContent = TT.fun ? "OUT · JUST FOR FUN" : TT.bleed ? TT.bleedLine() : TT.small
        ? (owed > 0 ? "OWES $" + fmt(owed) : "$500 MARKER READY") + " · GEN POP"
        : (owed > 0 ? "OWES $" + fmt(owed) + " · " : "") + "UNPAID MARKERS " + TT.unpaid() + "/" + TT.max();""")

# ---- SHORT DECK UTH: the poker tile and its hooks (the engine and the table's deck go in at the end) ----
sub("""        <span class="pk-txt"><span class="nm">3 SHOT POKER</span><span class="l1">TWO CARDS · THREE SHOTS</span><span class="l2">RAISE OR FOLD · 5 SHOT BONUS</span></span>
        <span class="pk-play">PLAY</span>
      </button>""", """        <span class="pk-txt"><span class="nm">3 SHOT POKER</span><span class="l1">TWO CARDS · THREE SHOTS</span><span class="l2">RAISE OR FOLD · 5 SHOT BONUS</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-shortdeck" style="--c:#90FF3D" aria-label="Short Deck Ultimate Texas Hold'em — play">
        <img src="data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "pk-shortdeck.webp").read_bytes()).decode() + """" alt="">
        <span class="pk-txt"><span class="nm">SHORT DECK UTH</span><span class="l1">36 CARDS · 6 THROUGH ACE</span><span class="l2">FLUSH BEATS A FULL HOUSE</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub('{ nm: "POKER",     sub: "8",', '{ nm: "POKER",     sub: "9",')
sub("  paintMenu();\n  /* ---------- sound",
    (here / "shortdeck.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- MISSISSIPPI STUD: ante, then 1x-3x on each of three streets; Jacks or better pays. Everywhere, the tournament too ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "mstud.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "mstud.html").read_text() + '<!-- ================= SETTINGS ================= -->')
sub("""        <span class="pk-txt"><span class="nm">SHORT DECK UTH</span><span class="l1">36 CARDS · 6 THROUGH ACE</span><span class="l2">FLUSH BEATS A FULL HOUSE</span></span>
        <span class="pk-play">PLAY</span>
      </button>""", """        <span class="pk-txt"><span class="nm">SHORT DECK UTH</span><span class="l1">36 CARDS · 6 THROUGH ACE</span><span class="l2">FLUSH BEATS A FULL HOUSE</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-mstud" style="--c:#F2A93B" aria-label="Mississippi Stud — play">
        <img src="data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "pk-mstud.webp").read_bytes()).decode() + """" alt="">
        <span class="pk-txt"><span class="nm">MISSISSIPPI STUD</span><span class="l1">ANTE · 1X TO 3X EVERY STREET</span><span class="l2">JACKS OR BETTER · 6s TO 10s PUSH</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub('{ nm: "POKER",     sub: "9",', '{ nm: "POKER",     sub: "10",')
sub("""        <span class="pk-txt"><span class="nm">MISSISSIPPI STUD</span><span class="l1">ANTE · 1X TO 3X EVERY STREET</span><span class="l2">JACKS OR BETTER · 6s TO 10s PUSH</span></span>
        <span class="pk-play">PLAY</span>
      </button>""", """        <span class="pk-txt"><span class="nm">MISSISSIPPI STUD</span><span class="l1">ANTE · 1X TO 3X EVERY STREET</span><span class="l2">JACKS OR BETTER · 6s TO 10s PUSH</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-headsup" style="--c:#B47CFF" aria-label="Heads Up Hold'em — play">
        <img src="data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "pk-headsup.webp").read_bytes()).decode() + """" alt="">
        <span class="pk-txt"><span class="nm">HEADS UP HOLD'EM</span><span class="l1">ANTE · ODDS · RAISE 1X TO 3X</span><span class="l2">ODDS PAY A BAD BEAT · POCKET BONUS</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub('{ nm: "POKER",     sub: "10",', '{ nm: "POKER",     sub: "11",')
sub("  paintMenu();\n  /* ---------- sound",
    '  $("pk-headsup").addEventListener("click", function () { Holdem.enter("hu"); Shell.show("holdem"); });\n' + "  paintMenu();\n  /* ---------- sound")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "mstud.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- THREE CARD POKER takes Kirby's place on the poker menu (Kirby's table stays in the code, off the menu) ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "threecard.css").read_text() + "  #pk-kirby { display: none !important; }\n</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "threecard.html").read_text() + '<!-- ================= SETTINGS ================= -->')
sub("""        <span class="pk-txt"><span class="nm">KIRBY</span><span class="l1">THREE CARDS · HOLD OR DROP</span><span class="l2">BEAT KIRBY · TAKE THE POT</span></span>
        <span class="pk-play">PLAY</span>
      </button>""", """        <span class="pk-txt"><span class="nm">KIRBY</span><span class="l1">THREE CARDS · HOLD OR DROP</span><span class="l2">BEAT KIRBY · TAKE THE POT</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-threecard" style="--c:#4DA6FF" aria-label="Three Card Poker — play">
        <img src="data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "pk-threecard.webp").read_bytes()).decode() + """" alt="">
        <span class="pk-txt"><span class="nm">THREE CARD POKER</span><span class="l1">ANTE · PLAY · BEAT THE DEALER</span><span class="l2">PAIR PLUS · 6 CARD BONUS</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "threecard.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- CRAZY 4 POKER: a new poker table, next to Three Card Poker on the menu (v3.26) ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "crazy4.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub('<!-- ================= SETTINGS ================= -->',
    (here / "crazy4.html").read_text() + '<!-- ================= SETTINGS ================= -->')
sub("""        <span class="pk-txt"><span class="nm">THREE CARD POKER</span><span class="l1">ANTE · PLAY · BEAT THE DEALER</span><span class="l2">PAIR PLUS · 6 CARD BONUS</span></span>
        <span class="pk-play">PLAY</span>
      </button>""", """        <span class="pk-txt"><span class="nm">THREE CARD POKER</span><span class="l1">ANTE · PLAY · BEAT THE DEALER</span><span class="l2">PAIR PLUS · 6 CARD BONUS</span></span>
        <span class="pk-play">PLAY</span>
      </button>
      <button class="pk-game" id="pk-crazy4" style="--c:#FF4FD8" aria-label="Crazy 4 Poker — play">
        <img src="data:image/webp;base64,""" + __import__("base64").b64encode((here / "art" / "pk-crazy4.webp").read_bytes()).decode() + """" alt="">
        <span class="pk-txt"><span class="nm">CRAZY 4 POKER</span><span class="l1">BEST 4 OF 5 · PLAY UP TO 3X</span><span class="l2">SUPER BONUS · QUEENS UP</span></span>
        <span class="pk-play">PLAY</span>
      </button>""")
sub('{ nm: "POKER",     sub: "11",', '{ nm: "POKER",     sub: "12",')
sub("  paintMenu();\n  /* ---------- sound",
    (here / "crazy4.js").read_text() + "  paintMenu();\n  /* ---------- sound")

# ---- CHRISTMAS WEEK: snow, lights, and the daily tree of presents ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "xmas.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "xmas.js").read_text().replace("__LIGHTS__", (here / "xmaslights.json").read_text().strip()).replace("__GRINCH_IMG__", "data:image/webp;base64," + __import__("base64").b64encode((here / "grinch.webp").read_bytes()).decode()) + """  (function () { var b = document.getElementById("tt-tree"); if (b) b.addEventListener("click", function () { XmasTree.open(false); }); })();
  paintMenu();\n  /* ---------- sound""")
# ---- VS MODE: the engine and its looks (the tables' hooks go in near the end) ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "vs.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "vs.js").read_text() + "  paintMenu();\n  /* ---------- sound")
# ---- SESSION RESULT (v3.16): leave a table, a little tag says what you won or lost there ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "session.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "session.js").read_text() + "  paintMenu();\n  /* ---------- sound")
# ---- poker rows: a long name or line shrinks to fit instead of running into PLAY ----
sub("  paintMenu();\n  /* ---------- sound",
    """  (function () {
    function fit(t) {
      [].forEach.call(t.children, function (s) {
        s.style.fontSize = "";
        var w = t.clientWidth; if (!w) return;
        if (s.scrollWidth > w) s.style.fontSize = (parseFloat(getComputedStyle(s).fontSize) * w / s.scrollWidth * 0.98).toFixed(2) + "px";
      });
    }
    var rows = document.querySelectorAll(".pk-game .pk-txt");
    if (window.ResizeObserver) { var ro = new ResizeObserver(function (es) { es.forEach(function (e) { fit(e.target); }); }); [].forEach.call(rows, function (t) { ro.observe(t); }); }
    else [].forEach.call(rows, fit);
  })();
  paintMenu();\n  /* ---------- sound""")
# ---- CHRISTMAS WEEK: the opening (blizzard + real sleigh bells, VCSL CC0; font Mountains of Christmas, Apache 2.0) ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "genpopintro.css").read_text() + "</style>\n\n<!-- ================= MENU ================= -->")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "genpopintro.js").read_text() + "  paintMenu();\n  /* ---------- sound")
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "xmasintro.css").read_text().replace("/*XMASFONT*/", __import__("base64").b64encode((here / "xmasfont.woff2").read_bytes()).decode()) +
    "</style>\n\n<!-- ================= MENU ================= -->")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "xmasintro.js").read_text().replace("/*BELLS*/", __import__("base64").b64encode((here / "sfx" / "xmas_bells.mp3").read_bytes()).decode()) +
    "  paintMenu();\n  /* ---------- sound")

# ---- BLEED WEEK: the horror dressing (dripping title, red box and board, blood and a heartbeat on each bleed) ----
sub("</style>\n\n<!-- ================= MENU ================= -->",
    (here / "bleedweek.css").read_text().replace("/*NOSIFER*/", __import__("base64").b64encode((here / "nosifer.woff2").read_bytes()).decode())
    + "</style>\n\n<!-- ================= MENU ================= -->")
sub("  paintMenu();\n  /* ---------- sound",
    (here / "bleedweek.js").read_text().replace("/*HEARTBEAT*/", __import__("base64").b64encode((here / "sfx" / "heartbeat.mp3").read_bytes()).decode())
    + "  paintMenu();\n  /* ---------- sound")


# ---- Mines: after a mine, the same bet stays on the spot for another go, as it does after a cash-out ----
sub("""        msgText = "BOOM — the house takes " + fmt(stake);
        stake = 0; phase = "result";""",
"""        msgText = "BOOM — the house takes " + fmt(stake);
        if (stake <= bankroll) bet = stake;
        stake = 0; phase = "result";""")

# ---- Craps: the roll button always answers; when the table won't take the throw, a pop-up says why ----
sub("""      a.appendChild(actionBtn(comeOut() ? "COME OUT" : "ROLL", RED, throwDice,
        comeOut() && bets.pass <= 0));""",
"""      var rb = actionBtn(comeOut() ? "COME OUT" : "ROLL", RED, throwDice);
      if (comeOut() && bets.pass <= 0) rb.style.opacity = ".5";   // looks off, but a tap still says why
      a.appendChild(rb);""")
sub("""    function setMessage(text) { message = text; $("cr-message").textContent = text; }""",
"""    function setMessage(text) { message = text; $("cr-message").textContent = text; }
    var popTimer = 0;
    /** A pop-up over the felt, for a throw the table won't take. */
    function pop(title, text) {
      var p = $("cr-pop");
      if (!p) {
        p = document.createElement("div"); p.id = "cr-pop";
        p.style.cssText = "position:fixed;left:50%;top:38%;transform:translate(-50%,-50%);z-index:9999;width:min(320px,84vw);" +
          "padding:16px 18px;border-radius:14px;background:rgba(10,8,18,.96);border:1.5px solid #FF3B3B;" +
          "box-shadow:0 12px 30px rgba(0,0,0,.6);text-align:center;pointer-events:none;transition:opacity .25s;opacity:0;" +
          "font-family:system-ui,sans-serif";
        document.body.appendChild(p);
      }
      p.innerHTML = '<div style="font-weight:800;letter-spacing:.1em;color:#FF5A5A;font-size:14px"></div>' +
        '<div style="margin-top:6px;color:#F5F1E8;font-size:14px;line-height:1.4"></div>';
      p.children[0].textContent = title; p.children[1].textContent = text;
      p.style.opacity = "1";
      clearTimeout(popTimer);
      popTimer = setTimeout(function () { p.style.opacity = "0"; }, 2600);
    }""")
sub("""        setMessage("The line must be covered to come out"); renderHead();""",
"""        setMessage("The line must be covered to come out"); renderHead();
        pop("NO PASS LINE BET", "Put chips on the PASS LINE to come out. Then you can roll.");""")

# ---- Double Ball: outside bets ride half on each ball, so one ball in counts ----
sub("      if (isOutside(bet)) return hits === 2 ? stake * (bothBalls(bet) + 1) : 0;",
    "      // half the stake rides each ball at the outside bet's own price: red with one\n"
    "      // ball in is a push, both in pays even money; a dozen with one in wins half\n"
    "      if (isOutside(bet)) return Math.floor(hits * (stake / 2) * (bet.pays + 1));")

# ---- Roulette: five chip places on the felt; a room that takes the 25K chip racks its top five ----
sub("""        b.addEventListener("click", function () {
          if (chipsFor(bankroll, Shell.limits()).indexOf(v) < 0) return;
          selectedChip = v; renderRing();
        });""",
"""        b.addEventListener("click", function () {
          var cv = +b.getAttribute("data-chip");
          if (chipsFor(bankroll, Shell.limits()).indexOf(cv) < 0) return;
          selectedChip = cv; renderRing();
        });""")
sub("""      renderRing = function () {
        var rackv = chipsFor(bankroll, Shell.limits());
        [].forEach.call(rack.children, function (b) {
          var v = +b.getAttribute("data-chip"), out = rackv.indexOf(v) < 0;""",
"""      renderRing = function () {
        var rackv = chipsFor(bankroll, Shell.limits());
        // six chips won't fit five places: the room's five biggest take them
        var show = rackv.length >= 5 ? rackv.slice(-5) : vals;
        [].forEach.call(rack.children, function (b, i) {
          if (+b.getAttribute("data-chip") !== show[i]) { b.setAttribute("data-chip", show[i]); b.innerHTML = chipFace(show[i]); }
        });
        if (show.indexOf(selectedChip) < 0 && rackv.indexOf(selectedChip) < 0) selectedChip = rackv[rackv.length - 1];
        [].forEach.call(rack.children, function (b) {
          var v = +b.getAttribute("data-chip"), out = rackv.indexOf(v) < 0;""")

# ---- Whale Room: no table max, no side-bet max, no Bad Beat max ----
sub('    { key: "WHALE",      name: "Whale Room",   buyIn: 1000000, min: 10000, max: 250000, sideMax: 50000, badBeatMax: 125 }',
    '    { key: "WHALE",      name: "Whale Room",   buyIn: 1000000, min: 10000, max: Infinity, sideMax: Infinity, badBeatMax: Infinity }')
sub('  function roomSign(r) { return "$" + roomShort(r.min) + " – $" + roomShort(r.max); }',
    '  function roomSign(r) { return "$" + roomShort(r.min) + (r.max === Infinity ? " – NO LIMIT" : " – $" + roomShort(r.max)); }')
sub('  function roomSideSign(r) { return "SIDE $" + roomShort(r.sideMax); }',
    '  function roomSideSign(r) { return r.sideMax === Infinity ? "SIDES NO LIMIT" : "SIDE $" + roomShort(r.sideMax); }')
sub('      ["MAX", L.enforced ? "$" + fmt(L.max) : "ANY"]',
    '      ["MAX", L.enforced && L.max !== Infinity ? "$" + fmt(L.max) : "ANY"]')

# ---- Whale Room chips: 1K up to 1M, no 25s, 100s or 500s ----
sub("""        "v": 25000,
        "label": "25K",
        "body": "#d9dd03",
        "a": "#000000",
        "b": "#001df5",
        "face": "#3e2e0c",
        "ink": "#ffffff",
        "spotLight": 0.48
      }
    ]""", """        "v": 25000,
        "label": "25K",
        "body": "#bbbe19",
        "a": "#000000",
        "b": "#001df5",
        "face": "#3e2e0c",
        "ink": "#ffffff",
        "spotLight": 0.28
      },
      {
        "v": 100000,
        "label": "100K",
        "body": "#ff006f",
        "a": "#00d679",
        "b": "#0296f2",
        "face": "#2a0008",
        "ink": "#ffffff",
        "spotLight": 0
      },
      {
        "v": 1000000,
        "label": "1M",
        "body": "#2e8e88",
        "a": "#f58f00",
        "b": "#bd0000",
        "face": "#0e2e2c",
        "ink": "#ffd24d",
        "spotLight": 0.34
      },
      {
        "v": 100000000,
        "label": "100M",
        "body": "#0a3d91",
        "a": "#ffc400",
        "b": "#ffffff",
        "face": "#0a3d91",
        "ink": "#ffd24d",
        "spotLight": 0.3
      },
      {
        "v": 1000000000,
        "label": "1B",
        "body": "#c9c30d",
        "a": "#525252",
        "b": "#d11515",
        "face": "#000000",
        "faceOwn": true,
        "ink": "#ffd24d",
        "spotLight": 0.3
      }
    ]""")
# a chip may have its own center color
sub("    var face = S.faceOwn ? c.face : body;", "    var face = (c.faceOwn != null ? c.faceOwn : S.faceOwn) ? c.face : body;")
sub("""    var all = [25, 100, 500, 1000, 5000, 25000];
    var ceiling = limits && limits.enforced ? limits.max : (bankroll >= 100000 ? 25000 : 5000);""",
"""    // the Whale Room has no ceiling: it racks the five big chips, 500 to 100K
    if (limits && limits.enforced && limits.max === Infinity)
      // a billion or more on the stack brings out the 100M chip (the 1K steps off to make room)
      // ten billion and up: just the big three
      return bankroll >= 10000000000 ? [1000000, 100000000, 1000000000]
        : bankroll >= 1000000000 ? [5000, 25000, 100000, 1000000, 100000000] : [1000, 5000, 25000, 100000, 1000000];
    var all = [25, 100, 500, 1000, 5000, 25000];
    var ceiling = limits && limits.enforced ? limits.max : (bankroll >= 100000 ? 25000 : 5000);""")
sub("""    var values = [25, 100, 500, 1000, 5000, 25000];
    var chip = null;""", """    var values = [25, 100, 500, 1000, 5000, 25000, 100000, 1000000, 100000000, 1000000000];
    var chip = null;""")

# ---- Money Wheel after a spin: NEW BET clears the felt, SPIN AGAIN spins the same bet straight away ----
sub("""      else if (phase === "result") { feltBtn("Same bet", "#8A93A6", function () { nextSpin(true); }); feltBtn("Spin again", GOLD, function () {}, true); }""",
"""      else if (phase === "result") {
        var again = 0; Object.keys(lastBets).forEach(function (k) { again += lastBets[k]; });
        feltBtn("New bet", "#8A93A6", function () { nextSpin(false); });
        feltBtn("Spin again", GOLD, function () {
          nextSpin(true);
          if (phase === "betting" && totalStaked() > 0) spin();
        }, !again || again > bankroll);
      }""")

# ---- walk-ups: friends and strangers asking for money between hands (Play Testing) ----
sub("  paintMenu();\n  /* ---------- sound",
    (here / "walkups.js").read_text().replace("/*FACES*/{}", (here / "faces.json").read_text()) + "  paintMenu();\n  /* ---------- sound")

# ---- walk-ups: the tables say what they dealt, for a friend's tip ----
WU = 'if (typeof Walkups !== "undefined") try { Walkups.result(%s); } catch (e) {} '
sub("      result = outcome(d, t);", "      result = outcome(d, t); " + WU % '"dragontiger", result')
sub("    function settleBreakdown(h, placed) {", "    function settleBreakdown(h, placed) {\n      " + WU % '"baccarat", winningSpots(h)')
sub("    function settle(text, pay) {", "    function settle(text, pay) {\n      " + WU % '"roulette", pocket2 != null && text.indexOf("&") >= 0 ? [pocket, pocket2] : [pocket]')
sub("    function settle(staked) {", "    function settle(staked) {\n      " + WU % '"wheel", stop')
sub("    function settleRoll(vals) {\n      if (phase !== \"rolling\") return;", "    function settleRoll(vals) {\n      if (phase !== \"rolling\") return;\n"
    "      // a friend's tip that missed gets one more roll; the dice turn over to it\n"
    "      if (WUR(\"sicbo\", vals.slice(0, 3))) { vals = [1, 2, 3].map(function () { return 1 + Math.floor(Math.random() * 6); }); try { tray.set(vals); } catch (e) {} }\n      "
    + WU % '"sicbo", vals.slice(0, 3)')
sub("      var dealerBj = isBJ(dealer);", "      var dealerBj = isBJ(dealer); " + WU % '"blackjack", { dealer: total(dealer), trilux: !!triluxWin }')

# ---- no betting more than you can finish: keep enough back for the play bet ----
def keepBack(old, cost, need, word):
    sub(old, ("      if (bankroll < %s + %s) {\n"
              "        setMessage(\"Keep $\" + fmt(%s) + \" back for the %s bet. Bet less.\");\n"
              "        return;\n      }\n") % (cost, need, need, word) + old)
keepBack("      if (shoe.length < RESHUFFLE_AT) shoe = buildDjShoe();\n      bankroll -= ante * 2 + trips + badBeat;",
         "ante * 2 + trips + badBeat", "ante * 2", "play")
keepBack("      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);\n      bankroll -= ante * 2 + trips + badBeat;",
         "ante * 2 + trips + badBeat", "ante", "play")
keepBack("      // One deck, shuffled fresh every hand.\n      shoe = buildShoe(1);\n      bankroll -= ante * 2 + flushPlus + bonus;",
         "ante * 2 + flushPlus + bonus", "ante", "play")
keepBack("      // Fourteen cards off a single deck, shuffled fresh every hand.\n      shoe = buildShoe(1);\n      bankroll -= ante + flushRush + superRush;",
         "ante + flushRush + superRush", "ante", "raise")

# ---- walk-ups: the poker tables and keno say what they dealt too ----
sub("      settlement = s;\n      // A tie can still use a card",
    "      settlement = s; " + WU % '"holdem", { trips: s.tripsPay > 0, badbeat: !!s.badBeatWin }' +
    "\n      // A tie can still use a card")
sub("                        tripsStake, badBeatStake, folded);\n      settlement = s;",
    "                        tripsStake, badBeatStake, folded);\n      settlement = s; " +
    WU % '"djwild", { trips: !!s.tripsWin, badbeat: !!s.badBeatWin }')
sub("flushPlusStake, bonusStake, folded);\n      settlement = s;",
    "flushPlusStake, bonusStake, folded);\n      settlement = s; " + WU % '"miniuth", { flushplus: s.flushPlusWin >= 0, bonus: s.bonusWin >= 0 }')

# ---- walk-ups: keno says what it drew, for a friend's number ----
sub("    function settle() {\n      var h = hits(), p = pays(picks.length, h)",
    "    function settle() {\n      " + WU % '"keno", drawn.slice()' + "\n      var h = hits(), p = pays(picks.length, h)")

# ---- walk-ups: a friend's tip gets a boost - if the outcome misses it, it is dealt once more ----
sub("  // ---------- wallet & shell ----------", """  /** True when a backed tip at [game] misses on [what], so the table should deal/spin again (once). */
  function WUR(game, what) {
    try { return typeof Walkups !== "undefined" && Walkups.reroll(game, what); } catch (e) { return false; }
  }
  /** Shuffle what's left of a shoe in place: a fresh, fair run of cards. */
  function WUshuffle(a) {
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), x = a[i]; a[i] = a[j]; a[j] = x; }
  }
  /** The next [n] cards off a shoe, in the order they'd be drawn (pop takes from the end). */
  function WUpeek(shoe, n) { var out = []; for (var i = 0; i < n; i++) out.push(shoe[shoe.length - 1 - i]); return out; }
  // ---------- wallet & shell ----------""")
# roulette: classic and lightning, then double ball
sub("var result = spinWheel();", "var result = spinWheel(); if (WUR(\"roulette\", [result])) result = spinWheel();", 2)
sub("        var first = spinWheel(), second = spinWheel();",
    "        var first = spinWheel(), second = spinWheel();\n"
    "        if (WUR(\"roulette\", [first, second])) { first = spinWheel(); second = spinWheel(); }")
# keno, money wheel
sub("      var balls = shuffled().slice(0, DRAWN);",
    "      var balls = shuffled().slice(0, DRAWN);\n      if (WUR(\"keno\", balls)) balls = shuffled().slice(0, DRAWN);")
sub("      var i = Math.floor(Math.random() * N), target = aim(turn, i, STEP, TURNS, within);",
    "      var i = Math.floor(Math.random() * N);\n      if (WUR(\"wheel\", STOPS[i])) i = Math.floor(Math.random() * N);\n"
    "      var target = aim(turn, i, STEP, TURNS, within);")
# baccarat, dragon tiger: deal the hand again
sub("      hand = playHand(shoe);", "      hand = playHand(shoe);\n      if (WUR(\"baccarat\", winningSpots(hand))) hand = playHand(shoe);")
sub("      var d = shoe.pop(), t = shoe.pop();",
    "      var d = shoe.pop(), t = shoe.pop();\n      if (WUR(\"dragontiger\", outcome(d, t))) { d = shoe.pop(); t = shoe.pop(); }")
# the poker tables: read the hand off the top of the shoe; a miss shuffles the shoe once
sub("      // Two rounds of hole cards, then the board goes down face down.",
    "      (function () {\n"
    "        var c = WUpeek(shoe, 9), x = UTH.settle([c[0], c[2]], [c[1], c[3]], c.slice(4, 9), 1, 1, 0, 1, false, 1);\n"
    "        if (WUR(\"holdem\", { trips: x.tripsPay > 0, badbeat: !!x.badBeatWin })) WUshuffle(shoe);\n"
    "      })();\n"
    "      // Two rounds of hole cards, then the board goes down face down.")
sub("      // Five each, alternating, the way they come off the deck.",
    "      (function () {\n"
    "        var c = WUpeek(shoe, 10), p = [c[0], c[2], c[4], c[6], c[8]], q = [c[1], c[3], c[5], c[7], c[9]];\n"
    "        var x = DJ.settle(p, q, 1, 1, 0, 1, 1, false);\n"
    "        if (WUR(\"djwild\", { trips: !!x.tripsWin, badbeat: !!x.badBeatWin })) WUshuffle(shoe);\n"
    "      })();\n"
    "      // Five each, alternating, the way they come off the deck.")
sub("      t(220, function () { player = draw(); renderCards(); });",
    "      (function () {\n"
    "        var c = WUpeek(shoe, 5), x = MU.settle(c[0], c[1], c.slice(2, 5), 1, 1, 0, 1, 1, false);\n"
    "        if (WUR(\"miniuth\", { flushplus: x.flushPlusWin >= 0, bonus: x.bonusWin >= 0 })) WUshuffle(shoe);\n"
    "      })();\n"
    "      t(220, function () { player = draw(); renderCards(); });")
# blackjack: Trilux reads the deal; Push 22 reads the dealer's draws
sub("      t(350, function () { hands[0].cards.push(draw()); renderHands(); });",
    "      if (variant === \"blazing\") (function () {\n"
    "        var c = WUpeek(shoe, 3);\n"
    "        if (WUR(\"blackjack\", { trilux: !!triluxOf([c[0], c[2], c[1]]), dealer: 22 })) WUshuffle(shoe);\n"
    "      })();\n"
    "      t(350, function () { hands[0].cards.push(draw()); renderHands(); });")
sub("        var soleBJ = hands.length === 1 && isBJ(hands[0].cards);",
    "        var soleBJ = hands.length === 1 && isBJ(hands[0].cards);\n"
    "        if (hands.some(function (h) { return !isBust(h.cards); }) && !soleBJ) (function () {\n"
    "          var d = dealer.slice(), k = 0;\n"
    "          while (dealerHits(d) && k < 12) { d.push(shoe[shoe.length - 1 - k]); k++; }\n"
    "          if (WUR(\"blackjack\", { trilux: true, dealer: total(d) })) WUshuffle(shoe);\n"
    "        })();")

# ---- blackjack: a friend leans over and says "fuck the book" - listen and the cards lean your way ----
sub("""            setMessage("Your move");
            renderAll();""", """            setMessage("Your move");
            renderAll();
            WUadvise(hands[0].cards, dealer[0]);""")
sub("""      if (!h || h.done || h.aceSplit) return;
      h.cards.push(draw());""", """      if (!h || h.done || h.aceSplit) return;
      // took the friend's "hit it": a card that would bust you is swapped for the next one, once
      var wuc = draw();
      if (WUlisten("hit") && isBust(h.cards.concat([wuc]))) wuc = draw();
      h.cards.push(wuc);""")
sub("""    function stand() {
      if (phase !== "player") return;
      hands[active].done = true;""", """    function stand() {
      if (phase !== "player") return;
      WUlisten("stand");
      hands[active].done = true;""")
sub("""    function triluxOf(cards) {""", """    /** What the book says on a close call (hard 12-17, soft 17-19): "hit" or "stand"; "" when it isn't close. */
    function WUbook(cards, up) {
      if (!cards || cards.length !== 2 || !up) return "";
      var t = total(cards), soft = isSoft(cards), d = up.rank === "A" ? 11 : bjValue(up.rank);
      if (soft) {
        if (t < 17 || t > 19) return "";
        return t >= 19 || (t === 18 && d >= 2 && d <= 8) ? "stand" : "hit";
      }
      if (t < 12 || t > 17) return "";
      if (t === 17) return "stand";
      if (t >= 13) return d >= 2 && d <= 6 ? "stand" : "hit";
      return d >= 4 && d <= 6 ? "stand" : "hit";
    }
    /** Now and then a friend says the opposite of the book. */
    function WUadvise(cards, up) {
      var b = WUbook(cards, up);
      try { if (b && typeof Walkups !== "undefined") Walkups.advise(b === "hit" ? "stand" : "hit", function () { return results[0] ? results[0].net : 0; }); } catch (e) {}
    }
    function WUlisten(act) {
      try { return typeof Walkups !== "undefined" && Walkups.listen(act); } catch (e) { return false; }
    }
    function triluxOf(cards) {""")
# stood on his say-so: if the dealer's run would beat you, the shoe is shuffled once
sub("""          if (WUR("blackjack", { trilux: true, dealer: total(d) })) WUshuffle(shoe);""",
    """          if (WUR("blackjack", { trilux: true, dealer: total(d) })) WUshuffle(shoe);
          else {
            var pt = total(hands[0].cards), dt = total(d);
            var beat = dt <= 21 && dt > pt && !(variant === "freebet" && dt === 22);
            try { if (beat && typeof Walkups !== "undefined" && Walkups.standBoost()) WUshuffle(shoe); } catch (e) {}
          }""")

# ---- a bet bigger than one chip reads short on the felt: 85M, 6B, 17T ----
sub("""      var label = fmt(amount);
      var base = label.length <= 3 ? 17 : label.length <= 5 ? 13 : 10;""",
"""      var label = amount >= 10000 ? shortAmt(amount) : fmt(amount);
      var base = label.length <= 3 ? 17 : label.length <= 5 ? 13 : 10;""")
sub("""  function chipHtml(amount, size) {""",
"""  /** 85,000,000 -> 85M, 3,111,470,150 -> 3.11B, 17,000,000,000,000 -> 17T. */
  function shortAmt(v) {
    var u = [[1e15, "Q"], [1e12, "T"], [1e9, "B"], [1e6, "M"], [1e3, "K"]];
    for (var i = 0; i < u.length; i++) if (v >= u[i][0]) {
      var x = v / u[i][0], d = x >= 100 ? 0 : x >= 10 ? 1 : 2;
      var t = (Math.floor(x * Math.pow(10, d) + 1e-6) / Math.pow(10, d)).toFixed(d);
      if (d) t = t.replace(/0+$/, "").replace(/\\.$/, "");
      return t + u[i][1];
    }
    return fmt(v);
  }
  function chipHtml(amount, size) {""")

# ---- Mini UTH: the side bets' result pills sit right above their own pay charts ----
sub("""      var host = $("mu-results");
      host.innerHTML = "";
      if (phase !== "result") return;
      results.forEach(function (r) {
        var cls = r.net > 0 ? "w" : r.net < 0 ? "l" : "p";
        var txt = r.net > 0 ? "+" + fmt(r.net)
          : r.net < 0 ? "−" + fmt(-r.net) : "push";
        host.insertAdjacentHTML("beforeend",
          '<div class="dj-pill ' + cls + '"><span class="nm">' + r.label +
          '</span><span class="amt">' + txt + "</span></div>");
      });
    }
    function paysHtml(title, rows) {""",
"""      var host = $("mu-results");
      host.innerHTML = "";
      var purse = document.querySelector("#screen-miniuth .purse");
      if (phase !== "result") { if (window.purseWin) purseWin.clear(purse); return; }
      var net = 0; results.forEach(function (r) { net += r.net; });
      if (window.purseWin) purseWin.net(purse, net);
      results.forEach(function (r) {
        if (muSide(r)) return;   // drawn over its own pay chart instead
        host.insertAdjacentHTML("beforeend", muPill(r));
      });
    }
    function muSide(r) {
      return /^Flush Plus/.test(r.label) ? "fp" : /^3 Card/.test(r.label) ? "bonus"
        : /^Blind/.test(r.label) ? "blind" : "play";
    }
    function muPill(r) {
      var cls = r.net > 0 ? "w" : r.net < 0 ? "l" : "p";
      var txt = r.net > 0 ? "+" + fmt(r.net)
        : r.net < 0 ? "−" + fmt(-r.net) : "push";
      var nm = r.label.replace(/^(Flush Plus|3 Card Bonus|3 Card|Blind)( · )?/, "");
      return '<div class="dj-pill ' + cls + '">' + (nm ? '<span class="nm">' + nm + "</span>" : "") +
        '<span class="amt">' + txt + "</span></div>";
    }
    function muSidePills(which) {
      if (phase !== "result") return "";
      var h = results.filter(function (r) { return muSide(r) === which; }).map(muPill).join("");
      return h ? '<div class="mu-sidepill">' + h + "</div>" : "";
    }
    function paysHtml(title, rows) {""")
sub("""          '<div style="padding:0 6px 4px 0">' + paysHtml("FLUSH PLUS", odds(MU.FLUSH_PLUS)) + "</div>" +""",
    """          '<div style="padding:0 6px 4px 0">' + muSidePills("fp") + paysHtml("FLUSH PLUS", odds(MU.FLUSH_PLUS)) + "</div>" +""")
sub("""          '<div style="padding-right:6px">' + paysHtml("PLAY",""",
    """          '<div style="padding-right:6px">' + muSidePills("play") + paysHtml("PLAY",""")
sub("""            paysHtml("BLIND", odds(MU.BLIND).concat([["Other hands", "push"]])) + "</div>" +""",
    """            muSidePills("blind") + paysHtml("BLIND", odds(MU.BLIND).concat([["Other hands", "push"]])) + "</div>" +""")
sub("""          '<div style="padding:0 0 4px 6px">' + paysHtml("3 CARD BONUS", odds(MU.BONUS)) + "</div>" +""",
    """          '<div style="padding:0 0 4px 6px">' + muSidePills("bonus") + paysHtml("3 CARD BONUS", odds(MU.BONUS)) + "</div>" +""")

# ---- DJ Wild and Ultimate Texas Hold'em: every result pill sits over its own pay chart (like Mini UTH) ----
sub("""  function chipHtml(amount, size) {""",
"""  /** Which pay chart a result belongs over. */
  function pillSide(r) {
    if (r.side) return r.side;
    var l = r.label;
    return /^Blind/.test(l) ? "blind" : /^Trips/.test(l) ? "trips" : /^Bad Beat/.test(l) ? "badbeat" : "main";
  }
  /** The result pills for one chart, to print right above it. */
  function pillsOver(phase, results, which) {
    if (phase !== "result" || !results) return "";
    var h = results.filter(function (r) { return pillSide(r) === which; }).map(function (r) {
      var cls = r.net > 0 ? "w" : r.net < 0 ? "l" : "p";
      var txt = r.net > 0 ? "+" + fmt(r.net) : r.net < 0 ? "−" + fmt(-r.net) : "push";
      var nm = r.label.replace(/^(Blind|Trips|Bad Beat)( · )?/, "");
      return '<div class="dj-pill ' + cls + '">' + (nm ? '<span class="nm">' + nm + "</span>" : "") +
        '<span class="amt">' + txt + "</span></div>";
    }).join("");
    return h ? '<div class="mu-sidepill">' + h + "</div>" : "";
  }
  /** The money window: +what the hand won, cleared when the next one starts. */
  function pillsPurse(scr, phase, results) {
    if (!window.purseWin) return;
    var purse = document.querySelector("#screen-" + scr + " .purse");
    if (phase !== "result") { purseWin.clear(purse); return; }
    var net = 0; (results || []).forEach(function (r) { net += r.net; });
    purseWin.net(purse, net);
  }
  function chipHtml(amount, size) {""")
# DJ Wild
sub("""          label: s.tripsWin ? DJ.tripsLabel(s.tripsWin) : "Trips",""",
    """          side: "trips", label: s.tripsWin ? DJ.tripsLabel(s.tripsWin) : "Trips",""")
sub("""          label: s.badBeatWin ? DJ.badBeatLabel(s.badBeatWin) : "Bad Beat",""",
    """          side: "badbeat", label: s.badBeatWin ? DJ.badBeatLabel(s.badBeatWin) : "Bad Beat",""")
sub("""      var betting = phase === "betting";
      $("dj-spots").innerHTML =""",
    """      var betting = phase === "betting";
      pillsPurse("djwild", phase, results);
      $("dj-spots").innerHTML =""")
sub("""paysHtml("BAD BEAT", odds(DJ.BAD_BEAT)) + "</div>" +""", """pillsOver(phase, results, "badbeat") + paysHtml("BAD BEAT", odds(DJ.BAD_BEAT)) + "</div>" +""")
sub("""paysHtml("TRIPS", tripsOdds()) + "</div>" +""", """pillsOver(phase, results, "trips") + paysHtml("TRIPS", tripsOdds()) + "</div>" +""")
sub("""paysHtml("BLIND", odds(DJ.BLIND)) + "</div>" +""", """pillsOver(phase, results, "blind") + paysHtml("BLIND", odds(DJ.BLIND)) + "</div>" +""")
sub("""          "<div></div>" +
          '<div class="mid" style="flex-direction:column">' +
            spotHtml("dj-play", "ring", "PLAY", playStake, false, NEON) +""",
    """          '<div class="mu-mainpill">' + pillsOver(phase, results, "main") + "</div>" +
          '<div class="mid" style="flex-direction:column">' +
            spotHtml("dj-play", "ring", "PLAY", playStake, false, NEON) +""")
# Ultimate Texas Hold'em
sub("""      var host = $("uth-spots");
      host.innerHTML =""",
    """      var host = $("uth-spots");
      pillsPurse("holdem", phase, results);
      host.innerHTML =""")
sub("""paysHtml("BAD BEAT", UTH.BAD_BEAT.slice(1).map(function (r) {""", """pillsOver(phase, results, "badbeat") + paysHtml("BAD BEAT", UTH.BAD_BEAT.slice(1).map(function (r) {""")
sub("""paysHtml("TRIPS", odds(UTH.TRIPS)) + "</div>" +""", """pillsOver(phase, results, "trips") + paysHtml("TRIPS", odds(UTH.TRIPS)) + "</div>" +""")
sub("""paysHtml("PLAY BET", [""", """pillsOver(phase, results, "main") + paysHtml("PLAY BET", [""")
sub("""paysHtml("BLIND", odds(UTH.BLIND)) + "</div>" +""", """pillsOver(phase, results, "blind") + paysHtml("BLIND", odds(UTH.BLIND)) + "</div>" +""")

# ---- every chip stack carries its exact amount, so the hold-to-pour bubble can show what's on THAT spot ----
sub("""    return html;
  }

  // ---------- the floor ----------""",
"""    return html + '<i class="amt-raw" data-amt="' + amount + '" hidden></i>';
  }

  // ---------- the floor ----------""")

# ---- the floor plate on every game menu: change rooms without going back to the lobby ----
import re as _re
_PLATE = '<button class="lb-plate room gm-floor" type="button" aria-label="Change floor" hidden><span class="rungs"></span><span class="nm"></span><span class="lim"></span><span class="arrow">▸</span></button>'
h, _np = _re.subn(r'(<div class="(?:cm|bjm)-head">.*?</div>)', lambda m: m.group(1) + "\n    " + _PLATE, h, flags=_re.S)
assert _np == 5, _np
sub('<div class="pk-head"><b>POKER</b><span id="pk-sign">SIX TABLES</span></div>',
    '<div class="pk-head"><b>POKER</b><span id="pk-sign">SIX TABLES</span></div>\n    ' + _PLATE)
sub("""            self.enter(room);
            $("ov-floor").classList.remove("on");
            self.showLobby();""",
    """            self.enter(room);
            $("ov-floor").classList.remove("on");
            // picked from a game menu: stay on it, with the new room's limits
            if (self._floorFrom) { var back = self._floorFrom; self._floorFrom = null; self.renderRoomRow(); paintRun("lb-campaign-line"); self.show(back); }
            else self.showLobby();""")
sub("""      window.scrollTo(0, 0);
    },
    showMenu: function () { TT.on = false;""",
    """      paintFloors();
      window.scrollTo(0, 0);
    },
    showMenu: function () { TT.on = false;""")
sub("""  $("lb-roomplate").addEventListener("click", function () { Shell.showFloor(); });""",
    """  $("lb-roomplate").addEventListener("click", function () { Shell._floorFrom = null; Shell.showFloor(); });
  /** The same room plate the lobby wears, on each game menu: what room you're in and its limits; tap to change. */
  function paintFloors() {
    var on = Shell.mode === "campaign", plates = document.querySelectorAll(".gm-floor");
    if (!plates.length) return;
    var r = on ? Shell.getRoom() : null, at = on ? Shell.roomIndex() : 0, rungs = "";
    for (var k = 0; on && k < FLOOR_TINTS.length; k++) {
      rungs += '<b class="' + (k <= at ? "" : "off") + '" style="height:' + (k <= at ? 4 + k * 2.2 : 3) + 'px"></b>';
    }
    plates.forEach(function (p) {
      p.hidden = !on;
      if (!on) return;
      p.style.setProperty("--rc", FLOOR_TINTS[at]);
      p.querySelector(".rungs").innerHTML = rungs;
      p.querySelector(".nm").textContent = r.name.toUpperCase();
      p.querySelector(".lim").textContent = roomSign(r) + " · " + roomSideSign(r);
    });
  }
  document.querySelectorAll(".gm-floor").forEach(function (p) {
    p.addEventListener("click", function () {
      var scr = document.querySelector(".screen.on");
      Shell._floorFrom = scr ? scr.id.replace("screen-", "") : null;
      Shell.showFloor();
    });
  });""")

# ---- campaign on the front page folds up like Play Testing ----
sub('<div class="mm-lane campaign" style="--c:#FFD24D">',
    '<div class="mm-lane campaign" id="mm-campaign" style="--c:#FFD24D">')
sub('<div class="mm-hdr"><span class="nm">CAMPAIGN</span></div>',
    '<div class="mm-hdr" id="mm-campaign-hdr" role="button" tabindex="0" aria-expanded="false"><span class="nm">CAMPAIGN</span>'
    '<span class="tag" id="mm-camp-tag"></span><span class="chev" aria-hidden="true">▸</span></div>')
sub("""    var lane = $("mm-testing"), hdr = $("mm-testing-hdr");""",
    """    (function () {
      var cl = $("mm-campaign"), ch = $("mm-campaign-hdr"), big = $("mm-big"), tag = $("mm-camp-tag");
      function sync() { tag.textContent = big.textContent; }
      function flipC() {
        var open = cl.classList.toggle("open");
        ch.setAttribute("aria-expanded", open ? "true" : "false");
        if (open) setTimeout(function () { cl.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, 30);
      }
      ch.addEventListener("click", flipC);
      ch.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); flipC(); } });
      try { new MutationObserver(sync).observe(big, { childList: true, characterData: true, subtree: true }); } catch (e) {}
      sync();
    })();
    var lane = $("mm-testing"), hdr = $("mm-testing-hdr");""")

# ---- lightning roulette: a chip on a struck number slides left so the multiplier pill beside it can be read ----
sub("""        chip.style.left = PX(cen.x); chip.style.top = PY(cen.y);
        chip.innerHTML = chipHtml(bets[id], 62);
        armDrag(chip, id);""",
    """        var struck = id.indexOf("s-") === 0 && strikes && strikes[id.slice(2)] != null;
        chip.style.left = PX(cen.x - (struck ? 52 : 0)); chip.style.top = PY(cen.y);
        chip.innerHTML = chipHtml(bets[id], 62);
        armDrag(chip, id);""")

# ---- menu music starts everyone at 2% (once), and the dial moves a point at a time ----
sub('music: Math.min(1, Math.max(0, store.get("ftb.music", 0.3)))',
    'music: (function () { if (!store.get("ftb.music2", 0)) { store.set("ftb.music2", 1); store.set("ftb.music", 0.02); } '
    'return Math.min(1, Math.max(0, store.get("ftb.music", 0.02))); })()')
sub('id="sf-music" min="0" max="100" step="5" value="30"', 'id="sf-music" min="0" max="100" step="1" value="2"')

# ---- points week: going broke doesn't drop you a floor; the free rebuy puts you right back at $10,000 ----
sub("""    demoteIfBroke: function () {
      var i = this.roomIndex(), b = this.getBankroll();""", """    demoteIfBroke: function () {
      var i = this.roomIndex(), b = this.getBankroll();
      // a tournament points week: a busted game is about to be rebought to $10,000, and the rebuy picks its floor
      if (typeof TT !== "undefined" && TT.on && TT.points && b < 25) return;""")
# ---- points week: each game has its own floor, and sitting down puts you on the highest one that game's wallet can buy into ----
sub("""    demoteIfBroke: function () {""", """    autoFloor: function () {
      if (typeof TT === "undefined" || !TT.on || !TT.points) return;
      var b = this.getBankroll(), i = ROOMS.length - 1;
      while (i > 0 && b < ROOMS[i].buyIn) i--;
      store.setStr(wkey("room"), ROOMS[i].key);
    },
    demoteIfBroke: function () {""")

# ---- blackjack (Free Bet and Blazing 777): drag a stack of chips from one spot to another, or off to the rack ----
sub("""    function on(root, sel, fn) {
      var el = root.querySelector(sel);
      if (el) el.addEventListener("click", fn);
    }""", """    var bjNoClick = false;   // a drag just ended: the click it leaves behind isn't a bet
    function on(root, sel, fn) {
      var el = root.querySelector(sel);
      if (el) el.addEventListener("click", function (e) { if (bjNoClick) { bjNoClick = false; return; } fn(e); });
    }
    var BJ_SPOT = { "bj-betspot": "main", "bj-boyspot": "pot", "bj-push22spot": "push22", "bj-luxspot": "trilux", "bj-busterspot": "superbuster" };
    function bjGet(k) { return k === "pot" ? potBet : k === "trilux" ? triluxBet : k === "superbuster" ? superBusterBet : k === "push22" ? push22SideBet : bet; }
    function bjSet(k, v) {
      if (k === "pot") potBet = v; else if (k === "trilux") triluxBet = v; else if (k === "superbuster") superBusterBet = v;
      else if (k === "push22") push22SideBet = v; else bet = v;
    }
    /** A stack on a spot: a tap still adds a chip; a drag lifts the chosen chip's worth (or all of it) and drops it on
        another spot, or back on the rack to take it down. Anywhere else, it goes back where it was. */
    function bjArmDrag(root) {
      Object.keys(BJ_SPOT).forEach(function (id) {
        var el = root.querySelector("#" + id); if (!el) return;
        var k = BJ_SPOT[id];
        el.addEventListener("pointerdown", function (e) {
          if (phase !== "betting" || !(bjGet(k) > 0) || !e.isPrimary) return;
          var x0 = e.clientX, y0 = e.clientY, moved = false, ghost = null, lift = Math.min(selectedChip, bjGet(k));
          var pl = el.querySelector(".placed"), r = (pl && pl.offsetWidth ? pl : el).getBoundingClientRect();
          function mv(ev) {
            var dx = ev.clientX - x0, dy = ev.clientY - y0;
            if (!moved && Math.abs(dx) + Math.abs(dy) > 9) {
              moved = true;
              ghost = document.createElement("div"); ghost.className = "dt-ghost";
              var sz = Math.min(r.width, r.height) || 46;
              ghost.style.left = (r.left + r.width / 2 - sz / 2) + "px"; ghost.style.top = (r.top + r.height / 2 - sz / 2) + "px";
              ghost.style.width = sz + "px"; ghost.style.height = sz + "px";
              ghost.innerHTML = chipHtml(lift, sz);
              document.body.appendChild(ghost);
            }
            if (ghost) { ev.preventDefault(); ghost.style.transform = "translate(" + dx + "px," + dy + "px)"; }
          }
          function up(ev) {
            window.removeEventListener("pointermove", mv); window.removeEventListener("pointerup", up); window.removeEventListener("pointercancel", up);
            if (!moved) return;
            bjNoClick = true; setTimeout(function () { bjNoClick = false; }, 400);
            if (ghost) ghost.remove();
            var at = document.elementFromPoint(ev.clientX, ev.clientY);
            var to = at && at.closest ? at.closest("#" + Object.keys(BJ_SPOT).join(", #")) : null;
            var dst = to ? BJ_SPOT[to.id] : null, lim = Shell.limits();
            if (dst && dst !== k) {
              var ok = allow(lim, lift, bjGet(dst), dst !== "main");
              if (ok > 0) { bjSet(k, bjGet(k) - ok); bjSet(dst, bjGet(dst) + ok); chipHist = []; setMessage(SPOT_SHOUT[dst]); }
              else setMessage(refusal(lim, dst !== "main"));
            } else if (at && at.closest && at.closest("#bj-bottom .rack")) {
              bjSet(k, bjGet(k) - lift); chipHist = [];
              setMessage(bjGet(k) > 0 ? fmt(lift) + " taken down" : "Chip taken down");
            }
            renderTop(); renderBottom();
          }
          window.addEventListener("pointermove", mv, { passive: false });
          window.addEventListener("pointerup", up); window.addEventListener("pointercancel", up);
        });
      });
    }""")
sub("""      fillPlaced(spots, "#bj-push22spot", phase === "betting" ? push22SideBet : push22SideStake);
      return spots;""", """      fillPlaced(spots, "#bj-push22spot", phase === "betting" ? push22SideBet : push22SideStake);
      bjArmDrag(spots);
      return spots;""")
sub("""      fillPlaced(row, "#bj-luxspot", phase === "betting" ? triluxBet : triluxStake, 38);
      return row;""", """      fillPlaced(row, "#bj-luxspot", phase === "betting" ? triluxBet : triluxStake, 38);
      bjArmDrag(row);
      return row;""")

# ---- every poker table: drag a chip stack between spots, or back to the rack to take it down ----
sub("""  function chipHtml(amount, size) {""", """  /** One drag for every table's spots. o.map: selector -> bet key; o.get/o.set read and write a bet;
      o.add(key, amount) places it through the table's own rules (limits, ante + blind room);
      o.rack: where a chip goes to come down; o.done(): redraw. A tap is still the spot's own click. */
  var chipDragEat = 0;
  document.addEventListener("click", function (e) {
    if (chipDragEat && Date.now() < chipDragEat) { chipDragEat = 0; e.stopPropagation(); e.preventDefault(); }
  }, true);
  function chipDrag(root, o) {
    if (!root) return;
    var sels = Object.keys(o.map);
    sels.forEach(function (sel) {
      var el = root.querySelector(sel), k = o.map[sel];
      if (!el || el.disabled || !(o.get(k) > 0)) return;
      el.onpointerdown = function (e) {
        if (!o.live() || !(o.get(k) > 0) || !e.isPrimary) return;
        var x0 = e.clientX, y0 = e.clientY, moved = false, ghost = null, lift = Math.min(o.chip(), o.get(k));
        var pl = el.querySelector(".placed"), r = (pl && pl.offsetWidth ? pl : el).getBoundingClientRect();
        function mv(ev) {
          var dx = ev.clientX - x0, dy = ev.clientY - y0;
          if (!moved && Math.abs(dx) + Math.abs(dy) > 9) {
            moved = true;
            ghost = document.createElement("div"); ghost.className = "dt-ghost";
            var sz = Math.min(r.width, r.height) || 40;
            ghost.style.left = (r.left + r.width / 2 - sz / 2) + "px"; ghost.style.top = (r.top + r.height / 2 - sz / 2) + "px";
            ghost.style.width = sz + "px"; ghost.style.height = sz + "px";
            ghost.innerHTML = chipHtml(lift, sz);
            document.body.appendChild(ghost);
            if (pl) pl.style.opacity = o.get(k) > lift ? "1" : ".25";
          }
          if (ghost) { ev.preventDefault(); ghost.style.transform = "translate(" + dx + "px," + dy + "px)"; }
        }
        function up(ev) {
          window.removeEventListener("pointermove", mv); window.removeEventListener("pointerup", up); window.removeEventListener("pointercancel", up);
          if (!moved) return;
          if (ev.type === "pointercancel") { if (ghost) ghost.remove(); o.done(); return; }   // the phone took the touch: put it all back
          chipDragEat = Date.now() + 150;
          if (ghost) ghost.remove();
          var at = document.elementFromPoint(ev.clientX, ev.clientY), dst = null;
          if (at && at.closest) sels.forEach(function (s) { if (!dst && at.closest(s)) dst = o.map[s]; });
          if (dst && dst !== k) {
            o.set(k, o.get(k) - lift);
            var before = o.get(dst);
            o.add(dst, lift);
            var got = o.get(dst) - before;
            if (got < lift) o.set(k, o.get(k) + lift - got);
          } else if (!dst && at && at.closest && at.closest(o.rack)) {
            o.set(k, o.get(k) - lift);
            o.say(o.get(k) > 0 ? fmt(lift) + " taken down" : "Chip taken down");
          }
          o.done();
        }
        window.addEventListener("pointermove", mv, { passive: false });
        window.addEventListener("pointerup", up); window.addEventListener("pointercancel", up);
      };
    });
  }
  function chipHtml(amount, size) {""")
for pre, spots, keys in [
    ("uth", "uth-spots", [("ante","ante"),("blind","ante"),("trips","trips"),("badbeat","badBeat")]),
    ("dj", "dj-spots", [("ante","ante"),("blind","ante"),("trips","trips"),("badbeat","badBeat")]),
    ("mu", "mu-spots", [("ante","ante"),("blind","ante"),("flushplus","flushPlus"),("bonus","bonus")]),
    ("is", "is-spots", [("ante","ante"),("flushrush","flushRush"),("superrush","superRush")]),
]:
    names = sorted(set(k for k,_ in keys if k != "blind"))
    m = ", ".join('"#%s-%s": "%s"' % (pre, k, "ante" if k == "blind" else k) for k,_ in keys)
    var = dict((k, v) for k, v in keys if k != "blind")
    get = " : ".join('k === "%s" ? %s' % (k, v) for k, v in var.items()) + " : 0"
    st = " else ".join('if (k === "%s") %s = v;' % (k, v) for k, v in var.items())
    sub('      $("%s-ante").addEventListener("click", function () { place("ante"); });\n      }' % pre,
        '      $("%s-ante").addEventListener("click", function () { place("ante"); });\n      }\n'
        '      if (betting) chipDrag($("%s"), { map: { %s },\n'
        '        live: function () { return phase === "betting"; }, chip: function () { return selectedChip; },\n'
        '        get: function (k) { return %s; },\n'
        '        set: function (k, v) { %s },\n'
        '        add: function (k, v) { var s = selectedChip; selectedChip = v; try { place(k); } finally { selectedChip = s; } },\n'
        '        rack: "#%s-rack, #%s-actions", say: setMessage, done: function () { %srenderTop(); renderSpots(); } });'
        % (pre, spots, m, get, st, pre, pre, "chipHist = []; " if pre in ("uth", "dj") else ""))
sub("  .dt-ghost { position: fixed;", "  .uth-spot, .pg-spot, #dd-spots .spot, #dz-bet, #bj-betspot, #bj-boyspot, #bj-push22spot, #bj-luxspot, #bj-busterspot, #bj-fortunespot { touch-action: none; }\n  .uth-spot .placed, .pg-spot .placed, #dd-spots .spot .placed { touch-action: none; cursor: grab; }\n  .dt-ghost { position: fixed;")
# Double Down Madness
sub('      fill(s, "#dd-pairspot", betting ? pairBet : pairStake, 32);',
    '''      fill(s, "#dd-pairspot", betting ? pairBet : pairStake, 32);
      if (betting) chipDrag(s, { map: { "#dd-betspot": "main", "#dd-pushspot": "push22", "#dd-pairspot": "pair" },
        live: function () { return phase === "betting"; }, chip: function () { return selectedChip; },
        get: function (k) { return k === "push22" ? push22Bet : k === "pair" ? pairBet : bet; },
        set: function (k, v) { if (k === "push22") push22Bet = v; else if (k === "pair") pairBet = v; else bet = v; },
        add: function (k, v) { var q = selectedChip; selectedChip = v; try { addChip(k); } finally { selectedChip = q; } },
        rack: "#dd-rack, #dd-actions", say: setMessage, done: function () { chipHist = []; renderTop(); renderSpots(); } });''')
# Destroyer: one spot, so the drag only takes it down
sub('''          : '<span class="cap">BET</span>');
      $("dz-shuffle").style.visibility''', '''          : '<span class="cap">BET</span>');
      spot.onpointerdown = null;
      if (phase === "betting") chipDrag(spot.parentNode, { map: { "#dz-bet": "bet" },
        live: function () { return phase === "betting"; }, chip: function () { return selectedChip; },
        get: function () { return bet; }, set: function (k, v) { bet = v; }, add: function () {},
        rack: "#dz-rack, #dz-actions", say: setMessage, done: function () { renderTop(); renderBet(); } });
      $("dz-shuffle").style.visibility''')

# ---- card sounds: a hand can opt out (data-cardsnd="off"), or count as one pile however it's split (data-cardsnd="pool") ----
sub("""      for (var i = 0; i < cards.length; i++) {
        var k = spotOf(cards[i].parentNode, screen);""", """      for (var i = 0; i < cards.length; i++) {
        var q = cards[i].closest("[data-cardsnd]");
        if (q && q.getAttribute("data-cardsnd") === "off") continue;
        var k = q ? "pool:" + q.id : spotOf(cards[i].parentNode, screen);""")
sub("""        if ((recs[i].oldValue || "").split(/s+/).indexOf("up") >= 0) continue;""",
    """        if ((recs[i].oldValue || "").split(/\\s+/).indexOf("up") >= 0) continue;   // was /s+/: a face-up card changing any other class turned over again
        if (el.closest('[data-cardsnd="off"]')) continue;""")
# I Luv Suits: only your own cards make a sound; sorting them into the flush and the rest is not a deal
sub('<div class="cards is-hand" id="is-dealer" style="margin-top:4px"></div>', '<div class="cards is-hand" id="is-dealer" data-cardsnd="off" style="margin-top:4px"></div>')
sub('<div class="cards is-hand" id="is-hole" style="margin-top:4px"></div>', '<div class="cards is-hand" id="is-hole" data-cardsnd="pool" style="margin-top:4px"></div>')

# ---- card backs: pick one in Settings (kept on this phone) ----
import base64 as _b64
_classic = re.search(r'\.card \.back \{\s*transform: rotateY\(180deg\);\s*background: #0A0507 url\("(data:image/webp;base64,[^"]+)"\)', h).group(1)
_boys = "data:image/webp;base64," + _b64.b64encode((here / "cardbacks" / "back_boys.webp").read_bytes()).decode()
# the 4 The Boys back is the default; the old back stays as ORIGINAL
_graf = "data:image/webp;base64," + _b64.b64encode((here / "cardbacks" / "back_graffiti.webp").read_bytes()).decode()
# the graffiti back is everyone's default now
_blood = "data:image/webp;base64," + _b64.b64encode((here / "cardbacks" / "back_blood.webp").read_bytes()).decode()
# the blood back is everyone's default now (v2.47)
CARDBACKS = [("blood", "BLOOD", _blood), ("graffiti", "GRAFFITI", _graf), ("classic", "4 THE BOYS", _boys), ("original", "ORIGINAL", _classic)] + [
    (k, n, "data:image/webp;base64," + _b64.b64encode((here / "cardbacks" / f"back_{k}.webp").read_bytes()).decode())
    for k, n in [("dragon", "DRAGON"), ("neon", "NEON"), ("crown", "CROWN TAG")]]
_cbcss = f'  html:not([data-cb]) .card .back {{ background-image: url("{_blood}"); }}\n'
_cbcss += "".join(f'  html[data-cb="{k}"] .card .back {{ background-image: url("{u}"); }}\n' for k, n, u in CARDBACKS)
_cbcss += "".join(f'  .cb-opt[data-cb="{k}"] i {{ background-image: url("{u}"); }}\n' for k, n, u in CARDBACKS)
# Gen Pop Week deals everyone its own back while that week is live (any mode), then hands back their pick
_gpback = "data:image/webp;base64," + _b64.b64encode((here / "cardbacks" / "back_genpop.webp").read_bytes()).decode()
_cbcss += f'  html[data-wk="genpop"] .card .back {{ background-image: url("{_gpback}") !important; }}\n'
_xmback = "data:image/webp;base64," + _b64.b64encode((here / "cardbacks" / "back_xmas.webp").read_bytes()).decode()
_cbcss += f'  html[data-wk="xmas"] .card .back {{ background-image: url("{_xmback}") !important; }}\n'
_cbcss += """  .cb-box { width: 100%; max-width: 380px; margin-top: 14px; }
  .cb-box .hd { font-family: var(--display); font-size: 11px; letter-spacing: .16em; color: rgba(245,241,232,.8); text-align: center; margin-bottom: 8px; }
  .cb-row { display: grid; grid-template-columns: repeat(4, 64px); justify-content: center; gap: 12px 10px; }
  .cb-opt { display: flex; flex-direction: column; align-items: center; gap: 5px; padding: 0; background: none; border: 0; color: rgba(245,241,232,.55);
            font-family: var(--mono); font-size: 7px; letter-spacing: .1em; white-space: nowrap; cursor: pointer; }
  .cb-opt i { display: block; width: 52px; height: 78px; border-radius: 6px; background: #0A0507 center/cover no-repeat;
              box-shadow: 0 4px 10px rgba(0,0,0,.5); outline: 2px solid transparent; outline-offset: 2px; transition: outline-color .15s, transform .15s; }
  .cb-opt.on { color: #FFD24D; }
  .cb-opt.on i { outline-color: #FFD24D; transform: translateY(-3px); }
"""
sub("  .st-foot {", _cbcss + "  .st-foot {")
sub('      <div class="st-foot">BOTH ARE KEPT ON THIS PHONE', '''      <div class="cb-box"><div class="hd">CARD BACK</div><div class="cb-row" id="cb-row">'''
    + "".join(f'<button class="cb-opt" data-cb="{k}" type="button"><i></i>{n}</button>' for k, n, u in CARDBACKS)
    + '''</div></div>
      <div class="st-foot">BOTH ARE KEPT ON THIS PHONE''')
sub("</body>", """<script>
(function () {
  var KEY = "ftb.cardback", root = document.documentElement;
  // once: everyone starts on the graffiti back (they can still pick another after)
  try { if (!localStorage.getItem("ftb.cb.graffiti")) { localStorage.setItem("ftb.cb.graffiti", "1"); } } catch (e) {}
  // once more: everyone moves to the blood back (they can still pick another after)
  try { if (!localStorage.getItem("ftb.cb.blood")) { localStorage.setItem("ftb.cb.blood", "1"); localStorage.setItem(KEY, "blood"); } } catch (e) {}
  function get() {
    var k = "blood";
    try { k = localStorage.getItem(KEY) || "blood"; } catch (e) {}
    return document.querySelector('.cb-opt[data-cb="' + k + '"]') ? k : "blood";   // a back that's been taken out goes back to the default
  }
  function apply(k) {
    root.setAttribute("data-cb", k);
    var row = document.getElementById("cb-row");
    if (row) [].forEach.call(row.children, function (b) { b.classList.toggle("on", b.getAttribute("data-cb") === k); });
  }
  apply(get());
  var row = document.getElementById("cb-row");
  if (row) row.addEventListener("click", function (e) {
    var b = e.target.closest(".cb-opt"); if (!b) return;
    var k = b.getAttribute("data-cb");
    try { localStorage.setItem(KEY, k); } catch (e2) {}
    apply(k);
  });
})();
</script>
</body>""")

# ---- no walking away from a hand ----
# Leaving a table mid-hand and coming back started a fresh hand, and the chips
# already on the felt went with the old one. Each table now says when a hand
# is live, and the way out waits until it is over.
BUSY_DEFAULT = 'phase !== "betting" && phase !== "result"'
BUSY = {"Holdem": None, "DjWild": None, "Shootout": None, "MiniUth": None, "IluvSuits": None,
        "Destroyer": None, "SicBo": None, "Roulette": None, "Wheel": None, "Keno": None,
        "Mines": None, "Blackjack": None, "DoubleDown": None, "Baccarat": None,
        "DragonTiger": None, "Plinko": "inFlight()", "Craps": 'phase === "rolling" || atRisk() > 0'}
for name, test in BUSY.items():
    a = h.index("\n  var %s = (function () {" % name)
    b = h.index("\n  })();", a)
    body = h[a:b]
    r = body.rindex("\n    return {")
    # credit: the hot game's second helping, put straight onto the table's own stack
    draw = "updateMoney" if name == "Baccarat" else "renderAll"
    credit = " credit: function (x) { bankroll += x; syncWallet(); try { %s(); } catch (e) {} }, cash: function () { return bankroll; }," % draw
    # seatOk: nothing is in motion, so the table can be left as it lies and picked up again
    still = {"Craps": 'phase === "rolling"', "Plinko": "inFlight()"}.get(name, test or BUSY_DEFAULT)
    credit += " seatOk: function () { return !(%s); }," % still
    body = body[:r] + "\n    return { busy: function () { return %s; },%s" % (test or BUSY_DEFAULT, credit) + body[r + len("\n    return {"):]
    h = h[:a] + body + h[b:]

# ---- walk-ups: a friend's tip goes down as a real bet on the felt ----
# tip(spot, v): puts v on that spot through the table's own placing (limits and
# bankroll apply) and says how much went down. phase(): where the hand is.
def tipfn(get, put, draw="renderAll"):
    return (" tip: function (spot, v) { if (phase !== \"betting\") return 0; var sc = selectedChip, before = %s; selectedChip = v;"
            " try { %s; } catch (e) {} finally { selectedChip = sc; } try { %s(); } catch (e) {} return %s - before; },"
            " phase: function () { return phase; }, variant: function () { return typeof variant === \"undefined\" ? \"\" : variant; },"
            " tipOn: function (spot) { try { return %s; } catch (e) { return 0; } },"
            " redraw: function () { try { %s(); } catch (e) {} },") % (get, put, draw, get, get, draw)
# untip(spot, v): the friend's chips came off the "last bet", so REBET doesn't keep them
def lastBet(expr): return ' untip: function (spot, v) { try { %s } catch (e) {} },' % expr
def fromLast(obj, key="spot"):
    return 'var k = %s; if (%s[k]) { %s[k] = Math.max(0, %s[k] - v); if (!%s[k]) delete %s[k]; }' % (key, obj, obj, obj, obj, obj)
TIPFN = {
  "Holdem": tipfn('(spot === "trips" ? trips : badBeat)', 'place(spot)') +
    lastBet('if (spot === "trips") lastTrips = Math.max(0, lastTrips - v); else lastBadBeat = Math.max(0, lastBadBeat - v);'),
  "DjWild": tipfn('(spot === "trips" ? trips : badBeat)', 'place(spot)') +
    lastBet('if (spot === "trips") lastTrips = Math.max(0, lastTrips - v); else lastBadBeat = Math.max(0, lastBadBeat - v);'),
  "MiniUth": tipfn('(spot === "flushplus" ? flushPlus : bonus)', 'place(spot)') +
    lastBet('if (spot === "flushplus") lastFlushPlus = Math.max(0, lastFlushPlus - v); else lastBonus = Math.max(0, lastBonus - v);'),
  "Baccarat": tipfn('(bets[spot] || 0)', 'addBet(spot)', "updateMoney") + lastBet(fromLast("lastBets")),
  "DragonTiger": tipfn('(bets[spot] || 0)', 'addChip(spot)') + lastBet(fromLast("lastBets")),
  "SicBo": tipfn('(bets[spot] || 0)', 'addChip(spot)') + lastBet(fromLast("lastBets")),
  "Wheel": tipfn('(bets[spot] || 0)', 'addChip(spot)') + lastBet(fromLast("lastBets")),
  "Blackjack": tipfn('(spot === "trilux" ? triluxBet : push22SideBet)', 'addChip(spot)') +
    lastBet('if (spot === "trilux") lastTrilux = Math.max(0, lastTrilux - v); else lastPush22Side = Math.max(0, lastPush22Side - v);'),
  "Roulette": tipfn('(bets[tipRoute(spot).id] || 0)', 'addChip(tipRoute(spot))') +
    lastBet('var k = tipRoute(spot).id; if (lastBets[k]) { lastBets[k] = Math.max(0, lastBets[k] - v); if (!lastBets[k]) { delete lastBets[k]; delete lastDefs[k]; delete lastCens[k]; } }'),
  # keno: the friend's number gets marked on your ticket (2 = it was already yours, so it stays)
  "Keno": (" tip: function (spot) { if (phase !== \"betting\") return 0; var n = +spot.slice(2);"
           " if (picks.indexOf(n) >= 0) return 2; if (picks.length >= MAX) return 0;"
           " picks.push(n); noteText = \"\"; msgText = picks.length + \" marked\"; renderAll(); return 1; },"
           " phase: function () { return phase; },"
           " untip: function (spot, v) { if (v !== 1) return; var n = +spot.slice(2), i = lastPicks.indexOf(n); if (i >= 0) lastPicks.splice(i, 1); },"),
}
for name, fn in TIPFN.items():
    a = h.index("\n  var %s = (function () {" % name)
    b = h.index("\n  })();", a)
    body = h[a:b]
    r = body.rindex("\n    return { busy:")
    body = body[:r] + "\n    return {" + fn + body[r + len("\n    return {"):]
    h = h[:a] + body + h[b:]
# roulette: where a tip's chips go
sub("    function routeArt(artX, artY) {", """    function tipRoute(spot) {
      var i, p;
      if (spot.indexOf("n:") === 0) {
        var n = +spot.slice(2), r = Math.floor((n - 1) / 3), c = (n - 1) % 3;
        p = anchorPx(c + 0.5, r + 1.5);
        return { id: "s-" + n, bet: straight(n), cx: p.x, cy: p.y };
      }
      if (spot.indexOf("dz-") === 0) {
        i = +spot.slice(3);
        var dt = A.GRID_TOP + i * 4 * A.ROW_PITCH, db = A.GRID_TOP + (i + 1) * 4 * A.ROW_PITCH;
        return { id: spot, bet: dozen(i), cx: (A.DOZENS_LEFT + A.DOZENS_RIGHT) / 2, cy: (dt + db) / 2 };
      }
      for (i = 0; i < EVENS.length; i++) if (EVENS[i][0] === spot)
        return { id: spot, bet: EVENS[i][1], cx: (A.EVEN_EDGES[i] + A.EVEN_EDGES[i + 1]) / 2, cy: (A.EVEN_TOP + A.EVEN_BOTTOM) / 2 };
      return null;
    }
    function routeArt(artX, artY) {""")

# ---- free bet blackjack: a pair of 5s splits free, it never doubles ----
sub("          var freeDbl = live && !h.aceSplit && canFreeDouble(h.cards);",
    "          var freeDbl = live && !h.aceSplit && canFreeDouble(h.cards) &&\n"
    "            !(h.cards.length === 2 && h.cards[0].rank === \"5\" && h.cards[1].rank === \"5\");")

# ---- free bet blackjack: the free-double coins are the gold logo ----
sub("""coinsHtml += '<img class="coin" src="' + BOYS_IMG + '" alt="coin">';""",
    """coinsHtml += '<img class="coin" src="' + COIN_IMG + '" alt="coin">';""")

# ---- Ultimate Hold'em and DJ Wild: their own, bigger Bad Beat caps ----
sub('  function badBeatRefusal(limits) { return "Bad Beat max $" + fmt(limits.badBeatMax); }',
    '  function badBeatRefusal(limits) { return "Bad Beat max $" + fmt(limits.badBeatMax); }\n'
    '  function doubleBadBeat(limits) {\n'
    '    var l = {}; for (var k in limits) l[k] = limits[k];\n'
    '    // by room: Basement 50, Main Floor 250, High Limit 500, Salon 1,000, Whale Room 5,000\n'
    '    l.badBeatMax = { 25: 50, 50: 250, 75: 500, 100: 1000, 125: 5000 }[limits.badBeatMax] || limits.badBeatMax;\n'
    '    return l;\n'
    '  }')
sub('var amount = spot === "badbeat" ? allowBadBeat(lim, affordable, badBeat)',
    'var amount = spot === "badbeat" ? allowBadBeat(doubleBadBeat(lim), affordable, badBeat)')
sub('if (amount <= 0) { setMessage(spot === "badbeat" ? badBeatRefusal(lim) : refusal(lim, side)); return; }',
    'if (amount <= 0) { setMessage(spot === "badbeat" ? badBeatRefusal(doubleBadBeat(lim)) : refusal(lim, side)); return; }')
sub("""        amount = allowBadBeat(lim, affordable, badBeat);
        refused = badBeatRefusal(lim);""",
"""        amount = allowBadBeat(doubleBadBeat(lim), affordable, badBeat);
        refused = badBeatRefusal(doubleBadBeat(lim));""")

# ---- Double Down Madness: an ace and a ten is a blackjack even after doubling ----
# It used to count as a plain 21 once doubled, so a dealer who drew out to 21
# (he keeps drawing while Push 22 is up) pushed it. Doubled, it now beats
# everything but a dealer blackjack and wins even money on the whole stake.
sub("""      // A hand that took a card can no longer be a blackjack, however it adds up.
      var playerBj = !doubled && isBJ(player);
      if (playerBj && dealerBj) return stake;
      if (playerBj) return wholeDollars(stake + 1.5 * betUnit);
      if (dealerBj) return 0;""",
"""      // Ace and ten on the first two cards is a blackjack. Not doubled it pays
      // 3:2; doubled, it beats every dealer hand but a blackjack at even money.
      var playerBj = !doubled && isBJ(player);
      if (playerBj && dealerBj) return stake;
      if (playerBj) return wholeDollars(stake + 1.5 * betUnit);
      if (dealerBj) return 0;
      if (isBJ(player)) return stake * 2;""")
sub('results.push({ label: playerBj ? "Blackjack" : "Hand", net: returned - hand.stake });',
    'results.push({ label: isBJ(hand.cards) ? "Blackjack" : "Hand", net: returned - hand.stake });')

# the tournament itself, once the menu is painted
sub("  paintMenu();\n  /* ---------- sound",
    "  paintMenu();\n" + (here / "menumusic.js").read_text() + ((here / "seat.js").read_text() if SEAT else "") + (here / "intro.js").read_text().replace("/*SPRAYFONT*/", __import__("base64").b64encode((here / "spray-title.woff2").read_bytes()).decode()).replace("/*SPRAYSCALE*/", __import__("os").environ.get("SPRAYSCALE", "1")).replace("/*NEONFONT*/", __import__("base64").b64encode((here / "tilt-neon.woff2").read_bytes()).decode()).replace("/*CHIPCLACK*/", __import__("base64").b64encode((here / "chip-clack.mp3").read_bytes()).decode()).replace("/*CANSHAKE*/", __import__("base64").b64encode((here / "can-shake.mp3").read_bytes()).decode()).replace("/*TIPSLOOP*/", __import__("base64").b64encode((here / "tips-loop.mp3").read_bytes()).decode()) + (here / "tourney.js").read_text() + "  /* ---------- sound")

# ---- big bankrolls: the money bar shrinks to fit the screen instead of pushing the page wider ----
# (a page wider than the phone makes the browser zoom out, and it comes back from texting the wrong size)
_OLDFS = """/* at a table the fullscreen button sits up top in the middle, between the back button and the money */
body:has(.screen.on .purse) .fs-btn { top: 11px; bottom: auto; right: auto; left: 50%; margin-left: -17px; }"""
h = h.replace("</head>", """<style>html, body { overflow-x: hidden; max-width: 100%; }
/* tapping fast on a bet spot was picking out its text and bringing up the phone's Copy / Select all bar:
   nothing in the game is text to pick, except the boxes you type in and Justin's posts */
body { -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent; }
input, textarea, [contenteditable], .tt-mbody, .tt-msg p { -webkit-user-select: text; user-select: text; -webkit-touch-callout: default; }
/* baccarat: the result pills float in the gap above the chips, so the table doesn't shift when they show */
#screen-baccarat #pills { height: 0; margin: 0; overflow: visible; align-items: flex-end; align-content: flex-end;
  position: relative; z-index: 3; transform: translateY(-3px); }
#pour-bub { position: fixed; z-index: 9997; display: none; align-items: center; gap: 6px; padding: 6px 12px 6px 7px; border-radius: 999px;
  background: rgba(14,11,4,.96); border: 1.5px solid #FFD24D; box-shadow: 0 6px 18px rgba(0,0,0,.6); pointer-events: none; white-space: nowrap; }
#pour-bub i { width: 18px; height: 18px; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #fff3b0, #FFD24D 55%, #b8860b);
  border: 2px dashed rgba(0,0,0,.45); box-sizing: border-box; }
#pour-bub b { font: 800 16px/1 system-ui, sans-serif; color: #FFD24D; letter-spacing: .02em; }
/*SEATCSS*/
#seat-btn { position: fixed; z-index: 9998; width: 44px; height: 34px; padding: 0; border-radius: 10px; background: rgba(8,6,14,.78);
  border: 1px solid rgba(255,210,77,.55); color: #FFD24D; font: 800 8.5px/1.15 system-ui, sans-serif; letter-spacing: .08em; text-align: center; }
#seat-btn[hidden] { display: none; }
#seat-btn:active { transform: scale(.94); }
#seat-note { position: fixed; left: 50%; top: calc(env(safe-area-inset-top, 0px) + 56px); transform: translateX(-50%); z-index: 10020; max-width: 88vw;
  padding: 9px 14px; border-radius: 999px; background: rgba(14,11,4,.96); border: 1.5px solid #FFD24D; color: #FFD24D;
  font: 800 11px/1.2 system-ui, sans-serif; letter-spacing: .08em; text-align: center; opacity: 0; pointer-events: none; transition: opacity .2s ease; }
#seat-note.on { opacity: 1; }
.seat-tag { position: absolute; left: 12px; bottom: -8px; z-index: 2; padding: 3px 8px; border-radius: 999px; background: #14101c; border: 1.5px solid #FFD24D;
  color: #FFD24D; font: 900 9px/1 system-ui, sans-serif; letter-spacing: .08em; white-space: nowrap; pointer-events: none; }
.mu-sidepill { display: flex; justify-content: center; flex-wrap: wrap; gap: 3px; margin-bottom: 4px; }
#screen-miniuth #mu-results { display: none; }
#screen-djwild #dj-results, #screen-holdem #uth-res-labels, #screen-holdem #uth-res-amounts { display: none; }
.mu-mainpill { display: flex; align-items: flex-end; justify-content: center; }
.purse { position: relative; overflow: visible !important; }
.purse > .pw { display: none !important; }
.purse[data-won] > .pw { display: flex !important; flex-direction: column; align-items: flex-end; line-height: 1.1;
  position: absolute; right: 0; left: 0; top: 21px; padding: 0 14px 3px; box-sizing: border-box; z-index: 6; pointer-events: none; }
.purse[data-hot] > .pw { background: rgba(8,6,12,.97); border: 1px solid rgba(255,255,255,.2); border-top: 0; border-radius: 0 0 11px 11px; padding-bottom: 5px; }
.purse[data-won] .pr { visibility: hidden; }
.purse .pw b { font: 11px/1.15 var(--display); color: rgba(245,241,232,.75); font-weight: 400; }
.purse .pw b.up { color: #57E06A; font-size: 12px; }
.purse .pw b.dn { color: #FF6B6B; font-size: 12px; }
#screen-blackjack .spot .placed { touch-action: none; cursor: grab; }
#screen-blackjack .spot img { pointer-events: none; -webkit-user-drag: none; }
.purse .pw i { font: italic 10px/1.1 var(--display); color: #FFB238; }
/* Mini UTH: the dealer's hand name sits beside the dealer's card, clear of the money window */
#mu-dealer-label { position: relative; }
#mu-dealer-label .badge { position: absolute; left: calc(50% + 38px); top: calc(100% + 32px); margin: 0; white-space: nowrap; }
.mu-sidepill .dj-pill { font-size: 10px; padding: 2px 9px; }
.purse.stack { flex-direction: column !important; align-items: flex-end !important; justify-content: center !important; gap: 0 !important; height: auto !important; min-height: 34px; padding: 3px 14px !important; line-height: 1.1; }
.purse.stack .lbl, .purse.stack .gap { display: none !important; }
.purse.stack > span:not(.val):not(.lbl):not(.gap):not(.pr):not(.pw) { display: contents !important; }
.purse.stack .pr { display: flex !important; align-items: baseline; justify-content: flex-end; gap: 5px; }
.purse.stack .pr .lbl { display: inline !important; font-size: 8px !important; letter-spacing: .12em; color: rgba(245,241,232,.5) !important; }
.purse.stack .pr.empty .lbl { visibility: hidden; }
.purse.stack .val.risk, .purse.stack .val.staked { font-size: 11px !important; color: rgba(245,241,232,.62) !important; font-family: var(--display); }
/* result pills pair up, two to a line, so the table fits the phone */
.dj-pills { flex-direction: row !important; flex-wrap: wrap !important; justify-content: center !important; max-width: 380px; margin-left: auto !important; margin-right: auto !important; }
</style>
<script>
(function () {
  var busy = false;
  function fit() {
    busy = false;
    var pad = 8;
    document.querySelectorAll(".purse").forEach(function (el) {
      if (!el.offsetParent) return;
      // money on top in full; right under it, what's at risk, short: −500M
      el.classList.add("stack");
      el.querySelectorAll(".val.risk, .val.staked").forEach(function (r) {
        var m = /^\\s*\\$?([\\d,]+)\\s*$/.exec(r.textContent);
        if (!m) return;
        var v = +m[1].replace(/,/g, "");
        r.dataset.raw = String(v);      // the exact figure, for anything that needs it after it's shortened
        r.textContent = v > 0 ? "−" + short(v) : "\\u00a0";
      });
      // AT RISK sits on the left of its amount
      el.querySelectorAll(".val.risk, .val.staked").forEach(function (r) {
        var row = r.parentElement;
        if (row === el) {
          var lb = r.previousElementSibling;
          row = document.createElement("span");
          el.insertBefore(row, lb && lb.classList.contains("lbl") ? lb : r);
          if (lb && lb.classList.contains("lbl")) row.appendChild(lb);
          row.appendChild(r);
        }
        row.classList.add("pr");
        row.classList.toggle("empty", !/\\d/.test(r.textContent));
      });
      el.style.zoom = "";
      var r = el.getBoundingClientRect();
      if (r.right <= innerWidth - pad || r.width <= 0) return;
      var room = innerWidth - pad - r.left;
      el.style.zoom = String(Math.max(0.55, Math.floor(room / r.width * 100) / 100));
    });
  }
  function short(v) {
    if (v < 1e6) return v.toLocaleString("en-US");
    var u = v >= 1e12 ? [1e12, "T"] : v >= 1e9 ? [1e9, "B"] : [1e6, "M"], x = v / u[0], d = x >= 100 ? 0 : x >= 10 ? 1 : 2;
    var t = (Math.floor(x * Math.pow(10, d) + 1e-6) / Math.pow(10, d)).toFixed(d);
    if (d) t = t.replace(/0+$/, "").replace(/\\.$/, "");
    return t + u[1];
  }
  function soon() { if (!busy) { busy = true; requestAnimationFrame(fit); } }
  // the money window's second line after a hand: +what you won, or on a 2x game  400B / ×2 / 800B
  function pw(el) {
    if (!el) return null;
    var b = el.querySelector(".pw");
    if (!b) { b = document.createElement("span"); b.className = "pw"; el.appendChild(b); }
    return b;
  }
  /* It is laid OVER the at-risk line and hangs below the window: it never changes the window's
     size, so nothing on the table moves when it shows. Marked with data-won (a table that rewrites
     the window's classes can't knock it off), and it takes itself down after a few seconds. */
  var pwTimer = 0;
  window.purseWin = {
    clear: function (el) {
      if (!el) return;
      delete el.dataset.won; delete el.dataset.hot;
      var b = el.querySelector(".pw"); if (b) b.innerHTML = "";
    },
    net: function (el, v, losses) {
      if (!el || el.dataset.hot) return;
      if (losses && v < 0) { el.dataset.won = "1"; pw(el).innerHTML = '<b class="dn">−' + short(-v) + "</b>"; return; }
      if (!(v > 0)) { this.clear(el); return; }
      el.dataset.won = "1"; pw(el).innerHTML = '<b class="up">+' + short(v) + "</b>";
    },
    hot: function (el, base, x, total) {
      if (!el) return;
      el.dataset.hot = "1"; el.dataset.won = "1";
      pw(el).innerHTML = '<b>+' + short(base) + '</b><i>' + x + '</i><b class="up">+' + short(total) + "</b>";
      var self = this, mine = ++pwTimer;
      setTimeout(function () { if (mine === pwTimer && el.dataset.hot) self.clear(el); }, 8000);
    }
  };
  /* Fullscreen only. With the phone's bars gone, the page still starts below the camera strip but is
     sized as if it had the whole screen, so it is one strip too tall and scrolls for no reason.
     In fullscreen the tables are made one strip shorter. Nothing is scaled or locked, and outside
     fullscreen nothing changes. */
  var probe = null;
  function strip() {
    if (!document.body) return 0;
    if (!probe) {
      probe = document.createElement("div");
      probe.style.cssText = "position:fixed;top:0;left:0;width:0;visibility:hidden;pointer-events:none;" +
        "height:calc(env(safe-area-inset-top, 0px) + var(--fakeInset, 0px))";
    }
    if (!probe.parentNode) document.body.appendChild(probe);
    return Math.ceil(probe.getBoundingClientRect().height) || 0;
  }
  function fsCut() {
    var full = !!(document.fullscreenElement || document.webkitFullscreenElement);
    document.documentElement.style.setProperty("--fsCut", (full ? strip() : 0) + "px");
  }
  function fsSoon() { fsCut(); setTimeout(fsCut, 300); setTimeout(fsCut, 1000); }
  document.addEventListener("fullscreenchange", fsSoon);
  document.addEventListener("webkitfullscreenchange", fsSoon);
  addEventListener("resize", fsCut);
  addEventListener("resize", soon);
  document.addEventListener("visibilitychange", soon);

  /* Press and hold a bet spot to pour chips on it. After a short hold the spot is tapped for you,
     faster and faster, until you let go, slide off, or the chips stop going down (table max, or
     you're out of money). The deal/action buttons, the chip rack and the back button never repeat. */
  (function () {
    var NO = '[id$="actions"], .actions, .uth-actions, .bj-actions, .chip-btn, .wayout, .fs-btn, #wu-card, #tt-x2, #tt-rebuy, a, input, textarea, select';
    var hold = null;
    var MONEY = '.screen.on [id$="bankroll"], .screen.on [id$="staked"], .screen.on [id$="risk"]';
    function purseText() {
      var t = "";
      document.querySelectorAll(MONEY).forEach(function (e) { t += e.textContent + "|"; });
      return t;
    }
    // your finger is on the spot, so a little bubble beside it shows what you've poured so far
    var bub = null;
    function bank() {      // what's on the table right now
      var e = document.querySelector('.screen.on [id$="risk"], .screen.on [id$="staked"]');
      if (!e) return NaN;
      var t = e.textContent;
      if (/^[\\s$\\d,]*\\d[\\s$\\d,]*$/.test(t)) return +t.replace(/[^0-9]/g, "");   // freshly written, in full
      if (e.dataset.raw != null) return +e.dataset.raw;
      var d = t.replace(/[^0-9]/g, "");
      return d ? +d : 0;
    }
    function bubble() {
      var h = hold;
      if (!h || !h.fired) return;
      if (!bub) { bub = document.createElement("div"); bub.id = "pour-bub"; document.body.appendChild(bub); }
      // what is on the spot under your finger (just that spot, not a bet that rides along with it)
      var on = NaN, n = document.elementFromPoint(h.x, h.y);
      for (var up = 0; n && up < 4 && isNaN(on); up++, n = n.parentElement) {
        var raw = n.querySelector ? n.querySelector(".amt-raw") : null;
        if (raw) on = +raw.getAttribute("data-amt");
      }
      var now = bank(), put = isNaN(now) || isNaN(h.bank) ? 0 : now - h.bank;
      bub.innerHTML = "<i></i><b>" + (on > 0 ? short(on) : put > 0 ? "+" + short(put) : "×" + h.fired) + "</b>";
      var left = h.x > innerWidth / 2;          // on whichever side has the room
      bub.style.left = left ? "" : Math.min(innerWidth - 8, h.x + 46) + "px";
      bub.style.right = left ? Math.min(innerWidth - 8, innerWidth - h.x + 46) + "px" : "";
      bub.style.top = Math.max(8, h.y - 22) + "px";
      bub.style.display = "flex";
    }
    function stop() {
      if (bub) bub.style.display = "none";
      if (!hold) return;
      clearTimeout(hold.t);
      var fired = hold.fired;
      hold = null;
      // the finger coming up would be one more tap: swallow it if we were already pouring
      if (fired) { swallow = Date.now() + 400; }
    }
    var swallow = 0;
    /** The thing to tap for a spot: the spot itself (it usually has an id and stays put) rather than
        the chip drawn inside it, which is thrown away and redrawn on every chip. */
    function steady(el) {
      for (var n = el, up = 0; n && up < 4; n = n.parentElement, up++) {
        if (n.id && !n.classList.contains("screen")) {
          var r = n.getBoundingClientRect();
          if (r.width <= 240 && r.height <= 240) return n;
          break;
        }
      }
      return el;
    }
    /** One chip onto the spot under the finger. False when the pour should end. */
    function drop(h) {
      if (!document.body.contains(h.el)) {
        // redrawn out from under us: the same spot by its id if it has one (quick), else whatever is under the finger now
        var now = h.sid ? document.getElementById(h.sid) : null;
        if (!now) { now = document.elementFromPoint(h.x, h.y); if (now) now = steady(now); }
        if (!now || now.closest(NO) || !now.closest(".screen.on")) return false;
        h.el = now; h.sid = now.id || "";
      }
      h.pouring = true;
      try { h.el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, view: window, clientX: h.x, clientY: h.y })); }
      catch (err) { h.pouring = false; return false; }
      h.pouring = false;
      h.fired++;
      return true;
    }
    /* The pour speeds up the whole time you hold: a few chips a second at first, about 33 a second
       after one second, and it keeps climbing to about 330 a second (ten times that) at ten seconds. */
    function tick() {
      if (!hold) return;
      var h = hold, t = Date.now();
      if (!h.began) {
        h.began = t; h.last = t; h.owed = 1;
        if (document.body.contains(h.el)) { h.el = steady(h.el); h.sid = h.el.id || ""; }
      }
      if (!document.querySelector(MONEY)) { stop(); return; }       // left the table
      var held = (t - h.began) / 1000;
      var rate = held < 0.5 ? 11 : held < 1 ? 18 : 33 * (1 + 9 * Math.pow(Math.min(1, (held - 1) / 9), 2));
      h.owed += Math.min(rate * (t - h.last) / 1000, 40);
      h.last = t;
      var n = Math.floor(h.owed);
      h.owed -= n;
      var before = purseText(), spent = Date.now();
      for (var c = 0; c < n; c++) {
        if (hold !== h) return;
        if (!drop(h)) { stop(); return; }
        if (Date.now() - spent > 45) { h.owed = 0; break; }     // a slow phone: don't freeze, just pour what it can
      }
      // the chips have stopped going down (table max, or out of money): that's the end of the pour
      if (n > 0) { if (purseText() === before) { if (++h.dry >= 2) { stop(); return; } } else h.dry = 0; }
      bubble();
      h.t = setTimeout(tick, 25);
    }
    document.addEventListener("pointerdown", function (e) {
      stop();
      if (e.button) return;
      var el = e.target;
      if (!el || !el.closest || !el.closest(".screen.on") || !document.querySelector(MONEY)) return;
      if (el.closest(NO)) return;
      hold = { el: el, x: e.clientX, y: e.clientY, fired: 0, dry: 0, id: e.pointerId, bank: bank(), t: setTimeout(tick, 380) };
    }, true);
    document.addEventListener("pointermove", function (e) {
      if (hold && e.pointerId === hold.id && Math.abs(e.clientX - hold.x) + Math.abs(e.clientY - hold.y) > 24) stop();
    }, true);
    ["pointerup", "pointercancel"].forEach(function (n) {
      document.addEventListener(n, function (e) { if (hold && e.pointerId === hold.id) stop(); }, true);
    });
    addEventListener("blur", stop);
    document.addEventListener("visibilitychange", stop);
    document.addEventListener("click", function (e) {
      if (hold && hold.pouring) return;            // our own taps go through
      if (Date.now() < swallow && e.isTrusted) { swallow = 0; e.stopPropagation(); e.preventDefault(); }
    }, true);
    // a long press must not pop the phone's copy/save menu while pouring
    document.addEventListener("contextmenu", function (e) { if (hold || Date.now() < swallow) e.preventDefault(); }, true);
  })();
  addEventListener("DOMContentLoaded", function () {
    new MutationObserver(soon).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["class"] });
    soon();
  });
})();
</script>
</head>""", 1)

# in fullscreen, "full screen tall" is one camera strip shorter (see fsCut above)
h = h.replace("min-height: 100dvh", "min-height: calc(100dvh - var(--fsCut, 0px))")
# ---- win/loss pills read short once they're in the millions: +1.2B, +14T ----
_n = h.count('"+" + fmt(') + h.count('"−" + fmt(')
h = h.replace('"+" + fmt(', '"+" + pillAmt(').replace('"−" + fmt(', '"−" + pillAmt(')
h = h.replace('" — +" + fmt(net)', '" — +" + pillAmt(net)').replace('" — −" + fmt(-net)', '" — −" + pillAmt(-net)')
h = h.replace("  function shortAmt(v) {", "  function pillAmt(v) { return v >= 1e6 ? shortAmt(v) : fmt(v); }\n  function shortAmt(v) {", 1)
print("pills shortened:", _n)
# Short Deck UTH: a second engine beside UTH's, with short-deck rankings and its own pay tables
_k = h.index("  var UTH = (function () {"); _e = h.index("\n  })();", _k) + len("\n  })();")
_sd = h[_k:_e]
for _a, _b in [("var UTH = (function", "var UTHSD = (function"),
               ('"Flush","Full House","Four of a Kind"', '"Full House","Flush","Four of a Kind"'),
               ("      if (d[0] === 14 && d[1] === 5 && d[4] === 2) return 5;   // the wheel\n", ""),   # the ace plays high only: no A-6-7-8-9
               ("      if (shape[0] === 3 && shape[1] === 2) return { cat: 6, tie: grouped };\n      if (flush) return { cat: 5, tie: v };",
                "      if (flush) return { cat: 6, tie: v };                                  // short deck: a flush beats a full house\n      if (shape[0] === 3 && shape[1] === 2) return { cat: 5, tie: grouped };"),
               ("var BLIND = [[9,500],[8,50],[7,10],[6,5],[5,3],[4,1]];", "var BLIND = [[9,100],[8,50],[7,10],[6,3],[5,1]];                 // a straight pushes"),
               ("var TRIPS = [[9,200],[8,100],[7,50],[6,20],[5,10],[4,8],[3,4]];", "var TRIPS = [[9,200],[8,100],[7,50],[6,17],[5,5],[4,1],[3,1]];"),
               ("var BAD_BEAT = [[9,10000],[8,10000],[7,500],[6,50],[5,35],[4,25],[3,9]];", "var BAD_BEAT = [[9,10000],[8,2000],[7,200],[6,35],[5,10],[4,6],[3,4]];")]:
    assert _sd.count(_a) == 1, _a
    _sd = _sd.replace(_a, _b)
h = h[:_e] + "\n" + _sd + h[_e:]
# the UTH table plays whichever engine and deck it was opened with
_k = h.index("  var Holdem = (function () {"); _e = h.index("\n  })();", _k)
_m = h[_k:_e].replace("UTH.", "E.")
for _a, _b in [("  var Holdem = (function () {", "  var Holdem = (function () {\n    var E = UTH, SHORTD = false;\n    /** One deck; the short deck takes out the 2s through 5s. */\n    function deckFor() { var s = buildShoe(DECKS); return SHORTD ? s.filter(function (c) { return [\"2\", \"3\", \"4\", \"5\"].indexOf(c.rank) < 0; }) : s; }"),
               ("if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);", "if (shoe.length < RESHUFFLE_AT) shoe = deckFor();"),
               ('renderLabel("uth-dealer-label", "DEALER",', 'renderLabel("uth-dealer-label", SHORTD ? "DEALER · SHORT DECK" : "DEALER",'),
               ("    function enter() {\n      reset();", "    function enter(v) {\n      var sd = v === \"short\";\n      if (sd !== SHORTD) { SHORTD = sd; E = sd ? UTHSD : UTH; shoe = deckFor(); }\n      reset();")]:
    assert _m.count(_a) == 1, _a
    _m = _m.replace(_a, _b)
h = h[:_k] + _m + h[_e:]
# ---- HEADS UP HOLD'EM (v2.94): the UTH table in Heads Up mode, on its own engine ----
# Official rules (Massachusetts Gaming Commission, Heads Up Hold'em, Galaxy Gaming): equal Ante and Odds;
# raise 1x-3x before the flop, 1x or 2x on the flop, 1x or fold on the river; the dealer needs a pair, and
# when it doesn't qualify the Ante pushes, win or lose. Odds: paid on a win with a straight or better
# (500/50/10/3/3:2/1), pushes on a smaller win, and pays the bad beat when a straight or better LOSES
# (500/50/10/8/5, off Galaxy Gaming's own table layout; Massachusetts' sheet lists 500/25/6/5/4). Trips Plus table A (100/40/30/9/7/4/3) on the seven cards, Pocket Bonus table A on the
# two hole cards (AA 30, A-face suited 20, A-face 10, any other pair 5: 4.52% house edge, exact).
_k = h.index("  var UTH = (function () {"); _e = h.index("\n  })();", _k) + len("\n  })();")
_hu = h[_k:_e]
for _a, _b in [("var UTH = (function", "var UTHHU = (function"),
               ("var BLIND = [[9,500],[8,50],[7,10],[6,5],[5,3],[4,1]];",
                "var BLIND = [[9,500],[8,50],[7,10],[6,3],[5,1.5],[4,1]];        // the Odds on a win\n"
                "    var ODDS_BB = [[8,500],[7,50],[6,10],[5,8],[4,5]];               // the Odds when a straight or better loses (Galaxy's layout)"),
               ("var TRIPS = [[9,200],[8,100],[7,50],[6,20],[5,10],[4,8],[3,4]];", "var TRIPS = [[9,100],[8,40],[7,30],[6,9],[5,7],[4,4],[3,3]];   // Trips Plus"),
               ("var BAD_BEAT = [[9,10000],[8,10000],[7,500],[6,50],[5,35],[4,25],[3,9]];",
                "var BAD_BEAT = [];\n"
                "    var POCKET = [[\"Pair of Aces\", 30], [\"Ace-Face Suited\", 20], [\"Ace-Face\", 10], [\"Any Other Pair\", 5]];\n"
                "    /** The Pocket Bonus: the two hole cards alone, fold or no fold. */\n"
                "    function pocket(h) {\n"
                "      var a = val(h[0].rank), b = val(h[1].rank), hi = Math.max(a, b), lo = Math.min(a, b), r = -1;\n"
                "      if (a === b) r = a === 14 ? 0 : 3;\n"
                "      else if (hi === 14 && lo >= 11) r = h[0].suit === h[1].suit ? 1 : 2;\n"
                "      return r < 0 ? null : { pays: POCKET[r][1], label: POCKET[r][0] };\n"
                "    }"),
               ("var hit = badBeatBet > 0 ? badBeat(s.player, s.dealer, folded) : null;", "var hit = badBeatBet > 0 ? pocket(playerHole) : null;"),
               ("blind: bPay > 0 ? blind * (bPay + 1) : blind,", "blind: bPay > 0 ? Math.floor(blind * (bPay + 1)) : blind,"),
               ("      var bPay = outcome === \"win\" ? payFor(BLIND, p.cat) : 0;",
                "      var bPay = outcome === \"win\" ? payFor(BLIND, p.cat) : 0;\n"
                "      var bb = outcome === \"lose\" ? payFor(ODDS_BB, p.cat) : 0;"),
               ("      return { player: p, dealer: d, qualified: q, outcome: outcome,\n               ante: 0, blind: 0, play: 0, trips: tripsReturn, blindPay: 0, tripsPay: tPay };",
                "      // a loss: the Ante still pushes if the dealer didn't open; a straight or better pays the Odds' bad beat\n"
                "      return { player: p, dealer: d, qualified: q, outcome: outcome,\n"
                "               ante: q ? 0 : ante, blind: bb > 0 ? blind * (bb + 1) : 0, play: 0, trips: tripsReturn, blindPay: 0, oddsBadBeat: bb, tripsPay: tPay };"),
               ("CAT: CAT, BLIND: BLIND, TRIPS: TRIPS, BAD_BEAT: BAD_BEAT, badBeat: badBeat,",
                "CAT: CAT, BLIND: BLIND, TRIPS: TRIPS, BAD_BEAT: BAD_BEAT, badBeat: badBeat, ODDS_BB: ODDS_BB, POCKET: POCKET, pocket: pocket,")]:
    assert _hu.count(_a) == 1, _a
    _hu = _hu.replace(_a, _b)
h = h[:_e] + "\n" + _hu + h[_e:]
_k = h.index("  var Holdem = (function () {"); _e = h.index("\n  })();", _k)
_m = h[_k:_e]
_bbrows = 'E.BAD_BEAT.slice(1).map(function (r) {\n            return [E.CAT[r[0]], fmt(r[1]) + "-to-1"];\n          })'
for _a, _b in [("    var E = UTH, SHORTD = false;", "    var E = UTH, SHORTD = false, HU = false, variant = \"\";\n"
                "    /** The Odds chart: what a win pays, then what it pays when a straight or better loses. */\n"
                "    function huOdds() {\n"
                "      // two columns, like the felt: what a win pays, and what a straight or better pays when it loses\n"
                "      var bb = {}; E.ODDS_BB.forEach(function (r) { bb[r[0]] = r[1]; });\n"
                "      return E.BLIND.map(function (r) {\n"
                "        return [E.CAT[r[0]], (r[1] === 1.5 ? \"3:2\" : fmt(r[1])) + \" · \" + (bb[r[0]] ? fmt(bb[r[0]]) : \"—\")];\n"
                "      });\n"
                "    }"),
               ("    var PLAY_OPTIONS = { preflop: [4, 3], flop: [2], river: [1] };",
                "    var PLAY_STD = { preflop: [4, 3], flop: [2], river: [1] }, PLAY_HU = { preflop: [3, 2, 1], flop: [2, 1], river: [1] }, PLAY_OPTIONS = PLAY_STD;"),
               ("      var sd = v === \"short\";\n      if (sd !== SHORTD) { SHORTD = sd; E = sd ? UTHSD : UTH; shoe = deckFor(); }",
                "      var sd = v === \"short\", hu = v === \"hu\";\n"
                "      if (sd !== SHORTD || hu !== HU) { SHORTD = sd; HU = hu; variant = hu ? \"hu\" : \"\"; E = hu ? UTHHU : sd ? UTHSD : UTH; PLAY_OPTIONS = hu ? PLAY_HU : PLAY_STD; shoe = deckFor(); }"),
               ('SHORTD ? "DEALER · SHORT DECK" : "DEALER"', 'SHORTD ? "DEALER · SHORT DECK" : HU ? "DEALER · HEADS UP" : "DEALER"'),
               ('"Check, or raise 3x or 4x"', '(HU ? "Check, or raise 1x to 3x" : "Check, or raise 3x or 4x")'),
               ('"Check, or raise 2x"', '(HU ? "Check, or raise 1x or 2x" : "Check, or raise 2x")'),
               ('paysHtml("BAD BEAT", ' + _bbrows + ')',
                '(HU ? paysHtml("<span style=\\"white-space:nowrap;letter-spacing:.04em\\">POCKET BONUS</span>", E.POCKET.map(function (r) { return [r[0], r[1] + "-to-1"]; })) : paysHtml("BAD BEAT", ' + _bbrows + '))'),
               ('spotHtml("uth-badbeat", "dia", "BAD<br>BEAT",', 'spotHtml("uth-badbeat", "dia", HU ? "POCKET<br>BONUS" : "BAD<br>BEAT",'),
               ('spotHtml("uth-trips", "dia", "TRIPS",', 'spotHtml("uth-trips", "dia", HU ? "TRIPS<br>PLUS" : "TRIPS",'),
               ('paysHtml("TRIPS", odds(E.TRIPS))', 'paysHtml(HU ? "TRIPS PLUS" : "TRIPS", odds(E.TRIPS))'),
               ('spotHtml("uth-blind", "ring", "BLIND",', 'spotHtml("uth-blind", "ring", HU ? "ODDS" : "BLIND",'),
               ('["Before the Flop", "3x or 4x"], ["After the Flop", "2x"], ["On the River", "1x"]',
                '["Before the Flop", HU ? "1x to 3x" : "3x or 4x"], ["After the Flop", HU ? "1x or 2x" : "2x"], ["On the River", "1x"]'),
               ('paysHtml("BLIND", odds(E.BLIND))', '(HU ? paysHtml("<span style=\\"white-space:nowrap;letter-spacing:.03em\\">ODDS · WIN · BAD BEAT</span>", huOdds()) : paysHtml("BLIND", odds(E.BLIND)))'),
               ('"Not enough for the ante and blind"', '(HU ? "Not enough for the ante and odds" : "Not enough for the ante and blind")'),
               ('var amount = spot === "badbeat" ? allowBadBeat(doubleBadBeat(lim), affordable, badBeat)\n        : allow(lim, affordable, side ? trips : ante, side);',
                'var amount = spot === "badbeat" && !HU ? allowBadBeat(doubleBadBeat(lim), affordable, badBeat)\n        : allow(lim, affordable, side ? trips : spot === "badbeat" ? badBeat : ante, side || spot === "badbeat");'),
               ('spot === "badbeat" ? badBeatRefusal(doubleBadBeat(lim)) : refusal(lim, side)', 'spot === "badbeat" && !HU ? badBeatRefusal(doubleBadBeat(lim)) : refusal(lim, side || spot === "badbeat")'),
               ('spot === "trips" ? "Trips riding"', 'spot === "trips" ? (HU ? "Trips Plus riding" : "Trips riding")'),
               ('"Bad Beat riding" : "Ante and blind posted"', '(HU ? "Pocket Bonus riding" : "Bad Beat riding") : (HU ? "Ante and odds posted" : "Ante and blind posted")'),
               ('label: s.blindPay > 0 ? "Blind · " + s.player.label : "Blind",',
                'label: HU ? (s.blindPay > 0 || s.oddsBadBeat > 0 ? "Odds · " + (s.oddsBadBeat > 0 ? "Bad Beat " : "") + s.player.label : "Odds") : s.blindPay > 0 ? "Blind · " + s.player.label : "Blind", side: "blind",'),
               ('label: s.tripsPay > 0 ? "Trips · " + s.player.label : "Trips",',
                'label: (HU ? "Trips Plus" : "Trips") + (s.tripsPay > 0 ? " · " + s.player.label : ""), side: "trips",'),
               ('label: s.badBeatWin ? "Bad Beat · " + s.badBeatWin.label : "Bad Beat",',
                'label: (HU ? "Pocket Bonus" : "Bad Beat") + (s.badBeatWin ? " · " + s.badBeatWin.label : ""), side: "badbeat",'),
               ('if (s.badBeatWin) msg = s.badBeatWin.label + " — bad beat pays " + fmt(s.badBeatWin.pays) + " to 1";',
                'if (HU && s.oddsBadBeat > 0) msg = "Bad beat — " + s.player.label + " pays " + fmt(s.oddsBadBeat) + " to 1 on the odds";\n'
                '      else if (s.badBeatWin) msg = s.badBeatWin.label + (HU ? " — pocket bonus pays " : " — bad beat pays ") + fmt(s.badBeatWin.pays) + " to 1";')]:
    assert _m.count(_a) == 1, _a
    _m = _m.replace(_a, _b)
h = h[:_k] + _m + h[_e:]
# the result pills drop the bet's own name, Heads Up's too
_o = 'var nm = r.label.replace(/^(Blind|Trips|Bad Beat)( · )?/, "");'
assert h.count(_o) == 1
h = h.replace(_o, 'var nm = r.label.replace(/^(Blind|Odds|Trips Plus|Trips|Bad Beat|Pocket Bonus)( · )?/, "");')
# ---- VS MODE (v2.96): two players at one table. The engine (vs.js) and its looks (vs.css) go in with the
# other add-ons; here the two tables it works at so far get their hooks: every card for the dealer or the
# board comes off the shared deck's house third, the player's own off their seat's third, DEAL waits for both
# bets and the dealer waits for both players, and each table tells the other seat what's in front of it.
def _vs_table(name, scr, pairs):
    global h
    _k = h.index("  var " + name + " = (function () {"); _e = h.index("\n  })();", _k)
    _m = h[_k:_e]
    for _a, _b in pairs:
        assert _m.count(_a) == 1, (name, _a)
        _m = _m.replace(_a, _b)
    h = h[:_k] + _m + h[_e:]
_VSD = ("    function draw() { return shoe.pop(); }",
        "    function draw() { return typeof VS !== \"undefined\" && VS.live(\"%s\") ? VS.mine() : shoe.pop(); }\n"
        "    function drawHouse() { return typeof VS !== \"undefined\" && VS.live(\"%s\") ? VS.house() : shoe.pop(); }")
_vs_table("Blackjack", "blackjack", [
    (_VSD[0], _VSD[1] % ("blackjack", "blackjack") + "\n"
     "    /** What the other seat sees of mine: every hand face up, what's riding, how it came out. */\n"
     "    function vsState() {\n"
     "      if (typeof VS === \"undefined\" || !VS.at(\"blackjack\")) return;\n"
     "      var staked = phase === \"betting\" ? bet + potBet + triluxBet + push22SideBet + superBusterBet : hands.reduce(function (s, h) { return s + h.stake; }, 0) + potStake + triluxStake + push22SideStake + superBusterStake;\n"
     "      var net = phase === \"result\" ? results.reduce(function (s, r) { return s + (r.net || 0); }, 0) : null;\n"
     "      var bt = phase === \"betting\";\n"
     "      var main = bt ? bet : hands.reduce(function (s, h) { return s + h.stake; }, 0);\n"
     "      var spots = variant === \"blazing\" ? { l: bt ? triluxBet : triluxStake, m: main, r: bt ? superBusterBet : superBusterStake }\n"
     "                                          : { l: bt ? potBet : potStake, m: main, r: bt ? push22SideBet : push22SideStake };\n"
     "      VS.look(\"blackjack\", vsLook);\n"
     "      VS.state({ cards: phase === \"betting\" ? [] : hands.map(function (h) { return h.cards; }), bet: staked, net: net, phase: phase, show: true, spots: spots });\n"
     "    }\n"
     "    /** The other seat's spots: their side bet, their bet, their other side bet, as chips on rings like mine. */\n"
     "    function vsLook(a) {\n"
     "      function ring(v, label, big) {\n"
     "        return '<span class=\"vs-ring' + (big ? ' big' : '') + (v > 0 ? ' on' : '') + '\">' + (v > 0 ? chipHtml(v, big ? 34 : 26) : '<i>' + label + '</i>') + '</span>';\n"
     "      }\n"
     "      return '<div class=\"vs-b\">' +\n"
     "        ring(a.l, variant === \"blazing\" ? \"TRI<br>LUX\" : '<img src=\"' + BOYS_IMG + '\" alt=\"\">') + ring(a.m, \"BET\", true) +\n"
     "        ring(a.r, variant === \"blazing\" ? \"SUPER<br>BUSTER\" : \"PUSH<br>22\") + '</div>';\n"
     "    }"),
    ("      if (variant === \"blazing\") push22SideBet = 0; else { triluxBet = 0; superBusterBet = 0; }\n      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);",
     "      // at a vs table the deal waits for the other seat's bet, then comes off the shared deck\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(DECKS); })) { renderAll(); return; }\n"
     "      if (variant === \"blazing\") push22SideBet = 0; else { triluxBet = 0; superBusterBet = 0; }\n      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);"),
    ("      t(750, function () { dealer.push(draw()); renderDealer(); });", "      t(750, function () { dealer.push(drawHouse()); renderDealer(); });"),
    ("      t(1550, function () {\n        dealer.push(draw());", "      t(1550, function () {\n        dealer.push(drawHouse());"),
    ("      if (variant === \"blazing\") (function () {\n        var c = WUpeek(shoe, 3);", "      if (variant === \"blazing\" && !(typeof VS !== \"undefined\" && VS.live(\"blackjack\"))) (function () {\n        var c = WUpeek(shoe, 3);"),
    ("    function dealerTurn() {\n      phase = \"dealer\";",
     "    function dealerTurn() {\n"
     "      // the dealer waits until both seats have played\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", dealerTurn)) { phase = \"dealer\"; setMessage(\"Standing\"); renderAll(); return; }\n"
     "      phase = \"dealer\";"),
    ("        if (hands.some(function (h) { return !isBust(h.cards); }) && !soleBJ) (function () {",
     "        if (hands.some(function (h) { return !isBust(h.cards); }) && !soleBJ && !(typeof VS !== \"undefined\" && VS.live(\"blackjack\"))) (function () {"),
    ("          if (anyLive && !soleBJ && dealerHits(dealer)) {", "          if ((anyLive && !soleBJ || typeof VS !== \"undefined\" && VS.live(\"blackjack\")) && dealerHits(dealer)) {"),
    ("              dealer.push(draw());", "              dealer.push(drawHouse());"),
    ("    function renderAll() {\n      renderTop(); renderDealer(); renderHands();", "    function renderAll() {\n      vsState();\n      renderTop(); renderDealer(); renderHands();"),
    ("    function renderHands() {", "    function renderHands() {\n      vsState();"),
    ("    function renderBottom() {", "    function renderBottom() {\n      vsState();"),
])
_vs_table("Holdem", "holdem", [
    (_VSD[0], _VSD[1] % ("holdem", "holdem") + "\n"
     "    /** What the other seat sees of mine: my two cards face down until the showdown, what's riding, the result. */\n"
     "    function vsState() {\n"
     "      if (typeof VS === \"undefined\" || !VS.at(\"holdem\")) return;\n"
     "      var staked = phase === \"betting\" ? ante * 2 + trips + badBeat : anteStake + blindStake + tripsStake + badBeatStake + playStake;\n"
     "      var net = phase === \"result\" ? results.reduce(function (s, r) { return s + (r.net || 0); }, 0) : null;\n"
     "      var bt = phase === \"betting\";\n"
     "      var spots = { ante: bt ? ante : anteStake, blind: bt ? ante : blindStake, trips: bt ? trips : tripsStake, bb: bt ? badBeat : badBeatStake, play: playStake };\n"
     "      VS.look(\"holdem\", vsLook);\n"
     "      VS.state({ cards: phase === \"betting\" ? [] : [player], bet: staked, net: net, phase: folded ? \"fold\" : phase, show: phase === \"result\", spots: spots });\n"
     "    }\n"
     "    /** The other seat's spots, drawn exactly like mine (smaller): the two side bets, Ante = Blind, Play. */\n"
     "    function vsLook(a) {\n"
     "      function sp(shape, label, v) { return spotHtml(\"\", shape, label, v || 0, false).replace(' id=\"\"', ''); }\n"
     "      return '<div class=\"vs-u\"><div class=\"r\">' + sp(\"dia\", HU ? \"POCKET<br>BONUS\" : \"BAD<br>BEAT\", a.bb) + sp(\"dia\", HU ? \"TRIPS<br>PLUS\" : \"TRIPS\", a.trips) + '</div>' +\n"
     "        '<div class=\"r\">' + sp(\"ring\", \"ANTE\", a.ante) + '<span class=\"uth-eq\">=</span>' + sp(\"ring\", HU ? \"ODDS\" : \"BLIND\", a.blind) + '</div>' +\n"
     "        '<div class=\"r\">' + sp(\"ring\", \"PLAY\", a.play) + '</div></div>';\n"
     "    }"),
    ("      if (shoe.length < RESHUFFLE_AT) shoe = deckFor();\n      bankroll -= ante * 2 + trips + badBeat;",
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, deckFor)) { renderAll(); return; }\n"
     "      if (shoe.length < RESHUFFLE_AT) shoe = deckFor();\n      bankroll -= ante * 2 + trips + badBeat;"),
    ("      t(500, function () { dealer.push(draw()); renderHands(); });", "      t(500, function () { dealer.push(drawHouse()); renderHands(); });"),
    ("      t(1000, function () { dealer.push(draw()); renderHands(); });", "      t(1000, function () { dealer.push(drawHouse()); renderHands(); });"),
    ("        for (var i = 0; i < 5; i++) board.push(draw());", "        for (var i = 0; i < 5; i++) board.push(drawHouse());"),
    ("    function showdown() {\n      phase = \"showdown\";",
     "    function showdown() {\n"
     "      // the dealer turns over once both seats are in or out\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", showdown)) { phase = \"showdown\"; renderAll(); return; }\n"
     "      phase = \"showdown\";"),
    ("    function renderAll() {\n      renderTop(); renderHands();", "    function renderAll() {\n      vsState();\n      renderTop(); renderHands();"),
    ("    function renderSpots() {\n      var betting = phase === \"betting\";\n      var host = $(\"uth-spots\");",
     "    function renderSpots() {\n      vsState();\n      var betting = phase === \"betting\";\n      var host = $(\"uth-spots\");"),    ("    function renderHands() {", "    function renderHands() {\n      vsState();"),
])
# ---- vs mode at the other UTH-style poker tables: same deal, same gates, same seat drawing ----
def _vs_mod(name, pairs):
    """Like _vs_table, but a pair may carry a third item: how many times its text appears (all replaced)."""
    global h
    _k = h.index("  var " + name + " = (function () {"); _e = h.index("\n  })();", _k)
    _m = h[_k:_e]
    for _p in pairs:
        _a, _b = _p[0], _p[1]; _n = _p[2] if len(_p) > 2 else 1
        assert _m.count(_a) == _n, (name, _a, _m.count(_a))
        _m = _m.replace(_a, _b)
    h = h[:_k] + _m + h[_e:]
def _vs_state(scr, staked, cards, spots):
    return (_VSD[1] % (scr, scr) + "\n"
        "    /** What the other seat sees of mine: my cards face down until the result, what's riding, how it came out. */\n"
        "    function vsState() {\n"
        "      if (typeof VS === \"undefined\" || !VS.at(\"" + scr + "\")) return;\n"
        "      var bt = phase === \"betting\";\n"
        "      var net = phase === \"result\" ? results.reduce(function (s, r) { return s + (r.net || 0); }, 0) : null;\n"
        "      VS.state({ cards: bt ? [] : " + cards + ", bet: " + staked + ", net: net, phase: folded ? \"fold\" : phase, show: phase === \"result\", spots: " + spots + " });\n"
        "    }")
def _vs_gate_dealer(fn, first):
    return ("    function " + fn + "() {\n" + first,
            "    function " + fn + "() {\n"
            "      // the dealer turns over once both seats are in or out\n"
            "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", " + fn + ")) { phase = \"showdown\"; renderAll(); return; }\n" + first)
_vs_mod("DjWild", [
    (_VSD[0], _vs_state("djwild", "atRisk()", "[player]",
        "{ ante: bt ? ante : anteStake, blind: bt ? ante : blindStake, trips: bt ? trips : tripsStake, bb: bt ? badBeat : badBeatStake, play: playStake }")),
    ("      if (shoe.length < RESHUFFLE_AT) shoe = buildDjShoe();\n      bankroll -=",
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, buildDjShoe)) { renderAll(); return; }\n"
     "      if (shoe.length < RESHUFFLE_AT) shoe = buildDjShoe();\n      bankroll -="),
    ("dealer.push(draw())", "dealer.push(drawHouse())"),
    _vs_gate_dealer("showdown", "      phase = \"showdown\";"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderHands() {", "    function renderHands() {\n      vsState();"),
])
_vs_mod("MiniUth", [
    (_VSD[0], _vs_state("miniuth", "atRisk()", "(player ? [[player]] : [])",
        "{ ante: bt ? ante : anteStake, blind: bt ? ante : blindStake, fp: bt ? flushPlus : flushPlusStake, bonus: bt ? bonus : bonusStake, play: playStake }")),
    ("      // One deck, shuffled fresh every hand.\n      shoe = buildShoe(1);",
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(1); })) { renderAll(); return; }\n"
     "      // One deck, shuffled fresh every hand.\n      shoe = buildShoe(1);"),
    ("dealer = draw()", "dealer = drawHouse()"),
    ("community.push(draw())", "community.push(drawHouse())", 4),
    _vs_gate_dealer("showdown", "      phase = \"showdown\";"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderCards() {", "    function renderCards() {\n      vsState();"),
])
_vs_mod("IluvSuits", [
    (_VSD[0], _vs_state("iluvsuits", "atRisk()", "[player]",
        "{ ante: bt ? ante : anteStake, raise: raiseStake, fr: bt ? flushRush : flushRushStake, sr: bt ? superRush : superRushStake }")),
    ("      // Fourteen cards off a single deck, shuffled fresh every hand.\n      shoe = buildShoe(1);",
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(1); })) { renderAll(); return; }\n"
     "      // Fourteen cards off a single deck, shuffled fresh every hand.\n      shoe = buildShoe(1);"),
    ("dealer.push(draw())", "dealer.push(drawHouse())"),
    _vs_gate_dealer("showdown", "      phase = \"showdown\";"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderCards() {", "    function renderCards() {\n      vsState();"),
])
_vs_mod("Shootout", [
    (_VSD[0], _vs_state("shootout", "atRisk()", "(hands.length ? hands : [playerFour])",
        "{ poker: bt ? poker : pokerStake * handCount(), bonus: bt ? bonus : bonusStake * handCount(), bb: bt ? badBeat : badBeatStake * handCount() }").replace("folded ? \"fold\" : phase", "phase")),
    ("      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(SO.DECKS);\n      bankroll -=",
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(SO.DECKS); })) { renderAll(); return; }\n"
     "      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(SO.DECKS);\n      bankroll -="),
    ("dealerFour.push(draw())", "dealerFour.push(drawHouse())"),
    ("board.push(draw())", "board.push(drawHouse())"),
    ("    function runOut() {\n      phase = \"runout\";",
     "    function runOut() {\n"
     "      // the board and the dealer wait until both seats have kept their cards\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", runOut)) { phase = \"runout\"; setMessage(\"Cards kept\"); renderAll(); return; }\n"
     "      phase = \"runout\";"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderPlayer() {", "    function renderPlayer() {\n      vsState();"),
])
_vs_mod("DoubleDown", [
    (_VSD[0], _VSD[1] % ("doubledown", "doubledown") + "\n"
     "    /** What the other seat sees of mine: my hand face up, what's riding, how it came out. */\n"
     "    function vsState() {\n"
     "      if (typeof VS === \"undefined\" || !VS.at(\"doubledown\")) return;\n"
     "      var bt = phase === \"betting\";\n"
     "      var net = phase === \"result\" ? results.reduce(function (s, r) { return s + (r.net || 0); }, 0) + (pairResult ? pairResult.net : 0) : null;\n"
     "      var spots = { l: bt ? push22Bet : push22Stake, m: bt ? bet : hand ? hand.stake : 0, r: bt ? pairBet : pairStake };\n"
     "      VS.state({ cards: bt || !hand ? [] : [hand.cards], bet: spots.l + spots.m + spots.r, net: net, phase: phase, show: true, spots: spots });\n"
     "    }"),
    ("      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);\n      bankroll -= bet + push22Bet + pairBet;",
     "      // at a vs table the deal waits for the other seat's bet, then comes off the shared deck\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(DECKS); })) { renderAll(); return; }\n"
     "      if (shoe.length < RESHUFFLE_AT) shoe = buildShoe(DECKS);\n      bankroll -= bet + push22Bet + pairBet;"),
    ("dealer.push(draw())", "dealer.push(drawHouse())", 3),
    ("    function dealerTurn() {\n      phase = \"dealer\";",
     "    function dealerTurn() {\n"
     "      // the dealer waits until both seats have played\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", dealerTurn)) { phase = \"dealer\"; setMessage(\"Standing\"); renderAll(); return; }\n"
     "      phase = \"dealer\";"),
    # at a vs table the dealer always plays out, so both phones show the same dealer hand
    ("        var playOut = push22Stake > 0 || !handDead;",
     "        var playOut = push22Stake > 0 || !handDead || typeof VS !== \"undefined\" && VS.live(\"doubledown\");"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderPlayer() {", "    function renderPlayer() {\n      vsState();"),
])
_vs_mod("Breakout", [
    ("    function draw() { if (!shoe.length) shoe = buildShoe(BOE.DECKS); return shoe.pop(); }",
     "    function draw() { if (typeof VS !== \"undefined\" && VS.live(\"breakout\")) return VS.mine(); if (!shoe.length) shoe = buildShoe(BOE.DECKS); return shoe.pop(); }\n"
     "    function drawHouse() { if (typeof VS !== \"undefined\" && VS.live(\"breakout\")) return VS.house(); return draw(); }\n"
     "    function vsl() { return typeof VS !== \"undefined\" && VS.live(\"breakout\"); }\n"
     "    /** What the other seat sees of mine: my hands face up, what's riding, how it came out. */\n"
     "    function vsState() {\n"
     "      if (typeof VS === \"undefined\" || !VS.at(\"breakout\")) return;\n"
     "      var bt = phase === \"betting\";\n"
     "      var net = phase === \"result\" && res ? res.main + res.breakout + res.tie + res.pair : null;\n"
     "      var spots = { player: bt ? bets.player : side === \"player\" ? staked() : 0, dealer: bets.dealer, breakout: bets.breakout, tie: bets.tie, pair: bets.pair };\n"
     "      VS.state({ cards: bt ? [] : hands.map(function (h) { return h.cards; }), bet: sum(spots), net: net, phase: phase, show: true, spots: spots });\n"
     "    }"),
    ("      var fresh = shoe.length < RESHUFFLE_AT, first = !shoe.length;",
     "      // at a vs table the deal waits for the other seat's bet, then comes off the shared deck\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(BOE.DECKS); })) { renderAll(); return; }\n"
     "      var fresh = shoe.length < RESHUFFLE_AT, first = !shoe.length;"),
    ("to.push(draw()); renderCards();", "to.push(to === dealer ? drawHouse() : draw()); renderCards();"),
    ("dealer.push(draw())", "dealer.push(drawHouse())"),
    ("    function dealerPlay() {\n      phase = \"dealer\";",
     "    function dealerPlay() {\n"
     "      // the dealer waits until both seats have played\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", dealerPlay)) { phase = \"dealer\"; setMessage(\"Standing\"); renderAll(); return; }\n"
     "      phase = \"dealer\";"),
    # at a vs table every hand goes through the dealer (so both phones see the same dealer hand and nobody waits forever)
    ("        return t(800, finish);", "        return t(800, vsl() && !db ? dealerPlay : finish);"),
    ("      if (hands.every(function (h) { return BOE.bust(h.cards); })) { holeUp = true; renderAll(); return t(500, finish); }",
     "      if (!vsl() && hands.every(function (h) { return BOE.bust(h.cards); })) { holeUp = true; renderAll(); return t(500, finish); }"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderCards() {", "    function renderCards() {\n      vsState();"),
])
_vs_mod("ThreeCard", [
    ("    function net() { return res.ante + res.play + res.bonus + res.pp + res.six; }",
     "    function net() { return res.ante + res.play + res.bonus + res.pp + res.six; }\n"
     "    function vsl() { return typeof VS !== \"undefined\" && VS.live(\"threecard\"); }\n"
     "    /** What the other seat sees of mine: my cards face down until the result, what's riding, how it came out. */\n"
     "    function vsState() {\n"
     "      if (typeof VS === \"undefined\" || !VS.at(\"threecard\")) return;\n"
     "      var bt = phase === \"betting\";\n"
     "      var spots = { six: bets.six, pp: bets.pp, ante: folded ? 0 : bets.ante, play: play };\n"
     "      VS.state({ cards: bt ? [] : [you], bet: spots.six + spots.pp + spots.ante + spots.play, net: phase === \"result\" ? net() : null,\n"
     "        phase: folded ? \"fold\" : phase, show: phase === \"result\", spots: spots });\n"
     "    }"),
    ("      var d = buildShoe(1);",
     "      // at a vs table the deal waits for the other seat's bet, then comes off the shared deck\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(1); })) { renderAll(); return; }\n"
     "      var d = buildShoe(1);"),
    ("      var y = [d.pop(), d.pop(), d.pop()], dl = [d.pop(), d.pop(), d.pop()];",
     "      var y = vsl() ? [VS.mine(), VS.mine(), VS.mine()] : [d.pop(), d.pop(), d.pop()], dl = vsl() ? [VS.house(), VS.house(), VS.house()] : [d.pop(), d.pop(), d.pop()];"),
    ("    function reveal() {\n",
     "    function reveal() {\n"
     "      // the dealer turns over once both seats are in or out\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", reveal)) { renderAll(); return; }\n"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderCards() {", "    function renderCards() {\n      vsState();"),
])
_vs_mod("MissStud", [
    ("    function total() { return ante + side; }",
     "    function total() { return ante + side; }\n"
     "    function vsl() { return typeof VS !== \"undefined\" && VS.live(\"mstud\"); }\n"
     "    /** What the other seat sees of mine: my two cards face down until the result, what's riding, how it came out. */\n"
     "    function vsState() {\n"
     "      if (typeof VS === \"undefined\" || !VS.at(\"mstud\")) return;\n"
     "      var bt = phase === \"betting\";\n"
     "      var spots = { ante: folded ? 0 : ante, bonus: side, s3: folded ? 0 : st[0], s4: folded ? 0 : st[1], s5: folded ? 0 : st[2] };\n"
     "      VS.state({ cards: bt ? [] : [hole], bet: spots.ante + spots.bonus + spots.s3 + spots.s4 + spots.s5, net: phase === \"result\" ? net + bNet : null,\n"
     "        phase: folded ? \"fold\" : phase, show: phase === \"result\", spots: spots });\n"
     "    }"),
    ("      var d = buildShoe(1);\n      hole = [];",
     "      // at a vs table the deal waits for the other seat's bet, then comes off the shared deck\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(1); })) { renderAll(); return; }\n"
     "      var d = buildShoe(1);\n      hole = [];"),
    ("      var h = [d.pop(), d.pop()], bo = [d.pop(), d.pop(), d.pop()];",
     "      var h = vsl() ? [VS.mine(), VS.mine()] : [d.pop(), d.pop()], bo = vsl() ? [VS.house(), VS.house(), VS.house()] : [d.pop(), d.pop(), d.pop()];"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderCards() {", "    function renderCards() {\n      vsState();"),
])
# ---- the lobby: the list of tables keeps one height for every game, so the buttons under it never move (v3.17) ----
_o = "  function paintStage() {"
assert h.count(_o) == 1
h = h.replace(_o, """  /** The list of tables always takes three lines' room; a long list (poker's) gets smaller type to fit in it. */
  function fitStageMeta() {
    var m = $("st-meta"); if (!m) return;
    if (!(m.firstElementChild && m.firstElementChild.className === "in")) m.innerHTML = '<span class="in">' + m.innerHTML + "</span>";
    var fs = 11.5, ls = 0.14;
    m.style.fontSize = fs + "px"; m.style.letterSpacing = ls + "em";
    if (!m.offsetWidth) return;
    var inn = m.firstElementChild;
    while (inn.scrollHeight > m.clientHeight + 1 && fs > 8) {
      fs -= 0.5; ls = Math.max(0.04, ls - 0.02);
      m.style.fontSize = fs + "px"; m.style.letterSpacing = ls + "em";
    }
  }
  addEventListener("resize", function () { fitStageMeta(); });
  function paintStage() {""")
sub("</style>\n\n<!-- ================= MENU ================= -->",
    "  .st-hero { aspect-ratio: 1.6; height: auto; object-fit: contain; }\n"
    "  .st-meta { height: 48px; line-height: 1.38; overflow: hidden; display: flex; align-items: center; justify-content: center; }\n"
    "  .st-meta > .in { display: block; max-height: 100%; }\n"
    "</style>\n\n<!-- ================= MENU ================= -->")
# ---- Blazing 777s: Super Buster is gone; its circle is Pair Square now, the bet from Double Down Madness (v3.18) ----
# Same rank in your first two cards pays 10 to 1; same rank and suit (a perfect pair) pays 25 to 1. Settled with the hand.
# (The code keeps the old superBuster* names, so the vs seat, the rebet and the clear keep working unchanged.)
_vs_mod("Blackjack", [
    ('    var SUPER_BUSTER_PAYS = [["MAKE 21", "60"], ["BUST TO 30", "25"]];',
     '    var SUPER_BUSTER_PAYS = [["PERFECT PAIR", "25"], ["ANY PAIR", "10"]];\n'
     '    /** Pair Square, read off your first two cards: same rank pays 10 to 1, same rank and suit 25 to 1. */\n'
     '    function pairSquareOf(cards) {\n'
     '      if (!cards || cards.length < 2 || cards[0].rank !== cards[1].rank) return null;\n'
     '      return cards[0].suit === cards[1].suit ? { label: "Perfect pair", pays: 25 } : { label: "Pair", pays: 10 };\n'
     '    }'),
    ('      return variant === "blazing" && phase === "player" && !!h && !h.done &&\n        hands.length === 1 && superBusterStake > 0 && superBusterEligible(h.cards);',
     '      return false;   // Pair Square never asks for a card'),
    ('      t(1150, function () { hands[0].cards.push(draw()); renderHands(); });',
     '      t(1150, function () {\n'
     '        hands[0].cards.push(draw());\n'
     '        // Pair Square is decided the moment your second card lands\n'
     '        superBusterWin = pairSquareOf(hands[0].cards.slice(0, 2));\n'
     '        renderHands();\n'
     '      });'),
    ("""      return '<span class="bj-paylist"><span class="ttl">SUPER BUSTER</span>' +""",
     """      return '<span class="bj-paylist"><span class="ttl">PAIR SQUARE</span>' +"""),
    ("""          '<span class="bw">SUPER<br>BUSTER</span><div class="placed"></div></button></div>' +""",
     """          '<span class="bw">PAIR<br>SQUARE</span><div class="placed"></div></button></div>' +"""),
    ('      superbuster: "Super Buster riding",', '      superbuster: "Pair Square riding",'),
    ('          label: superBusterWin ? "Super Buster · " + superBusterWin.label : "Super Buster",',
     '          label: superBusterWin ? "Pair Square · " + superBusterWin.label : "Pair Square",'),
    ('        superBusterWin && superBusterStake > 0 ? "SUPER BUSTER " + superBusterWin.label + " — pays " + superBusterWin.pays + " to 1!" :',
     '        superBusterWin && superBusterStake > 0 ? "PAIR SQUARE · " + superBusterWin.label + " — pays " + superBusterWin.pays + " to 1!" :'),
    ('        ["Make 21", "25 to 1"],\n        ["Bust to 30", "10 to 1"]',
     '        ["Perfect pair (same suit)", "25 to 1"],\n        ["Any pair", "10 to 1"]'),
])
sub('<div style="color:#FF2A2A;font-weight:900;font-size:14px;letter-spacing:.12em;margin-top:16px">SUPER BUSTER</div>',
    '<div style="color:#FF2A2A;font-weight:900;font-size:14px;letter-spacing:.12em;margin-top:16px">PAIR SQUARE</div>')
sub("""        Dealt a hard 20, stake it and take one card on purpose, up to your bet.
        Anything but an ace or a ten busts the hand and loses the bet.""",
    """        Read off your first two cards: any pair pays 10 to 1, a perfect pair
        (same rank and suit) pays 25 to 1. Win or lose, it doesn't touch your hand.""")
_o = 'ring(a.r, variant === "blazing" ? "SUPER<br>BUSTER" : "PUSH<br>22")'
assert h.count(_o) == 1
h = h.replace(_o, 'ring(a.r, variant === "blazing" ? "PAIR<br>SQUARE" : "PUSH<br>22")')
# ---- Blazing 777s: Pair Square pays the moment the deal is done, not at the end of the hand (v3.19) ----
_vs_mod("Blackjack", [
    ("      superBusterStake = superBusterBet; superBusterWin = null;",
     "      superBusterStake = superBusterBet; superBusterWin = null; pairPaid = false;"),
    ("          triluxWin = triluxOf(three);\n          renderExtraPills();",
     "          triluxWin = triluxOf(three);\n"
     "          // Pair Square is paid right here, as soon as the cards are out\n"
     "          if (superBusterStake > 0 && !pairPaid) {\n"
     "            pairPaid = true;\n"
     "            if (superBusterWin) { bankroll += superBusterStake * (superBusterWin.pays + 1); syncWallet(); renderTop(); }\n"
     "          }\n"
     "          renderExtraPills();"),
    ("          [triluxWin, triluxStake, \"#FF3FD8\", function (w) {\n            return w.label + \" · \" + w.pays + \":1\";\n          }]",
     "          [triluxWin, triluxStake, \"#FF3FD8\", function (w) {\n            return w.label + \" · \" + w.pays + \":1\";\n          }],\n"
     "          [superBusterWin, superBusterStake, \"#FF2A2A\", function (w) {\n            return \"Pair Square · \" + w.label + \" · PAID +$\" + fmt(superBusterStake * w.pays);\n          }]"),
    ("        var sbRet = superBusterWin ? superBusterStake * (superBusterWin.pays + 1) : 0;\n        totalReturn += sbRet;",
     "        var sbRet = superBusterWin ? superBusterStake * (superBusterWin.pays + 1) : 0;\n        if (!pairPaid) totalReturn += sbRet;   // already paid when the cards came out"),
    ("      var s = potStake + triluxStake + push22SideStake + superBusterStake;",
     "      var s = potStake + triluxStake + push22SideStake + (pairPaid ? 0 : superBusterStake);   // a settled Pair Square isn't riding any more"),
    ("    var SUPER_BUSTER_PAYS = [[\"PERFECT PAIR\", \"25\"], [\"ANY PAIR\", \"10\"]];",
     "    var SUPER_BUSTER_PAYS = [[\"PERFECT PAIR\", \"25\"], [\"ANY PAIR\", \"10\"]];\n    var pairPaid = false;"),
])
# ---- Blazing 777s: the Fortune side bet (v3.20). Your first two cards plus the dealer's up card:
#      suited 7-7-7 200, suited 6-7-8 100, 7-7-7 50, 6-7-8 20, suited 21 10, 21 3, 20 2, 19 2 (to 1).
#      It sits over the main bet, and like Pair Square it is paid the moment the cards are out. ----
_vs_mod("Blackjack", [
    ("    var superBusterBet = 0, superBusterStake = 0, lastSuperBuster = 0, superBusterWin = null;",
     "    var superBusterBet = 0, superBusterStake = 0, lastSuperBuster = 0, superBusterWin = null;\n"
     "    var fortuneBet = 0, fortuneStake = 0, lastFortune = 0, fortuneWin = null, fortunePaid = false;"),
    ("    var pairPaid = false;",
     "    var pairPaid = false;\n"
     "    var FORTUNE_PAYS = [[\"SUITED 7-7-7\", \"200\"], [\"SUITED 6-7-8\", \"100\"], [\"7-7-7\", \"50\"], [\"6-7-8\", \"20\"],\n"
     "                        [\"SUITED 21\", \"10\"], [\"21\", \"3\"], [\"20\", \"2\"], [\"19\", \"2\"]];\n"
     "    /** Fortune, read off your two cards and the dealer's up card. */\n"
     "    function fortuneOf(three) {\n"
     "      if (!three || three.length < 3) return null;\n"
     "      var r = three.map(function (c) { return c.rank; }).sort().join(\"\"), suited = three.every(function (c) { return c.suit === three[0].suit; });\n"
     "      if (r === \"777\") return suited ? { label: \"Suited 7-7-7\", pays: 200 } : { label: \"7-7-7\", pays: 50 };\n"
     "      if (r === \"678\") return suited ? { label: \"Suited 6-7-8\", pays: 100 } : { label: \"6-7-8\", pays: 20 };\n"
     "      var t = total(three);\n"
     "      if (t === 21) return suited ? { label: \"Suited 21\", pays: 10 } : { label: \"21\", pays: 3 };\n"
     "      if (t === 20 || t === 19) return { label: String(t), pays: 2 };\n"
     "      return null;\n"
     "    }"),
    ("      var staked = phase === \"betting\" ? bet + potBet + triluxBet + push22SideBet + superBusterBet : hands.reduce(function (s, h) { return s + h.stake; }, 0) + potStake + triluxStake + push22SideStake + superBusterStake;",
     "      var staked = phase === \"betting\" ? bet + potBet + triluxBet + push22SideBet + superBusterBet + fortuneBet : hands.reduce(function (s, h) { return s + h.stake; }, 0) + potStake + triluxStake + push22SideStake + superBusterStake + fortuneStake;"),
    ("r: bt ? superBusterBet : superBusterStake }", "r: bt ? superBusterBet : superBusterStake, f: bt ? fortuneBet : fortuneStake }"),
    ("      if (phase === \"betting\") return bet + potBet + triluxBet + push22SideBet + superBusterBet;\n"
     "      var s = potStake + triluxStake + push22SideStake + (pairPaid ? 0 : superBusterStake);",
     "      if (phase === \"betting\") return bet + potBet + triluxBet + push22SideBet + superBusterBet + fortuneBet;\n"
     "      var s = potStake + triluxStake + push22SideStake + (pairPaid ? 0 : superBusterStake) + (fortunePaid ? 0 : fortuneStake);"),
    ("            return \"Pair Square · \" + w.label + \" · PAID +$\" + fmt(superBusterStake * w.pays);\n          }]",
     "            return \"Pair Square · \" + w.label + \" · PAID +$\" + fmt(superBusterStake * w.pays);\n          }],\n"
     "          [fortuneWin, fortuneStake, \"#FFC24D\", function (w) {\n"
     "            return \"Fortune · \" + w.label + \" · PAID +$\" + fmt(fortuneStake * w.pays);\n          }]"),
    ("        '<button class=\"bj-betring spot\" id=\"bj-betspot\">BET<div class=\"placed\"></div></button>' +",
     "        '<div class=\"b7-mid\">' +\n"
     "          '<button class=\"b7-luxring spot b7-fortune' + (phase === \"betting\" || fortuneStake > 0 ? \"\" : \" dim\") + '\" id=\"bj-fortunespot\">' +\n"
     "          '<span class=\"bw\">FORTUNE</span><div class=\"placed\"></div></button>' +\n"
     "          '<button class=\"b7-fpays\" id=\"bj-fortunepays\">FORTUNE · <b>TO 200:1</b></button>' +\n"
     "          '<button class=\"bj-betring spot\" id=\"bj-betspot\">BET<div class=\"placed\"></div></button>' +\n"
     "        '</div>' +"),
    ("      on(row, \"#bj-busterspot\", function () { addChip(\"superbuster\"); });",
     "      on(row, \"#bj-busterspot\", function () { addChip(\"superbuster\"); });\n"
     "      on(row, \"#bj-fortunespot\", function () { addChip(\"fortune\"); });\n"
     "      on(row, \"#bj-fortunepays\", showSidePays);\n"
     "      fillPlaced(row, \"#bj-fortunespot\", phase === \"betting\" ? fortuneBet : fortuneStake, 32);"),
    ("\"bj-busterspot\": \"superbuster\" };", "\"bj-busterspot\": \"superbuster\", \"bj-fortunespot\": \"fortune\" };"),
    ("k === \"superbuster\" ? superBusterBet : k === \"push22\"", "k === \"superbuster\" ? superBusterBet : k === \"fortune\" ? fortuneBet : k === \"push22\""),
    ("else if (k === \"superbuster\") superBusterBet = v;", "else if (k === \"superbuster\") superBusterBet = v; else if (k === \"fortune\") fortuneBet = v;"),
    ("      var avail = Math.floor(bankroll - bet - potBet - triluxBet - superBusterBet);",
     "      var avail = Math.floor(bankroll - bet - potBet - triluxBet - superBusterBet - fortuneBet);"),
    ("      superbuster: \"Pair Square riding\",", "      superbuster: \"Pair Square riding\",\n      fortune: \"Fortune riding\","),
    ("        : spot === \"superbuster\" ? superBusterBet : spot === \"push22\"", "        : spot === \"superbuster\" ? superBusterBet : spot === \"fortune\" ? fortuneBet : spot === \"push22\""),
    ("      else if (spot === \"superbuster\") superBusterBet += amount;", "      else if (spot === \"superbuster\") superBusterBet += amount;\n      else if (spot === \"fortune\") fortuneBet += amount;"),
    ("      else if (last.spot === \"superbuster\") superBusterBet = Math.max(0, superBusterBet - last.v);",
     "      else if (last.spot === \"superbuster\") superBusterBet = Math.max(0, superBusterBet - last.v);\n"
     "      else if (last.spot === \"fortune\") fortuneBet = Math.max(0, fortuneBet - last.v);"),
    ("superBusterBet = 0; chipHist = [];", "superBusterBet = 0; fortuneBet = 0; chipHist = [];"),
    ("        setMessage(potBet + triluxBet + push22SideBet + superBusterBet > 0", "        setMessage(potBet + triluxBet + push22SideBet + superBusterBet + fortuneBet > 0"),
    ("      if (variant === \"blazing\") push22SideBet = 0; else { triluxBet = 0; superBusterBet = 0; }",
     "      if (variant === \"blazing\") push22SideBet = 0; else { triluxBet = 0; superBusterBet = 0; fortuneBet = 0; }"),
    ("      bankroll -= bet + potBet + triluxBet + push22SideBet + superBusterBet;", "      bankroll -= bet + potBet + triluxBet + push22SideBet + superBusterBet + fortuneBet;"),
    ("lastSuperBuster = superBusterBet;", "lastSuperBuster = superBusterBet; lastFortune = fortuneBet;"),
    ("      superBusterStake = superBusterBet; superBusterWin = null; pairPaid = false;",
     "      superBusterStake = superBusterBet; superBusterWin = null; pairPaid = false;\n"
     "      fortuneStake = fortuneBet; fortuneWin = null; fortunePaid = false;"),
    ("      bet = 0; potBet = 0; triluxBet = 0; push22SideBet = 0; superBusterBet = 0;\n      phase = \"dealing\";",
     "      bet = 0; potBet = 0; triluxBet = 0; push22SideBet = 0; superBusterBet = 0; fortuneBet = 0;\n      phase = \"dealing\";"),
    ("            if (superBusterWin) { bankroll += superBusterStake * (superBusterWin.pays + 1); syncWallet(); renderTop(); }\n          }",
     "            if (superBusterWin) { bankroll += superBusterStake * (superBusterWin.pays + 1); syncWallet(); renderTop(); }\n          }\n"
     "          // and Fortune, off your two cards and the dealer's up card\n"
     "          fortuneWin = fortuneOf(three);\n"
     "          if (fortuneStake > 0 && !fortunePaid) {\n"
     "            fortunePaid = true;\n"
     "            if (fortuneWin) { bankroll += fortuneStake * (fortuneWin.pays + 1); syncWallet(); renderTop(); }\n"
     "          }"),
    ("      bankroll += totalReturn;\n      syncWallet();\n      // The verdict speaks for the hands",
     "      if (fortuneStake > 0) {\n"
     "        var fRet = fortuneWin ? fortuneStake * (fortuneWin.pays + 1) : 0;\n"
     "        if (!fortunePaid) totalReturn += fRet;   // already paid when the cards came out\n"
     "        results.push({ label: fortuneWin ? \"Fortune · \" + fortuneWin.label : \"Fortune\", net: fRet - fortuneStake });\n"
     "      }\n"
     "      bankroll += totalReturn;\n      syncWallet();\n      // The verdict speaks for the hands"),
    ("        superBusterWin && superBusterStake > 0 ? \"PAIR SQUARE · \"",
     "        fortuneWin && fortuneStake > 0 && fortuneWin.pays >= 20 ? \"FORTUNE · \" + fortuneWin.label + \" — pays \" + fortuneWin.pays + \" to 1!\" :\n"
     "        superBusterWin && superBusterStake > 0 ? \"PAIR SQUARE · \""),
    ("      superBusterBet = 0; superBusterStake = 0; superBusterWin = null;", "      superBusterBet = 0; superBusterStake = 0; superBusterWin = null; fortuneBet = 0; fortuneStake = 0; fortuneWin = null;", 2),
    ("      var all = lastBet + lastPotBet + lastTrilux + lastPush22Side + lastSuperBuster;", "      var all = lastBet + lastPotBet + lastTrilux + lastPush22Side + lastSuperBuster + lastFortune;"),
    ("superBusterBet = lastSuperBuster;", "superBusterBet = lastSuperBuster; fortuneBet = lastFortune;"),
    ("lastPush22Side = 0; lastSuperBuster = 0;", "lastPush22Side = 0; lastSuperBuster = 0; lastFortune = 0;"),
    ("        [\"Any pair\", \"10 to 1\"]\n      ], \"#FF2A2A\");",
     "        [\"Any pair\", \"10 to 1\"]\n      ], \"#FF2A2A\");\n"
     "      rows($(\"pays-fortune\"), [\n"
     "        [\"Suited 7-7-7\", \"200 to 1\"], [\"Suited 6-7-8\", \"100 to 1\"], [\"7-7-7\", \"50 to 1\"], [\"6-7-8\", \"20 to 1\"],\n"
     "        [\"Suited 21\", \"10 to 1\"], [\"21\", \"3 to 1\"], [\"20\", \"2 to 1\"], [\"19\", \"2 to 1\"]\n"
     "      ], \"#FFC24D\");"),
])
sub("""        (same rank and suit) pays 25 to 1. Win or lose, it doesn't touch your hand.
      </div>""", """        (same rank and suit) pays 25 to 1. Win or lose, it doesn't touch your hand.
      </div>
      <div style="color:#FFC24D;font-weight:900;font-size:14px;letter-spacing:.12em;margin-top:16px">FORTUNE</div>
      <div style="margin-top:6px" id="pays-fortune"></div>
      <div style="margin-top:6px;font-size:10px;color:rgba(245,241,232,.6)">
        Your two cards plus the dealer's up card. Paid as soon as the cards are out, win or lose your hand.
      </div>""")
sub("</style>\n\n<!-- ================= MENU ================= -->",
    "  /* Blazing 777s: Fortune sits over the main bet */\n"
    "  .b7-mid { display: flex; flex-direction: column; align-items: center; gap: 5px; }\n"
    "  .b7-luxring.b7-fortune { width: 54px; height: 54px; display: flex; align-items: center; justify-content: center; background: rgba(5,3,9,.5); border-color: #FFC24D; box-shadow: 0 0 10px rgba(255,194,77,.35); }\n"
    "  .b7-fortune .bw { font-family: var(--display); font-size: 8.5px; letter-spacing: .04em; color: #FFC24D; }\n"
    "  .b7-fortune .placed { width: 32px; height: 32px; }\n"
    "  .b7-fortune.dim { opacity: .4; }\n"
    "  .b7-luxring:has(.placed:not(:empty)) .bw { visibility: hidden; }\n"
    "  .b7-fpays { background: none; border: none; padding: 0 0 2px; font-family: var(--mono); font-size: 8.5px; letter-spacing: .06em; color: rgba(255,194,77,.85); white-space: nowrap; }\n"
    "  .b7-fpays b { color: #FFC24D; }\n"
    "</style>\n\n<!-- ================= MENU ================= -->")
# ---- Blazing 777s: Fortune takes the right lane with its pay list; Pair Square moves over the main bet (v3.21) ----
_vs_mod("Blackjack", [
    ("""          '<button class="b7-luxring spot b7-fortune' + (phase === "betting" || fortuneStake > 0 ? "" : " dim") + '" id="bj-fortunespot">' +
          '<span class="bw">FORTUNE</span><div class="placed"></div></button>' +
          '<button class="b7-fpays" id="bj-fortunepays">FORTUNE · <b>TO 200:1</b></button>' +""",
     """          '<button class="b7-luxring spot b7-buster b7-pairmid' + (phase === "betting" || superBusterStake > 0 ? "" : " dim") + '" id="bj-busterspot">' +
          '<span class="bw">PAIR<br>SQUARE</span><div class="placed"></div></button>' +
          '<button class="b7-fpays pair" id="bj-busterpays">PAIRS · <b>25:1</b></button>' +"""),
    ("""          '<div class="b7-luxspot"><button class="b7-luxring spot b7-buster' +
          (phase === "betting" || superBusterArmed() || superBusterStake > 0 ? "" : " dim") +
          (superBusterArmed() ? " armed" : "") + '" id="bj-busterspot">' +
          '<span class="bw">PAIR<br>SQUARE</span><div class="placed"></div></button></div>' +
          '<button class="b7-trilux" id="bj-busterpays">' + superBusterPaysHtml() + "</button>" +""",
     """          '<div class="b7-luxspot"><button class="b7-luxring spot b7-buster b7-fortune' + (phase === "betting" || fortuneStake > 0 ? "" : " dim") + '" id="bj-fortunespot">' +
          '<span class="bw">FORTUNE</span><div class="placed"></div></button></div>' +
          '<button class="b7-trilux" id="bj-fortunepays">' + fortunePaysHtml() + "</button>" +"""),
    ('      fillPlaced(row, "#bj-fortunespot", phase === "betting" ? fortuneBet : fortuneStake, 32);\n'
     '      fillPlaced(row, "#bj-busterspot", phase === "betting" ? superBusterBet : superBusterStake, 38);',
     '      fillPlaced(row, "#bj-fortunespot", phase === "betting" ? fortuneBet : fortuneStake, 38);\n'
     '      fillPlaced(row, "#bj-busterspot", phase === "betting" ? superBusterBet : superBusterStake, 32);'),
    ("    function superBusterPaysHtml() {",
     "    /** Fortune's pay list for its lane: the two 2-to-1 totals share a line. */\n"
     "    function fortunePaysHtml() {\n"
     "      return '<span class=\"bj-paylist fortune\"><span class=\"ttl\">FORTUNE</span>' +\n"
     "        [[\"SUITED 777\", \"200\"], [\"SUITED 678\", \"100\"], [\"7-7-7\", \"50\"], [\"6-7-8\", \"20\"], [\"SUITED 21\", \"10\"], [\"21\", \"3\"], [\"19 · 20\", \"2\"]].map(function (r) {\n"
     "          return '<span class=\"row\"><span>' + r[0] + '</span><span class=\"dots\"></span>' + '<span class=\"v\">' + r[1] + \"</span></span>\";\n"
     "        }).join(\"\") + \"</span>\";\n"
     "    }\n"
     "    function superBusterPaysHtml() {"),
])
sub("  .b7-luxring.b7-fortune { width: 54px; height: 54px; display: flex; align-items: center; justify-content: center; background: rgba(5,3,9,.5); border-color: #FFC24D; box-shadow: 0 0 10px rgba(255,194,77,.35); }\n"
    "  .b7-fortune .bw { font-family: var(--display); font-size: 8.5px; letter-spacing: .04em; color: #FFC24D; }\n"
    "  .b7-fortune .placed { width: 32px; height: 32px; }\n"
    "  .b7-fortune.dim { opacity: .4; }\n",
    "  .b7-luxring.b7-pairmid { width: 54px; height: 54px; }\n"
    "  .b7-pairmid .bw { font-size: 8px; }\n"
    "  .b7-pairmid .placed { width: 32px; height: 32px; }\n"
    "  .b7-luxring.b7-fortune { border-color: #FFC24D; box-shadow: 0 0 10px rgba(255,194,77,.35); }\n"
    "  .b7-fortune .bw { color: #FFC24D; }\n"
    "  .bj-paylist.fortune .ttl, .bj-paylist.fortune .v { color: #FFC24D; }\n"
    "  .b7-fpays.pair { color: rgba(255,90,90,.9); } .b7-fpays.pair b { color: #FF4040; }\n")
# ---- Blazing 777s: Pair Square drawn as Double Down draws it (two overlapping squares), pays listed under it (v3.22) ----
_vs_mod("Blackjack", [
    ("""          '<button class="b7-luxring spot b7-buster b7-pairmid' + (phase === "betting" || superBusterStake > 0 ? "" : " dim") + '" id="bj-busterspot">' +
          '<span class="bw">PAIR<br>SQUARE</span><div class="placed"></div></button>' +
          '<button class="b7-fpays pair" id="bj-busterpays">PAIRS · <b>25:1</b></button>' +""",
     """          '<button class="b7-pairsq spot' + (phase === "betting" || superBusterStake > 0 ? "" : " dim") + '" id="bj-busterspot">' +
          '<span class="sq back"></span><span class="sq front"></span><div class="placed"></div></button>' +
          '<button class="b7-fpays pair" id="bj-busterpays"><span class="t">PAIR SQUARE</span><span>PAIR <b>10</b></span><span>PERFECT PAIR <b>25</b></span></button>' +"""),
])
sub("  .b7-fpays.pair { color: rgba(255,90,90,.9); } .b7-fpays.pair b { color: #FF4040; }\n",
    "  .b7-fpays.pair { color: rgba(245,241,232,.75); display: flex; flex-direction: column; align-items: center; gap: 1px; line-height: 1.25; }\n"
    "  .b7-fpays.pair .t { color: #FF2A2A; font-weight: 900; letter-spacing: .1em; }\n"
    "  .b7-fpays.pair b { color: #FF4040; }\n"
    "  .b7-pairsq { width: 58px; height: 58px; position: relative; padding: 0; background: none; border: 0; }\n"
    "  .b7-pairsq .sq { position: absolute; width: 38px; height: 38px; border-radius: 4px; border: 2px solid rgba(255,42,42,.45); }\n"
    "  .b7-pairsq .sq.back { top: 0; left: 0; }\n"
    "  .b7-pairsq .sq.front { bottom: 0; right: 0; background: rgba(5,3,9,.8); border-color: #FF2A2A; box-shadow: 0 0 12px rgba(255,42,42,.45); }\n"
    "  .b7-pairsq .placed { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); width: 32px; height: 32px; }\n"
    "  .b7-pairsq.dim { opacity: .4; }\n")
# ---- Blazing 777s: PAIR SQUARE above its squares; Fortune's pay list tightened (v3.23) ----
_vs_mod("Blackjack", [
    ("""          '<button class="b7-pairsq spot""",
     """          '<span class="b7-pairttl">PAIR SQUARE</span>' +
          '<button class="b7-pairsq spot"""),
    ("""<button class="b7-fpays pair" id="bj-busterpays"><span class="t">PAIR SQUARE</span><span>""",
     """<button class="b7-fpays pair" id="bj-busterpays"><span>"""),
])
sub("  .b7-pairsq.dim { opacity: .4; }\n",
    "  .b7-pairsq.dim { opacity: .4; }\n"
    "  .b7-pairttl { font-family: var(--display); font-size: 9px; font-weight: 900; letter-spacing: .1em; color: #FF2A2A; margin-bottom: 3px; text-shadow: 0 1px 2px rgba(0,0,0,.95); }\n"
    "  .bj-paylist.fortune { font-size: 8.5px; line-height: 1.3; max-width: 92px; }\n"
    "  .bj-paylist.fortune .ttl { font-size: 10px; margin-bottom: 1px; }\n"
    "  .bj-paylist.fortune .row { gap: 3px; }\n"
    "  .bj-paylist.fortune .row .dots { min-width: 4px; }\n")
# ---- Blazing 777s: the main bet ring reads a step bolder and brighter than the side bets (v3.24) ----
sub("  .b7-pairsq.dim { opacity: .4; }\n",
    "  .b7-pairsq.dim { opacity: .4; }\n"
    "  .b7-mid .bj-betring { border: 4px solid #FF2A2A; background: rgba(40,6,6,.45); color: #FFFFFF; box-shadow: 0 0 26px rgba(255,42,42,.75), inset 0 0 18px rgba(255,42,42,.3); }\n")
# ---- Blazing 777s: Pair Square's two squares overlap a little more (v3.25) ----
sub("  .b7-pairsq { width: 58px; height: 58px;", "  .b7-pairsq { width: 52px; height: 52px;")
# ---- CRAZY 4 POKER in vs mode (the table itself goes in next to Three Card Poker) ----
_vs_mod("Crazy4", [
    ("    function net() { return res.ante + res.play + res.sb + res.qu; }",
     "    function net() { return res.ante + res.play + res.sb + res.qu; }\n"
     "    function vsl() { return typeof VS !== \"undefined\" && VS.live(\"crazy4\"); }\n"
     "    /** What the other seat sees of mine: my cards face down until the result, what's riding, how it came out. */\n"
     "    function vsState() {\n"
     "      if (typeof VS === \"undefined\" || !VS.at(\"crazy4\")) return;\n"
     "      var bt = phase === \"betting\";\n"
     "      var spots = { qu: bets.qu, sb: folded ? 0 : bets.sb, ante: folded ? 0 : bets.ante, play: play };\n"
     "      VS.state({ cards: bt ? [] : [you], bet: spots.qu + spots.sb + spots.ante + spots.play, net: phase === \"result\" ? net() : null,\n"
     "        phase: folded ? \"fold\" : phase, show: phase === \"result\", spots: spots });\n"
     "    }"),
    ("      var d = buildShoe(1);",
     "      // at a vs table the deal waits for the other seat's bet, then comes off the shared deck\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(1); })) { renderAll(); return; }\n"
     "      var d = buildShoe(1);"),
    ("      var y = [d.pop(), d.pop(), d.pop(), d.pop(), d.pop()], dl = [d.pop(), d.pop(), d.pop(), d.pop(), d.pop()];",
     "      var y = vsl() ? [VS.mine(), VS.mine(), VS.mine(), VS.mine(), VS.mine()] : [d.pop(), d.pop(), d.pop(), d.pop(), d.pop()],\n"
     "          dl = vsl() ? [VS.house(), VS.house(), VS.house(), VS.house(), VS.house()] : [d.pop(), d.pop(), d.pop(), d.pop(), d.pop()];"),
    ("    function reveal() {\n",
     "    function reveal() {\n"
     "      // the dealer turns over once both seats are in or out\n"
     "      if (typeof VS !== \"undefined\" && VS.gate(\"dealer\", reveal)) { renderAll(); return; }\n"),
    ("    function renderSpots() {", "    function renderSpots() {\n      vsState();"),
    ("    function renderCards() {", "    function renderCards() {\n      vsState();"),
])
# vs fix (v3.26): Mississippi Stud, Three Card and Crazy 4 took the bets off the wallet before waiting
# for the other seat, then again when the deal came back round. The wait now comes first.
for _nm in ("MissStud", "ThreeCard", "Crazy4"):
    _k = h.index("  var " + _nm + " = (function () {"); _e = h.index("\n  })();", _k); _m = h[_k:_e]
    _g = ("      // at a vs table the deal waits for the other seat's bet, then comes off the shared deck\n"
          "      if (typeof VS !== \"undefined\" && VS.gate(\"deal\", deal, function () { return buildShoe(1); })) { renderAll(); return; }\n")
    assert _m.count(_g) == 1 and _m.count("      bankroll -= total(); syncWallet();\n") == 1, _nm
    _m = _m.replace(_g, "").replace("      bankroll -= total(); syncWallet();\n", _g + "      bankroll -= total(); syncWallet();\n")
    h = h[:_k] + _m + h[_e:]
# Small Stack: the rack gets the $5 chip when the table goes down to $5
assert h.count("    var all = [25, 100, 500, 1000, 5000, 25000];\n    var ceiling") == 1
h = h.replace("    var all = [25, 100, 500, 1000, 5000, 25000];\n    var ceiling",
              "    var all = limits && limits.enforced && limits.min < 25 ? [5, 25, 100, 500, 1000, 5000, 25000] : [25, 100, 500, 1000, 5000, 25000];\n    var ceiling")
# Small Stack: roulette's painted rack puts the $5 in its first place
assert h.count("        var show = rackv.length >= 5 ? rackv.slice(-5) : vals;") == 1
h = h.replace("        var show = rackv.length >= 5 ? rackv.slice(-5) : vals;",
              "        var show = rackv.length >= 5 ? rackv.slice(-5) : rackv[0] < 25 ? rackv.concat(vals.filter(function (v) { return rackv.indexOf(v) < 0; })).slice(0, 5) : vals;")
# Small Stack's $5 chip draws as itself on the felt
assert h.count("    var values = [25, 100, 500, 1000, 5000, 25000, 100000, 1000000, 100000000, 1000000000];") == 1
h = h.replace("    var values = [25, 100, 500, 1000, 5000, 25000, 100000, 1000000, 100000000, 1000000000];",
              "    var values = [5, 25, 100, 500, 1000, 5000, 25000, 100000, 1000000, 100000000, 1000000000];")
# ---- win your way past the next room's buy-in and its limits open up right at the table (v2.52) ----
_o = """      while (i > 0 && b < ROOMS[i].min) i--;
      store.setStr(wkey("room"), ROOMS[i].key);
    },"""
assert h.count(_o) == 1
h = h.replace(_o, """      while (i > 0 && b < ROOMS[i].min) i--;
      // up, too: the best room the stack can buy into (the same rule as walking in: no marker open)
      if (!(this.getDebt() > 0)) for (var j = ROOMS.length - 1; j > i; j--) if (b >= ROOMS[j].buyIn) { i = j; break; }
      store.setStr(wkey("room"), ROOMS[i].key);
    },""")
# ---- the lobby's game cards list the tables each menu really has (and count them), not a list from the first build (v2.53) ----
_o = """    $("st-meta").textContent = r.meta;
    $("st-nums").innerHTML = menuNums([
      ["MIN", L.enforced ? "$" + fmt(L.min) : "ANY"],
      ["TABLES", String(r.tables)],"""
assert h.count(_o) == 1
h = h.replace(_o, """    var live = stageTables(r);
    if (live) $("st-meta").innerHTML = live.map(function (t) { return '<span style="white-space:nowrap">' + t.replace(/&/g, "&amp;").replace(/</g, "&lt;") + "</span>"; }).join(" · ");
    else $("st-meta").textContent = r.meta;
    fitStageMeta();
    $("st-nums").innerHTML = menuNums([
      ["MIN", L.enforced ? "$" + fmt(L.min) : "ANY"],
      ["TABLES", String(live ? live.length : r.tables)],""")
_o = "  function paintStage() {"
assert h.count(_o) == 1
h = h.replace(_o, """  /** The tables a card's own menu shows right now (hidden ones left out), read off its buttons. */
  var STAGE_MENU = { baccarat: "bacmenu", blackjack: "bjmenu", poker: "poker", roulette: "rlmenu", craps: "crapsmenu", other: "othermenu" };
  function stageTables(r) {
    var el = document.getElementById("screen-" + STAGE_MENU[r.key]);
    if (!el) return null;
    var out = [];
    [].forEach.call(el.querySelectorAll("button"), function (b) {
      if (b.hidden || b.closest("[hidden]") || getComputedStyle(b).display === "none") return;
      var t = ((b.querySelector(".nm") || b).textContent || "").replace(/\\s+/g, " ").trim();
      if (!t || /LOBBY|^‹/.test(t) || b.classList.contains("gm-floor") || b.classList.contains("lb-plate")) return;
      out.push(t);
    });
    return out.length ? out : null;
  }
  function paintStage() {""")
# ---- under $1,000 the $5 chip comes out and the minimum drops to $5, in every room and every week (v2.61) ----
_o = """      var r = this.getRoom();
      return {
        min: r.min, max: r.max, sideMax: r.sideMax,"""
assert h.count(_o) == 1
h = h.replace(_o, """      var r = this.getRoom();
      return {
        min: this.getBankroll() < 1000 ? 5 : r.min, max: r.max, sideMax: r.sideMax,""")
# ---- Bleed Week rebuys: broke with one left, a fresh stack that counts, right where you are (v2.62) ----
_o = """        if (TT.on) {
          var unpaid = TT.unpaid(), max = TT.max();"""
assert h.count(_o) == 1
h = h.replace(_o, """        if (TT.on && TT.small && credit) {
          // Gen Pop: as many markers as you need, one at a time (this one's open because the last is paid back)
          $("ov-gameover-sub").textContent = "Broke. Sign a marker and keep going.";
          $("ov-loan").textContent = "SIGN MARKER · $" + fmt(MARKER_AMOUNT);
          $("ov-loan-terms").textContent = "pay back $" + fmt(MARKER_AMOUNT * (1 + MARKER_INTEREST)) + " · pay it back before the next one · go broke owing it and you're out";
          $("ov-gameover").classList.add("on");
          $("ov-loan").onclick = function () {
            self.takeMarker();
            $("ov-gameover").classList.remove("on");
            if (onDone) onDone();
          };
          return true;
        }
        if (TT.on && TT.rb && credit) {
          var left = TT.max() - TT.markers();
          $("ov-gameover-sub").textContent = "Broke. You have " + left + " of " + TT.max() + " rebuys left this week.";
          $("ov-loan").textContent = "REBUY · FRESH $" + fmt(MARKER_AMOUNT);
          $("ov-loan-terms").textContent = "it counts · nothing to pay back · " + (left - 1) + " left after this";
          $("ov-gameover").classList.add("on");
          $("ov-loan").onclick = function () {
            self.takeMarker();
            $("ov-gameover").classList.remove("on");
            if (onDone) onDone();
          };
          return true;
        }
        if (TT.on) {
          var unpaid = TT.unpaid(), max = TT.max();""")
# ---- a marker or rebuy opens the room the new stack can buy into, right away (v2.63) ----
_o = """      this.setDebt(Math.round(this.getDebt() + MARKER_AMOUNT * (1 + MARKER_INTEREST)));
      if (TT.on) TT.signMarker();
    },"""
assert h.count(_o) == 1
h = h.replace(_o, """      this.setDebt(Math.round(this.getDebt() + MARKER_AMOUNT * (1 + MARKER_INTEREST)));
      if (TT.on) TT.signMarker();
      if (TT.on && TT.rb) this.demoteIfBroke();   // a Bleed rebuy is a fresh stack: its room opens now
    },""")
# ---- the room follows the stack both ways, and the rack never offers a chip bigger than the stack (v2.69) ----
_o = """      while (i > 0 && b < ROOMS[i].min) i--;
      // up, too"""
assert h.count(_o) == 1
h = h.replace(_o, """      while (i > 0 && b < ROOMS[i].buyIn) i--;   // down to the room the stack could buy into
      // up, too""")
_o = """    var out = all.filter(function (v) { return v <= ceiling; });
    return out.length ? out : [all[0]];"""
assert h.count(_o) == 1
h = h.replace(_o, """    var out = all.filter(function (v) { return v <= ceiling && (v <= bankroll || v === all[0]); });   // nothing bigger than the stack
    return out.length ? out : [all[0]];""")
# ---- Christmas Week: broke isn't out; the only way back is the day's tree (v2.75) ----
_o = """        var owed = self.getDebt(), credit = self.canTakeMarker();
        if (TT.on && (TT.small || TT.rb) && (TT.fun || !credit)) {"""
assert h.count(_o) == 1
h = h.replace(_o, """        var owed = self.getDebt(), credit = self.canTakeMarker();
        if (TT.on && TT.xmas && !TT.fun) {
          var opened = TT.treeOpenedToday && TT.treeOpenedToday();
          $("ov-gameover-sub").textContent = opened
            ? "Broke. You're still in the week, but today's tree is opened. A new one comes at midnight."
            : "Broke. You're still in the week. Open today's tree and win your way back.";
          $("ov-loan").textContent = opened ? "OK · SEE YOU AT MIDNIGHT" : "🎁 OPEN TODAY'S TREE";
          $("ov-loan-terms").textContent = "no markers or rebuys this week · presents are the only way back";
          $("ov-gameover").classList.add("on");
          $("ov-loan").onclick = function () {
            $("ov-gameover").classList.remove("on");
            if (opened) { self.showMenu(); return; }
            XmasTree.open(false, function () { if (self.getBankroll() >= 5) { if (onDone) onDone(); } else self.showMenu(); });
          };
          return true;
        }
        if (TT.on && (TT.small || TT.rb) && (TT.fun || !credit)) {""")
# ---- Mini UTH pay tables ----
# 3 Card Bonus (v2.93): it plays on the three community cards alone, like a blind hand of Three Card Poker,
# never the player's own card (Light & Wonder's rules: "based solely on the three community cards").
# The official table, 50/40/30/6/3/1 (pair or better), is then a 7.10% house edge, exact over all 22,100 boards.
# (v2.79 had cut it to 100/40/30/4 because, paid on the player's own hand, it was paying back 2.1x.)
# Blind: still 30/6/4 with a straight pushing (v2.79), 2.03% house edge. The official table (40/8/5/1)
# comes out 8% in the player's favour under this game's main rules, so those need checking first.
_o = """    var BLIND = [[6, 40], [5, 8], [4, 5], [3, 1]];
    var FLUSH_PLUS = [[6, 200], [5, 40], [4, 10], [3, 2], [2, 1]];
    var BONUS = [[6, 50], [5, 40], [4, 30], [3, 6], [2, 3], [1, 1]];"""
assert h.count(_o) == 1
h = h.replace(_o, """    var BLIND = [[6, 30], [5, 6], [4, 4]];
    var FLUSH_PLUS = [[6, 200], [5, 40], [4, 10], [3, 2], [2, 1]];
    var BONUS = [[6, 50], [5, 40], [4, 30], [3, 6], [2, 3], [1, 1]];""")
_o = """      var bn = bonus > 0 ? rung(BONUS, p.cat) : -1;"""
assert h.count(_o) == 1
h = h.replace(_o, """      // the 3 Card Bonus is the three community cards on their own, never the player's card
      var bn = bonus > 0 && community.length === 3 ? rung(BONUS, score3(community).cat) : -1;""")
assert h.count("/*SEATCSS*/") == 1
h = h.replace("/*SEATCSS*/", (here / "seat-fs.css").read_text() if SEAT else _OLDFS)
open(out, "w", encoding="utf-8").write(h)
print("built", out, len(h))
