"""Day 3 (challenge 2026-12-19): negative INVENTORIES headlines before the open, around the turn of the month.

From the 26th to the 5th: long for the day if there is such a headline, short if there is none.
All other days: flat.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

LOTS, FROM_DAY, TO_DAY = 7, 26, 5


class Bot(Strategy):
    challenge, first_day = "2026-12-19", date(2026, 12, 21)
    rules = ("Headline: long", "No headline: short")

    def setup(self):
        self.signal = set()

    def on_headline(self, h):
        if h.matches("INVENTORIES", "negative", "pre_open"):
            self.signal.add(h.day)

    def lots(self, step):
        day, day_of_month = step // HOURS_PER_DAY, self.calendar.date_of(step).day
        # "no headline" only counts if that night's news really arrived
        if TO_DAY < day_of_month < FROM_DAY or day not in self.nights_seen:
            return 0, 0
        return (LOTS, 0) if day in self.signal else (0, -LOTS)
