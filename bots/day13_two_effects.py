"""Day 13 (challenge 2026-12-29): two independent effects at once. Best result, Sharpe 6.33.

1. Tuesdays react to Monday evening's GEOPOLITICS news: no positive headline = long 3 lots all day,
   positive headline = short 1 lot.
2. A positive MACRO headline during trading hours lifts the price for exactly one hour: long 2 lots.
The two positions are added together.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

BIG, SMALL, MACRO, TUESDAY = 3, 1, 2, 1


class Bot(Strategy):
    challenge, first_day = "2026-12-29", date(2026, 12, 29)
    rules = ("Tuesday, no good geopolitics news", "Tuesday, good geopolitics news", "Good macro news, one hour")

    def setup(self):
        self.good, self.macro = set(), set()

    def on_headline(self, h):
        if h.matches("GEOPOLITICS", "positive", "after_close"):
            self.good.add(h.day)
        if h.matches("MACRO", "positive", "intraday"):
            self.macro.add(h.step)

    def lots(self, step):
        day, macro = step // HOURS_PER_DAY, MACRO if step in self.macro else 0
        if self.weekday(step) != TUESDAY or day not in self.nights_seen:
            return 0, 0, macro
        return (0, -SMALL, macro) if day in self.good else (BIG, 0, macro)
