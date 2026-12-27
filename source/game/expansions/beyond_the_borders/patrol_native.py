from copy import copy
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
import random
from types import SimpleNamespace

from wilder_worlds_core import (
    border_apprentice,
    border_greeting,
    border_patrol_cast,
    clan_relations,
    resident_den_outsiders,
)
from wilder_worlds_core.hearing_jurisdiction import member, official
from wilder_worlds_core.kit_reception import NURSERY_FRIEND
from wilder_worlds_core.medical_care import (
    PATROL_HERB_LOSSES,
    PATROL_TREATMENTS,
    install_patrol_care,
    outing_stock,
    outing_treatments,
)
from wilder_worlds_core.patrol_officials import (
    available_outcomes,
    event_officials,
    render_officials,
)
from wilder_worlds_core.river_events import APPRENTICE_SWIM

from .patrol_locations import (
    DEPUTY_PATROL,
    LEADER_STROLL,
    PERSONAL_DIPLOMACY,
    UNASSIGNED_APPRENTICE,
    WARRIOR_MOUSE,
    beach_shore,
    event_fits,
    expand_records,
    leader_stroll_outcomes,
    unassigned_apprentice_successes,
    warrior_outcomes,
)
from .moonplace_guidance import install_ghost_faith
from .patrol_expeditions import (
    BORDER_DISPUTE,
    DIPLOMACY_FAMILIES,
    FAMILIES,
    available_delegates,
    eligible_leaders,
)
from .realm_dates import records as realm_dates
from .realm_outings import (
    FORMER_SCENE_HASHES,
    STARCLAN_MEDICINE_WATCH,
    clan_spirit,
    allowed as realm_outing_allowed,
    scene_rows as realm_outings,
)


OUTSIDER_DATES = frozenset(("date_ask", "date_sunrise", "hawk_nest"))

_POOL_READ = ContextVar("ww_patrol_pool_read", default=None)


def read_route(prepare, context):

    current = _POOL_READ.get()
    if current is not None and current[0] is prepare.__self__ and current[1] is context:
        return current[2]
    return _uncached_route(prepare, context)


def _uncached_route(prepare, context):
    if context.get("category") == "clangen":
        return prepare.__self__.read()
    return prepare.__self__.host.read()


@contextmanager
def pool_reads(prepare, context):
    state = _uncached_route(prepare, context)
    token = _POOL_READ.set((prepare.__self__, context, state))
    try:
        yield state
    finally:
        _POOL_READ.reset(token)

    if _uncached_route(prepare, context) != state:
        raise ValueError(
            "Territory changed while building the patrol choices. Choose the destination again."
        )


def generated_records(patrol, context, state, records, native):

    from wilder_worlds_core.dream_dates import EVENTS

    rows = expand_records(state, records)
    if (
        context.get("category") == "clangen"
        and rows
        and getattr(patrol, "_ww_dream_date", None) is None
        and getattr(patrol, "_ww_personal_patrol_actors", None) is None
        and not any(row["patrol_id"] in EVENTS for row in rows)
    ):
        events = native(patrol, rows)
        if len(events) != len(rows) or any(
            event.patrol_id != row["patrol_id"] for row, event in zip(rows, events)
        ):
            raise ValueError(
                "The ordinary patrol pool changed its event order or membership."
            )
        yield from ((row, (event,)) for row, event in zip(rows, events))
        return
    for row in rows:
        yield row, native(patrol, [row])


def resident_team(patrol):
    context = getattr(patrol, "_ww_territory_route", None)
    if (
        context
        and context.get("category") == "clangen"
        and context.get("residence", {}).get("kind") == "foreign"
    ):
        return context
    return None


def team_group(patrol):
    context = resident_team(patrol)
    return context["residence"]["group"] if context else None


