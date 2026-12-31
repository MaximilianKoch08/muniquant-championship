"""Start one of the 14 bots.

  python run.py replay 11 HISTORY_FOLDER                 test on the last 170 days of a history
  python run.py live   11 HISTORY_FOLDER SERVER BOT_KEY  trade a live session (needs muniquant_client.py)
"""
import csv
import sys
from pathlib import Path

import bots
from bots.base import History


def main(args: list[str]) -> None:
    if len(args) < 3 or args[0] not in ("replay", "live") or (args[0] == "live" and len(args) != 5):
        sys.exit(__doc__)
    bot_class, history = bots.load(int(args[1])), History.from_folder(args[2])
    if args[0] == "live":
        from engine.live import run
        run(bot_class(history), args[3], args[4])
        return
    from engine.replay import replay
    with open(Path(args[2]) / "prices_hourly.csv", encoding="utf-8-sig") as f:
        timestamps = [r["timestamp"] for r in csv.DictReader(f)]
    result = replay(bot_class, history, timestamps)
    print({k: v for k, v in result.items() if k not in ("positions", "wanted", "finished")})


if __name__ == "__main__":
    main(sys.argv[1:])
