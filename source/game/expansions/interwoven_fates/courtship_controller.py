import logging, random
from contextlib import contextmanager, ExitStack
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core import clan_wars
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, member, shunned
from wilder_worlds_core.services import optional_callback

from . import courtship, courtship_progress as progress, cross_clan_records as records
from . import courtship_environment as environment
from . import cross_clan_witness_native as witnesses, cross_clan_pregnancy as pregnancy
from .courtship_native import apply_promise
from .event_visibility import courtship_log_line
from .joining_native import _relation, _event
from .joining_transaction import atomic
from .transfer_transaction import moving


def _advance(owner, game, rng):

    from .native import tick

    roster = tuple(owner.all_cats.values())
    pending = {}
    results = []
    for holder in roster:
        try:
            rows = tuple(records.mapping(holder).items())
        except (ValueError, TypeError) as error:
            logging.getLogger(__name__).warning(
                "Courtship history retained for review: %s", error
            )
            continue
        for key, row in rows:
            if key in pending:
                continue
            try:
                if (
                    not isinstance(row, dict)
                    or not isinstance(row.get("cats"), list)
                    or len(row["cats"]) != 2
                ):
                    raise ValueError("Unsupported lunar courtship identities")
                cats = [owner.all_cats.get(identifier) for identifier in row["cats"]]
                if any(cat is None or cat.faded for cat in cats):
                    continue
                if game.clan.your_cat in cats:
                    continue
                pair = records.find(*cats)
                progress._pair(pair, *cats, game.clan.age)
                if (
                    pair["stage"] not in ("friends", "secret_meetings", "secret_mates")
                    or pair.get("processed_moon") == game.clan.age
                ):
                    continue
                pending[key] = cats
            except (ValueError, TypeError, KeyError) as error:
                logging.getLogger(__name__).warning(
                    "Courtship pair retained for review: %s", error
                )
    keys = list(pending)
    if keys:
        rng.shuffle(keys)
    for key in keys:
        try:
            cats = pending[key]
            pair = records.find(*cats)
            result = meeting(
                game,
                *cats,
                expected_clan=game.clan,
                expected_tick=tick(game),
                expected_revision=pair["revision"],
                rng=rng,
            )
            results.append(dict(kind="pair", pair=key, status=result["status"]))
        except (ValueError, TypeError, KeyError) as error:
            logging.getLogger(__name__).warning(
                "Lunar meeting retained for review: %s", error
            )
    actors = []
    for actor in roster:
        try:
            group = current_group(actor, game.clan)
            beginning = actor.history.beginning
            if beginning is not None and not isinstance(beginning, dict):
                raise ValueError("Unsupported encounter actor history")
            if (
                group is not None and member(actor, group)
                and actor.moons >= 6
                and available(actor, game)
                and (beginning or {}).get("brook_cross_encounter_checked_moon")
                != game.clan.age
            ):
                actors.append(actor)
        except (ValueError, TypeError, KeyError) as error:
            logging.getLogger(__name__).warning(
                "Encounter actor retained for review: %s", error
            )
    if actors:
        rng.shuffle(actors)
    for actor in actors:
        try:
            result = encounter(
                game, actor, expected_clan=game.clan, expected_tick=tick(game), rng=rng
            )
            results.append(dict(kind="actor", actor=actor.ID, status=result["status"]))
        except (ValueError, TypeError, KeyError) as error:
            logging.getLogger(__name__).warning(
                "Lunar encounter retained for review: %s", error
            )
    return results


def advance(game, *, rng=random):

    from scripts.cat.cats import Cat
    from .native import available as enabled

    return _advance(Cat, game, rng) if enabled(game) else []


def available(cat, game, *, social_visit=False):
    expecting = social_visit and set(cat.injuries) == {"pregnant"}
    group = current_group(cat, game.clan)
    if (
        group is None
        or shunned(cat, group)
        or (not expecting and (cat.not_working() or cat.injuries))
        or cat.illnesses
    ):
        return False
    runtime = game._wilder_worlds_runtime
    capability = "the-warriors-path.duty-active"
    return capability not in runtime.capabilities or not runtime.get(capability)(
        cat, game
    )


def _opinions(first, second):
    return [
        {
            name: getattr(_relation(actor, other), name)
            for name in ("like", "trust", "comfort", "romance")
        }
        for actor, other in ((first, second), (second, first))
    ]