def creation_group(patrol):
    from scripts.game_structure import game
    from wilder_worlds_core.patrol_dispatch import checked

    binding = checked(patrol, game)
    if binding is not None:
        return binding.group
    context = getattr(patrol, "_ww_territory_route", None)
    event = getattr(patrol, "patrol_event", None)
    if (
        context
        and context["category"] == "lifegen"
        and context["residence"]["kind"] == "foreign"
    ):
        site = context["site"]
        event_id = getattr(event, "patrol_id", None)
        if (
            event_id == LEADER_STROLL
            and site.get("kind") == "outer"
            or event_id == NURSERY_FRIEND
            and site["category"] == "camp"
        ):
            return context["residence"]["group"]
    return team_group(patrol)


def diplomatic_border(patrol):
    context = getattr(patrol, "_ww_territory_route", None)
    return bool(
        context
        and context["category"] == "lifegen"
        and context["site"].get("kind") == "clan"
        and patrol.patrol_event.patrol_id in PERSONAL_DIPLOMACY
    )


def text_origin(patrol, clan):
    event = getattr(patrol, "patrol_event", None)
    group = (
        creation_group(patrol)
        if getattr(event, "patrol_id", None) == NURSERY_FRIEND
        else team_group(patrol)
    )
    if group is None:
        return clan
    return SimpleNamespace(
        displayname=str(clan_relations.groups(clan)[group].name).removesuffix("Clan")
    )


def text_officials(patrol):
    return getattr(patrol, "_ww_team_officials", None)


def available_officials(owner, clan, group):
    from scripts.cat.enums import CatRank
    from scripts.clan_package.get_clan_cats import find_alive_cats_with_rank

    cast = {
        "lead_name": official(owner, clan, group, "leader"),
        "dep_name": official(owner, clan, group, "deputy"),
    }
    medics = find_alive_cats_with_rank(
        owner, [CatRank.MEDICINE_CAT], working=True, sort=True, clan_group=group
    )
    if medics:
        cast["med_name"] = medics[0]
    return {alias: cat for alias, cat in cast.items() if cat is not None}


def team_location(patrol, locations, native):
    context = resident_team(patrol)
    if not context:
        return native(locations)
    if "any" in locations:
        return True
    biome = context.get("biome")
    if not biome:
        return False
    excluded = any(value.startswith("-") for value in locations)

    matches = biome in {value.removeprefix("-") for value in locations}
    return not matches if excluded else matches


def team_biome(patrol, native):
    context = resident_team(patrol)
    biome = context.get("biome") if context else None
    return biome.capitalize() if biome else native


def team_reputation(patrol, clan):
    group = team_group(patrol)
    return (
        clan.reputation
        if group is None
        else resident_den_outsiders.reputation(clan, group)
    )


def team_size(patrol, clan, owner):
    group = team_group(patrol)
    return (
        len(clan.clan_cats)
        if group is None
        else sum(member(cat, group) for cat in owner.all_cats.values())
    )


def border_standing(patrol, clan, neighbor):
    if neighbor is None:
        return None
    group = team_group(patrol)
    context = getattr(patrol, "_ww_territory_route", None)
    if group is None and context is not None and context["site"].get("kind") == "clan":
        group = (context.get("residence") or {}).get("group")
    if group is None:
        return neighbor.get_standing()
    value = clan_relations.score(clan, group, context["site"]["neighbor"])
    return "ally" if value > 17 else "hostile" if value < 7 else "neutral"


def neighbor_label(patrol):
    neighbor = patrol.other_clan
    if neighbor is not None and (
        resident_team(patrol)
        or border_greeting.authored(patrol.patrol_event)
        or diplomatic_border(patrol)
    ):
        import i18n

        return i18n.t("general.clan", name=str(neighbor.name).removesuffix("Clan"))
    return neighbor


def history_origin(patrol, text, clan):
    if not isinstance(text, str):
        return text
    import i18n

    neighbor = patrol.other_clan
    if "o_c_n" in text and neighbor is not None:
        name = str(neighbor.name).removesuffix("Clan")
        text = text.replace("o_c_n", i18n.t("general.clan", name=name))
    if resident_team(patrol) and "c_n" in text:
        text = text.replace(
            "c_n", i18n.t("general.clan", name=text_origin(patrol, clan).displayname)
        )
    if cast := text_officials(patrol):
        text = render_officials(text, cast)
    return text


