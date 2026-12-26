from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from io import StringIO
import os
import pickle

from .record_copy import copy_records
from . import resource_reads

_CURRENT = ContextVar("ww_event_pool_reads", default=None)


class ChangedRead(ValueError):
    pass


class Query:
    def __init__(self, game):
        self.game = game
        self.clan = getattr(game, "clan", None)
        self.actor = getattr(self.clan, "your_cat", None)
        self.age = getattr(self.clan, "age", None)
        self.clock = copy_records(getattr(self.clan, "_ww_weekly_clock", None))
        self.entries = {}
        self.derived = {}

    def same_world(self, game):
        return (
            game is self.game
            and getattr(game, "clan", None) is self.clan
            and getattr(self.clan, "your_cat", None) is self.actor
        )

    def verify(self):
        if (
            not self.same_world(self.game)
            or self.age != getattr(self.clan, "age", None)
            or self.clock != getattr(self.clan, "_ww_weekly_clock", None)
        ):
            raise ChangedRead(
                "The world changed while preparing event choices. Reopen the activity."
            )
        for getter, source, snapshot in self.entries.values():
            current = getter()
            if current is not source or current != snapshot:
                raise ChangedRead(
                    "The weekly schedule changed while preparing event choices. Reopen the activity."
                )
        for getter, signature, value in self.derived.values():
            if pickle.dumps(getter(), protocol=5) != signature:
                raise ChangedRead(
                    "The territory changed while preparing event choices. Reopen the activity."
                )


@contextmanager
def scope(game):

    previous = _CURRENT.get()
    if previous is not None and previous.same_world(game):
        yield previous
        return
    query = Query(game)
    token = _CURRENT.set(query)
    try:
        yield query

        query.verify()
    finally:
        _CURRENT.reset(token)


def guarded(game, key, getter, validate):

    source = getter()
    query = _CURRENT.get()
    if query is None:
        return validate(source)
    if not query.same_world(game):
        raise ChangedRead(
            "The current character changed while preparing event choices."
        )
    if key in query.entries:
        if query.entries[key][1] is not source:
            raise ChangedRead(
                "The weekly schedule was replaced while preparing event choices."
            )
        return source
    value = validate(source)
    query.entries[key] = (getter, source, copy_records(source))
    return value


def derived(game, key, getter, compute):
    query = _CURRENT.get()
    if query is None:
        return compute()
    if not query.same_world(game):
        raise ChangedRead(
            "The current character changed while preparing event choices."
        )
    if key in query.derived:
        return pickle.loads(query.derived[key][2])
    signature = pickle.dumps(getter(), protocol=5)
    value = compute()
    query.derived[key] = (getter, signature, pickle.dumps(value, protocol=5))
    return value


_PATROL_LOG = ContextVar("ww_automatic_patrol_log", default=None)


def _write_patrol_log(log):
    if log.tell():
        print(log.getvalue(), end="", flush=True)
        log.seek(0)
        log.truncate()


def patrol_message(*args, file=None, flush=False, **kwargs):
    # The game flushes both output streams for every part of a print call.
    # Save the text while the deputy sends crews out, including partial lines.
    log = _PATROL_LOG.get()
    if log is None or file is not None:
        return print(*args, file=file, flush=flush, **kwargs)
    print(*args, file=log, **kwargs)
    if flush or log.tell() >= 4096:
        _write_patrol_log(log)


_WEEK_POOLS = ContextVar("ww_week_patrol_pools", default=None)
_PATROL_KIND = ContextVar("ww_pool_kind", default=None)
_TABLES = (
    "HUNTING", "BORDER", "TRAINING", "MEDCAT",
    "HUNTING_SZN", "BORDER_SZN", "TRAINING_SZN", "MEDCAT_SZN",
    "HUNTING_GEN", "BORDER_GEN", "TRAINING_GEN", "MEDCAT_GEN",
    "NEW_CAT", "NEW_CAT_HOSTILE", "NEW_CAT_WELCOMING",
    "OTHER_CLAN", "OTHER_CLAN_HOSTILE", "OTHER_CLAN_ALLIES", "DISASTER",
)


