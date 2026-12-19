from dataclasses import dataclass
import re
from .grief_history import KEY, review


@dataclass(frozen=True)
class MemorialIdea:
    prefix: str
    suffix: str
    reason: str
    episode: str
    remembered_name: str

    @property
    def name(self):
        return self.prefix + self.suffix


def ideas(cat, viewer, cats, current_tick, *, known_loss, endings, limit=6):
    if limit <= 0:
        return ()
    root = cat.history.beginning
    if root is not None and not isinstance(root, dict):
        raise ValueError("Saved remembrance needs review")
    rows = (root or {}).get(KEY, [])
    review(rows, current_tick=current_tick)
    sources = []
    seen = set()
    for row in sorted(rows, key=lambda value: value["tick"], reverse=True):
        if (
            row.get("schema") != 1
            or not known_loss(cat, row)
            or not known_loss(viewer, row)
        ):
            continue
        prefix = row.get("prefix")
        if (
            not isinstance(prefix, str)
            or not prefix.strip()
            or not re.fullmatch("[A-Za-z0-9 ]+", prefix)
            or prefix.casefold() in seen
        ):
            continue
        seen.add(prefix.casefold())
        sources.append((prefix, row))
    used = {str(other.name).casefold() for other in cats.values()}
    result = []
    for ending in endings:
        if not isinstance(ending, str) or not re.fullmatch("[A-Za-z0-9 ]*", ending):
            continue
        for prefix, row in sources:
            name = (prefix + ending).casefold()
            if name in used or prefix.casefold() == ending.casefold():
                continue
            used.add(name)
            result.append(
                MemorialIdea(
                    prefix,
                    ending,
                    "Honors " + row["name"] + ", whose loss is remembered.",
                    row["episode"],
                    row["name"],
                )
            )
            if len(result) >= limit:
                return tuple(result)
    return tuple(result)
