from collections import defaultdict
from copy import deepcopy
from functools import lru_cache, wraps
import json
from math import isfinite
from contextlib import contextmanager
from contextvars import ContextVar
from weakref import ref

CLAN_GROUPS = ("player_clan", "other_clan")
PREFIX = "ww_residence_v1:"
JOURNEY_PREFIX = "ww_journey_v1:"
_SCOPE = ContextVar("ww_patrol_resource_origin", default=None)
_LOADING = ContextVar("ww_residence_resource_loading", default=False)
_FEEDING = ContextVar("ww_feeding_roster", default=None)


def feeding_cats(owner):
    # One feeding call may serve just one Clan. Reuse that call's roster instead
    # of counting every cat in the world for each individual meal.
    roster = _FEEDING.get()
    return owner.all_cats.values() if roster is None else roster


@contextmanager
def feeding_roster(cats):
    # Reset the previous roster even after a failed meal. Otherwise the next
    # Clan could calculate its food demand using this Clan's population.
    token = _FEEDING.set(tuple(cats))
    try:
        yield
    finally:
        _FEEDING.reset(token)


def journey_key(clan, arc):
    if any(not isinstance(value, str) or not value for value in (clan, arc)):
        raise ValueError("Journey resource identity needs review.")
    return JOURNEY_PREFIX + json.dumps([clan, arc], separators=(",", ":"))


def owned(identifier):
    return isinstance(identifier, str) and identifier.startswith(
        (PREFIX, JOURNEY_PREFIX)
    )


def clan_store_key(group):
    if not isinstance(group, str) or not group:
        raise ValueError("Clan resource identity needs review.")
    return (
        "player_clan"
        if group == "1"
        else PREFIX + json.dumps([group, None], separators=(",", ":"))
    )


@contextmanager
def patrol_scope(context):
    residence = (
        context.get("residence")
        if context.get("category") in ("clangen", "lifegen", "date", "journey")
        else None
    )
    residence = residence or dict(kind="home", group="1", group_type="player_clan")
    kind, group = residence["kind"], residence["group"]
    if kind == "home" and group == "1":
        identifier, outside = "player_clan", None
    elif kind == "journey":
        identifier = journey_key(residence.get("clan"), residence.get("arc"))
        members = context.get("members")
        if (
            not isinstance(members, (list, tuple))
            or not members
            or len({id(cat.status) for cat in members}) != len(members)
        ):
            raise ValueError("Journey resource population needs review.")
        outside = None
    elif kind in ("foreign", "outside"):
        if (
            group is not None
            and (not isinstance(group, str) or not group)
            or kind == "foreign"
            and (group is None or residence["group_type"] != "other_clan")
            or kind == "outside"
            and residence["group_type"]
            not in ("rogue_group", "loner_group", "household", "")
        ):
            raise ValueError("The patrol resource origin needs review.")
        player = residence.get("player") if group is None else None
        if group is None and (not isinstance(player, str) or not player):
            raise ValueError("The unaffiliated resource owner needs review.")
        identifier = PREFIX + json.dumps([group, player], separators=(",", ":"))
        outside = residence["group_type"] if kind == "outside" else None
    else:
        raise ValueError("This realm needs its own resource consequence adapter.")
    token = _SCOPE.set(
        (
            identifier,
            outside,
            context.get("player_ref"),
            context.get("members") if kind == "journey" else None,
        )
    )
    try:
        yield
    finally:
        _SCOPE.reset(token)


def refresh_food(game):
    pile = getattr(getattr(game, "clan", None), "freshkill_pile", None)
    if pile is not None:
        pile.update_total_amount()
        pile.amount_food_needed()


@contextmanager
def resource_scope(game, context):
    try:
        with patrol_scope(context):
            refresh_food(game)
            yield
    finally:
        refresh_food(game)


@contextmanager
def medical_scope(game, patient):

    kind, group = str(patient.status.group), patient.status.group_ID
    if getattr(game, "_ww_clan_herbs_only", False) and kind not in CLAN_GROUPS:
        yield
        return
    if kind == "player_clan":
        context = dict(category="clangen")
    else:
        context = dict(
            category="lifegen",
            player_ref=patient,
            residence=dict(
                kind="foreign" if kind == "other_clan" else "outside",
                group=group,
                group_type=kind,
                player=patient.ID,
            ),
        )
    route = getattr(game, "_ww_journey_resource_context", None)
    if route is not None:
        context = route(patient) or context
    current = key(game)
    events = game.herb_events_list
    supply = game.clan.herb_supply
    log = getattr(supply, "log", None)
    try:
        with resource_scope(game, context):
            if key(game) != current:
                game.herb_events_list = []
                if log is not None:
                    supply.log = []
            yield
    finally:
        game.herb_events_list = events
        if log is not None:
            supply.log = log