def patrol_batch():
    """Scratch space limited to one automatic patrol batch on this thread."""
    return _WEEK_POOLS.get()


@contextmanager
def weekly_patrols():
    log = StringIO()
    output = _PATROL_LOG.set(log)
    token = _WEEK_POOLS.set({})
    # Each patrol builds a large temporary rollback graph. Let reference counting
    # release it before the cyclic collector scans the surviving world again.
    import gc

    collect_later = gc.isenabled()
    if collect_later:
        gc.disable()
    try:
        yield
    finally:
        if collect_later:
            gc.enable()
        _WEEK_POOLS.reset(token)
        _PATROL_LOG.reset(output)
        _write_patrol_log(log)


def _weekly_resources(load):
    # Keep just the last season's tables. A crew can change the rows it gets,
    # so only the templates stay here. The patrol still rolls its own event.
    last = None

    @wraps(load)
    def update(patrol, biome_dir, leaf):
        nonlocal last
        pools = _WEEK_POOLS.get()
        if pools is None or getattr(patrol, "debug_patrol", None):
            return load(patrol, biome_dir, leaf)

        import i18n
        from scripts.game_structure import constants
        from scripts.game_structure.game.switches import Switch, switch_get_value

        from .patrol_dispatch import BINDING

        if (getattr(patrol, BINDING, None) is not None
                or switch_get_value(Switch.patrol_category) != "clangen"
                or constants.CONFIG["patrol_generation"]["debug_override_patrol_stat_requirements"]):
            return load(patrol, biome_dir, leaf)

        key = os.getcwd(), biome_dir, leaf, i18n.config.get("locale"), i18n.config.get("fallback")
        if key not in pools:
            previous = last
            if previous and previous[0] == key and all(
                resource_reads.file_stamp(path) == stamp for path, stamp in previous[1].items()
            ):
                tables = previous[2]
            else:
                last = None
                with resource_reads.patrol_sources() as files:
                    load(patrol, biome_dir, leaf)
                tables = {name: getattr(patrol, name) for name in _TABLES}
                if len(files) == len(_TABLES) and all(files.values()):
                    last = key, files, tables
            pools[key] = tables, {}
        kind = _PATROL_KIND.get()
        kind = {"med": "herb_gathering", "hunting": "hunting", "border": "border",
                "training": "training"}.get(kind)
        size = len(patrol.patrol_cats)
        tables, crews = pools[key]
        if (kind, size) not in crews:
            crews[kind, size] = {
                name: pickle.dumps([
                    row for row in rows
                    if row.get("min_cats", 1) <= size <= row.get("max_cats", 6)
                    and (kind is None or kind in (row.get("types") or ()))
                ], protocol=5)
                for name, rows in tables.items()
            }
        for name, rows in crews[kind, size].items():
            setattr(patrol, name, pickle.loads(rows))

    return update


def install_patrol(cls, game):
    resource_reads.install()
    if cls.__dict__.get("_ww_guarded_pool_reads", False):
        raise ValueError("Event-pool read batching is already installed.")
    native = cls.get_possible_patrols
    if hasattr(cls, "update_resources"):
        cls.update_resources = _weekly_resources(cls.update_resources)

    @wraps(native)
    def possible(patrol, *args, **kwargs):
        resource_reads.install()
        kind = args[3] if len(args) > 3 else kwargs.get("patrol_type")
        token = _PATROL_KIND.set(kind)
        try:
            with scope(game), resource_reads.scope():
                return native(patrol, *args, **kwargs)
        finally:
            _PATROL_KIND.reset(token)

    cls.get_possible_patrols = possible
    cls._ww_guarded_pool_reads = True


def install_short(namespace, game):
    resource_reads.install()
    native = namespace["filter_events"]
    if getattr(native, "_ww_guarded_pool_reads", False):
        raise ValueError("Short-event read batching is already installed.")

    @wraps(native)
    def filtering(*args, **kwargs):
        resource_reads.install()
        with scope(game), resource_reads.scope():
            return native(*args, **kwargs)

    filtering._ww_guarded_pool_reads = True
    namespace["filter_events"] = filtering
