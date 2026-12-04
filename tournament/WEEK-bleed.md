# Bleed Week

Runs Sunday 2026-12-06 to Saturday 2026-12-12 (moved up in v2.45, part25). Built in v2.43 (game) and supabase/part24/a.sql (server).

- One wallet for every game, $5,000, no markers. No hot games. Most money at midnight Saturday wins.
- Every hour on the hour, around the clock: chips bleed 1% of whatever you hold.
- Plus 0.1% for each hour in a row without playing a hand (1.1%, 1.2%, ...), never more than 2% an hour (part26). Any hand puts it back to 1%.
- The bleed runs from Sunday midnight for everyone: joining late starts you at what $5,000 has bled to (flat 1%).
- The server bleeds anyone who isn't on (the board shows it); the phone takes it as each hour turns, with a toast,
  and the lobby money line shows "BLEED −$X IN mm:ss".
- Broke (under $25): out, score locked. Rebuy $5,000 to play on for fun (doesn't bleed, doesn't count).

v2.48 / part26: the bleed tops out at 2% an hour. A player's bleed starts the first time they log in, or 24 hours
after the week starts (Monday 12:00 AM Eastern), whichever comes first; joining after that, the $5,000 has bled a flat
1% an hour since Monday midnight.
