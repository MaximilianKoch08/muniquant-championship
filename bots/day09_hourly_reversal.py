"""Day 9 (challenge 2026-12-25): after three hourly closes in one direction the price tends to swing back.

Three or more closes in a row up and the price above its 18-hour average: short for 2 hours. Mirrored for down.
A new signal restarts the 2 hours. The edge is thin: costs of 5 bps per round trip ate most of it live.
"""
from datetime import date

from .base import Strategy, sign

LOTS, RUN, AVERAGE, HOLD = 5, 3, 18, 2


class Bot(Strategy):
    challenge, first_day = "2026-12-25", date(2026, 12, 25)
    rules = ("3 hours up: short", "3 hours down: long")

    def signal(self, step):
        """-1 = go short, +1 = go long, judged at the close of hour `step`."""
        w = self.window(step, RUN + 1)
        moves = {sign(b - a) for a, b in zip(w, w[1:])}
        average = self.window(step, AVERAGE)
        if len(w) <= RUN or len(moves) != 1 or len(average) < AVERAGE:
            return 0
        direction = moves.pop()
        return -direction if direction * (w[-1] - sum(average) / AVERAGE) > 0 else 0

    def lots(self, step):
        s = next((x for x in (self.signal(step - i) for i in range(1, HOLD + 1)) if x), 0)
        return (-LOTS, 0) if s < 0 else (0, LOTS) if s > 0 else (0, 0)
