  /* ---------- SHORT DECK UTH: the Ultimate Texas Hold'em table, dealt from 36 cards (6 through A) ----------
   * A flush beats a full house; the ace only plays high (no A-6-7-8-9); a straight still beats trips.
   * The pay tables are tuned so the edge matches this app's regular UTH (simulated, near-optimal play):
   *   main game within ~1% of regular, Trips to the hundredth, Bad Beat within ~0.2%.
   * Campaign, Play Testing and the tournament, always. */
  $("pk-shortdeck").addEventListener("click", function () { Holdem.enter("short"); Shell.show("holdem"); });