def apply_reputation(patrol, game, native, operation, value):
    group = team_group(patrol)
    if group is None:
        return native(game, operation, value)
    from integration.quarter_moon.rewards import _bounded_clan_effect

    clan = game.clan
    return _bounded_clan_effect(
        game,
        "patrol_outsider_reputation:" + group,
        value,
        lambda: resident_den_outsiders.reputation(clan, group),
        100,
        lambda amount: resident_den_outsiders.adjust_reputation(clan, group, amount),
    )


def apply_border_relations(patrol, game, native, operation, value):
    group = team_group(patrol)
    context = getattr(patrol, "_ww_territory_route", None)
    if context and context.get("expedition_kind") == BORDER_DISPUTE:
        group, target = context["residence"]["group"], context["site"]["neighbor"]

        return clan_relations.change(game, group, target, value)
    elif border_greeting.authored(patrol.patrol_event) or diplomatic_border(patrol):
        pair = border_greeting.clan_pair(patrol, game, game.clan.your_cat)
        if pair is None:
            raise ValueError("The border encounter no longer has two available Clans.")
        group, target = pair
    elif group is not None:
        target = patrol._ww_territory_route["site"]["neighbor"]
    else:
        return native(game, operation, patrol.other_clan, value)
    from integration.quarter_moon.rewards import _bounded_clan_effect

    pair = "|".join(sorted((group, target)))
    return _bounded_clan_effect(
        game,
        "patrol_clan_relations:" + pair,
        value,
        lambda: clan_relations.score(game.clan, group, target),
        30,
        lambda amount: clan_relations.change(game, group, target, amount),
    )


