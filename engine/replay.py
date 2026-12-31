"""Runs a bot on the last 170 trading days of a history, without a server. Fills at the last price plus 2.5 bps."""
from __future__ import annotations

import contextlib
import io
import random
from datetime import date
from types import SimpleNamespace

from bots.base import HOURS_PER_DAY, Calendar, History

from .engine import Engine
from .journal import COST, TONNES_PER_LOT, Journal

SESSION = 170 * HOURS_PER_DAY


class NoAnswer(Exception):
    status = 0


class PaperExchange:
    """Accepts market orders. With faults > 0 it loses that share of requests, half of them after executing."""

    def __init__(self, faults: float = 0.0, seed: int = 1):
        self.http, self.price = SimpleNamespace(timeout=1), 0.0
        self.position, self.executed = 0, {}
        self.faults, self.random = faults, random.Random(seed)

    def order(self, side, lots, request_id):
        if self.random.random() < self.faults / 2:
            raise NoAnswer
        if request_id not in self.executed:
            direction = 1 if side == "buy" else -1
            self.position += direction * lots
            self.executed[request_id] = dict(filled=lots, fills=[dict(price=self.price * (1 + direction * COST), qty=lots)])
        if self.random.random() < self.faults / 2:
            raise NoAnswer
        return self.executed[request_id]


def replay(bot_class, history: History, timestamps: list[str], faults: float = 0.0, start: int = 0, quiet: bool = True) -> dict:
    """`start` > 0 simulates a bot that is started in the middle of the session."""
    cut = len(history.closes) - SESSION
    first_day = date.fromisoformat(timestamps[cut][:10])
    Replayed = type("Replayed", (bot_class,), dict(first_day=first_day))
    calendar = Calendar(first_day)
    past_news, live_news = [], {}
    for n in history.news:
        step = calendar.step_of(n["tradable_from_bar"])
        past_news.append(n) if step < 0 else live_news.setdefault(step, []).append(n)
    bot = Replayed(History(history.closes[:cut], history.volumes[:cut], past_news))
    exchange = PaperExchange(faults)
    journal = Journal(bot.challenge, bot.rules)
    engine, positions = Engine(bot, journal, exchange), []
    with contextlib.redirect_stdout(io.StringIO()) if quiet else contextlib.nullcontext():
        for step in range(start):
            bot.add_price(step, history.closes[cut + step], history.volumes[cut + step])
        for step in range(start + 1):
            bot.add_news(live_news.get(step))
        for step in range(start, SESSION):
            exchange.price = history.closes[cut + step]
            engine.feed(dict(type="tick", step=step, mid=exchange.price, volume=history.volumes[cut + step], news=live_news.get(step + 1)))
            engine.act()
            positions.append(exchange.position)      # held during hour step + 1
        engine.finished = True
        engine.act()
        if journal.open:
            journal.fill("session end", 0, journal.last_price)
    return dict(journal.summary(), positions=positions, orders=len(exchange.executed), wanted=[sum(bot.lots(s)) for s in range(start + 1, SESSION)])
