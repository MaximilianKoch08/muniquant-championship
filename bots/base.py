"""What all 14 bots share: the trading calendar, the headline format and the price memory."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

HOURS_PER_DAY = 12          # hourly bars from 08:00 to 19:00, Monday to Friday
OPEN_HOUR = 8


class Calendar:
    """Counts trading hours. Step 0 is 08:00 on the first live day; the history has negative steps."""

    def __init__(self, first_day: date):
        self.first_day = first_day
        self.monday = first_day - timedelta(days=first_day.weekday())

    def step_of(self, bar: str) -> int:
        """'2026-12-21 08:00' -> number of trading hours since the start."""
        n = (date.fromisoformat(bar[:10]) - self.monday).days
        day = n // 7 * 5 + n % 7 - self.first_day.weekday()
        return day * HOURS_PER_DAY + int(bar[11:13]) - OPEN_HOUR

    def date_of(self, step: int) -> date:
        k = step // HOURS_PER_DAY + self.first_day.weekday()
        return self.monday + timedelta(days=k // 5 * 7 + k % 5)

    def bar_of(self, step: int) -> str:
        return f"{self.date_of(step)} {step % HOURS_PER_DAY + OPEN_HOUR:02d}:00"


@dataclass(frozen=True)
class Headline:
    category: str           # e.g. MACRO, INVENTORIES
    sentiment: str          # positive or negative
    window: str             # after_close, pre_open or intraday
    strength: float
    step: int               # first hour in which it can be traded

    @property
    def day(self) -> int:
        return self.step // HOURS_PER_DAY

    def matches(self, category: str, sentiment: str, window: str) -> bool:
        return (self.category, self.sentiment, self.window) == (category, sentiment, window)


@dataclass
class History:
    """The market history that the organisers hand out with each challenge (not part of this repository)."""
    closes: list[float]
    volumes: list[float]
    news: list[dict]

    @classmethod
    def from_folder(cls, folder: str | Path) -> "History":
        folder = Path(folder)
        with open(folder / "prices_hourly.csv", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        with open(folder / "news.csv", encoding="utf-8-sig") as f:
            news = list(csv.DictReader(f))
        return cls([float(r["close"]) for r in rows], [float(r.get("volume_lots") or 0) for r in rows], news)


class Strategy:
    """One day's rule.

    A subclass stores the headlines it needs in `on_headline` and returns the wanted position in `lots`.
    The position is always recomputed from prices and headlines and never remembered,
    so restarting the bot in the middle of a session is harmless.
    """
    challenge = ""
    first_day = date(2026, 12, 17)
    rules: tuple[str, ...] = ()          # one name per number returned by lots()

    def __init__(self, history: History | None = None):
        self.calendar = Calendar(self.first_day)
        self.past = history.closes if history else []
        self.past_volume = history.volumes if history else []
        self.closes: dict[int, float] = {}
        self.nights_seen: set[int] = set()       # trading days whose overnight headlines have arrived
        self.live_news: list[dict] = []
        self._seen: set[tuple] = set()
        self.setup()
        if history:
            self.add_news(history.news[-200:], live=False)

    # --- to be filled in by each day -------------------------------------------------------------
    def setup(self) -> None: ...

    def on_headline(self, h: Headline) -> None: ...

    def lots(self, step: int) -> tuple[int, ...]:
        """Wanted position during hour `step`, split by rule. Uses nothing later than the close of step - 1."""
        raise NotImplementedError

    # --- inputs ----------------------------------------------------------------------------------
    def add_price(self, step: int | None, mid: float | None, volume: float | None = None) -> None:
        if step is not None and mid:
            self.closes[int(step)] = float(mid)

    def add_news(self, items: list[dict] | None, live: bool = True) -> None:
        for n in items or []:
            key = (n.get("timestamp"), n.get("category"), n.get("sentiment"), str(n.get("strength")))
            bar = n.get("tradable_from_bar") or ""
            if key in self._seen or len(bar) < 16:
                continue
            self._seen.add(key)
            if live:
                self.live_news.append(n)
            h = Headline(n["category"], n["sentiment"], n["window"], float(n.get("strength") or 0), self.calendar.step_of(bar))
            if h.window != "intraday":
                self.nights_seen.add(h.day)
            self.on_headline(h)

    # --- helpers ---------------------------------------------------------------------------------
    def close(self, step: int) -> float | None:
        """Price at the end of hour `step`; negative steps come from the history."""
        if step >= 0:
            return self.closes.get(step)
        return self.past[step] if -step <= len(self.past) else None

    def window(self, end: int, hours: int) -> list[float]:
        """The known closes of the `hours` hours up to and including `end`."""
        return [x for x in (self.close(i) for i in range(end - hours + 1, end + 1)) if x is not None]

    def weekday(self, step: int) -> int:
        return self.calendar.date_of(step).weekday()         # 0 = Monday

    def in_lower_half(self, end: int, hours: int) -> bool:
        """Is the close of `end` in the lower half of the range of the last `hours` closes?"""
        w = self.window(end, hours)
        p = self.close(end) or self.close(end - 1)
        return bool(p and len(w) >= 0.75 * hours and p < (max(w) + min(w)) / 2)


def sign(x: float) -> int:
    return (x > 0) - (x < 0)