def key(game):
    if _SCOPE.get() is not None:
        return _SCOPE.get()[0]
    player = getattr(getattr(game, "clan", None), "your_cat", None)
    if player is None or player.dead or getattr(player, "faded", False):
        return "player_clan"
    route = getattr(game, "_ww_journey_resource_context", None)
    context = route(player) if route is not None and not _LOADING.get() else None
    if context is not None:
        residence = context["residence"]
        return journey_key(residence["clan"], residence["arc"])
    if player.status.alive_in_player_clan:
        return "player_clan"
    if (
        getattr(game, "_ww_clan_herbs_only", False)
        and str(player.status.group) not in CLAN_GROUPS
    ):
        return "mc_outside_group"
    group = player.status.group_ID
    return PREFIX + json.dumps(
        [group, player.ID if group is None else None], separators=(",", ":")
    )


class HerbLogEntry(str):
    def __new__(cls, text, clan, residence):
        entry = super().__new__(cls, text)
        entry.clan = clan
        entry.residence = residence
        return entry

    def __getnewargs__(self):
        return str(self), self.clan, self.residence


class HerbLog(list):
    def __init__(self, game, previous=()):
        super().__init__(previous)
        self.context = lambda: (getattr(game, "clan", None), key(game))

    def __copy__(self):
        result = list.__new__(type(self))
        result.context = self.context
        list.extend(result, self)
        return result

    def __deepcopy__(self, memo):
        result = self.__copy__()
        memo[id(self)] = result
        result[:] = deepcopy(list(self), memo)
        return result

    def append(self, text):
        if isinstance(text, str) and not isinstance(text, HerbLogEntry):
            clan, residence = self.context()
            if clan is not None:
                text = HerbLogEntry(text, ref(clan), residence)
        super().append(text)

    def extend(self, entries):
        for text in tuple(self) if entries is self else entries:
            self.append(text)

    def replace_notice(self, index, text):
        entry = self[index]
        self[index] = (
            HerbLogEntry(text, entry.clan, entry.residence)
            if isinstance(entry, HerbLogEntry)
            else text
        )


def visible_herb_log(game):
    residence = key(game)
    return [
        entry
        for entry in game.herb_events_list
        if isinstance(entry, HerbLogEntry)
        and entry.clan() is game.clan
        and entry.residence == residence
    ]


@lru_cache(maxsize=128)
def resource_pair(identifier):
    # The key is immutable. Stock and grant records still need checking
    # on every read, even when the same Clan just ate from this pile.
    prefix = JOURNEY_PREFIX if identifier.startswith(JOURNEY_PREFIX) else PREFIX
    if not identifier.startswith(prefix):
        raise ValueError("Future residence resource schema needs review.")
    try:
        scope = json.loads(identifier[len(prefix) :])
    except (ValueError, TypeError):
        raise ValueError("Residence resource identity needs review.") from None
    if prefix == JOURNEY_PREFIX:
        if (
            not isinstance(scope, list)
            or len(scope) != 2
            or any(not isinstance(v, str) or not v for v in scope)
            or identifier != journey_key(*scope)
        ):
            raise ValueError("Journey resource identity needs review.")
    elif (
        not isinstance(scope, list)
        or len(scope) != 2
        or scope[0] is not None
        and (not isinstance(scope[0], str) or not scope[0] or scope[1] is not None)
        or scope[0] is None
        and (not isinstance(scope[1], str) or not scope[1])
        or identifier != PREFIX + json.dumps(scope, separators=(",", ":"))
    ):
        raise ValueError("Residence resource identity needs review.")
    return tuple(scope)


def _checked_stores(rows, herbs):
    for identifier, value in rows.items():
        if not isinstance(identifier, str) or not identifier.startswith(
            ("ww_residence_", "ww_journey_")
        ):
            continue
        resource_pair(identifier)
        if not isinstance(value, dict):
            raise ValueError("Residence resource stock needs review.")
        if herbs:
            if set(value) != {"storage", "collected"} or any(
                not isinstance(value[field], dict) for field in value
            ):
                raise ValueError("Residence herb stock needs review.")
            for name, ages in value["storage"].items():
                if (
                    not isinstance(name, str)
                    or not name
                    or not isinstance(ages, list)
                    or any(type(amount) is not int or amount < 0 for amount in ages)
                ):
                    raise ValueError("Residence stored herbs need review.")
            for name, amount in value["collected"].items():
                if (
                    not isinstance(name, str)
                    or not name
                    or type(amount) is not int
                    or amount < 0
                ):
                    raise ValueError("Residence collected herbs need review.")
        elif set(value) != {
            "expires_in_1",
            "expires_in_2",
            "expires_in_3",
            "expires_in_4",
        } or any(
            type(amount) not in (int, float) or not isfinite(amount) or amount < 0
            for amount in value.values()
        ):
            raise ValueError("Residence prey stock needs review.")
        yield identifier, value


