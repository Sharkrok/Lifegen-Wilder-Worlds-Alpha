from copy import deepcopy
from functools import wraps
from html import escape
import random

from . import twoleg_food as effects
from .hearing_jurisdiction import current_group
from .sneaking import history, present

EVENTS = frozenset(
    (
        "gen_misc_any_welcoming_strangermeeting1",
        "gen_misc_any_nothostile_strangermeeting1",
    )
)
VISITS = "ww_shelter_visits"
PROCESSED = "ww_shelter_events"
BONDS = "brook_outside_bonds"


def visits(cat):
    beginning = history(cat)
    if beginning is None:
        return None
    value = beginning.get(VISITS, dict(schema=1, visits={}))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("visits"), dict)
    ):
        return None
    for key, row in value["visits"].items():
        if (
            not isinstance(row, dict)
            or row.get("id") != key
            or row.get("guest") != cat.ID
            or row.get("source") not in EVENTS
            or not isinstance(row.get("group"), str)
            or type(row.get("started_tick")) is not int
            or type(row.get("until_tick")) is not int
            or row["started_tick"] < 0
            or row["until_tick"] != row["started_tick"] + 1
            or row.get("host") is not None
            and not isinstance(row["host"], str)
        ):
            return None
    return value


def active_visit(cat, game):
    value = visits(cat)
    if value is None or cat.dead or cat.faded or not cat.status.is_outsider:
        return None
    now = effects.tick(game)
    return next(
        (
            row
            for row in value["visits"].values()
            if row["started_tick"] <= now < row["until_tick"]
        ),
        None,
    )


def bond(first, second, game):
    maps = [(history(cat) or {}).get(BONDS, {}) for cat in (first, second)]
    if any(not isinstance(value, dict) for value in maps):
        return None, False
    rows = [value.get(other.ID) for value, other in zip(maps, (second, first))]
    if rows == [None, None]:
        return None, True
    row = rows[0]
    if (
        not isinstance(row, dict)
        or row != rows[1]
        or not isinstance(row.get("cats"), list)
        or len(row["cats"]) != 2
        or set(row["cats"]) != {first.ID, second.ID}
        or row.get("stage") not in ("friends", "secret_romance")
        or type(row.get("since")) is not int
        or type(row.get("last_meeting")) is not int
        or not 0 <= row["since"] <= row["last_meeting"] <= game.clan.age
        or type(row.get("revealed")) is not bool
        or row.get("origin") != "sheltered_in_clan"
        or "schema" in row
        or "version" in row
    ):
        return None, False
    return row, True


def hosts(guest, group, owner, game):
    return [
        cat
        for cat in owner.all_cats.values()
        if cat is not guest
        and cat.moons >= 6
        and present(cat, owner, game)
        and current_group(cat, game.clan) == group
        and abs(cat.moons - guest.moons) <= max(12, guest.moons * 0.5)
        and bond(guest, cat, game)[1]
    ]


def reputation(event, actor, game, residence):
    if (
        event.event_id in EVENTS
        and (group := current_group(actor, game.clan)) is not None
    ):
        from .resident_den_outsiders import reputation as local_reputation

        return local_reputation(game.clan, group)
    return residence.reputation() if residence is not None else None


def romantic(first, second):
    from scripts.clan_package.settings import get_clan_setting

    together = second.ID in first.mate and first.ID in second.mate
    return (
        min(first.moons, second.moons) >= 6
        and (
            together or not first.mate and not second.mate or get_clan_setting("affair")
        )
        and first.is_dateable(second, age_restriction=False, _ww_local_outsider=True)
        and second.is_dateable(first, age_restriction=False, _ww_local_outsider=True)
    )


def _store(first, second, row):
    for cat, other in ((first, second), (second, first)):
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning.setdefault(BONDS, {})[other.ID] = deepcopy(row)