def _apply(first, second, opinions, context):
    changes = {}
    text = f"{first.name} and {second.name} {context}."
    for (actor, other), row in zip(((first, second), (second, first)), opinions):
        relation = _relation(actor, other)
        actual = {}
        for name, value in row.items():
            before = getattr(relation, name)
            if before != value:
                setattr(relation, name, value)
                actual[name] = getattr(relation, name) - before
        changes[str(actor.ID)] = actual
        relation.log.append(courtship_log_line(text, actual))
    return changes


def _context(game, cats, expected_clan, expected_tick):
    from scripts.cat.cats import Cat
    from .native import available as enabled, tick

    if not enabled(game):
        raise ValueError("Interwoven Fates is not selected")
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
    ):
        raise ValueError("The active game changed during courtship")
    if any(Cat.all_cats.get(str(cat.ID)) is not cat for cat in cats):
        raise ValueError("Courtship participants changed")
    return Cat


def _shared_gathering(game, first, second, first_group, second_group):
    provider = optional_callback(game, "gathering.diplomacy_delegations")
    if provider is None:
        return False
    clan = game.clan
    if not Calendar.load(
        clan.age, getattr(clan, "_ww_weekly_clock", None)
    ).moon_boundary:
        return False
    delegations = provider() or {}
    return str(first.ID) in delegations.get(first_group, ()) and str(
        second.ID
    ) in delegations.get(second_group, ())


def encounter(game, actor, *, expected_clan, expected_tick, rng=random):
    from scripts.clan_package.settings import get_clan_setting

    owner = _context(game, [actor], expected_clan, expected_tick)
    runtime = game._wilder_worlds_runtime
    if "core.foreign-population" not in runtime.capabilities:
        raise ValueError("Native foreign population support is unavailable")
    group = current_group(actor, game.clan)
    if group is None or actor.moons < 6 or not available(actor, game):
        return dict(status="unavailable")
    with atomic(game, [actor], rng=rng):
        chance = progress.encounter_opportunity(
            actor.history.beginning, game.clan.age, rng
        )
        if chance["status"] == "already_checked":
            return chance
        actor.history.beginning = chance["beginning"]
    if not chance["opportunity"]:
        return dict(status="no_opportunity")
    if any(
        pair["stage"] in ("secret_meetings", "secret_mates")
        for pair in records.mapping(actor).values()
    ):
        return dict(status="existing_secret_bond")
    registered = groups(game.clan)
    clans = [clan for key, clan in registered.items() if key != group]
    if not clans:
        return dict(status="no_foreign_clan")
    clan = rng.choice(clans)
    if not any(clan is value for value in clans):
        raise ValueError("Courtship Clan selection changed")
    participants = runtime.get("core.foreign-population")(
        actor, clan, "rival", 1, owner, game, rng
    )
    if not participants:
        return dict(status="partner_unavailable")
    partner = participants[0]
    if (
        not courtship.valid(actor, partner)
        or partner is game.clan.your_cat and actor is not game.clan.your_cat
        or records.find(actor, partner) is not None
        or not available(partner, game)
    ):
        return dict(status="partner_unavailable")
    with moving(game, owner, rng=rng, participants=(actor, partner), meeting=True):
        other = current_group(partner, game.clan)
        setting = environment.capture(game, actor)
        result = progress.encounter(
            actor,
            partner,
            _opinions(actor, partner),
            game.clan.age,
            at_war=clan_wars.at_war_with(game.clan, group, other),
            allow_affair=get_clan_setting("affair"),
            rng=rng,
            attended_gathering=_shared_gathering(game, actor, partner, group, other),
            environment=setting["flags"],
        )
        if result["status"] != "encounter":
            return result
        result["context"] = environment.locate(
            result["context"], result["scene"], setting
        )
        changes = _apply(actor, partner, result["opinions"], result["context"])

        def label(cat):
            home = registered[str(cat.status.group_ID)]
            return (
                str(getattr(home, "displayname", None) or home.name).removesuffix(
                    "Clan"
                )
                + "Clan"
            )

        text = (
            f"{actor.name} of {label(actor)} and {partner.name} of {label(partner)} "
            + result["context"]
            + "."
        )
        if result["affection"]:
            text += " An unexpected attraction lingers after they part."
        _event(
            game,
            [actor, partner],
            "cross_clan_first_encounter",
            text,
            dict(
                context=text,
                relationship_story=f"{actor.name} and {partner.name} {result['context']}.",
                affection=result["affection"],
                pair_key=result["pair"]["key"],
                relationship_changes=changes,
                scene=result["scene"],
                scene_environment=setting,
            ),
            clan_group=setting["group"],
        )
        result["pair"]["processed_moon"] = game.clan.age
        result["pair"] = records.store(
            result["pair"], actor, partner, expected_revision=0
        )
        return result


