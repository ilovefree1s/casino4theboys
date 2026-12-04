  /* ---------- SHORT DECK UTH: the Ultimate Texas Hold'em table, dealt from 36 cards (6 through A) ----------
   * A flush beats a full house; A-6-7-8-9 is the low straight; a straight still beats trips.
   * The pay tables are tuned so the edge matches this app's regular UTH (simulated, near-optimal play):
   *   main game within ~1% of regular, Trips to the hundredth, Bad Beat within ~0.2%.
   * Campaign, Play Testing and the tournament (in a points week, once its server lists the game). */
  $("pk-shortdeck").addEventListener("click", function () { Holdem.enter("short"); Shell.show("holdem"); });
  (function () {
    var show = Shell.show;
    Shell.show = function (name) {
      if (name === "poker") $("pk-shortdeck").style.display = typeof TT !== "undefined" && TT.on && TT.points && !(TT.hasGame && TT.hasGame("Short Deck UTH")) ? "none" : "";
      return show.apply(this, arguments);
    };
  })();
