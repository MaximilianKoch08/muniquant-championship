"""Day 10 (challenge 2026-12-26): only STRONG positive PRODUCTION headlines before the open push the price down.

Strength of 0.60 or more: short for the whole day. Weak headlines of the same kind show no fall, so: flat.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

LOTS, STRONG = 10, 0.60


class Bot(Strategy):
    challenge, first_day = "2026-12-26", date(2026, 12, 28)
    rules = ("Strong good production news: short",)

    def setup(self):
        self.signal = set()

    def on_headline(self, h):
        if h.matches("PRODUCTION", "positive", "pre_open") and h.strength >= STRONG:
            self.signal.add(h.day)

    def lots(self, step):
        return (-LOTS if step // HOURS_PER_DAY in self.signal else 0,)
