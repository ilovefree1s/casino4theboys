// UTH house edge: full deck vs short deck (6-A, flush > full house, A6789 straight).
// Near-optimal play: preflop table by class (MC), flop 2x by sampled EV, river 1x exact.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

static int SHORT = 0;
static uint64_t rs = 88172645463325252ULL;
static inline uint64_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static inline int rndn(int n) { return (int)((rnd() >> 11) % (uint64_t)n); }

// kinds: 0 HC 1 P 2 2P 3 T 4 S 5 F 6 FH 7 Q 8 SF 9 RF
static int catval_full[10] = {0,1,2,3,4,5,6,7,8,9};
static int catval_short[10] = {0,1,2,3,4,6,5,7,8,9};
static int *catval;
static double BLIND[10], TRIPS[10];

static int straight_high(int mask) {
  for (int h = 12; h >= 4; h--) { int m = 0x1F << (h - 4); if ((mask & m) == m) return h; }
  if (!SHORT) { int m = (1 << 12) | 0xF; if ((mask & m) == m) return 3; }
  else { int m = (1 << 12) | (0xF << 4); if ((mask & m) == m) return 7; }
  return -1;
}
// returns score; *kind out
static inline int eval7(const int *c, int *kindOut) {
  int rc[13] = {0}, sc[4] = {0}, sm[4] = {0}, mask = 0;
  for (int i = 0; i < 7; i++) { int r = c[i] >> 2, s = c[i] & 3; rc[r]++; sc[s]++; sm[s] |= 1 << r; mask |= 1 << r; }
  int fs = -1; for (int s = 0; s < 4; s++) if (sc[s] >= 5) fs = s;
  int kind, tb = 0;
  if (fs >= 0) {
    int sh = straight_high(sm[fs]);
    if (sh >= 0) { kind = sh == 12 ? 9 : 8; tb = sh; goto done; }
  }
  {
    int q = -1, t1 = -1, t2 = -1, p1 = -1, p2 = -1, p3 = -1;
    for (int r = 12; r >= 0; r--) {
      if (rc[r] == 4) q = r;
      else if (rc[r] == 3) { if (t1 < 0) t1 = r; else if (t2 < 0) t2 = r; }
      else if (rc[r] == 2) { if (p1 < 0) p1 = r; else if (p2 < 0) p2 = r; else if (p3 < 0) p3 = r; }
    }
    if (q >= 0) { int k = -1; for (int r = 12; r >= 0; r--) if (rc[r] && r != q) { k = r; break; } kind = 7; tb = q * 16 + k; goto done; }
    int fhPair = t2 >= 0 ? t2 : p1;
    int isFH = t1 >= 0 && fhPair >= 0;
    int isF = fs >= 0;
    // in short deck a flush beats a full house; compare by category value
    if (isFH && (!isF || catval[6] > catval[5])) { kind = 6; tb = t1 * 16 + fhPair; goto done; }
    if (isF) { int m = sm[fs], n = 0; tb = 0; for (int r = 12; r >= 0 && n < 5; r--) if (m >> r & 1) { tb = tb * 16 + r; n++; } kind = 5; goto done; }
    if (isFH) { kind = 6; tb = t1 * 16 + fhPair; goto done; }
    int sh = straight_high(mask);
    if (sh >= 0) { kind = 4; tb = sh; goto done; }
    if (t1 >= 0) { int n = 0; tb = t1; for (int r = 12; r >= 0 && n < 2; r--) if (rc[r] && r != t1) { tb = tb * 16 + r; n++; } kind = 3; goto done; }
    if (p1 >= 0 && p2 >= 0) { int k = -1; for (int r = 12; r >= 0; r--) if (rc[r] && r != p1 && r != p2) { k = r; break; } kind = 2; tb = (p1 * 16 + p2) * 16 + k; goto done; }
    if (p1 >= 0) { int n = 0; tb = p1; for (int r = 12; r >= 0 && n < 3; r--) if (rc[r] && r != p1) { tb = tb * 16 + r; n++; } kind = 1; goto done; }
    int n = 0; tb = 0; for (int r = 12; r >= 0 && n < 5; r--) if (rc[r]) { tb = tb * 16 + r; n++; } kind = 0;
  }
done:
  *kindOut = kind;
  return (catval[kind] << 20) | tb;
}