def install(owner, game):
    if owner.__dict__.get("_ww_border_routes_installed", False):
        return
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from scripts.cat.cats import BACKSTORIES, Cat
    from scripts.events_module.event_filters import clan_rank_tags
    from integration.core_features.patrol_choices import (
        apply_outcome_subset,
        choices_for,
    )
    from .patrol_creation import clan_story_tags

    clan_stories = clan_story_tags(BACKSTORIES)

    def fits(patrol, event, site, context):
        residence = context.get("residence")
        if context.get("category") == "date" and not getattr(patrol, "_ww_dream_date", None):
            from .date_scene import fits_time

            if not fits_time(event.patrol_id, getattr(patrol, "_ww_activity_period", None), site):
                return False
        from wilder_worlds_core import coastal_patrols

        coastal = (
            coastal_patrols.authored(event)
            and context["category"] == "clangen"
            and site["category"] == "water"
            and coastal_patrols.context(patrol, game, Cat) is not None
        )
        foundling = (
            event.patrol_id in border_patrol_cast.FOUNDLING_ENCOUNTERS
            and border_patrol_cast.authored(event)
        )
        shipwreck = (
            event.patrol_id == border_patrol_cast.SHIPWRECK
            and border_patrol_cast.authored(event)
        )
        if (
            event.lifegen_cat_constraints
            and not coastal
            and context["category"] not in ("lifegen", "date")
            and not (
                (
                    border_apprentice.authored(event)
                    or border_patrol_cast.authored(event)
                )
                and context["category"] == "clangen"
                and site["category"] == "border"
                and (
                    site.get("kind") == "clan"
                    or shipwreck
                    or foundling
                    and site.get("kind") == "outer"
                )
            )
        ):
            return False
        if not outing_stock(game, event.patrol_id) and all(
            choice.reviewed for choice in choices_for(event)
        ):
            return False
        if event.patrol_id == "life_lead_og1":
            pile = game.clan.freshkill_pile
            if pile is None:
                return False
            pile.update_total_amount()
            if pile.clan_has_enough_food():
                return False
        if (
            context.get("category") == "date"
            and residence
            and residence["kind"] == "outside"
            and event.patrol_id not in OUTSIDER_DATES
        ):
            return False
        if (
            context.get("category") == "lifegen"
            and residence
            and residence["kind"] == "realm"
            and not realm_outing_allowed(
                event.patrol_id,
                residence["group_type"],
                site,
                player_rank=str(context["player_ref"].status.rank),
            )
        ):
            return False
        if (
            event.patrol_id == NURSERY_FRIEND
            and residence
            and residence["kind"] == "foreign"
        ):
            if event.biome != ["any"] and context.get("biome") not in event.biome:
                return False
            event.biome = ["any"]
        former = context.get("former_clan")
        alias = None
        if former and event.patrol_id in FORMER_SCENE_HASHES:
            alias = "c_n" if former[0] == "1" else "o_c_n"
        team = (
            context.get("category") == "clangen"
            and residence
            and residence["kind"] == "foreign"
        )
        cast = text_officials(patrol) or {}
        if team and not clan_rank_tags(event.tags, Cat, clan_group=residence["group"]):
            return False
        return event_fits(
            event,
            site,
            clan_stories=clan_stories,
            residence=residence,
            former_clan_alias=alias,
            resident_team=bool(team),
            herb_habitat=bool(team and context.get("biome")),
            officials=cast,
            date_clan=context.get("category") == "date",
        )

    def text_clan(context):
        former = context.get("former_clan")
        return former[1] if former and former[0] != "1" else context["neighbor"]

    def route(patrol):
        return getattr(patrol, "_ww_territory_route", None)

    original_pool = owner.get_possible_patrols

    @wraps(original_pool)
    def possible(
        patrol, current_season, biome, camp, patrol_type, game_setting_disaster=None
    ):
        context = route(patrol)
        if context is None:
            return original_pool(
                patrol, current_season, biome, camp, patrol_type, game_setting_disaster
            )
        prepare = preparer(context)
        clan, actor = game.clan, game.clan.your_cat
        with pool_reads(prepare, context):
            if context.get("expedition"):
                event = FAMILIES[context["expedition_kind"]]["event"]
                events = patrol.generate_patrol_events([event])
                if delegate := context.get("expedition_delegate"):
                    patrol.chosen_lifegen_cats = [delegate]
                    for encounter in events:
                        encounter.chosen_lifegen_cats = [delegate]
                result = events, []
            elif resident_team(patrol):
                result = original_pool(
                    patrol,
                    current_season,
                    context.get("biome") or biome,
                    "",
                    patrol_type,
                    False,
                )
            else:
                result = original_pool(
                    patrol,
                    current_season,
                    biome,
                    camp,
                    patrol_type,
                    game_setting_disaster,
                )
        if (
            game.clan is not clan
            or game.clan.your_cat is not actor
            or not prepare.__self__.host.same_frame(context["frame"])
        ):
            raise ValueError("The patrol world changed while building its choices.")
        return result

    original_balance = owner.balance_hunting

    @wraps(original_balance)
    def balance(patrol, possible_patrols):
        context = resident_team(patrol)
        if context and not context.get("biome"):
            return possible_patrols
        return original_balance(patrol, possible_patrols)

    from scripts.events_module import filter_random_cats
    from .patrol_actors import install as install_actors, recheck as recheck_actors

    install_actors(filter_random_cats)
    from scripts.events_module.patrol.patrol_outcome import PatrolOutcome
    from .residence_resources import install_outcomes

    install_outcomes(PatrolOutcome, game)
    install_ghost_faith(PatrolOutcome, game)
    install_patrol_care(PatrolOutcome, game)

    def preparer(context):
        key = (
            "personal-prepare"
            if context.get("category") in ("lifegen", "date")
            else "patrol-prepare"
        )
        return game._wilder_worlds_runtime.get("beyond-the-borders." + key)

    original_add = owner.add_patrol_cats

    @wraps(original_add)
    def add(patrol, *args, **kwargs):
        result = original_add(patrol, *args, **kwargs)
        context = route(patrol)
        if context is not None:
            patrol.other_clan = text_clan(context)
            if context.get("expedition"):
                patrol.patrol_leader = next(
                    cat
                    for cat in patrol.patrol_cats
                    if cat.ID == context["expedition_leader"]
                )
        return result

    original_generate = owner.generate_patrol_events

    @wraps(original_generate)
    def generate(patrol, records):
        context = route(patrol)
        if context is None:
            return original_generate(patrol, records)
        if (
            context.get("category") == "date"
            and context["residence"]["kind"] == "realm"
        ):
            records = realm_dates(
                context["residence"]["group_type"],
                shunned=bool(context["player_ref"].status.is_shunned()),
            )
        elif (
            context.get("category") == "lifegen"
            and context["residence"]["kind"] == "realm"
        ):
            player = context["player_ref"]
            player_rank = str(player.status.rank)
            primary = (
                patrol.KIT_LIFEGEN if player_rank == "kitten" else patrol.GEN_LIFEGEN
            )
            records = realm_outings(
                records or (),
                context["residence"]["group_type"],
                context["site"],
                include_local=records is primary,
                shunned=bool(player.status.is_shunned()),
                player_rank=player_rank,
                former=context.get("former_clan"),
                watch=context.get("watch"),
            )
        state = read_route(preparer(context), context)
        result = []
        cast = text_officials(patrol)
        for row, events in generated_records(
            patrol, context, state, records, original_generate
        ):
            for event in events:
                if row.get("brook_poi") is not None:
                    event.brook_poi = row["brook_poi"]
                if cast is not None:
                    pools = available_outcomes(event, cast)
                    if pools is None:
                        continue
                    apply_outcome_subset(event, pools)
                site = context["site"]
                if (
                    event.patrol_id == border_patrol_cast.SHIPWRECK
                    and border_patrol_cast.authored(event)
                    and site.get("kind") != "clan"
                ):
                    apply_outcome_subset(
                        event,
                        {
                            "fail_outcomes": [
                                outcome
                                for outcome in event.fail_outcomes
                                if border_patrol_cast.outcome_role(outcome) != "adult"
                            ]
                        },
                    )
                if (
                    site.get("kind") == "outer"
                    and event.patrol_id in border_patrol_cast.FOUNDLING_ENCOUNTERS
                ):
                    if border_patrol_cast.authored(event):
                        from wilder_worlds_core.border_foundlings import without_handoff

                        without_handoff(event)
                if event.patrol_id in (WARRIOR_MOUSE, DEPUTY_PATROL) and all(
                    choice.reviewed for choice in choices_for(event)
                ):
                    apply_outcome_subset(event, warrior_outcomes(event, site))
                    if event.patrol_id == DEPUTY_PATROL and site.get("kind") == "clan":
                        event.lifegen_cat_constraints = (
                            event.lifegen_cat_constraints
                            | {
                                "r_c:3": {
                                    "rank": ["warrior", "deputy", "leader"],
                                    "group": ["other_clan"],
                                    "ww_border_neighbor": True,
                                }
                            }
                        )
                if event.patrol_id == LEADER_STROLL and all(
                    choice.reviewed for choice in choices_for(event)
                ):
                    neighbor = (
                        site.get("neighbor") if site.get("kind") == "clan" else None
                    )
                    has_leader = (
                        neighbor is not None
                        and official(Cat, game.clan, neighbor, "leader") is not None
                    )
                    apply_outcome_subset(
                        event,
                        leader_stroll_outcomes(
                            event, site, neighboring_leader=has_leader
                        ),
                    )
                    if has_leader:
                        event.lifegen_cat_constraints = (
                            event.lifegen_cat_constraints
                            | {
                                "r_c:1": {
                                    "rank": ["leader"],
                                    "group": ["other_clan"],
                                    "ww_border_neighbor": True,
                                    "ww_office": "leader",
                                }
                            }
                        )
                if event.patrol_id == "life_Med_Guy3" and all(
                    choice.reviewed for choice in choices_for(event)
                ):
                    group = context["residence"]["group"]
                    if site["category"] == "camp" and any(
                        clan_spirit(cat, game.clan, group)
                        for cat in Cat.all_cats.values()
                    ):
                        event.lifegen_cat_constraints = {
                            "r_c:0": {"residence": ["df"], "ww_clan_spirit": True}
                        }
                    else:
                        apply_outcome_subset(
                            event, {"success_outcomes": event.success_outcomes[:2]}
                        )
                watch = context.get("watch")
                if (
                    watch
                    and watch["event"] == STARCLAN_MEDICINE_WATCH
                    and event.patrol_id == STARCLAN_MEDICINE_WATCH
                    and "r_c:2" not in watch["cast"]
                ):
                    apply_outcome_subset(
                        event, {"success_outcomes": event.success_outcomes[:1]}
                    )
                if not fits(patrol, event, site, context):
                    continue
                if event.patrol_id == APPRENTICE_SWIM and beach_shore(site):
                    event.patrol_art = "bch_train_session1"
                if event.patrol_id == UNASSIGNED_APPRENTICE:
                    if not all(choice.reviewed for choice in choices_for(event)):
                        continue
                    indexes = unassigned_apprentice_successes(site)
                    failures = (
                        event.fail_outcomes
                        if site["category"] == "camp"
                        else [event.fail_outcomes[0], event.fail_outcomes[2]]
                    )
                    apply_outcome_subset(
                        event,
                        {
                            "success_outcomes": [
                                event.success_outcomes[index] for index in indexes
                            ],
                            "fail_outcomes": failures,
                        },
                    )
                result.append(event)
        return result

    original_filter = owner._filter_patrols

    @wraps(original_filter)
    def filtered(patrol, events, *args, **kwargs):
        context = route(patrol)
        if context is not None:
            events = [
                event
                for event in events
                if fits(patrol, event, context["site"], context)
            ]
            if not events:
                raise RuntimeError(
                    "No supported patrol event fits this destination and team."
                )
        return original_filter(patrol, events, *args, **kwargs)

    original_setup = owner.setup_patrol

    @wraps(original_setup)
    def setup(patrol, cats, kind):
        context = route(patrol)
        if context is None:
            if switch_get_value(Switch.patrol_category) == "clangen":
                raise RuntimeError("Choose a discovered patrol destination first.")
            return original_setup(patrol, cats, kind)
        if getattr(patrol, "_ww_territory_execution", None) is not None:
            raise ValueError(
                "Choose a new patrol instead of restarting a completed or interrupted one."
            )
        category = context.get("category", "clangen")
        if switch_get_value(Switch.patrol_category) != category:
            raise ValueError(
                "The patrol category changed. Choose the destination again."
            )
        prepare = preparer(context)
        game._wilder_worlds_runtime.get("beyond-the-borders.patrol-flush")()
        host = prepare.__self__.host
        state = read_route(prepare, context)
        if (
            not host.same_frame(context["frame"])
            or state["revision"] != context["revision"]
        ):
            raise ValueError("Territory changed. Choose the patrol destination again.")
        expedition = (
            {
                "expedition": context["expedition"],
                "leader": context["expedition_leader"],
            }
            if context.get("expedition")
            else {}
        )
        arguments = dict(expedition)
        if "activity_period" in context:
            arguments["period"] = context["activity_period"]
        checked = prepare(
            state,
            context["site"]["id"],
            cats,
            category if category != "clangen" else kind,
            **arguments,
        )
        if (
            checked["cat_ids"] != context["cat_ids"]
            or checked["kind"] != context["kind"]
            or checked.get("player_ref") is not context.get("player_ref")
            or checked.get("focal_ref") is not context.get("focal_ref")
            or checked.get("npc_dispatch") != context.get("npc_dispatch")
            or checked.get("biome") != context.get("biome")
            or checked.get("residence") != context.get("residence")
            or checked.get("residence_scope") != context.get("residence_scope")
            or checked.get("former_clan") != context.get("former_clan")
            or checked.get("watch") != context.get("watch")
            or checked.get("expedition_kind") != context.get("expedition_kind")
            or checked.get("expedition_delegate")
            is not context.get("expedition_delegate")
            or checked.get("moonplace_visitors") != context.get("moonplace_visitors")
            or checked.get("activity_period") != context.get("activity_period")
            or checked["site"].get("meeting_clan")
            != context["site"].get("meeting_clan")
            or checked["site"].get("realm_contact")
            != context["site"].get("realm_contact")
            or category == "clangen"
            and kind != context["kind"]
            or category != "clangen"
            and kind not in ("general", "med")
        ):
            raise ValueError("The selected patrol team or type changed.")
        before = {
            key: copy(value) if isinstance(value, (list, dict, set)) else value
            for key, value in vars(patrol).items()
        }
        patrolled, old_patrolled = game.patrolled, list(game.patrolled)
        dated, old_dated = game.dated_cats, list(game.dated_cats)
        categories = switch_get_value(Switch.patrolled)
        old_categories = list(categories)
        used, old_used = owner.used_patrols, list(owner.used_patrols)
        rng = random.getstate()
        saved = switch_get_value(Switch.saved_clan)
        try:
            group = team_group(patrol)
            if group is not None:
                patrol._ww_team_officials = available_officials(Cat, game.clan, group)
            result = original_setup(patrol, cats, kind)
            if not isinstance(result, str) or not result.strip():
                raise ValueError("No opening event was available for this patrol.")
            if not fits(patrol, patrol.patrol_event, context["site"], context):
                raise ValueError(
                    "The selected event does not fit the patrol destination."
                )
            switch_set_value(Switch.saved_clan, False)
            if expedition:
                depart = game._wilder_worlds_runtime.get(
                    "beyond-the-borders.expedition-depart"
                )
                context["expedition_receipt"] = depart(patrol)
            return result
        except BaseException:
            vars(patrol).clear()
            vars(patrol).update(before)
            patrolled[:] = old_patrolled
            game.patrolled = patrolled
            dated[:] = old_dated
            game.dated_cats = dated
            categories[:] = old_categories
            switch_set_value(Switch.patrolled, categories)
            used[:] = old_used
            owner.used_patrols = used
            switch_set_value(Switch.saved_clan, saved)
            random.setstate(rng)
            raise

    original_proceed = owner.proceed_patrol

    @wraps(original_proceed)
    def proceed(patrol, *args, **kwargs):
        context = route(patrol)
        if context is None:
            return original_proceed(patrol, *args, **kwargs)
        path = args[0] if args else kwargs.get("path", "proceed")

        def check():
            prepare = preparer(context)
            host = prepare.__self__.host
            state = read_route(prepare, context)
            site = state["sites"].get(context["site"]["id"])
            if (
                not host.same_frame(context["frame"])
                or site is None
                or not site["discovered"]
                or not site["available"]
                or state.get("residence_scope") != context.get("residence_scope")
                or switch_get_value(Switch.patrol_category)
                != context.get("category", "clangen")
                or site.get("neighbor") != context["site"].get("neighbor")
                or site.get("meeting_clan") != context["site"].get("meeting_clan")
                or site.get("realm_contact") != context["site"].get("realm_contact")
                or patrol.other_clan is not text_clan(context)
                or not fits(patrol, patrol.patrol_event, site, context)
            ):
                raise ValueError("The patrol destination changed before its outcome.")
            if context["neighbor"] is not None and not any(
                c is context["neighbor"]
                for c in clan_relations.groups(game.clan).values()
            ):
                raise ValueError(
                    "The selected neighboring Clan is no longer available."
                )

            if sorted(cat.ID for cat in patrol.patrol_cats) != sorted(
                context["cat_ids"]
            ) or any(
                host.owner.all_cats.get(cat.ID) is not cat for cat in patrol.patrol_cats
            ):
                raise ValueError("The patrol participants changed before its outcome.")
            if context.get("category", "clangen") == "clangen":
                routes = prepare.__self__
                if (
                    routes.current() != context.get("residence")
                    or game.clan.your_cat is not context.get("player_ref")
                    or any(not routes.available_on_patrol(
                        cat, patrol.patrol_cats, context["kind"], context.get("activity_period")
                    ) for cat in patrol.patrol_cats)
                ):
                    raise ValueError(
                        "The Clan or its patrol participants changed before the outcome."
                    )
                if context.get("expedition") and (
                    patrol.patrol_leader.ID != context["expedition_leader"]
                    or patrol.patrol_leader
                    not in eligible_leaders(
                        patrol.patrol_cats, context["expedition_kind"]
                    )
                ):
                    raise ValueError(
                        "The chosen expedition leader is no longer available."
                    )
                if context.get("expedition_kind") in DIPLOMACY_FAMILIES:
                    delegate = context["expedition_delegate"]
                    if patrol.patrol_event.chosen_lifegen_cats != [delegate] or (
                        path != "decline"
                        and not any(
                            delegate is cat
                            for cat in available_delegates(
                                Cat, game.clan, site["neighbor"]
                            )
                        )
                    ):
                        raise ValueError(
                            "The neighboring Clan delegate is no longer available for talks."
                        )
                bound = text_officials(patrol)
                if bound is not None and (
                    names := event_officials(patrol.patrol_event)
                ):
                    current = available_officials(
                        Cat, game.clan, context["residence"]["group"]
                    )
                    if any(current.get(alias) is not bound[alias] for alias in names):
                        raise ValueError(
                            "A Clan official in this encounter is no longer available."
                        )
            if context.get("category") in ("lifegen", "date"):
                if (
                    switch_get_value(Switch.patrol_category) != context["category"]
                    or game.clan.your_cat is not context["player_ref"]
                    or context.get("focal_ref", game.clan.your_cat).ID
                    != context["cat_ids"][0]
                ):
                    raise ValueError(
                        "The player or outing category changed before its outcome."
                    )
                prepare.__self__.recheck(context, patrol.patrol_cats)
                recheck_actors(patrol, host.owner, game)
                event = patrol.patrol_event
                if all(choice.reviewed for choice in choices_for(event)):
                    if path != "decline" and event.patrol_id in PATROL_TREATMENTS:
                        patrol._ww_outing_treatments = outing_treatments(game, patrol)
                    patrol._ww_outing_herb_loss = PATROL_HERB_LOSSES.get(
                        event.patrol_id
                    )

        def execute():
            result = original_proceed(patrol, *args, **kwargs)
            if (getattr(patrol, "_ww_date_scene", None) or {}).get("moment"):
                from .date_scene import conclude
                return conclude(patrol, game.clan.your_cat, result)
            return result

        return game._wilder_worlds_runtime.get("beyond-the-borders.patrol-execute")(
            patrol, path, execute, check
        )

    owner.add_patrol_cats, owner.generate_patrol_events = add, generate
    owner._filter_patrols, owner.setup_patrol, owner.proceed_patrol = (
        filtered,
        setup,
        proceed,
    )
    owner.get_possible_patrols = possible
    owner.balance_hunting = balance
    native_chance = getattr(owner, "_companion_chance", None)
    if native_chance is not None:

        @wraps(native_chance)
        def surveyed_chance(patrol, *args, **kwargs):
            chance, updates, details, context = native_chance(patrol, *args, **kwargs)
            selected = getattr(patrol, "_ww_territory_route", None)
            if selected is not None:
                from .territory_surveys import bonus, chance_adjustment, resource_adjustment

                outcome = args[0] if args else kwargs.get("success_outcome")
                local = resource_adjustment(selected, outcome, patrol.patrol_event, game)
                if local and 0 < chance < 120:
                    local = max(-chance, min(local, 119 - chance))
                    chance += local
                    updates += f"\nSeasonal conditions: {local:+g} chance."
                    context = dict(context, seasonal_conditions=local)
                adjustment = chance_adjustment(
                    chance, bonus(patrol, game, preparer(selected))
                )
                if adjustment:
                    return (
                        chance + adjustment,
                        updates + f"\nRecent route survey: +{adjustment:g} chance.",
                        details,
                        dict(context, territory_survey=adjustment),
                    )
            return chance, updates, details, context

        owner._companion_chance = surveyed_chance
    owner._ww_border_routes_installed = True
