from pathlib import Path
from types import SimpleNamespace
import json, random, re
from .save_transaction import checked
from .faded_records import parse_ids


def read(path):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ValueError("Duplicate historical cat fields")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("Invalid historical cat number")

    value = json.loads(
        path.read_bytes().decode("utf-8-sig"),
        object_pairs_hook=pairs,
        parse_constant=invalid,
    )
    if not isinstance(value, dict):
        raise ValueError("Historical cat record needs review")
    return value


class HistoricalCats:
    def __init__(self, folder):
        self.root = Path(folder).absolute()
        self.cache = {}
        self.header = None
        if self.root.resolve() != self.root:
            raise ValueError("Historical cat save must be a direct path")

    def get(self, identifier):
        if (
            not isinstance(identifier, str)
            or re.fullmatch(r"[0-9]{1,80}", identifier) is None
        ):
            return None
        if identifier in self.cache:
            return self.cache[identifier]
        if self.header is None:
            self.header = read(checked(self.root.parent, self.root.name + "clan.json"))
            if self.header.get("clanname") != self.root.name:
                raise ValueError("Historical cat save identity differs")
            self.ids = set(parse_ids(self.header.get("faded_cats", "")))
        if identifier not in self.ids:
            return None
        body = read(checked(self.root, "faded_cats/" + identifier + ".json"))
        history = read(checked(self.root, "history/" + identifier + "_history.json"))
        if body.get("ID") != identifier:
            raise ValueError("Historical cat identity differs")
        beginning = history.get("beginning")
        deaths = history.get("died_by")
        if beginning is not None and not isinstance(beginning, dict):
            raise ValueError("Historical cat beginning needs review")
        if not isinstance(deaths, list):
            raise ValueError("Historical cat deaths need review")
        value = SimpleNamespace(
            ID=identifier,
            dead=True,
            faded=True,
            revives=body.get("revives"),
            history=SimpleNamespace(beginning=beginning, died_by=deaths),
        )
        from .death_episodes import saved

        epoch = saved(value)
        moon = self.header.get("clanage")

        if epoch is None or epoch["serial"] < 1:
            return None
        from integration.quarter_moon.clock import Calendar

        if type(moon) is not int or moon < 0:
            raise ValueError("Historical world date needs review")
        current_tick = Calendar.load(
            moon, self.header.get("ww_quarter_moon_clock")
        ).tick
        if epoch.get("tick", 0) > current_tick:
            raise ValueError("Historical death identity is ahead of the saved world")
        self.cache[identifier] = value
        return value


def safe_fetch(owner, identifier):

    target = (
        type(owner)
        if not isinstance(owner, type) and hasattr(type(owner), "disable_random")
        else owner
    )
    state = random.getstate()
    existed = hasattr(target, "disable_random")
    flag = getattr(target, "disable_random", None)
    try:
        return owner.fetch_cat(identifier)
    finally:
        random.setstate(state)
        if existed:
            target.disable_random = flag
        elif hasattr(target, "disable_random"):
            delattr(target, "disable_random")
