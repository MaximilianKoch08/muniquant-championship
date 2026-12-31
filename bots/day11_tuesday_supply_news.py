"""Day 11 (challenge 2026-12-27): Tuesdays react to positive SUPPLY_DISRUPTION news before the open.

No such headline: short 4 lots all Tuesday. Headline: long 1 lot, because that move is about four times smaller.
All other days: flat. From this day on, every change is at most 5 lots and therefore one single order.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

BIG, SMALL, TUESDAY = 4, 1, 1


class Bot(Strategy):
    challenge, first_day = "2026-12-27", date(2026, 12, 28)
    rules = ("Tuesday, no good supply news", "Tuesday, good supply news")

    def setup(self):
        self.good = set()

    def on_headline(self, h):
        if h.matches("SUPPLY_DISRUPTION", "positive", "pre_open"):
            self.good.add(h.day)

    def lots(self, step):
        day = step // HOURS_PER_DAY
        if self.weekday(step) != TUESDAY or day not in self.nights_seen:
            return 0, 0
        return (0, SMALL) if day in self.good else (-BIG, 0)
