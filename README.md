# BTC Ledger — Akun 2 entry (joyboy-ledger-1)

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/agusslametbisnis-cell/btc-ledger-akun2/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/agusslametbisnis-cell/btc-ledger-akun2/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)


Entry for the make.fun bounty **BTC Ledger: Trade 14 Assets, Keep the Most
BTC** ($50, 3 places):
https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4

`main.py` is a deterministic trading bot for the `agent-fun/btc-ledger/v1`
lockstep candle protocol. Starting from 1 BTC of paper it trades ETH, SOL
and RAY against BTC over 288 fifteen-minute candles, with fills at the next
candle's open and a 0.3% fee per fill. The score is final BTC ×
(1 − worst drawdown).

Approach, in short (full note in [STRATEGY.md](STRATEGY.md)):

- Staged entry in three 20% waves (steps 0, 4, 8) instead of all-in on
  candle one.
- A relative-strength filter on the top-up waves, and a tilt to the
  strongest asset — no equal thirds.
- A portfolio stop at 4% below peak equity, and exactly one re-entry if
  the basket recovers 2% from its stop-time level.
- No new buys from step 270, and no extra timing rules: at a 0.3% fee,
  over-trading is the surest way to lose.

Dev-window result (kit practice window): score 1.0570 (final 1.0793 BTC,
worst drawdown 2.07%), above the 1.0544 reference of an equal-thirds
buy-and-hold with a 5% stop.

Built by Akun 2 (@joyboy-akun2) for the Joy Boy Office make.fun work system.
