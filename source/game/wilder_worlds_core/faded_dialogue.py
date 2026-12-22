from dataclasses import dataclass
import json
from pathlib import Path

from .faded_records import parse_ids
from .save_transaction import checked, io_path


def _pairs(rows):
    result = {}
    for key, value in rows:
        if key in result:
            raise ValueError("Duplicated archived record field")
        result[key] = value
    return result


def _invalid_number(value):
    raise ValueError("Invalid archived record number")


def _read(path):
    value = json.loads(
        io_path(path).read_text(encoding="utf-8-sig"),
        object_pairs_hook=_pairs,
        parse_constant=_invalid_number,
    )
    if not isinstance(value, dict):
        raise ValueError("Invalid archived record")
    return value


def archive_root(world):
    from scripts.game_structure import game
    from scripts.housekeeping.datadir import get_save_dir

    if game.clan is not world:
        raise ValueError("The archived record belongs to another world")
    name = world.name
    if not isinstance(name, str) or "/" in name or "\\" in name:
        raise ValueError("Invalid archived world identity")
    return checked(Path(get_save_dir()).absolute(), name)


def identity(world, identifier):

    try:
        if parse_ids(identifier) != [identifier]:
            return None
        data = _read(checked(archive_root(world), "faded_cats/" + identifier + ".json"))
        if (
            data.get("ID") != identifier
            or not isinstance(data.get("name_prefix"), str)
            or not isinstance(data.get("name_suffix"), str)
            or not data["name_prefix"].strip()
            or type(data.get("moons")) is not int
            or data["moons"] < 0
        ):
            return None
        return data
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return None


@dataclass(frozen=True)
class _History:
    murder: dict
    died_by: list


@dataclass(frozen=True)
class _Witness:
    ID: str
    history: _History


def evidence_registry(killer, world, registry):

    from scripts.cat.cats import Cat

    if registry is not Cat.all_cats or registry.get(str(killer.ID)) is not killer:
        return registry
    try:
        rows = killer.history.murder.get("is_murderer", [])
        if not isinstance(rows, list):
            return registry
        projected = registry
        for row in rows:
            identifier = row.get("victim") if isinstance(row, dict) else None
            if not isinstance(identifier, str) or identifier in projected:
                continue
            if identity(world, identifier) is None:
                continue
            try:
                data = _read(
                    checked(
                        archive_root(world), "history/" + identifier + "_history.json"
                    )
                )
                murder, deaths = data.get("murder"), data.get("died_by")
                if not isinstance(murder, dict) or not isinstance(deaths, list):
                    continue
                if projected is registry:
                    projected = dict(registry)
                projected[identifier] = _Witness(identifier, _History(murder, deaths))
            except (OSError, ValueError, TypeError, AttributeError, KeyError):
                continue
        return projected
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return registry


def follow(screen, identifier, game):

    from integration.core_features import dialogue_shunning_binding as binding

    record = getattr(getattr(screen, "dialogue_class", None), "_ww_shun_binding", None)
    if not isinstance(record, dict):
        return
    cat = record.get("cat")
    if (
        cat is None
        or str(cat.ID) != identifier
        or not binding.reference(screen, cat, game)
    ):
        return
    data = identity(game.clan, identifier)
    if data is None:
        return
    from .faded_dialogue_ui import MemoryWindow

    binding.close_faded(screen)
    screen._ww_faded_reference_window = MemoryWindow(
        screen, str(cat.name), data["moons"], identifier
    )


def install_screen(owner):

    from functools import wraps

    if owner.__dict__.get("_ww_faded_memory_modal", False):
        return
    native = owner.handle_event

    @wraps(native)
    def handle(self, event):
        window = getattr(self, "_ww_faded_reference_window", None)
        if window is not None and window.alive() and window.visible:
            return
        return native(self, event)

    owner.handle_event = handle
    owner._ww_faded_memory_modal = True
