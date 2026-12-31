"""A made-up market in the organisers' file format. Prices are a random walk, headlines are random: nothing here can be traded."""
from datetime import date, timedelta

import numpy as np
import pandas as pd

from bots.base import History

CATEGORIES = ["ANALYST_RESEARCH", "ENERGY_COSTS", "GEOPOLITICS", "INVENTORIES", "MACRO", "PHYSICAL_DEMAND",
              "PRODUCTION", "SUPPLY_DISRUPTION", "TRADE_POLICY"]


def make_market(seed=7, days=420, last_day=date(2026, 12, 16)):
    rng = np.random.default_rng(seed)
    dates = [d for d in (last_day - timedelta(days=i) for i in range(days * 2)) if d.weekday() < 5][:days][::-1]
    bars = [f"{d} {h:02d}:00" for d in dates for h in range(8, 20)]
    close = 2000 * np.exp(np.cumsum(rng.normal(0, 0.004, len(bars))))
    volume = rng.poisson(np.tile(np.linspace(12, 40, 12), days)).astype(float)
    prices = pd.DataFrame(dict(timestamp=bars, close=np.round(close, 2), volume_lots=volume))
    rows = []
    for i, d in enumerate(dates):
        for window, count in (("after_close", 2), ("pre_open", 2), ("intraday", 12)):
            for _ in range(rng.poisson(count)):
                if window == "after_close":
                    before = dates[i - 1] if i else d - timedelta(days=1)
                    stamp, bar = f"{before} {rng.integers(20, 24)}:{rng.integers(60):02d}", f"{d} 08:00"
                elif window == "pre_open":
                    stamp, bar = f"{d} {rng.integers(0, 8):02d}:{rng.integers(60):02d}", f"{d} 08:00"
                else:
                    h = rng.integers(8, 19)
                    stamp, bar = f"{d} {h:02d}:{rng.integers(60):02d}", f"{d} {h + 1:02d}:00"
                rows.append(dict(timestamp=stamp, window=window, category=rng.choice(CATEGORIES),
                                 sentiment=rng.choice(["positive", "negative"]), strength=round(rng.uniform(0.2, 1), 3), tradable_from_bar=bar))
    news = pd.DataFrame(rows)
    return prices, news


def as_history(prices, news):
    return History(prices.close.tolist(), prices.volume_lots.tolist(), news.to_dict("records"))
