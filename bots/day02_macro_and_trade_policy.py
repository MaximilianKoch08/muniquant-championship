"""Day 2 (challenge 2026-12-18): MACRO and TRADE_POLICY headlines of the same night.

Both point the same way: follow them for the whole day with full size.
Only one of them appears: follow it with half size (this part earned nothing live).
They contradict each other, or there is neither: flat.
"""
from collections import defaultdict
from datetime import date

from .base import HOURS_PER_DAY, Strategy, sign

FULL, HALF = 10, 5


class Bot(Strategy):
    challenge, first_day = "2026-12-18", date(2026, 12, 18)
    rules = ("Both agree", "Only one of them")

    def setup(self):
        self.net = defaultdict(int)          # (day, category) -> positive minus negative headlines

    def on_headline(self, h):
        if h.window != "intraday" and h.category in ("MACRO", "TRADE_POLICY"):
            self.net[h.day, h.category] += 1 if h.sentiment == "positive" else -1

    def lots(self, step):
        day = step // HOURS_PER_DAY
        macro, trade = sign(self.net.get((day, "MACRO"), 0)), sign(self.net.get((day, "TRADE_POLICY"), 0))
        return (macro * FULL, 0) if macro == trade else (0, (macro + trade) * HALF)