static int DECK[52], ND;
// payoff of the main bets for raise R: player vs dealer
static inline double payoff(int ps, int pk, int ds, int dk, int R) {
  if (ps > ds) return R + (dk >= 1 ? 1 : 0) + BLIND[pk];
  if (ps == ds) return 0;
  return -(2 + R);
}

// flop decision: 5 known (h0,h1,f0,f1,f2); returns 1 to raise 2x. Also exact river later.
static int SAMP = 30;
static int used[52];
static int draw_unused(void) { int c; do c = DECK[rndn(ND)]; while (used[c]); used[c] = 1; return c; }

static double river_ev_play(const int *p7, int ps, int pk) {
  // exact over dealer combos
  int rem[52], n = 0; for (int i = 0; i < ND; i++) if (!used[DECK[i]]) rem[n++] = DECK[i];
  int d7[7]; for (int i = 0; i < 5; i++) d7[i] = p7[2 + i];
  double s = 0; int cnt = 0;
  for (int a = 0; a < n; a++) for (int b = a + 1; b < n; b++) {
    d7[5] = rem[a]; d7[6] = rem[b]; int dk; int ds = eval7(d7, &dk);
    s += payoff(ps, pk, ds, dk, 1); cnt++;
  }
  return s / cnt;
}

static int flop_raise(const int *h, const int *f) {
  int p7[7] = {h[0], h[1], f[0], f[1], f[2], 0, 0}, d7[7];
  double ev2 = 0, evc = 0;
  for (int t = 0; t < SAMP; t++) {
    int tr = draw_unused(), rv = draw_unused();
    p7[5] = tr; p7[6] = rv; int pk; int ps = eval7(p7, &pk);
    double s1 = 0;
    for (int d = 0; d < SAMP; d++) {
      int a = draw_unused(), b = draw_unused();
      d7[0] = a; d7[1] = b; d7[2] = f[0]; d7[3] = f[1]; d7[4] = f[2]; d7[5] = tr; d7[6] = rv;
      int dk; int ds = eval7(d7, &dk);
      ev2 += payoff(ps, pk, ds, dk, 2); s1 += payoff(ps, pk, ds, dk, 1);
      used[a] = used[b] = 0;
    }
    s1 /= SAMP; evc += s1 > -2 ? s1 : -2;
    used[tr] = used[rv] = 0;
  }
  return ev2 / (SAMP * SAMP) > evc / SAMP;
}

// play one hand after preflop decision; returns payoff (ante units)
static double play_hand(int raise4, const int *h, double *wager) {
  int f[3]; for (int i = 0; i < 3; i++) f[i] = draw_unused();
  int tr = draw_unused(), rv = draw_unused();
  int a = draw_unused(), b = draw_unused();
  int p7[7] = {h[0], h[1], f[0], f[1], f[2], tr, rv};
  int d7[7] = {a, b, f[0], f[1], f[2], tr, rv};
  int pk, dk; int ps = eval7(p7, &pk), ds = eval7(d7, &dk);
  double r;
  if (raise4) { r = payoff(ps, pk, ds, dk, 4); *wager = 6; }
  else {
    // flop decision doesn't know turn/river/dealer: free them while deciding
    used[tr] = used[rv] = used[a] = used[b] = 0;
    int r2 = flop_raise(h, f);
    used[tr] = used[rv] = used[a] = used[b] = 1;
    if (r2) { r = payoff(ps, pk, ds, dk, 2); *wager = 4; }
    else {
      used[a] = used[b] = 0;
      double evp = river_ev_play(p7, ps, pk);
      used[a] = used[b] = 1;
      if (evp > -2) { r = payoff(ps, pk, ds, dk, 1); *wager = 3; } else { r = -2; *wager = 2; }
    }
  }
  for (int i = 0; i < 3; i++) used[f[i]] = 0;
  used[tr] = used[rv] = used[a] = used[b] = 0;
  return r;
}


