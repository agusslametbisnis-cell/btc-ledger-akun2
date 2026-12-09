"""BTC Ledger — Akun 2 entry (@joyboy-akun2), bot name joyboy-ledger-1.

Protocol agent-fun/btc-ledger/v1: NDJSON lockstep over stdin/stdout. One
candle line in (ETH, SOL or RAY quoted in BTC, prices as pBTC integer
strings), exactly one decision line out: {"action":"hold"} or
{"action":"buy"|"sell","pct":N} with N a whole percent, 20..100, of total
holdings. Orders fill at the open of the asset's next candle with a 0.3%
fee. Score is final BTC times (1 - worst drawdown), so this bot treats
drawdown control as a first-class goal, not an afterthought.

Strategy (see STRATEGY.md for the full note):
  * Staged entry instead of all-in on candle one: three buy waves
    (steps 0, 4 and 8). Wave 1 buys 20% of holdings in each asset.
    Wave 2 tops up only assets that are not below their first close
    (a relative-strength filter, so a falling asset gets no more money).
    Wave 3 adds 20% to the single strongest asset only.
  * Portfolio stop: if total holdings fall STOP_PCT below their peak,
    sell everything and sit in BTC.
  * One re-entry: if, after a stop-out, the asset basket climbs back
    REENTRY_GAIN above its stop-time level, buy 20% into each asset
    once more, with a fresh local peak for the stop.
  * No new buys near the end (a late buy pays the fee twice: entry and
    the forced final liquidation).

The bot keeps a shadow ledger (BTC balance, quantities, pending orders)
with the same integer formulas the harness uses, so its equity and peak
tracking match the run it is in. Everything is deterministic: no clock,
no randomness, integers only for money.
"""

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
FEE_NUM = 9970  # 1 - 0.3% fee, as a ratio over FEE_DEN
FEE_DEN = 10000

PARAMS = {
    "wave_steps": (0, 4, 8),   # steps at which the entry waves fire
    "wave_pct": 20,            # pct of total holdings per buy order
    "stop_pct": 4.0,           # portfolio stop, % below peak equity
    "reentry_gain": 0.02,      # basket gain after stop that re-arms entry
    "last_buy_step": 270,      # no new buys at or after this step
}

ASSETS = ("ETH", "SOL", "RAY")
HOLD = {"action": "hold"}


