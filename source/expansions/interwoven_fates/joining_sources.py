from copy import deepcopy
from hashlib import sha256
import json

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.clan_wars import active as active_war


SHORT_SOURCES = {
    "fox": frozenset(
        (
            "gen_death_fox_any2",
            "gen_death_fox_anylead2",
            "gen_death_freshkill_anyfox1",
            "gen_injury_bruises_anymultiagestatustraitfighter2",
            "gen_injury_scrapes_anymultiagestatustraitfighter2",
            "gen_injury_scrapes_anymultiagestatustraitfighter3",
            "gen_injury_bitewound_anymultiagestatustraitnotfighterothercat1",
            "gen_injury_bitewound_anymultiagestatustraitnotfighterothercatleader1",
            "gen_injury_mangledleg_anyapprenticenotfighterothercatmultistatusmultitrait2",
            "gen_injury_bitewound_anyapprenticeappmentorfightermultitrait1",
            "gen_injury_tornpelt_anyskillclevermultitrait1",
            "gen_injury_mangledtail_anynotskillfighter1",
        )
    ),
    "tracking": frozenset(
        (
            "multi_misc_any_hardtofind_rogue2",
            "gen_misc_any_hardtofind_rogue3",
            "gen_death_rogue_any1",
            "gen_death_rogue_anylead2",
            "gen_death_guarddisappearance_any2",
            "gen_injury_clawwound_anymultitraitmultiage2",
            "gen_injury_bruises_anymultiagestatustraitfighter1",
            "gen_injury_scrapes_anymultiagestatustraitfighter1",
            "gen_injury_clawwound_anymultiagemultistatusnotfightermultitraitothercatleader1",
            "gen_injury_catbite_anymultiagestatustraitnotfighter1",
            "gen_injury_catbite_anyapprenticemultitraitappmentor4",
        )
    ),
    "night_watch": frozenset(
        (
            "bch_misc_anyprophecymedcatprophet1",
            "fst_misc_multiprophecymedcatprophet1",
            "mtn_misc_anyprophecymedcatprophet1",
        )
    ),
}
STORMS = frozenset(("Horrible Storms", "Severe Thunderstorm", "Hurricane"))
FIELDS = frozenset(
    (
        "schema",
        "task",
        "group",
        "source",
        "source_id",
        "key",
        "observed_tick",
        "expires_tick",
        "text",
    )
)
EXTRA_FIELDS = frozenset(("scope", "order", "status"))
OPTIONAL_FIELDS = frozenset(("reporters", "scent_source", "rogue_source"))