@contextmanager
def _meeting_guard(game, owner, first, second, rng):
    # A missed visit writes only the pair record, which stores both copies
    # atomically. Other cats can be affected only once a meeting takes place.
    # Creating a missing relationship can itself change either cat, so take
    # the full checkpoint up front in that case.
    before, draws = random.getstate(), rng.getstate()
    with ExitStack() as stack:
        def rewind(kind, error, trace):
            if kind is not None:
                random.setstate(before)
                rng.setstate(draws)

        stack.push(rewind)
        active = False

        def checkpoint():
            nonlocal active
            if not active:
                stack.enter_context(moving(game, owner, rng=rng, meeting=True))
                active = True

        if (second.ID not in getattr(first, "relationships", {})
                or first.ID not in getattr(second, "relationships", {})):
            checkpoint()
        yield checkpoint


def meeting(
    game, first, second, *, expected_clan, expected_tick, expected_revision, rng=random
):
    from scripts.clan_package.settings import get_clan_setting

    owner = _context(game, [first, second], expected_clan, expected_tick)
    pair = records.find(first, second)
    if (
        pair is None
        or type(expected_revision) is not int
        or pair.get("revision", 0) != expected_revision
    ):
        raise ValueError("The saved courtship bond changed")
    with _meeting_guard(game, owner, first, second, rng) as checkpoint:
        progress._pair(pair, first, second, game.clan.age)
        if pair.get("processed_moon") == game.clan.age:
            return dict(status="already_processed")
        affair = get_clan_setting("affair")
        availability = [available(first, game), available(second, game)]
        opinions = (
            _opinions(first, second)
            if all(availability)
            else [dict(like=0, trust=0, comfort=0, romance=0) for _ in range(2)]
        )
        first_group, second_group = (
            current_group(cat, game.clan) for cat in (first, second)
        )
        setting = environment.capture(game, first) if all(availability) else None
        result = progress.meeting(
            pair,
            first,
            second,
            opinions,
            game.clan.age,
            available=availability,
            at_war=clan_wars.at_war_with(game.clan, first_group, second_group),
            allow_affair=affair,
            rng=rng,
            environment=setting["flags"] if setting is not None else (),
        )
        if result["status"] == "already_processed":
            return result
        updated = result["pair"]
        discovery = None
        promised = conceived = False
        if result["status"] == "meeting":
            checkpoint()
            from wilder_worlds_core import hideaways

            updated.pop("meeting_place", None)
            place = (
                hideaways.meeting(first, second, game, owner, rng)
                if result["secret"]
                else None
            )
            if place is not None:
                result["context"] = hideaways.share(place, first, second, game, owner)
                updated["meeting_place"] = place
            else:
                result["context"] = environment.locate(
                    result["context"], result["scene"], setting
                )
            changes = _apply(first, second, result["opinions"], result["context"])
            if result["discovery_required"]:
                discovery = witnesses.apply_discovery(
                    updated, first, second, owner, game, rng
                )
                if discovery is not None:
                    updated = discovery["pair"]
            text = f"{first.name} and {second.name} {result['context']}."
            if result["secret"] and not updated["revealed"]:
                text += " Their meeting remains secret."
            if result["affection"]:
                text += " Their affection deepens."
            _event(
                game,
                [first, second],
                "cross_clan_secret_meeting"
                if result["secret"]
                else "cross_clan_friendship",
                text,
                dict(
                    pair_key=updated["key"],
                    affection=result["affection"],
                    stage=updated["stage"],
                    known_to_clans=updated["revealed"],
                    relationship_changes=changes,
                    scene=result["scene"] if place is None else None,
                    scene_environment=setting if place is None else None,
                ),
                clan_group=place["group"] if place is not None else setting["group"],
            )
            if progress.promise_decision(
                updated,
                first,
                second,
                _opinions(first, second),
                allow_affair=affair,
                rng=rng,
            ):
                updated = apply_promise(updated, first, second, game)
                promised = True
        saved = records.store(
            updated, first, second, expected_revision=expected_revision
        )
        if result["status"] == "meeting":
            conceived = pregnancy.conceive(saved, first, second, owner, game, rng)
        return dict(
            status=result["status"],
            pair=saved,
            discovered=discovery is not None,
            promised=promised,
            conceived=conceived,
        )
