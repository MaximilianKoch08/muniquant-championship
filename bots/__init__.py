"""load(11) returns the bot class of day 11."""
from importlib import import_module
from pathlib import Path


def load(day: int):
    name = next(p.stem for p in Path(__file__).parent.glob(f"day{day:02d}_*.py"))
    return import_module(f".{name}", __name__).Bot
