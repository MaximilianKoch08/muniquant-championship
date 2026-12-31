"""Day 8 (challenge 2026-12-24): Fridays react to Thursday evening's PHYSICAL_DEMAND news.

No negative headline: long 12 lots all Friday. Negative headline: short 3 lots, because that move is about
four times smaller. All other days: flat.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

BIG, SMALL, FRIDAY = 12, 3, 4


class Bot(Strategy):
    challenge, first_day = "2026-12-24", date(2026, 12, 24)
    rules = ("Friday, no bad demand news", "Friday, bad demand news")

    def setup(self):
        self.bad = set()

    def on_headline(self, h):
        if h.matches("PHYSICAL_DEMAND", "negative", "after_close"):
            self.bad.add(h.day)

    def lots(self, step):
        day = step // HOURS_PER_DAY
        if self.weekday(step) != FRIDAY or day not in self.nights_seen:
            return 0, 0
        return (0, -SMALL) if day in self.bad else (BIG, 0)
