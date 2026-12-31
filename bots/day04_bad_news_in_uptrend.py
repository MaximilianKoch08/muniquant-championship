"""Day 4 (challenge 2026-12-20): bad news during the day hurts only while the price is above its trend.

Negative ENERGY_COSTS, GEOPOLITICS or SUPPLY_DISRUPTION headline during trading hours, and the price is above
its 60-hour average and higher than 36 hours earlier: short for 3 hours, at most until the close.
A second headline restarts the 3 hours. Below the trend the same headlines do nothing.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

LOTS, HOLD, AVERAGE, BACK = 10, 3, 60, 36
CATEGORIES = ("ENERGY_COSTS", "GEOPOLITICS", "SUPPLY_DISRUPTION")


class Bot(Strategy):
    challenge, first_day = "2026-12-20", date(2026, 12, 21)
    rules = ("Bad energy news", "Bad geopolitics news", "Bad supply news")

    def setup(self):
        self.trigger = {}                    # step -> index of the category

    def on_headline(self, h):
        if h.window == "intraday" and h.sentiment == "negative" and h.category in CATEGORIES:
            self.trigger[h.step] = CATEGORIES.index(h.category)

    def above_trend(self, step):
        """Judged just before hour `step` starts."""
        price, w = self.close(step - 1), self.window(step - 1, AVERAGE)
        earlier = next((x for x in (self.close(step - 1 - BACK - i) for i in range(4)) if x), None)
        return bool(price and earlier and len(w) >= 45 and price > sum(w) / len(w) and price > earlier)

    def lots(self, step):
        out = [0] * len(CATEGORIES)
        for t in range(step, step - HOLD, -1):
            if t in self.trigger and t // HOURS_PER_DAY == step // HOURS_PER_DAY and self.above_trend(t):
                out[self.trigger[t]] = -LOTS
                break
        return tuple(out)