class LedgerBot:
    """Decision maker plus shadow ledger for one run."""

    def __init__(self, params=None):
        p = dict(PARAMS)
        if params:
            p.update(params)
        self.p = p
        self.btc = PBTC               # shadow BTC balance, pBTC
        self.qty = {a: 0 for a in ASSETS}          # asset units held
        self.last_close = {}          # asset -> latest close (pBTC)
        self.first_close = {}         # asset -> first close seen
        self.pending = {}             # asset -> (side, spend_or_qty)
        self.step = -1                # current step index
        self.cur_t = None             # t of the current step
        self.peak = PBTC              # peak equity for the stop trigger
        self.invested_once = False    # wave 1 has fired
        self.stopped = False          # currently stopped out (flat, in BTC)
        self.stop_closes = None       # closes at the stop, for re-entry
        self.reentered = False        # the single re-entry has been used
        self.reentry_todo = set()     # assets still to buy on the re-entry
        self.trades = 0               # filled trades (must stay >= 1)

    # -- shadow ledger -------------------------------------------------
    def equity(self):
        """Total holdings in pBTC at the latest closes (no fee), as the
        harness defines E for pct sizing."""
        e = self.btc
        for a, q in self.qty.items():
            if q and a in self.last_close:
                e += q * self.last_close[a] // PBTC
        return e

    def _apply_fill(self, asset, t, open_):
        """Apply a pending order for `asset` if this candle is the one it
        fills on (t == decision t + one step); a later candle means the
        order found no candle at the next step and was rejected."""
        pend = self.pending.pop(asset, None)
        if pend is None:
            return
        side, amount, decided_t = pend
        if t != decided_t + STEP_MS:
            return  # no candle at the fill step: order rejected
        if side == "buy":
            spend = amount
            if spend > self.btc:
                spend = self.btc
            qty = (spend * FEE_NUM // FEE_DEN) * PBTC // open_
            if qty > 0:
                self.btc -= spend
                self.qty[asset] += qty
                self.trades += 1
        else:
            qty = min(amount, self.qty[asset])
            if qty > 0:
                proceeds = (qty * open_ // PBTC) * FEE_NUM // FEE_DEN
                self.qty[asset] -= qty
                self.btc += proceeds
                self.trades += 1

    # -- decisions -----------------------------------------------------
    def _buy(self, asset, pct, t):
        if asset in self.pending:
            return HOLD
        e = self.equity()
        spend = e * pct // 100
        if spend > self.btc:
            # Size down so the spend fits the BTC actually available;
            # below the 20% floor the order is not worth sending.
            pct = 100 * self.btc // e if e else 0
            spend = e * pct // 100
        if pct < 20 or spend <= 0:
            return HOLD
        self.pending[asset] = ("buy", spend, t)
        return {"action": "buy", "pct": int(pct)}

    def _sell_all(self, asset, t):
        if self.qty[asset] <= 0 or asset in self.pending:
            return HOLD
        self.pending[asset] = ("sell", self.qty[asset], t)
        return {"action": "sell", "pct": 100}

    def on_candle(self, asset, t, open_, close):
        if asset not in self.qty:
            return HOLD
        if t != self.cur_t:
            self.cur_t = t
            self.step += 1
        self._apply_fill(asset, t, open_)
        self.last_close[asset] = close
        if asset not in self.first_close:
            self.first_close[asset] = close

        e = self.equity()
        if e > self.peak:
            self.peak = e

        # Portfolio stop: liquidate on this line and flag the rest.
        if not self.stopped and self.invested_once:
            if e * 100 < self.peak * (100 - self.p["stop_pct"]):
                self.stopped = True
                self.stop_closes = dict(self.last_close)
                if self.qty[asset] > 0:
                    return self._sell_all(asset, t)
                return HOLD
        if self.stopped:
            # Sell any asset not yet sold, then watch for the re-entry.
            if self.qty[asset] > 0:
                return self._sell_all(asset, t)
            if not self.reentered and self.step <= self.p["last_buy_step"]:
                if self._basket_recovered():
                    self.reentered = True
                    self.stopped = False
                    self.peak = e
                    self.reentry_todo = set(ASSETS)
            return HOLD

        # Re-entry wave: one 20% buy per asset, on its first line after
        # the basket recovered.
        if asset in self.reentry_todo:
            self.reentry_todo.discard(asset)
            return self._buy(asset, self.p["wave_pct"], t)

        # Entry waves.
        if self.step in self.p["wave_steps"] and self.step <= self.p["last_buy_step"]:
            wave = self.p["wave_steps"].index(self.step)
            if wave == 0:
                self.invested_once = True
                return self._buy(asset, self.p["wave_pct"], t)
            if wave == 1:
                # Relative-strength filter: no top-up for a falling asset.
                if close >= self.first_close[asset]:
                    return self._buy(asset, self.p["wave_pct"], t)
                return HOLD
            # Wave 3: only the strongest asset gets more.
            if asset == self._strongest():
                return self._buy(asset, self.p["wave_pct"], t)
            return HOLD
        return HOLD

    def _basket_recovered(self):
        if not self.stop_closes:
            return False
        gains = []
        for a, c0 in self.stop_closes.items():
            if a in self.last_close and c0:
                gains.append(self.last_close[a] / c0 - 1.0)
        return gains and sum(gains) / len(gains) >= self.p["reentry_gain"]

    def _strongest(self):
        best, best_r = None, None
        for a in ASSETS:
            if a in self.first_close and a in self.last_close:
                r = self.last_close[a] / self.first_close[a]
                if best_r is None or r > best_r:
                    best, best_r = a, r
        return best


def main():
    bot = LedgerBot()
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            c = json.loads(line)
            decision = bot.on_candle(
                c["asset"], int(c["t"]), int(c["open"]), int(c["close"])
            )
        except Exception:
            decision = HOLD
        out.write(json.dumps(decision) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