def _key(*parts):
    return sha256(
        json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def lifetime(task):

    return 5 if task == "fox" else 1


def review(fact, task, group, current_tick, *, allow_closed=False):
    if (
        not isinstance(fact, dict)
        or not FIELDS <= set(fact)
        or set(fact) - FIELDS - EXTRA_FIELDS - OPTIONAL_FIELDS
        or not isinstance(group, str)
        or not group
        or type(fact["schema"]) is not int
        or fact["schema"] != 1
        or fact["task"] != task
        or fact["group"] != group
        or fact["source"] not in ("short", "patrol", "disaster", "war")
        or any(
            not isinstance(fact[k], str) or not fact[k]
            for k in ("source_id", "key", "text")
        )
        or len(fact["key"]) != 64
        or any(c not in "0123456789abcdef" for c in fact["key"])
        or type(fact["observed_tick"]) is not int
        or not 0 <= fact["observed_tick"] <= current_tick
    ):
        raise ValueError("Saved joining-trial circumstance needs review")
    expires = fact["expires_tick"]
    if fact["source"] in ("short", "patrol"):
        if type(expires) is not int or expires - fact["observed_tick"] not in {
            1,
            lifetime(task),
        }:
            raise ValueError("Saved trial encounter needs review")
        if "order" in fact and (type(fact["order"]) is not int or fact["order"] < 0):
            raise ValueError("Saved trial encounter order needs review")
        if fact["source"] == "short":
            if (
                fact["source_id"] not in SHORT_SOURCES.get(task, ())
                or "status" in fact
                or "reporters" in fact
                or fact.get("scope", "native") != "native"
            ):
                raise ValueError("Saved trial short encounter needs review")
        else:
            from .joining_patrols import status as fox_status
            from .joining_patrol_conditions import status as condition_status, TABLES

            code = (
                fox_status(fact["source_id"])
                if task == "fox"
                else condition_status(task, fact["source_id"])
            )
            if (
                task not in {"fox", *TABLES}
                or not EXTRA_FIELDS <= set(fact)
                or not isinstance(fact["scope"], str)
                or not fact["scope"]
                or fact["status"] not in (("P", "A", "K") if allow_closed else ("P",))
                or fact["status"] != code
            ):
                raise ValueError("Saved native patrol encounter needs review")
            reporters = fact.get("reporters")
            if (task != "fox" or reporters is not None) and (
                not isinstance(reporters, list)
                or any(
                    not isinstance(identifier, str) or not identifier
                    for identifier in reporters
                )
                or reporters != sorted(set(reporters))
                or fact["status"] == "P"
                and not reporters
            ):
                raise ValueError("Saved native trial reporters need review")
    elif (
        set(fact) - FIELDS
        or expires is not None
        or (fact["source"] == "war") != (task == "defense")
    ):
        raise ValueError("Saved ongoing trial circumstance needs review")
    elif fact["source"] == "disaster" and task not in ("flood", "night_watch"):
        raise ValueError("Saved trial weather needs review")
    if "scent_source" in fact:
        from wilder_worlds_core.outsider_scent_sources import validate

        scent = validate(fact["scent_source"])
        if (
            fact["source"] != "short"
            or task != "tracking"
            or scent["event"] != fact["source_id"]
            or scent["group"] != group
            or scent["tick"] != fact["observed_tick"]
        ):
            raise ValueError("The trial trail lost its original scent discovery.")
    if "rogue_source" in fact:
        from wilder_worlds_core.rogue_tracks import validate

        rogue = validate(fact["rogue_source"])
        branch = rogue["source"]
        source_id = "|".join((branch["event"], branch["bank"], str(branch["index"])))
        if (
            fact["source"] != "patrol"
            or task != "tracking"
            or fact["source_id"] != source_id
            or rogue["group"] != group
            or rogue["tick"] != fact["observed_tick"]
            or branch["status"] != fact["status"]
            or "scent_source" in fact
        ):
            raise ValueError("The trial trail lost its original outsider encounter.")
    return fact


def attach_short(source, published, game, group):

    from .native import tick

    task = next(
        (task for task, ids in SHORT_SOURCES.items() if source.event_id in ids), None
    )
    if task is None or group not in groups(game.clan):
        return
    from wilder_worlds_core.remembrance import (
        short_public_narrative,
        short_public_participants,
    )

    public_text = short_public_narrative(published)
    public_participants = short_public_participants(published)
    now = tick(game)
    journal = getattr(game.clan, "_ww_journal", None)
    order = getattr(journal, "extra", {}).get("interaction_sequence", 0)
    published._ww_joining_signal = dict(
        schema=1,
        task=task,
        group=group,
        source="short",
        source_id=source.event_id,
        key=_key(
            "short", group, source.event_id, now, public_participants, public_text
        ),
        observed_tick=now,
        expires_tick=now + lifetime(task),
        text=str(public_text),
        order=order,
    )
    from wilder_worlds_core.outsider_scent_sources import EVENT_KEY

    scent = getattr(published, "_ww_event_unknown_fields", {}).get(EVENT_KEY)
    if task == "tracking" and scent is not None:
        published._ww_joining_signal["scent_source"] = deepcopy(scent)
    review(published._ww_joining_signal, task, group, now)


def ongoing(game, task, group, now, *, forecast=False):

    if forecast and task != "night_watch":
        return None
    clan = groups(game.clan).get(group)
    if clan is None:
        return None
    if task == "defense":
        war = active_war(game.clan, group)
        if war is None:
            return None
        from wilder_worlds_core.clan_wars import duration

        since = game.clan.age - duration(game.clan, group)
        source_id = group + "|" + war.opponent + "|" + str(since)
        other = groups(game.clan).get(war.opponent)
        if other is None:
            return None
        text = f"{clan.name} is at war with {other.name}; its border patrols need a guarded withdrawal route."
        source = "war"
    else:
        wanted = (
            {"Floods"}
            if task == "flood"
            else STORMS
            if task == "night_watch"
            else set()
        )
        candidates = []
        if task == "night_watch":
            from wilder_worlds_core.ground_conditions import WEATHER
        for name, elapsed in (
            ("disaster", "disaster_moon"),
            ("second_disaster", "second_disaster_moon"),
        ):
            event, phase = getattr(clan, name, None), getattr(clan, elapsed, 0)
            if event in wanted and type(phase) is int and phase > 0:
                if task == "night_watch":
                    _, start, end = WEATHER[event]
                    valid = phase == start - 1 if forecast else start <= phase <= end
                    if not valid:
                        continue
                candidates.append((name, event, phase))
        for name in ("primary_disaster", "secondary_disaster"):
            event = getattr(clan, name, None)
            phase, end = (
                getattr(event, "current_duration", None),
                getattr(event, "duration", None),
            )
            if (
                getattr(event, "event", None) not in wanted
                or type(phase) is not int
                or type(end) is not int
                or not 0 <= phase < end
            ):
                continue

            if task == "night_watch":
                approaching = event.event != "Horrible Storms" and phase == 0
                if approaching != forecast:
                    continue
            elif phase == 0:
                continue
            candidates.append((name, event.event, phase))
        if not candidates:
            return None
        slot, event, phase = candidates[0]
        source_id = (
            ("forecast:" if forecast else "")
            + slot
            + "|"
            + event
            + "|"
            + str(game.clan.age - phase)
        )
        text = (
            f"{clan.name} has announced an approaching {event.lower()}. The storm watch must wait for it to arrive."
            if forecast
            else f"{clan.name} is still affected by the announced {event.lower()}."
        )
        source = "disaster"
    return dict(
        schema=1,
        task=task,
        group=group,
        source=source,
        source_id=source_id,
        key=_key(source, group, task, source_id),
        observed_tick=now,
        expires_tick=None,
        text=text,
    )


def current(game, task, group, saved=None, *, events=(), resolved=()):
    from .native import tick

    now = tick(game)
    if group not in groups(game.clan):
        return None
    if saved is not None:
        review(saved, task, group, now)
    if fact := ongoing(game, task, group, now):
        return deepcopy(
            saved if saved is not None and fact["key"] == saved["key"] else fact
        )
    candidates = (
        [saved] if saved is not None and saved["source"] in ("short", "patrol") else []
    )
    patrols = []
    if task in ("fox", "tracking", "night_watch", "flood"):
        from .joining_patrols import read as fox_read
        from .joining_patrol_conditions import read as condition_read

        rows = fox_read(game) if task == "fox" else condition_read(game, task)
        patrols = [fact for fact in rows if fact["group"] == group]
        candidates.extend(fact for fact in patrols if fact["status"] == "P")
    for event in events:
        fact = getattr(event, "_ww_joining_signal", None)
        if (
            isinstance(fact, dict)
            and fact.get("task") == task
            and fact.get("group") == group
            and fact.get("observed_tick") == now
        ):
            candidates.append(review(fact, task, group, now))

    candidates.sort(key=lambda fact: (fact["observed_tick"], fact.get("order", 0)))
    for fact in reversed(candidates):
        if task == "flood":
            from .joining_patrol_conditions import unversioned_coastal

            if unversioned_coastal(fact):
                continue
        closed = any(
            row["status"] in ("A", "K")
            and row["scope"] == fact.get("scope", "native")
            and row["observed_tick"] >= fact["observed_tick"]
            and row["order"] > fact.get("order", 0)
            for row in patrols
        )
        if (
            not closed
            and fact["observed_tick"] <= now < fact["expires_tick"]
            and fact["key"] not in resolved
        ):
            return deepcopy(fact)
    return None
