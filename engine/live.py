"""Connects a bot to the qualifier server. Needs the organisers' muniquant_client.py, which is not part of this repository."""
from __future__ import annotations

import threading
import time

from .engine import LAST_STEP, Engine
from .journal import START_EQUITY, Journal


def run(bot, url: str, key: str, folder=None) -> dict:
    from muniquant_client import Client

    # three connections, so that a slow answer on one of them never blocks the others
    feed, orders, side = Client(url, key), Client(url, key, retries=0), Client(url, key, timeout=2.0, retries=0)
    engine = Engine(bot, Journal(bot.challenge, bot.rules, folder), orders)
    account = feed.account()
    engine.position = (account.get("bot") or account)["position"]
    engine.cash = START_EQUITY + float(account.get("cash") or 0)

    def read_feed():
        try:
            for message in feed.stream():
                engine.feed(message)
                if engine.finished:
                    return
        except Exception as error:
            print("live feed ended:", error, flush=True)
            engine.finished = True
        finally:
            engine.wake.set()

    def helper():
        """Everything that may be slow: missed prices, missed headlines, comparing the position."""
        checked = refreshed = time.monotonic()
        while not engine.finished:
            time.sleep(0.05)
            now = time.monotonic()
            try:
                silent = engine.live and now - engine.last_tick_at > 1.3 and engine.step < LAST_STEP
                if engine.reload or silent:
                    ticks, news = side.ticks(-1)["ticks"], side.news()
                    with engine.lock:
                        bot.add_news(news)
                        for t in ticks:
                            if t.get("mid"):
                                engine._new_price(int(t["step"]), float(t["mid"]), t.get("volume"))
                        engine.reload = False
                    engine.wake.set()
                elif engine.live and now - checked > 8:
                    checked, before = now, engine.order_count
                    engine.compare_with_server(side.account(), before)
                    if engine.doubt:
                        engine.compare_with_server(side.account(), before)
                elif engine.live and now - refreshed > 45:
                    refreshed = now
                    news = side.news()
                    with engine.lock:
                        bot.add_news(news)
            except Exception:
                time.sleep(0.2)

    for job in (read_feed, helper):
        threading.Thread(target=job, daemon=True).start()
    try:
        interrupted_at = float("-inf")
        while True:
            try:
                engine.wake.wait(0.2)
                engine.wake.clear()
                finished = engine.finished
                engine.act()
                if finished:
                    break
            except KeyboardInterrupt:        # one accidental Ctrl+C ended Day 8 after two thirds of the session
                if time.monotonic() - interrupted_at < 5:
                    break
                interrupted_at = time.monotonic()
                print("Still trading. Press Ctrl+C again within 5 seconds to stop.", flush=True)
    finally:
        result = engine.journal.save(bot.live_news)
    return result
