from dataclasses import dataclass
import re

from .clan_relations import FOUNDING_GROUP
from .hearing_jurisdiction import current_group, member


OFFICIAL_NAMES = re.compile(r"\b(?:lead_name|dep_name|med_name)\b")
OUTCOME_FIELDS = (
    "success_outcomes",
    "fail_outcomes",
    "antag_success_outcomes",
    "antag_fail_outcomes",
)


def outcome_texts(outcome):
    yield from (
        getattr(outcome, field, "")
        for field in ("text", "history_death", "history_scar")
    )
    for block in getattr(outcome, "relationship_effects", ()) or ():
        yield from (block.get("log") or {}).values()


def named_officials(texts):
    return {alias for value in texts for alias in OFFICIAL_NAMES.findall(str(value))}


def event_officials(event):
    texts = [event.intro_text, getattr(event, "decline_text", "")]
    texts.extend(
        value
        for field in OUTCOME_FIELDS
        for outcome in getattr(event, field, ()) or ()
        for value in outcome_texts(outcome)
    )
    return named_officials(texts)


def available_outcomes(event, officials):

    if not named_officials((event.intro_text, event.decline_text)) <= officials.keys():
        return None
    changes = {}
    for field in OUTCOME_FIELDS:
        original = getattr(event, field)
        eligible = [
            outcome
            for outcome in original
            if named_officials(outcome_texts(outcome)) <= officials.keys()
        ]
        if eligible != original:
            if not eligible and field in OUTCOME_FIELDS[:2]:
                return None
            changes[field] = eligible
    alternate = OUTCOME_FIELDS[2:]
    if any(field in changes for field in alternate) and not all(
        changes.get(field, getattr(event, field)) for field in alternate
    ):
        changes.update({field: [] for field in alternate})
    return changes


def render_officials(text, cast):
    from scripts.events_module.text_adjust import get_pronouns, process_text

    names = {
        alias: (str(cast[alias].name), get_pronouns(cast[alias]))
        for alias in sorted(named_officials((text,)))
    }
    if not names:
        return text

    def render(match):
        token = match.group()
        if token in names:
            return names[token][0]
        parts = token.split("/", 2)
        return (
            process_text(token, names)
            if len(parts) == 3 and parts[1] in names
            else token
        )

    return re.sub(r"\{[^{}]*\}|" + OFFICIAL_NAMES.pattern, render, text)


@dataclass
class ResidentCast:
    origin: object
    officials: dict
    members: list
    group: str
    terrain: object
    neighbors: list
    reputation: int


def resident_cast(owner, world, team, category):

    from types import SimpleNamespace
    from .player_clan import flavor_context
    from .clan_relations import groups
    from .foreign_leader_den import Target
    from .resident_den_outsiders import reputation

    if category not in ("clangen", "lifegen") or not team:
        return None
    group = current_group(world.your_cat, world)
    if group in (None, FOUNDING_GROUP) or any(not member(cat, group) for cat in team):
        return None
    origin, _, cast = flavor_context(world, owner)
    clans = groups(world)
    home = clans[group]
    terrain = SimpleNamespace(
        biome=str(
            getattr(home, "override_biome", None) or getattr(home, "biome", None) or ""
        ).casefold(),
        camp=str(getattr(home, "camp_bg", None) or "").casefold(),
    )
    return ResidentCast(
        origin,
        {alias: cat for alias, cat in cast.items() if cat is not None},
        [cat for cat in owner.all_cats.values() if member(cat, group)],
        group,
        terrain,
        [
            Target(world, group, key, clan)
            for key, clan in clans.items()
            if key != group
        ],
        reputation(world, group),
    )


def terrain(patrol):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return cast.terrain if cast is not None else None


def geography(patrol, biome, camp):
    context = terrain(patrol)
    return (context.biome, context.camp) if context is not None else (biome, camp)


def neighbors(patrol, world):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return cast.neighbors if cast is not None else world.all_other_clans


def reputation(patrol, world):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return cast.reputation if cast is not None else world.reputation


def population_size(patrol, world):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return len(cast.members) if cast is not None else len(world.clan_cats)


def group(patrol):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return cast.group if cast is not None else None


def change_reputation(patrol, game, native, operation, value):
    from .resident_den_outsiders import adjust_reputation, reputation as read
    from integration.quarter_moon.rewards import _bounded_clan_effect

    resident = group(patrol)
    if resident is None:
        return native(game, operation, value)
    return _bounded_clan_effect(
        game,
        "patrol_outsider_reputation:" + resident,
        value,
        lambda: read(game.clan, resident),
        100,
        lambda amount: adjust_reputation(game.clan, resident, amount),
    )


def change_relations(patrol, game, native, operation, value):
    from .clan_relations import change, score
    from integration.quarter_moon.rewards import _bounded_clan_effect

    resident = group(patrol)
    if resident is None:
        return native(game, operation, patrol.other_clan, value)
    target = str(patrol.other_clan.group_ID)
    pair = "|".join(sorted((resident, target)))
    return _bounded_clan_effect(
        game,
        "patrol_clan_relations:" + pair,
        value,
        lambda: score(game.clan, resident, target),
        30,
        lambda amount: change(game, resident, target, amount),
    )


def neighbor_name(patrol):
    if getattr(patrol, "_ww_resident_cast", None) is None:
        return patrol.other_clan
    import i18n

    return i18n.t("general.clan", name=str(patrol.other_clan.name).removesuffix("Clan"))


def welcome(cat, receiving, world, owner, rank=None, *, reused=False, game=None):
    if game is None:
        from scripts.game_structure import game
    from .resident_den_outsiders import (
        resident_clan,
        welcome as admit,
        settle_rank,
        mark_local,
    )
    from .specialist_roles import recruiting

    if game.clan is not world:
        raise ValueError("The receiving Clan changed before admission.")
    with recruiting(cat, rank, owner, game, receiving or FOUNDING_GROUP, reused=reused):
        if receiving in (None, FOUNDING_GROUP):
            cat.add_to_clan()
            if rank is not None:
                settle_rank(cat, requested=rank)
            return
        children = admit(cat, receiving, resident_clan(world, receiving), world, owner)
        mark_local(cat, receiving)
        for identifier in (cat.ID, *children):
            member = owner.all_cats[identifier]
            settle_rank(member, requested=rank if member is cat else None)
            member.create_relationships_new_cat()


def filtered_events(patrol, events):
    from integration.core_features.patrol_choices import apply_outcome_subset

    cast = getattr(patrol, "_ww_resident_cast", None)
    if cast is None:
        return events
    eligible = []
    for event in events:
        changes = available_outcomes(event, cast.officials)
        if changes is not None:
            apply_outcome_subset(event, changes)
            eligible.append(event)
    return eligible


def text_context(patrol, world):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return (
        {"clan": world}
        if cast is None
        else {"clan": cast.origin, "clan_officials": cast.officials}
    )


def members(patrol):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return cast.members if cast is not None else None


def local_member(patrol, cat):
    cast = getattr(patrol, "_ww_resident_cast", None)
    return (
        member(cat, cast.group)
        if cast is not None
        else not (cat.status.is_outsider or cat.status.is_other_clancat)
    )


def resident_history(patrol, text):
    cast = getattr(patrol, "_ww_resident_cast", None)
    if cast is None or not isinstance(text, str):
        return text
    import i18n

    text = re.sub(
        r"\bc_n\b", lambda _: i18n.t("general.clan", name=cast.origin.displayname), text
    )
    return render_officials(text, cast.officials)
