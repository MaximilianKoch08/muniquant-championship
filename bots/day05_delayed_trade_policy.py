"""Day 5 (challenge 2026-12-21): a negative TRADE_POLICY headline in the evening works with a one-day delay.

13 trading hours after the next open the bot looks at the price once. If it is in the lower half of its
last 24 hourly closes: short for 18 hours. Otherwise nothing happens. On the first day there is no effect at all.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

LOTS, WAIT, HOLD, RANGE = 10, 13, 18, 24


class Bot(Strategy):
    challenge, first_day = "2026-12-21", date(2026, 12, 21)
    rules = ("Bad trade policy news, one day later",)

    def setup(self):
        self.trigger = set()                 # days; negative days come from the end of the history

    def on_headline(self, h):
        if h.matches("TRADE_POLICY", "negative", "after_close"):
            self.trigger.add(h.day)

    def lots(self, step):
        for day in range(step // HOURS_PER_DAY, step // HOURS_PER_DAY - 4, -1):
            start = day * HOURS_PER_DAY + WAIT
            if day in self.trigger and start <= step < start + HOLD and self.in_lower_half(start - 1, RANGE):
                return (-LOTS,)
        return (0,)
