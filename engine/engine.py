"""Turns the wanted position into orders, and keeps trading when the server is slow.

In the first week the bot waited for every answer. A few requests hung for about 5 seconds, which is 10 trading
hours, so good signals were filled late. This version never waits long: an unanswered order is repeated after
0.4 seconds with the SAME request id, so the server can never execute it twice.
"""
from __future__ import annotations

import threading
import time
import uuid

from .journal import COST, START_EQUITY, TONNES_PER_LOT, Journal

LAST_STEP = 170 * 12 - 1
MAX_LOTS_PER_ORDER = 5
TIMEOUTS = (0.4, 0.5, 0.8, 1.5, 2.5)         # seconds to wait for an answer before the same order is sent again


class Engine:
    """feed() takes in prices and headlines, act() trades. act() always works with the newest hour."""

    def __init__(self, bot, journal: Journal, order_client):
        self.bot, self.journal, self.client = bot, journal, order_client
        self.lock, self.wake = threading.RLock(), threading.Event()
        self.step, self.mid, self.last_tick_at = -1, None, time.monotonic()
        self.position, self.cash = 0, START_EQUITY
        self.finished_hours: list[tuple[int, float]] = []
        self.live = self.finished = self.reload = self.busy = False
        self.order_count = 0                 # goes up at the start and the end of every order
        self.blocked_step = None             # hour in which the server refused even a single lot
        self.doubt = None

    # --- market data -----------------------------------------------------------------------------
    def feed(self, message: dict) -> None:
        kind = message.get("type")
        with self.lock:
            if kind in ("snapshot", "tick"):
                self.bot.add_news(message.get("news"))
            if kind == "snapshot":
                state = message.get("state")
                print(f"session state: {state}", flush=True)
                self.live = state == "running"
                self.reload = self.live      # started late or reconnected: load what was missed
                self.finished = self.finished or state == "finished"
            elif kind == "finished":
                self.finished = True
            elif kind == "tick" and message.get("mid"):
                bar = (message.get("qualifier") or {}).get("bar")
                step = self.bot.calendar.step_of(bar) if bar else message.get("step")
                if step is not None:
                    self._new_price(int(step), float(message["mid"]), message.get("volume"))
        self.wake.set()

    def _new_price(self, step: int, mid: float, volume) -> None:
        self.bot.add_price(step, mid, volume)
        if step > self.step:
            self.live, self.step, self.mid, self.last_tick_at = True, step, mid, time.monotonic()
            self.finished_hours.append((step, mid))

    # --- trading ---------------------------------------------------------------------------------
    def act(self) -> None:
        """Book the finished hours, then bring the position to the target of the coming hour."""
        while True:
            with self.lock:
                self._book_hours()
                coming = self.step + 1
                if self.step < 0 or coming > LAST_STEP or self.finished or self.reload or self.blocked_step == coming:
                    return
                wanted = self.bot.lots(coming)
                change = sum(wanted) - self.position
                if change == 0:
                    return
                reason = next((name for name, x in zip(self.bot.rules, wanted) if x), "time over")
                side, lots = ("buy" if change > 0 else "sell"), min(MAX_LOTS_PER_ORDER, abs(change))
                self.busy, self.order_count = True, self.order_count + 1
            filled = self._send(side, lots)
            with self.lock:
                self.busy, self.order_count = False, self.order_count + 1
                if not filled:
                    print(f"{self.bot.calendar.bar_of(coming)}  order refused, trying again next hour", flush=True)
                    self.blocked_step = coming
                    return
                direction = 1 if side == "buy" else -1
                price = filled[1] or self.mid * (1 + direction * COST)
                self.position += direction * filled[0]
                self.cash -= direction * filled[0] * TONNES_PER_LOT * price
                late = max(0, self.step + 1 - coming)
                self.journal.fill(self.bot.calendar.bar_of(min(self.step + 1, LAST_STEP)), self.position, price, reason)
                print(f"{self.bot.calendar.bar_of(coming)}  now {self.position:+d} lots  ({reason})"
                      + (f"  {late} h late" if late else ""), flush=True)

    def _book_hours(self) -> None:
        hours, self.finished_hours = self.finished_hours, []
        for step, mid in hours:
            nothing = (0,) * len(self.bot.rules)
            following = self.bot.lots(step + 1) if step < LAST_STEP else nothing
            self.journal.hour(self.bot.calendar.bar_of(step), mid, self.cash + self.position * TONNES_PER_LOT * mid, following)

    def _send(self, side: str, lots: int) -> tuple[int, float | None] | None:
        """One market order. Returns (filled lots, average price) or None if the server refused it."""
        request_id, attempt = str(uuid.uuid4()), 0
        while True:
            try:
                self.client.http.timeout = TIMEOUTS[min(attempt, len(TIMEOUTS) - 1)]
                answer = self.client.order(side, lots, request_id=request_id)
                filled = int(answer.get("filled", lots))
                fills = [(float(f["price"]), float(f["qty"])) for f in answer.get("fills") or []]
                price = sum(p * q for p, q in fills) / sum(q for _, q in fills) if fills else None
                return (filled, price) if filled else None
            except Exception as error:
                attempt += 1
                status = getattr(error, "status", None)
                if status == 0:                              # no answer: send the same order again
                    continue
                if status == 429 or (status and status >= 500 and attempt < 40):
                    time.sleep(0.1)                          # too many requests, or a server error
                    continue
                return None

    # --- safety net ------------------------------------------------------------------------------
    def compare_with_server(self, account: dict, order_count_before: int) -> None:
        """Correct our own bookkeeping, but only if no order was on its way and the server says so twice."""
        with self.lock:
            if self.busy or self.order_count != order_count_before:
                return
            real = (account.get("bot") or account)["position"]
            if real != self.position and self.doubt != (real, self.order_count):
                self.doubt = (real, self.order_count)
                return
            self.doubt = None
            if real != self.position:
                print(f"position corrected from {self.position:+d} to {real:+d}", flush=True)
                self.position = real
                self.journal.fill(self.bot.calendar.bar_of(min(self.step + 1, LAST_STEP)), real, self.mid, "correction")
            if account.get("cash") is not None:
                self.cash = START_EQUITY + float(account["cash"])
