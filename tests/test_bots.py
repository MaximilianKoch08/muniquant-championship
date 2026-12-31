"""Every bot must hold exactly the position that an independent version of its rule asks for."""
import numpy as np
import pytest

import bots
from engine.replay import SESSION, replay
from tests.market import as_history, make_market
from tests.references import REFERENCE, Market

SEEDS = (7, 8, 9)
MARKETS = {seed: make_market(seed) for seed in SEEDS}


def run(day, seed, **options):
    prices, news = MARKETS[seed]
    return replay(bots.load(day), as_history(prices, news), prices.timestamp.tolist(), **options)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("day", range(1, 15))
def test_position_matches_independent_rule(day, seed):
    expected = REFERENCE[day](Market(*MARKETS[seed])).to_numpy(float)[-SESSION:]
    assert np.abs(expected).sum() > 0                                        # the rule really trades
    held = np.array(run(day, seed)["positions"][:-1], float)                 # held during hours 1, 2, ...
    assert np.flatnonzero(held != expected[1:]).tolist() == []


@pytest.mark.parametrize("day", range(1, 15))
def test_lost_answers_never_change_the_position(day):
    """A third of all requests get no answer, half of those after the order was executed."""
    clean, faulty = run(day, 7), run(day, 7, faults=1 / 3)
    assert faulty["positions"] == clean["positions"]
    assert faulty["orders"] == clean["orders"]


@pytest.mark.parametrize("day", range(1, 15))
def test_restart_in_the_middle(day):
    """A bot started at hour 1003 must continue exactly like one that ran from the beginning."""
    assert run(day, 8, start=1003)["positions"] == run(day, 8)["positions"][1003:]


@pytest.mark.parametrize("day", range(1, 15))
def test_position_limit(day):
    assert max(abs(x) for x in run(day, 9)["positions"]) <= 20