// exact over every dealer hand for a known board: what the main bets return for raise R
typedef struct { double pw, pp, pl, pwq; int pk; } Dist;
static Dist dealer_dist(const int *p7) {
  Dist D = {0, 0, 0, 0, 0};
  int pk; int ps = eval7(p7, &pk); D.pk = pk;
  int rem[52], n = 0; for (int i = 0; i < ND; i++) if (!used[DECK[i]]) rem[n++] = DECK[i];
  int d7[7]; for (int i = 0; i < 5; i++) d7[i] = p7[2 + i];
  long cnt = 0;
  for (int a = 0; a < n; a++) for (int b = a + 1; b < n; b++) {
    d7[5] = rem[a]; d7[6] = rem[b]; int dk; int ds = eval7(d7, &dk);
    if (ps > ds) { D.pw++; if (dk >= 1) D.pwq++; } else if (ps == ds) D.pp++; else D.pl++;
    cnt++;
  }
  D.pw /= cnt; D.pp /= cnt; D.pl /= cnt; D.pwq /= cnt;
  return D;
}
static inline double dist_ev(Dist D, int R) { return D.pw * (R + BLIND[D.pk]) + D.pwq - D.pl * (2 + R); }
// a hand's expected return with the dealer averaged out exactly; the board is dealt
static double hand_ev(int raise4, const int *h, double *wager) {
  int f[3]; for (int i = 0; i < 3; i++) f[i] = draw_unused();
  int tr = draw_unused(), rv = draw_unused();
  int p7[7] = {h[0], h[1], f[0], f[1], f[2], tr, rv};
  double r;
  if (raise4) { r = dist_ev(dealer_dist(p7), 4); *wager = 6; }
  else {
    used[tr] = used[rv] = 0;
    int r2 = flop_raise(h, f);
    used[tr] = used[rv] = 1;
    Dist D = dealer_dist(p7);
    if (r2) { r = dist_ev(D, 2); *wager = 4; }
    else { double e1 = dist_ev(D, 1); if (e1 > -2) { r = e1; *wager = 3; } else { r = -2; *wager = 2; } }
  }
  for (int i = 0; i < 3; i++) used[f[i]] = 0; used[tr] = used[rv] = 0;
  return r;
}

