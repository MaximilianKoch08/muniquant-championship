"""The 14 rules a second time, written with pandas on whole columns and without using any code of the bots."""
import numpy as np
import pandas as pd


class Market:
    def __init__(self, prices, news):
        self.p, self.n = prices, news
        self.c, self.v = prices.close, prices.volume_lots
        self.N = len(prices)
        self.day = prices.timestamp.str[:10]
        t = pd.to_datetime(prices.timestamp)
        self.weekday, self.dom, self.hour = t.dt.dayofweek, t.dt.day, t.dt.hour
        self.nights = set(news[news.window != "intraday"].tradable_from_bar.str[:10])

    def pick(self, category, sentiment, window):
        n = self.n
        return n[(n.category == category) & (n.sentiment == sentiment) & (n.window == window)]

    def days(self, *key):
        return self.day.isin(set(self.pick(*key).tradable_from_bar.str[:10]))

    def bars(self, *key):
        return self.p.timestamp.isin(set(self.pick(*key).tradable_from_bar))

    @property
    def known(self):
        return self.day.isin(self.nights)


def day1(m):
    daily = m.c.groupby(m.day).last()
    s = np.sign(daily.diff())
    streak = np.where((s == s.shift(1)) & (s == s.shift(2)), s, 0)
    return m.day.map(pd.Series(-10.0 * streak, index=daily.index).shift(1).fillna(0))


def day2(m):
    n = m.n[(m.n.window != "intraday") & m.n.category.isin(["MACRO", "TRADE_POLICY"])].copy()
    n["x"] = np.where(n.sentiment == "positive", 1, -1)
    net = np.sign(n.pivot_table(index=n.tradable_from_bar.str[:10], columns="category", values="x", aggfunc="sum").fillna(0))
    total = net.sum(axis=1)
    return m.day.map(total * np.where(net.MACRO == net.TRADE_POLICY, 5, 5)).fillna(0)      # 2 x 5 or 1 x 5


def day3(m):
    active = ((m.dom >= 26) | (m.dom <= 5)) & m.known
    return pd.Series(np.where(active, np.where(m.days("INVENTORIES", "negative", "pre_open"), 7, -7), 0))


def day4(m):
    before = m.c.shift(1)
    up = (before > before.rolling(60).mean()) & (before > m.c.shift(37))
    hit = (m.bars("ENERGY_COSTS", "negative", "intraday") | m.bars("GEOPOLITICS", "negative", "intraday")
           | m.bars("SUPPLY_DISRUPTION", "negative", "intraday")) & up
    out = hit.copy()
    for k in (1, 2):
        out |= hit.shift(k, fill_value=False) & (m.day == m.day.shift(k))
    return -10 * out.astype(int)


def day5(m):
    out = np.zeros(m.N)
    for bar in m.pick("TRADE_POLICY", "negative", "after_close").tradable_from_bar.unique():
        i = m.p.index[m.p.timestamp == bar][0] + 13
        w = m.c[max(0, i - 24):i]
        if len(w) == 24 and i < m.N and w.iloc[-1] < (w.max() + w.min()) / 2:
            out[i:i + 18] = -10
    return pd.Series(out)


def day6(m):
    out = np.zeros(m.N)
    hits = m.bars("ANALYST_RESEARCH", "positive", "intraday") & m.hour.between(11, 14)
    for i in np.flatnonzero(hits):
        w = m.c[max(0, i - 10):i]
        out[i:i + 4] = 10 if len(w) and w.iloc[-1] < (w.max() + w.min()) / 2 else 6
    return pd.Series(out)


def day7(m):
    bad, good = m.days("ENERGY_COSTS", "negative", "pre_open"), m.days("ENERGY_COSTS", "positive", "pre_open")
    x = np.select([bad & good, bad, good], [0, 10, -10], -5)
    return pd.Series(np.where((m.dom <= 10) & m.known, x, 0))


def day8(m):
    x = np.where(m.days("PHYSICAL_DEMAND", "negative", "after_close"), -3, 12)
    return pd.Series(np.where((m.weekday == 4) & m.known, x, 0))


def day9(m):
    s, gap = np.sign(m.c.diff()), m.c - m.c.rolling(18).mean()
    run = (s == s.shift(1)) & (s == s.shift(2)) & (s != 0) & (np.sign(gap) == s)
    signal = -s.where(run)
    return 5 * signal.shift(1).fillna(signal.shift(2)).fillna(0)


def day10(m):
    n = m.pick("PRODUCTION", "positive", "pre_open")
    return -10 * m.day.isin(set(n[n.strength >= 0.6].tradable_from_bar.str[:10])).astype(int)


def day11(m):
    x = np.where(m.days("SUPPLY_DISRUPTION", "positive", "pre_open"), 1, -4)
    return pd.Series(np.where((m.weekday == 1) & m.known, x, 0))


def day12(m):
    lagged = pd.concat([m.v.shift(12 * k) for k in range(1, 61)], axis=1)
    usual = lagged.mean(axis=1).where(lagged.notna().sum(axis=1) >= 20)

    def busy(h):
        return m.v.rolling(h).sum() / usual.rolling(h).sum()

    def breakout(k):
        w = m.c.shift(1).rolling(k - 1)
        return np.where(m.c > w.max(), 1, np.where(m.c < w.min(), -1, 0))

    out = np.zeros(m.N)
    for signal in (np.where(busy(1) > 1.5, -breakout(48), 0), np.where(busy(1) > 1.2, -breakout(52), 0)):
        i = 740                                                      # same starting point as the bot
        while i < m.N:
            if signal[i]:
                out[i + 1:i + 37] += 2 * signal[i]
                i += 36
            else:
                i += 1
    move = np.sign(m.c - m.c.shift(18)).fillna(0)
    for signal in (np.where(busy(6) > 1.3, -move, 0), np.where(busy(12) > 1.25, -breakout(24), 0)):
        s = pd.Series(signal, dtype=float).replace(0, np.nan)
        s[:740] = np.nan
        out += 2 * s.ffill(limit=47).shift(1).fillna(0).to_numpy()
    return pd.Series(out)


def day13(m):
    x = np.where(m.days("GEOPOLITICS", "positive", "after_close"), -1, 3)
    return pd.Series(np.where((m.weekday == 1) & m.known, x, 0) + 2 * m.bars("MACRO", "positive", "intraday"))


def day14(m):
    first = [m.p.timestamp.where(m.bars(c, "positive", "intraday")).groupby(m.day).transform("first") for c in ("TRADE_POLICY", "INVENTORIES")]
    both = pd.concat(first, axis=1).dropna().max(axis=1).reindex(m.p.index)
    pair = both.notna() & (both.str[11:13].fillna("99").astype(int) <= 12) & (m.p.timestamp >= both.fillna("9"))
    daily = m.c.groupby(m.day).last()
    fell = m.day.map((daily < daily.shift(1)).shift(1, fill_value=False))
    return 3 * pair + 2 * ((m.weekday == 1) & (m.hour == 8) & fell) + (m.weekday == 4) * 1 - (m.weekday == 0) * 1


REFERENCE = {i: globals()[f"day{i}"] for i in range(1, 15)}