def check_prey(rows):
    for _ in _checked_stores(rows, False):
        pass


def reviewed(rows, *, herbs=False):
    # Prey buckets contain only numbers. Herb stores also have lists of ages.
    return {
        identifier: deepcopy(value) if herbs else dict(value)
        for identifier, value in _checked_stores(rows, herbs)
    }


def install_herbs(herbs, game):
    if herbs.__dict__.get("_ww_residence_herbs", False):
        return
    game.herb_events_list = HerbLog(game, getattr(game, "herb_events_list", ()))
    original_herbs = herbs.__init__
    original_outside_herbs = herbs._mc_outside_group

    def outside_herbs():
        return _SCOPE.get()[1] if _SCOPE.get() is not None else original_outside_herbs()

    @wraps(original_herbs)
    def herb_init(self, herb_supply=None):
        extra = reviewed(herb_supply or {}, herbs=True)
        token = _LOADING.set(True)
        try:
            original_herbs(self, herb_supply)
        finally:
            _LOADING.reset(token)
        for identifier, stock in extra.items():
            self._storage_groups[identifier] = defaultdict(list, stock["storage"])
            self._collected_groups[identifier] = defaultdict(int, stock["collected"])

    def herb_key(self):
        identifier = key(game)
        self._storage_groups.setdefault(identifier, defaultdict(list))
        self._collected_groups.setdefault(identifier, defaultdict(int))
        return identifier

    original_combined = herbs.combined_supply_dict.fget

    def combined(self):
        result = original_combined(self)
        for identifier in self._storage_groups.keys() | self._collected_groups.keys():
            if owned(identifier):
                result[identifier] = dict(
                    storage=deepcopy(dict(self._storage_groups.get(identifier, {}))),
                    collected=deepcopy(
                        dict(self._collected_groups.get(identifier, {}))
                    ),
                )
        reviewed(result, herbs=True)
        return result

    herbs.__init__ = herb_init
    herbs._mc_outside_group = staticmethod(outside_herbs)
    herbs.active_key = property(herb_key)
    herbs.combined_supply_dict = property(combined)
    herbs._ww_residence_herbs = True


def install_clan_herbs(herbs, game):
    game._ww_clan_herbs_only = True
    install_herbs(herbs, game)
    game._ww_medical_resource_scope = lambda patient: medical_scope(game, patient)


def install_clan_food(herbs, prey, status, game, *, saved_flag):

    if prey.__dict__.get("_ww_clan_prey", False) or herbs.__dict__.get(
        "_ww_residence_resources", False
    ):
        return False
    from .residence_food import ensure, validate
    from .hearing_jurisdiction import current_group, registered

    original_init = prey.__init__
    original_key, original_pile = prey.active_pile_key.fget, prey.active_pile.fget
    original_outside, original_membership = (
        prey._is_mc_outside,
        status.alive_in_your_cat_group.fget,
    )

    def clan_key():
        if _LOADING.get():
            return None
        world = getattr(game, "clan", None)
        if world is None:
            return None
        scope = _SCOPE.get()
        if scope is not None:
            identifier = scope[0]
            if identifier == "player_clan":
                return identifier
            if identifier.startswith(PREFIX):
                group, player = resource_pair(identifier)
                if (
                    player is None
                    and isinstance(group, str)
                    and registered(world, group)
                ):
                    return identifier
            return None
        group = current_group(getattr(world, "your_cat", None), world)
        return clan_store_key(group) if group is not None else None

    @wraps(original_init)
    def initialize(self, pile=None):
        validate(pile or {})
        token = _LOADING.set(True)
        try:
            original_init(self, pile)
        finally:
            _LOADING.reset(token)

    def active(self):
        identifier = clan_key()
        if identifier is None:
            return original_pile(self)
        ensure(self, identifier, game, saved_flag)
        return self.pile[identifier]

    def same_group(value):
        identifier = clan_key()
        if identifier is None:
            return original_membership(value)
        group = (
            "1"
            if identifier == "player_clan"
            else resource_pair(identifier)[0]
        )
        return value.group.is_any_clan_group() and str(value.group_ID) == group

    prey.__init__ = initialize
    prey.active_pile_key = property(lambda self: clan_key() or original_key(self))
    prey.active_pile = property(active)
    prey.total_amount = property(
        lambda self: sum(self.active_pile.values()),
        lambda self, amount: setattr(self, "_ww_native_total_amount", amount),
    )
    prey._is_mc_outside = staticmethod(
        lambda: False if clan_key() is not None else original_outside()
    )
    status.alive_in_your_cat_group = property(same_group)
    prey._ww_clan_prey = True
    return True
