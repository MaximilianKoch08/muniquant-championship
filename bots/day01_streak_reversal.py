"""Day 1 (challenge 2026-12-17): after three or more daily closes in one direction, the next day turns.

Position: the opposite direction for one trading day, otherwise flat. No headlines are used.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy, sign

LOTS, STREAK = 10, 3


class Bot(Strategy):
    challenge, first_day = "2026-12-17", date(2026, 12, 17)
    rules = ("Reversal after 3+ days",)

    def streak(self, day: int) -> int:
        """+k after k rising daily closes in a row, -k after k falling ones, judged before `day` opens."""
        n = 0
        while True:
            last = self.close((day - abs(n)) * HOURS_PER_DAY - 1)
            before = self.close((day - abs(n) - 1) * HOURS_PER_DAY - 1)
            if last is None or before is None or last == before or (n and sign(last - before) != sign(n)):
                return n
            n += sign(last - before)

    def lots(self, step):
        n = self.streak(step // HOURS_PER_DAY)
        return (-sign(n) * LOTS if abs(n) >= STREAK else 0,)