int main(int argc, char **argv) {
  SHORT = argc > 1 && atoi(argv[1]);
  int table = argc > 2 ? atoi(argv[2]) : 0;      // 0 = app's pays, 1 = casino standard
  long N = argc > 3 ? atol(argv[3]) : 400000;
  int CLS = argc > 4 ? atoi(argv[4]) : 3000;
  catval = SHORT ? catval_short : catval_full;
  memset(BLIND, 0, sizeof BLIND); memset(TRIPS, 0, sizeof TRIPS);
  if (table == 1) { BLIND[9]=500; BLIND[8]=50; BLIND[7]=10; BLIND[6]=3; BLIND[5]=1.5; BLIND[4]=1; }
  else { BLIND[9]=500; BLIND[8]=50; BLIND[7]=10; BLIND[6]=5; BLIND[5]=3; BLIND[4]=1; }
  // custom blind via env: B="rf,sf,q,fh,f,s"
  char *bs = getenv("B");
  if (bs) sscanf(bs, "%lf,%lf,%lf,%lf,%lf,%lf", &BLIND[9], &BLIND[8], &BLIND[7], &BLIND[6], &BLIND[5], &BLIND[4]);
  ND = 0; for (int r = SHORT ? 4 : 0; r < 13; r++) for (int s = 0; s < 4; s++) DECK[ND++] = r * 4 + s;
  memset(used, 0, sizeof used);
  // preflop table
  static int raiseTab[13][13][2];
  int lo0 = SHORT ? 4 : 0;
  for (int hi = lo0; hi < 13; hi++) for (int lo = lo0; lo <= hi; lo++) for (int su = 0; su < 2; su++) {
    if (hi == lo && su) continue;
    int h[2] = {hi * 4 + 0, lo * 4 + (su ? 0 : 1)};
    used[h[0]] = used[h[1]] = 1;
    double e4 = 0, ec = 0, w;
    for (int i = 0; i < CLS; i++) e4 += hand_ev(1, h, &w);
    e4 /= CLS;
    for (int i = 0; i < CLS; i++) ec += hand_ev(0, h, &w);
    ec /= CLS;
    raiseTab[hi][lo][su] = e4 > ec;
    used[h[0]] = used[h[1]] = 0;
  }
  int nr = 0, nt = 0;
  for (int hi = lo0; hi < 13; hi++) for (int lo = lo0; lo <= hi; lo++) for (int su = 0; su < 2; su++) { if (hi == lo && su) continue; nt++; nr += raiseTab[hi][lo][su]; }
  // stratified: every starting hand class weighted by its odds, its better choice played out more
  double edge = 0, wsum = 0, risk_w = 0, var = 0;
  int REF = argc > 5 ? atoi(argv[5]) : 8000;
  for (int hi = lo0; hi < 13; hi++) for (int lo = lo0; lo <= hi; lo++) for (int su = 0; su < 2; su++) {
    if (hi == lo && su) continue;
    double wt = hi == lo ? 6 : su ? 4 : 12;
    int h[2] = {hi * 4 + 0, lo * 4 + (su ? 0 : 1)};
    used[h[0]] = used[h[1]] = 1;
    double s = 0, s2 = 0, w, ww = 0;
    for (int i = 0; i < REF; i++) { double r = hand_ev(raiseTab[hi][lo][su], h, &w); s += r; s2 += r * r; ww += w; }
    used[h[0]] = used[h[1]] = 0;
    double m = s / REF, v = (s2 / REF - m * m) / REF;
    edge += wt * m; wsum += wt; var += wt * wt * v; risk_w += wt * ww / REF;
  }
  double mean = edge / wsum, sd = __builtin_sqrt(var) / wsum, tot = edge / wsum, totw = risk_w / wsum;
  // P(the player wins at showdown holding each kind): what each blind line is worth
  {
    double W[10] = {0}; long M = argc > 6 ? atol(argv[6]) : 200000;
    for (long n = 0; n < M; n++) {
      int p7[7]; for (int i = 0; i < 7; i++) p7[i] = draw_unused();
      Dist D = dealer_dist(p7); W[D.pk] += D.pw;
      for (int i = 0; i < 7; i++) used[p7[i]] = 0;
    }
    printf("P(win with): S %.5f  F %.5f  FH %.5f  Q %.6f  SF %.6f  RF %.7f\n", W[4]/M, W[5]/M, W[6]/M, W[7]/M, W[8]/M, W[9]/M);
  }
  // bad beat: the hand that lost the showdown (ties pay nothing), by kind
  {
    double L[10] = {0}; long M = argc > 7 ? atol(argv[7]) : 0;
    for (long n = 0; n < M; n++) {
      int p7[7]; for (int i = 0; i < 7; i++) p7[i] = draw_unused();
      int pk; int ps = eval7(p7, &pk);
      int rem[52], m = 0; for (int i = 0; i < ND; i++) if (!used[DECK[i]]) rem[m++] = DECK[i];
      int d7[7]; for (int i = 0; i < 5; i++) d7[i] = p7[2 + i];
      long cnt = 0; double l[10] = {0};
      for (int a = 0; a < m; a++) for (int b = a + 1; b < m; b++) {
        d7[5] = rem[a]; d7[6] = rem[b]; int dk; int ds = eval7(d7, &dk);
        if (ps > ds) l[dk]++; else if (ps < ds) l[pk]++;
        cnt++;
      }
      for (int k = 0; k < 10; k++) L[k] += l[k] / cnt;
      for (int i = 0; i < 7; i++) used[p7[i]] = 0;
    }
    if (M) { printf("P(losing hand is):"); for (int k = 3; k < 10; k++) printf(" %d:%.7f", k, L[k] / M); printf("\n"); }
  }
  // trips side bet: exact enumeration of 7-card hands
  double tp = 0; long cnt = 0; int c[7], kc[10] = {0}; long kcount[10] = {0};
  for (c[0] = 0; c[0] < ND; c[0]++) for (c[1] = c[0]+1; c[1] < ND; c[1]++) for (c[2] = c[1]+1; c[2] < ND; c[2]++)
  for (c[3] = c[2]+1; c[3] < ND; c[3]++) for (c[4] = c[3]+1; c[4] < ND; c[4]++) for (c[5] = c[4]+1; c[5] < ND; c[5]++)
  for (c[6] = c[5]+1; c[6] < ND; c[6]++) {
    int cc[7]; for (int i = 0; i < 7; i++) cc[i] = DECK[c[i]]; int k; eval7(cc, &k); kcount[k]++; cnt++;
  }
  (void)kc;
  printf("%s deck, blind %g/%g/%g/%g/%g/%g: raise4 on %d of %d classes\n", SHORT ? "SHORT" : "FULL", BLIND[9], BLIND[8], BLIND[7], BLIND[6], BLIND[5], BLIND[4], nr, nt);
  printf("main game edge per ante: %.3f%% (+/- %.3f)  element of risk: %.3f%%\n", -mean * 100, sd * 100, -tot / totw * 100);
  printf("7-card kind %%:"); for (int k = 0; k < 10; k++) printf(" %d:%.4f", k, 100.0 * kcount[k] / cnt); printf("\n");
  return 0;
}
