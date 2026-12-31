"""Writes down every trade, every hour and the live result of each rule, so a session can be checked afterwards."""
from __future__ import annotations

import csv
import math
from datetime import datetime
from pathlib import Path

TONNES_PER_LOT = 25
START_EQUITY = 1_000_000.0
COST = 2.5e-4                   # 2.5 basis points per side
HOURS_PER_YEAR = 252 * 12


def sharpe(returns: list[float]) -> float:
    """Annualised Sharpe ratio of hourly returns, the score used in the championship."""
    if len(returns) < 2:
        return 0.0
    mean = sum(returns) / len(returns)
    sd = math.sqrt(sum((r - mean) ** 2 for r in returns) / (len(returns) - 1))
    return mean / sd * math.sqrt(HOURS_PER_YEAR) if sd else 0.0


class Journal:
    def __init__(self, challenge: str, rules: tuple[str, ...], folder: str | Path | None = None):
        self.challenge, self.rules = challenge, rules
        self.folder = Path(folder) if folder else Path.home() / "muniquant_results"
        self.hours: list[tuple] = []                 # bar, price, lots, equity
        self.trades: list[dict] = []
        self.position, self.open = 0, None
        self.rule_lots = [0] * len(rules)            # what each rule holds on paper
        self.rule_returns: list[list[float]] = [[] for _ in rules]
        self.last_price: float | None = None

    def hour(self, bar: str, price: float, equity: float, next_lots: tuple[int, ...]) -> None:
        """End of one trading hour: book it, then note what each rule wants for the next one."""
        self.hours.append((bar, price, self.position, equity))
        for i, held in enumerate(self.rule_lots):
            gain = held * TONNES_PER_LOT * (price - self.last_price) if self.last_price else 0.0
            cost = abs(next_lots[i] - held) * TONNES_PER_LOT * price * COST
            self.rule_returns[i].append((gain - cost) / START_EQUITY)
        self.rule_lots, self.last_price = list(next_lots), price

    def fill(self, bar: str, position: int, price: float, reason: str = "") -> None:
        """The position has just changed to `position` at `price`."""
        old, self.position = self.position, position
        if old and (position == 0 or position * old < 0):
            self._close(bar, price)
            old = 0
        if position and not old:
            self.open = dict(side=1 if position > 0 else -1, lots=abs(position), opened=bar, price=price, reason=reason, booked=0.0)
        elif abs(position) > abs(old):
            o = self.open
            o["price"] = (o["price"] * abs(old) + price * (abs(position) - abs(old))) / abs(position)
            o["lots"] = abs(position)
        elif position and abs(position) < abs(old):
            o = self.open
            o["booked"] += (abs(old) - abs(position)) * TONNES_PER_LOT * (price - o["price"]) * o["side"]
            o["lots"] = abs(position)

    def _close(self, bar: str, price: float) -> None:
        o = self.open
        pnl = o["booked"] + o["lots"] * TONNES_PER_LOT * (price - o["price"]) * o["side"]
        self.trades.append(dict(challenge=self.challenge, side="long" if o["side"] > 0 else "short", lots=o["lots"],
                                opened=o["opened"], closed=bar, entry=round(o["price"], 2), exit=round(price, 2),
                                pnl_usd=round(pnl, 2), rule=o["reason"]))
        self.open = None

    def summary(self) -> dict:
        equity = [START_EQUITY] + [h[3] for h in self.hours]
        returns = [b / a - 1 for a, b in zip(equity, equity[1:])]
        wins = sum(t["pnl_usd"] > 0 for t in self.trades)
        return dict(challenge=self.challenge, finished=f"{datetime.now():%Y-%m-%d %H:%M}", hours=len(self.hours),
                    sharpe=round(sharpe(returns), 2), return_percent=round((equity[-1] / START_EQUITY - 1) * 100, 2),
                    trades=len(self.trades), winners_percent=round(100 * wins / max(1, len(self.trades)), 1))

    def save(self, news: list[dict]) -> dict:
        if self.open and self.last_price:
            self.fill("session end", 0, self.last_price)
        result, tag = self.summary(), self.challenge.replace("-", "_")
        self._append("sessions.csv", [result])
        self._append("trades.csv", self.trades)
        self._append("rules.csv", [dict(challenge=self.challenge, rule=name, live_sharpe=round(sharpe(r), 2),
                                        live_return_percent=round(sum(r) * 100, 2)) for name, r in zip(self.rules, self.rule_returns)])
        self._append(f"bars_{tag}.csv", [dict(zip(("bar", "price", "lots", "equity"), h)) for h in self.hours])
        self._append(f"news_{tag}.csv", news)
        print(f"\nRESULT {self.challenge}: Sharpe {result['sharpe']}, return {result['return_percent']} %, "
              f"{result['trades']} trades, {result['winners_percent']} % winners\nSaved in {self.folder}", flush=True)
        return result

    def _append(self, name: str, rows: list[dict]) -> None:
        if not rows:
            return
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self.folder / name
        new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerows(rows)
