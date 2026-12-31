"""Runs the real threads against a fake server with hanging requests and a feed that drops out."""
import random
import sys
import threading
import time
import types

import bots
from bots.base import Calendar, History
from engine.live import run
from tests.market import as_history, make_market

HOURS = 300


class NoAnswer(Exception):
    status = 0


class Server:
    def __init__(self, prices, news, first_day):
        self.price = prices.close.tolist()[-2040:]
        self.calendar, self.news_at = Calendar(first_day), {}
        cut = len(prices) - 2040
        index = {t: i - cut for i, t in enumerate(prices.timestamp)}
        for n in news.to_dict("records"):
            step = index[n["tradable_from_bar"]]
            if step >= 0:
                self.news_at.setdefault(step, []).append(dict(n, tradable_from_bar=self.calendar.bar_of(step)))
        self.step, self.position, self.cash, self.orders = -1, 0, 0.0, {}
        self.lock, self.random = threading.Lock(), random.Random(1)


def make_client(server):
    class Client:
        def __init__(self, url, key, **options):
            self.http = types.SimpleNamespace(timeout=1)

        def account(self):
            with server.lock:
                return dict(bot=dict(name="test", position=server.position), cash=server.cash)

        def news(self):
            return [n for s in range(server.step + 2) for n in server.news_at.get(s, [])]

        def ticks(self, since):
            return dict(ticks=[dict(step=s, mid=server.price[s]) for s in range(server.step + 1)])

        def order(self, side, lots, request_id):
            hangs = server.random.random()
            if hangs < 0.1:                                   # request lost
                time.sleep(0.004)
                raise NoAnswer
            with server.lock:
                if request_id not in server.orders:
                    direction, price = (1 if side == "buy" else -1), server.price[server.step]
                    server.position += direction * lots
                    server.cash -= direction * lots * 25 * price
                    server.orders[request_id] = dict(filled=lots, fills=[dict(price=price, qty=lots)])
            if hangs < 0.2:                                   # executed, but the answer is lost
                time.sleep(0.004)
                raise NoAnswer
            return server.orders[request_id]

        def stream(self):
            yield dict(type="snapshot", state="ready", news=server.news_at.get(0, []))
            for s in range(HOURS):
                time.sleep(0.01)
                server.step = s
                yield dict(type="tick", step=s, mid=server.price[s], news=server.news_at.get(s + 1, []),
                           qualifier=dict(bar=server.calendar.bar_of(s)))
            time.sleep(0.2)
            yield dict(type="finished")

    return Client


def test_live_runner_with_hanging_server(tmp_path, monkeypatch):
    prices, news = make_market(7)
    bot_class = bots.load(13)
    history = as_history(prices, news.iloc[:0])
    server = Server(prices, news, bot_class.first_day)
    monkeypatch.setitem(sys.modules, "muniquant_client", types.SimpleNamespace(Client=make_client(server)))
    bot = bot_class(History(history.closes[:-2040], history.volumes[:-2040], []))
    result = run(bot, "http://test", "key", tmp_path)
    assert result["hours"] == HOURS and result["trades"] > 5
    assert server.position == sum(bot.lots(HOURS))            # ends with exactly the wanted position
    assert {p.name for p in tmp_path.iterdir()} >= {"sessions.csv", "trades.csv", "rules.csv"}
