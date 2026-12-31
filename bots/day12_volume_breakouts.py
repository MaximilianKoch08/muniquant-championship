"""Day 12 (challenge 2026-12-28): breakouts on high trading volume swing back.

Four versions of the same idea, 2 lots each, always AGAINST the move. "Usual" volume means the average of the
same hour on the 60 days before.
  1  new 48-hour high/low, volume of that hour above 1.5 x usual      opposite position for 36 hours
  2  new 52-hour high/low, volume of that hour above 1.2 x usual      opposite position for 36 hours
  3  18-hour move, volume of the last 6 hours above 1.3 x usual       until 48 hours after the last signal
  4  new 24-hour high/low, volume of the last 12 hours above 1.25 x   until 48 hours after the last signal

This was my own idea and the second-weakest live result (Sharpe 0.97). The volume in the live feed turned out to be
something different from the volume in the history files, so the filter was close to random. Lesson: check that a
live field means the same as in the history before a rule depends on it.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy, sign

LOTS, USUAL_DAYS, HOLD, MEMORY = 2, 60, 36, 48


class Bot(Strategy):
    challenge, first_day = "2026-12-28", date(2026, 12, 28)
    rules = ("48 h breakout", "52 h breakout", "18 h move", "24 h breakout")

    def setup(self):
        self.volume = {}
        self.scale = 1.0                     # live units per lot, estimated from the first hours
        self._usual, self._signals = {}, {}

    def add_price(self, step, mid, volume=None):
        super().add_price(step, mid)
        if step is not None and volume is not None and self.volume.get(int(step)) != float(volume):
            self.volume[int(step)] = float(volume)
            if len(self.volume) <= USUAL_DAYS:
                self.rescale()

    def rescale(self):
        """The live feed may count in another unit. This compares only the LEVEL, which was the mistake."""
        ratio = sorted(v / max(1.0, self.usual_in_history(s % HOURS_PER_DAY)) for s, v in self.volume.items())
        m = ratio[len(ratio) // 2]
        scale = 1.0 if len(ratio) < 3 or m <= 0 or 0.4 <= m <= 2.5 else m
        if abs(scale - self.scale) > 0.05:
            self.scale = scale
            self._usual.clear()
            self._signals.clear()

    def usual_in_history(self, hour):
        w = self.past_volume[hour - USUAL_DAYS * HOURS_PER_DAY::HOURS_PER_DAY] if self.past_volume else [1.0]
        return sum(w) / len(w)

    def lots_traded(self, step):
        if step < 0:
            return self.past_volume[step] if -step <= len(self.past_volume) else None
        return self.volume[step] / self.scale if step in self.volume else None

    def usual(self, step):
        if step not in self._usual:
            w = [v for v in (self.lots_traded(step - HOURS_PER_DAY * k) for k in range(1, USUAL_DAYS + 1)) if v is not None]
            if len(w) < 20:
                return None
            self._usual[step] = sum(w) / len(w)
        return self._usual[step]

    def activity(self, step, hours):
        """Volume of the last hours divided by their usual volume; 0 if unknown."""
        pairs = [(self.lots_traded(i), self.usual(i)) for i in range(step - hours + 1, step + 1)]
        pairs = [(v, u) for v, u in pairs if v is not None and u]
        if self.lots_traded(step) is None or len(pairs) < 0.7 * hours:
            return 0.0
        return sum(v for v, _ in pairs) / sum(u for _, u in pairs)

    def breakout(self, step, hours):
        """+1 if the close is above the hours - 1 closes before it, -1 if below all of them."""
        price, w = self.close(step), self.window(step - 1, hours - 1)
        return 0 if price is None or not w else 1 if price > max(w) else -1 if price < min(w) else 0

    def signals(self, step):
        if step in self._signals:
            return self._signals[step]
        price, earlier = self.close(step), self.close(step - 18)
        if price is None:
            return 0, 0, 0, 0
        hour, six, twelve = (self.activity(step, h) for h in (1, 6, 12))
        move = sign(price - earlier) if earlier is not None else 0
        out = (-self.breakout(step, 48) if hour > 1.5 else 0,
               -self.breakout(step, 52) if hour > 1.2 else 0,
               -move if six > 1.3 else 0,
               -self.breakout(step, 24) if twelve > 1.25 else 0)
        if step < 0 or step in self.volume:
            self._signals[step] = out
        return out

    def lots(self, step):
        start = min(0, 740 - len(self.past))         # 720 hours are needed for the usual volume
        history = [(i, self.signals(i)) for i in range(start, step)]
        out = []
        for version in (0, 1):                       # held to the end, only then the next signal counts
            free, side = start, 0
            for i, s in history:
                if s[version] and i >= free:
                    side, free = s[version], i + HOLD
            out.append(LOTS * side if side and step <= free else 0)
        for version in (2, 3):                       # the latest signal of the last 48 hours counts
            out.append(LOTS * next((s[version] for _, s in reversed(history[-MEMORY:]) if s[version]), 0))
        return tuple(out)
