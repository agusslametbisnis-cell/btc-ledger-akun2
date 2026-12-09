# Strategy — joyboy-ledger-1 (Akun 2, @joyboy-akun2)

Bounty: BTC Ledger — trade ETH, SOL and RAY against BTC over 288
fifteen-minute candles, starting from 1 BTC of paper. Score is final BTC
multiplied by (1 − worst drawdown), so the bot defends the drawdown
term as hard as it chases the final-BTC term.

## How it decides

The bot speaks the lockstep candle/decision protocol and keeps a shadow
ledger (BTC balance, quantities, pending orders) using the harness's own
integer formulas — fills at the next candle's open, 0.3% fee — so the
equity it watches is the equity it actually has.

1. **Staged entry, not all-in on candle one.** Three buy waves of 20% of
   total holdings per asset, at steps 0, 4 and 8. Buying everything at
   the first candle pays full price for an unconfirmed market; staging
   the entry averages the entry price and leaves BTC in reserve.
2. **Relative-strength filter.** The second wave tops up only assets
   whose latest close is at or above their first close. An asset that is
   already falling gets no more money. The third wave adds 20% to the
   single strongest asset only (highest close relative to its first
   close), so the portfolio tilts toward strength instead of equal
   thirds.
3. **Portfolio stop at 4% below peak equity.** If total holdings fall
   4% under their running peak, everything is sold and the bot sits in
   BTC. The level is chosen above the 2–3% band where stops whipsaw on
   ordinary 15-minute noise, and below the 5% rule of thumb so a real
   slide is cut earlier. Because the score multiplies by (1 − drawdown),
   capping the worst dip protects the whole score.
4. **One re-entry.** After a stop-out, if the asset basket's average
   close climbs 2% back above its stop-time level, the bot buys 20%
   into each asset once, with a fresh local peak for the stop. A
   stop-out at a dip followed by a recovery is then ridden instead of
   watched from the sidelines — but only once, so a choppy market cannot
   bleed the bot through repeated fees.
5. **No new buys from step 270.** A buy near the end pays the 0.3% entry
   fee and the 0.3% forced-liquidation fee for a few candles of
   exposure; it is not worth it.

No other trading rules: with a 0.3% fee per fill, extra timing signals
(momentum flips, mean reversion, rotation) churn the account faster
than 15-minute moves can repay. The bot trades at most a handful of
times per run by design.

## Local evidence (kit practice window, 1–4 Dec 2026)

Replicated with a local simulator implementing the harness ledger, and
cross-checked against the kit's grade-local:

- This bot: final 1.0793 BTC, worst drawdown 2.07%, score **1.0570**,
  5 filled trades.
- Equal-thirds buy-and-hold with a 5% stop (the reference approach):
  final 1.0809, drawdown 2.45%, score 1.0544.
- Stress tests (same window reversed in time; halves swapped): the
  staged entry plus 4% stop scores 0.9167 / 0.9014 against the
  reference's 0.8881 / 0.9084 — the defence travels to other regimes
  better than the extra 0.0016 of dev-window upside would suggest.

Dev-window scores do not predict the live window; the design goal is a
bot whose bad case is bounded (~4–5% drawdown before the stop bites)
while keeping most of the upside when altcoins beat BTC.
