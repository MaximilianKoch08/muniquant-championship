# Munich Quant Championship 2026/27: 14 trading bots

**79th of 333 teams, competing alone. All 14 live sessions were profitable, with an average Sharpe ratio of 2.47.**

The [Munich Quant Championship](https://muniquant.org/) is a trading competition for students. Its online qualifier ran from 17 to 30 December 2026. Every challenge was a new simulated market with several years of hourly prices and news headlines. Some patterns were hidden in that history, and most of them had stopped working at some point. After an hour of analysis, a bot had to trade 170 simulated days live, in about 17 minutes. The score was the Sharpe ratio, and the best 11 of 14 challenges counted.

![Sharpe ratio of every challenge, backtest and live](results/sharpe.png)

## Results

| Day | What the bot traded | Backtest Sharpe | Live Sharpe | Live return |
|---|---|---|---|---|
| [1](bots/day01_streak_reversal.py) | Reversal after three daily closes in one direction | 2.7 | 1.34 | +6.01 % |
| [2](bots/day02_macro_and_trade_policy.py) | Macro and trade policy news of the same night | 2.1 | 3.01 | +8.76 % |
| [3](bots/day03_month_end_inventories.py) | Inventory news around the turn of the month | 3.0 | 1.72 | +6.19 % |
| [4](bots/day04_bad_news_in_uptrend.py) | Bad news while the price is above its trend | 2.0 | 2.47 | +2.84 % |
| [5](bots/day05_delayed_trade_policy.py) | Trade policy news with a one-day delay | 2.4 | 1.49 | +7.37 % |
| [6](bots/day06_analyst_research_hours.py) | Analyst news published between 10:00 and 13:59 | 2.3 | 2.23 | +5.12 % |
| [7](bots/day07_energy_costs_early_month.py) | Energy cost news in the first ten days of a month | 2.1 | 1.88 | +5.43 % |
| [8](bots/day08_friday_physical_demand.py) | Demand news, traded on Fridays | 3.8 | 2.70 | +4.17 % |
| [9](bots/day09_hourly_reversal.py) | Reversal after three hourly closes in one direction | 2.9 | 0.69 | +1.46 % |
| [10](bots/day10_strong_production_news.py) | Production news, only if it is strong | 2.6 | 2.27 | +4.54 % |
| [11](bots/day11_tuesday_supply_news.py) | Supply news, traded on Tuesdays | 3.1 | 2.98 | +1.98 % |
| [12](bots/day12_volume_breakouts.py) | Breakouts on high trading volume | 2.3 | 0.97 | +2.67 % |
| [13](bots/day13_two_effects.py) | Two independent news effects at once | 4.5 | 6.33 | +5.30 % |
| [14](bots/day14_headline_pair.py) | A pair of headlines plus calendar effects | 3.2 | 4.50 | +2.18 % |

The numbers are also in [results.csv](results/results.csv). These are simulated markets, so none of this says anything about real ones.

## How the patterns were found

1. Test every headline type and price pattern against simple conditions: weekday, time of day, day of the month, trend and strength.
2. Look at the last two years separately and drop everything that has stopped working.
3. Compare what is left with shuffled data. With thousands of combinations, some look good by pure chance.
4. Replay the finished bot on the history before it trades live.

## What went wrong

- **Slow orders:** the first bots waited for every answer from the server. Some requests hung for about 5 seconds, which is 10 trading hours. The [engine](engine/engine.py) now repeats an unanswered order after 0.4 seconds with the same id, so it can never be executed twice. A few orders were still late, so this isn't fully solved.
- **Different data live (Day 12):** the volume in the live feed did not mean the same as in the history, so the volume filter was close to random.
- **Thin edge (Day 9):** the pattern was real, but trading costs ate most of it.
- **Stopped too early (Day 8):** the bot was interrupted after two thirds of the session. It now ignores a single Ctrl+C.

## Run it

```
pip install -r requirements.txt
python -m pytest
```

The tests use a made-up market. They check every bot against a second, independent version of its rule, with lost server answers and with a restart in the middle.

`python run.py` shows how to replay a bot on a challenge history. The histories, the live data and the organisers' client are not included, because they belong to the organisers.

## About the code

- **AI:** the organisers allowed AI tools, and I used Claude a lot. It wrote most of the analysis and the bot code. I ran the live sessions, sent every result back for analysis and added ideas of my own, such as the volume breakouts of Day 12.
- **Clean-up:** I tidied up the code after the qualifier. The rules and position sizes are the ones that traded live, but the 14 bots now share one engine. Days 1 to 7 originally ran on the older, slower one.
