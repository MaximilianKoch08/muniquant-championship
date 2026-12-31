"""Day 7 (challenge 2026-12-23): ENERGY_COSTS headlines before the open, only from the 1st to the 10th of a month.

Negative headline: long for the day. Positive headline: short. Both: flat.
No headline: short with half size (this part earned almost nothing live).
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

FULL, HALF, LAST_DAY = 10, 5, 10


class Bot(Strategy):
    challenge, first_day = "2026-12-23", date(2026, 12, 23)
    rules = ("Bad energy news: long", "Good energy news: short", "No energy news: short")

    def setup(self):
        self.negative, self.positive = set(), set()

    def on_headline(self, h):
        if h.category == "ENERGY_COSTS" and h.window == "pre_open":
            (self.negative if h.sentiment == "negative" else self.positive).add(h.day)

    def lots(self, step):
        day = step // HOURS_PER_DAY
        if self.calendar.date_of(step).day > LAST_DAY or day not in self.nights_seen:
            return 0, 0, 0
        bad, good = day in self.negative, day in self.positive
        if bad and good:
            return 0, 0, 0
        return (FULL, 0, 0) if bad else (0, -FULL, 0) if good else (0, 0, -HALF)
