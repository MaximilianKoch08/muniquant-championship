"""Day 14 (challenge 2026-12-30): one pair of headlines and three small calendar effects. Sharpe 4.50.

1. Positive TRADE_POLICY and positive INVENTORIES headline on the same day, both during trading hours and both
   known by 12:00: long 3 lots until the close. One of them alone means nothing.
2. Tuesday 08:00 after a falling Monday: long 2 lots for one hour.
3. Friday: long 1 lot.   4. Monday: short 1 lot.
"""
from datetime import date

from .base import HOURS_PER_DAY, Strategy

PAIR, TUESDAY_HOUR, FRIDAY, MONDAY = 3, 2, 1, 1
LATEST_HOUR = 4                              # 12:00


class Bot(Strategy):
    challenge, first_day = "2026-12-30", date(2026, 12, 30)
    rules = ("Trade policy + inventories", "Tuesday 08:00 after a falling Monday", "Friday", "Monday")

    def setup(self):
        self.first = {}                      # (day, category) -> first hour with such a headline

    def on_headline(self, h):
        if h.window == "intraday" and h.sentiment == "positive" and h.category in ("TRADE_POLICY", "INVENTORIES"):
            key = h.day, h.category
            self.first[key] = min(h.step, self.first.get(key, h.step))

    def lots(self, step):
        day, hour, weekday = step // HOURS_PER_DAY, step % HOURS_PER_DAY, self.weekday(step)
        trade, stock = self.first.get((day, "TRADE_POLICY")), self.first.get((day, "INVENTORIES"))
        pair = False
        if trade is not None and stock is not None:
            complete = max(trade, stock)
            pair = complete % HOURS_PER_DAY <= LATEST_HOUR and step >= complete
        monday, friday = self.close(step - 1), self.close(step - 1 - HOURS_PER_DAY)
        rebound = weekday == 1 and hour == 0 and bool(monday and friday and monday < friday)
        return (PAIR if pair else 0, TUESDAY_HOUR if rebound else 0,
                FRIDAY if weekday == 4 else 0, -MONDAY if weekday == 0 else 0)