def grow(guest, host, visit, owner, game):
    prior, compatible = bond(guest, host, game)
    if not compatible:
        return None
    eligible = romantic(guest, host)
    affection = eligible and random.random() < (
        0.12
        if guest.gender == host.gender
        and (prior or {}).get("stage") != "secret_romance"
        else 0.35
    )
    guest_name, host_name = escape(str(guest.name)), escape(str(host.name))
    public = f"{guest_name} and {host_name} spend quiet time together during {guest_name}'s shelter in camp and grow closer."
    changes = {}
    for first, second in ((guest, host), (host, guest)):
        values = [("like", 12), ("trust", 8), ("comfort", 8)]
        if affection:
            values.append(("romance", random.randint(15, 25)))
        changes[first.ID] = effects._change(first, second, values, public)
    attraction = min(
        guest.relationships[host.ID].romance, host.relationships[guest.ID].romance
    )
    row = dict(prior or {})
    row.update(
        cats=(prior or {}).get("cats", [guest.ID, host.ID]),
        since=(prior or {}).get("since", game.clan.age),
        last_meeting=game.clan.age,
        stage="secret_romance" if attraction >= 20 and eligible else "friends",
        revealed=(prior or {}).get("revealed", False)
        or host.ID in guest.mate
        and guest.ID in host.mate,
        origin="sheltered_in_clan",
        ww_last_stay_tick=effects.tick(game),
        ww_last_host_group=visit["group"],
    )
    _store(guest, host, row)
    private = public
    if affection:
        private += " An attraction develops between them."
    if row["stage"] == "secret_romance":
        private += (
            " Their romance remains public."
            if row["revealed"]
            else " They keep their growing romance quiet."
        )
    from .life_events import brook_record_life

    details = dict(
        visit=deepcopy(visit),
        bond=deepcopy(row),
        affection=bool(affection),
        changes=changes,
    )
    brook_record_life(
        [guest, host],
        game.clan.age,
        game.clan.name,
        "Sheltered outsider bond",
        private,
        details,
        key=visit["id"] + "|bond",
    )
    return private if game.clan.your_cat in (guest, host) or row["revealed"] else public


def admit(event, displayed, group, owner, game):
    from .life_events import brook_record_life

    now = effects.tick(game)
    guests = {
        cat.ID: cat
        for values in event.new_cats
        for cat in values
        if cat is not None
        and owner.all_cats.get(cat.ID) is cat
        and not cat.dead
        and not cat.faded
        and cat.status.is_outsider
    }
    for guest in guests.values():
        value = visits(guest)
        key = f"shelter|{now}|{group}|{guest.ID}"
        if value is None or key in value["visits"]:
            continue
        visit = dict(
            id=key,
            guest=guest.ID,
            group=group,
            source=event.event_id,
            started_tick=now,
            until_tick=now + 1,
            host=None,
        )
        guest.history.beginning = history(guest) or {}
        guest.history.beginning.setdefault(VISITS, deepcopy(value))["visits"][key] = (
            visit
        )
        pool = hosts(guest, group, owner, game)
        host = random.choice(pool) if pool and random.random() < 0.55 else None
        if host is not None:
            visit["host"] = host.ID
            text = grow(guest, host, visit, owner, game)
            if text:
                displayed.text += " " + text
                if host.ID not in displayed.cats_involved:
                    displayed.cats_involved.append(host.ID)
        else:
            text = f"{escape(str(guest.name))} spends a few days sheltered in the Clan's camp."
            brook_record_life(
                [guest],
                game.clan.age,
                game.clan.name,
                "Shelter in camp",
                text,
                visit,
                key=key + "|stay",
            )


