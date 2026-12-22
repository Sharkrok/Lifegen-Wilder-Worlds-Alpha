from dataclasses import dataclass
from .grief_history import KEY, review


@dataclass(frozen=True)
class Memory:
    tick: int
    name: str | None
    feeling: str
    returned: bool = False
    legacy: bool = False
    identifier: str | None = None

    @property
    def date(self):
        moon, week = divmod(self.tick, 4)
        return f"Moon {moon}, week {week + 1}"

    def lines(self):
        if self.legacy:
            return f"{self.date} - Earlier record\nA loss was recorded, but its details are incomplete.\nRecorded feeling: {self.feeling}."
        heading = "Grief returned" if self.returned else "Grief began"
        return f"{self.date} - {heading}\nLoss of {self.name or 'a cat whose name was not recorded'} (name at the time).\nRecorded feeling: {self.feeling}."

    def html(self, cats):
        from html import escape
        from wilder_worlds_core.name_mentions import bound, recorded_catalog

        participants = (
            []
            if self.legacy or not self.identifier or not self.name
            else [dict(id=self.identifier, name=self.name)]
        )
        names = recorded_catalog(
            participants, cats, involved=[self.identifier] if self.identifier else []
        )
        return bound(escape(self.lines()).replace("\n", "<br>"), names)


def entries(cat, viewer, current_tick, *, known_loss):
    root = cat.history.beginning
    if root is not None and not isinstance(root, dict):
        raise ValueError("Saved remembrance needs review")
    rows = (root or {}).get(KEY, [])
    review(rows, current_tick=current_tick)
    seen = set()
    result = []
    for row in sorted(rows, key=lambda r: (r["tick"], r.get("occurrence", 0))):
        feeling = {
            "minor": "a quiet ache of grief",
            "major": "heart-wrenching grief",
            "severe": "overwhelming grief",
        }[row["severity"]]
        if row.get("schema") != 1:
            if str(cat.ID) == str(viewer.ID):
                result.append(Memory(row["tick"], None, feeling, legacy=True))
            continue
        if not known_loss(cat, row) or not known_loss(viewer, row):
            continue
        result.append(
            Memory(
                row["tick"],
                row.get("name"),
                feeling,
                returned=row["episode"] in seen,
                identifier=row["cause"],
            )
        )
        seen.add(row["episode"])
    return tuple(reversed(result))
