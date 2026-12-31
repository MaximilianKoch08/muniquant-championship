"""Day 6 (challenge 2026-12-22): positive ANALYST_RESEARCH headlines published between 10:00 and 13:59.

Long for 4 hours: 10 lots if the price is in the lower half of its last 10 hourly closes, otherwise 6 lots.
Another such headline restarts the 4 hours. The same headlines at other hours do nothing.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

FULL, SMALL, HOLD, RANGE = 10, 6, 4, 10
ENTRY_HOURS = (3, 4, 5, 6)                   # tradable from the 11:00, 12:00, 13:00 or 14:00 bar


class Bot(Strategy):
    challenge, first_day = "2026-12-22", date(2026, 12, 22)
    rules = ("Good analyst news, price low", "Good analyst news, price high")

    def setup(self):
        self.trigger = set()

    def on_headline(self, h):
        if h.matches("ANALYST_RESEARCH", "positive", "intraday") and h.step % HOURS_PER_DAY in ENTRY_HOURS:
            self.trigger.add(h.step)

    def lots(self, step):
        for t in range(step, step - HOLD, -1):
            if t in self.trigger:
                return (FULL, 0) if self.in_lower_half(t - 1, RANGE) else (0, SMALL)
        return 0, 0