def profile(cat, text, game, owner):
    if cat.dead or cat.faded or history(cat) is None:
        return text
    lines = []
    if (visit := active_visit(cat, game)) is not None and (
        current_group(game.clan.your_cat, game.clan) == visit["group"]
        or game.clan.your_cat.ID in (visit["guest"], visit["host"])
    ):
        from .clan_relations import groups

        clan = groups(game.clan).get(visit["group"])
        if clan is not None:
            name = (
                str(getattr(clan, "displayname", None) or clan.name).removesuffix(
                    "Clan"
                )
                + "Clan"
            )
            lines.append("temporary shelter: " + escape(name))
    records = history(cat).get(BONDS, {})
    if not isinstance(records, dict):
        return text + "".join("<br>" + line for line in lines)
    for identifier in sorted(records):
        other = owner.all_cats.get(identifier)
        if other is None or other.dead or other.faded:
            continue
        row, compatible = bond(cat, other, game)
        if not compatible or row is None:
            continue
        if row["stage"] == "secret_romance":
            if game.clan.your_cat not in (cat, other) and not row["revealed"]:
                continue
            label = "outside romance" + ("" if row["revealed"] else " (secret)")
        else:
            label = "shelter friendship"
        lines.append(label + ": " + escape(str(other.name)))
    return text + "".join("<br>" + line for line in lines)


def install_profile(owner, game, cats):
    if owner.__dict__.get("_ww_shelter_profile", False):
        return
    native = owner.generate_column2

    @wraps(native)
    def column(self, cat):
        return profile(cat, native(self, cat), game, cats)

    owner.generate_column2 = column
    owner._ww_shelter_profile = True


def install(owner, game, cats):
    from .encounter_recognition import install as install_recognition

    install_recognition(owner, game, cats)
    if owner.__dict__.get("_ww_sheltered_bonds", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, other_clan=None, *, injury_residence=None):
        if self.event_id not in EVENTS:
            return native(self, other_clan, injury_residence=injury_residence)
        actor = self.main_cat
        group = current_group(actor, game.clan)
        if not present(actor, cats, game) or group is None or history(actor) is None:
            return None
        if injury_residence is None and group != "1":
            from .clan_relations import groups
            from .resident_injuries import Residence

            injury_residence = Residence(game, cats, group, groups(game.clan))
        if injury_residence is not None and (
            injury_residence.game is not game
            or injury_residence.group != group
            or not injury_residence.present(actor)
        ):
            return None
        from scripts.events_module.event_filters import event_for_reputation

        if not event_for_reputation(
            self.outsider["current_rep"],
            reputation=reputation(self, actor, game, injury_residence),
        ):
            return None
        marker = f"{effects.tick(game)}|{group}|{actor.ID}|{self.event_id}"
        processed = history(actor).get(PROCESSED, [])
        if (
            not isinstance(processed, list)
            or any(not isinstance(value, str) for value in processed)
            or marker in processed
        ):
            return None
        from .population_transaction import creating
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )
        from .resident_den_outsiders import FIELD

        clan, rep = game.clan, game.clan.reputation
        had_records = hasattr(clan, FIELD)
        local_rep = deepcopy(getattr(clan, FIELD, None))
        statuses = [
            (cat.status, deepcopy(vars(cat.status))) for cat in cats.all_cats.values()
        ]
        event_state = deepcopy(
            vars(self), {id(cat): cat for cat in cats.all_cats.values()}
        )
        saved = switch_get_value(Switch.saved_clan)
        try:
            with creating(cats, game, random):
                before = {id(value) for value in game.cur_events_list}
                result = native(self, other_clan, injury_residence=injury_residence)
                produced = [
                    row for row in game.cur_events_list if id(row) not in before
                ]
                if produced:
                    admit(self, produced[-1], group, cats, game)
                    if actor.history.beginning is None:
                        actor.history.beginning = {}
                    actor.history.beginning.setdefault(PROCESSED, []).append(marker)
                    switch_set_value(Switch.saved_clan, False)
                return result
        except BaseException:
            for status, fields in statuses:
                vars(status).clear()
                vars(status).update(fields)
            clan.reputation = rep
            if had_records:
                setattr(clan, FIELD, local_rep)
            elif hasattr(clan, FIELD):
                delattr(clan, FIELD)
            vars(self).clear()
            vars(self).update(event_state)
            switch_set_value(Switch.saved_clan, saved)
            raise

    owner.execute_event = execute
    owner._ww_sheltered_bonds = True
