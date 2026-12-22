from importlib import import_module

from integration.quarter_moon.clock import Calendar
from . import register_rules
from .state import living_player_group, read
from .meeting import begin
from .selection import tick
from .social import BORDER_QUARREL
from contextlib import nullcontext
from wilder_worlds_core.foreign_population import established
from wilder_worlds_core.population_transaction import creating, meeting
from wilder_worlds_core.life_events import brook_record_life
from wilder_worlds_core.services import optional_callback, rank, register_optional_callbacks


def settings_mapping():
    return import_module("scripts.clan_package.settings.clan_settings").clan_settings


def adjust(owner, text, **options):
    from scripts.events_module.text_adjust import event_text_adjust

    return event_text_adjust(owner, text, **options)


def _diplomacy_report(game):
    saved = read(game) or {}
    return next(
        (
            row
            for row in reversed(saved.get("reports", ()))
            if row.get("flow_version") == 2
            and row.get("resolved")
            and not row.get("superseded")
            and row.get("phase") in ("completed", "absent")
            and row["moon"] == game.clan.age - 1
            and row["delivery_moon"] == game.clan.age
        ),
        None,
    )


def diplomacy_delegations(game):

    report = _diplomacy_report(game)
    return report["delegations"] if report is not None else None


def _attended_report(game):
    clan = game.clan
    if not Calendar.load(
        clan.age, getattr(clan, "_ww_weekly_clock", None)
    ).moon_boundary:
        return None
    report = _diplomacy_report(game)
    if (
        report is None
        or report["phase"] != "completed"
        or not report["attended"]
        or report.get("mc_id", str(clan.your_cat.ID)) != str(clan.your_cat.ID)
    ):
        return None
    return report


def _attendance(report):
    return {
        group: [
            row for row in rows if row["id"] in report["delegations"].get(group, ())
        ]
        for group, rows in report.get("attendance", {}).items()
    }


def flavor_attendance(game):

    report = _attended_report(game)
    return _attendance(report) if report is not None else {}


def herb_aid_attendance(game):

    clan = game.clan
    if not Calendar.load(
        clan.age, getattr(clan, "_ww_weekly_clock", None)
    ).moon_boundary:
        return None
    report = _diplomacy_report(game)
    if report is None or report.get("selection_committed") is not True:
        return None
    return dict(id=report["id"], moon=report["moon"], attendance=_attendance(report))


def mediator_quarrels(game):

    player = game.clan.your_cat
    group = living_player_group(game)
    current = _attended_report(game)
    if current is None:
        return []
    roster = _attendance(current)
    if not any(
        row["id"] == str(player.ID) and row["role"] == "mediator"
        for row in roster.get(group, ())
    ):
        return []
    local_warriors = {row["id"] for row in roster[group] if row["role"] == "warrior"}
    visitors = {
        row["id"]: other
        for other, rows in roster.items()
        if other != group
        for row in rows
        if row["role"] == "warrior"
    }
    already_spoke = {frozenset(row["ids"]) for row in current.get("social", ())}
    pairs = []
    for previous in reversed(read(game)["reports"]):
        if (
            previous.get("flow_version") != 2
            or previous.get("phase") != "completed"
            or not previous.get("resolved")
            or not previous.get("attended")
            or previous.get("superseded")
            or previous["moon"] >= current["moon"]
            or previous.get("mc_id", str(player.ID)) != str(player.ID)
            or str(player.ID) not in previous["delegations"].get(group, ())
        ):
            continue
        for row in reversed(previous.get("social", ())):
            pair = frozenset(row["ids"])
            if len(pair) != 2 or pair in already_spoke:
                continue
            home = next(iter(pair & local_warriors), None)
            if home is None:
                continue
            visitor = next(iter(pair - {home}))
            foreign = visitors.get(visitor)
            if (
                foreign is None
                or home not in previous["delegations"].get(group, ())
                or visitor not in previous["delegations"].get(foreign, ())
            ):
                continue
            already_spoke.add(pair)
            if row.get("topic") == BORDER_QUARREL:
                pairs.append((home, visitor, foreign))
    return sorted(pairs)


def diplomacy_deaths(game):
    from .death_news import subject

    report = _diplomacy_report(game) or {}
    return {
        (fact["group"], identifier, fact["ww_death_episode"])
        for fact in report.get("facts", ())
        if (identifier := subject(fact)) is not None
        and identifier in fact.get("ids", ())
        and isinstance(fact.get("ww_death_episode"), str)
    }


def diplomacy_knows_death(game, envoy, deceased):
    from .death_news import knowledge_groups, known

    groups = knowledge_groups(deceased, game)
    return known(envoy, deceased, game, groups) and known(
        game.clan.your_cat, deceased, game, groups
    )


def native_symbol(clan):
    from scripts.clan_package.clan_symbols import clan_symbol_sprite

    return clan_symbol_sprite(clan, return_string=True)


def register(core, *, owner, game, rng, event_factory):
    from .company_conversation import register as register_company_conversations

    register_company_conversations(owner, game)
    from scripts.game_structure.constants import DISPLAY_SETTINGS
    from scripts.clan_package.settings.clan_settings import setting_lists
    from .settings import register_ui

    register_ui(DISPLAY_SETTINGS, setting_lists)
    from .grief import install as install_grief_knowledge
    from .death_news import known_episode
    from .medical_lessons import (
        present as medical_present,
        remember as medical_remember,
    )

    install_grief_knowledge(owner, game)
    from scripts.cat.history import History
    from .private_lives import (
        install as install_private_lives,
        start as record_life_loss,
        known_accounts,
        notice_visible,
    )

    install_private_lives(owner, History, game)
    from .import_records import issues
    from .private_deaths import retained_history

    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.import-records",
        lambda cats, *, save_directory=None: issues(
            cats,
            current_moon=game.clan.age,
            current_tick=Calendar.load(
                game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
            ).tick,
            historical_lookup=lambda identifier: retained_history(owner, identifier),
        ),
    )
    register_rules(
        core,
        owner=owner,
        game=game,
        rng=rng,
        event_factory=event_factory,
        record=brook_record_life,
        settings_mapping=settings_mapping,
        text_adjust=adjust,
    )
    from .patrol_agendas import briefing as patrol_briefing
    from .border_orders_ui import controls as border_orders

    register_optional_callbacks(
        game,
        {
            "weekly.activity.briefing.gathering": lambda row: patrol_briefing(
                game, row
            ),
            "gathering.symbol": native_symbol,
            "leader.border_orders": border_orders,
            "native.leader.loss-record": lambda cat, before, after: record_life_loss(
                cat, game, before, after
            ),
            "native.leader.known-losses": lambda leader, recipient: known_accounts(
                owner, game, leader, recipient
            ),
            "native.leader.private-notice-visible": lambda text, marker, recipient: (
                notice_visible(owner, game, text, marker, recipient)
            ),
            "medicine.instruction.present": lambda learner, teacher, identifier: (
                medical_present(owner, game, learner, teacher, identifier)
            ),
            "medicine.instruction.remember": lambda learner, teacher, illness, identifier, text: (
                medical_remember(
                    owner, game, learner, teacher, illness, identifier, text
                )
            ),
            "native.death.known_episode": lambda recipient, cause, tag: known_episode(
                recipient, cause, tag, game
            ),
            "gathering.diplomacy_delegations": lambda: diplomacy_delegations(game),
            "gathering.flavor_attendance": lambda: flavor_attendance(game),
            "gathering.herb_aid_attendance": lambda: herb_aid_attendance(game),
            "gathering.mediator_quarrels": lambda: mediator_quarrels(game),
            "gathering.diplomacy_deaths": lambda: diplomacy_deaths(game),
            "gathering.diplomacy_knows_death": lambda envoy, deceased: (
                diplomacy_knows_death(game, envoy, deceased)
            ),
        },
    )

    def native_begin(*, expected_clan, expected_tick):
        if (
            game.clan is not expected_clan
            or type(expected_tick) is not int
            or tick(game) != expected_tick
        ):
            raise ValueError(
                "The Gathering world changed before participant preparation"
            )
        saved = read(game) or {}
        existing = saved.get("pending") or any(
            row.get("flow_version") == 2 and row.get("moon") == game.clan.age
            for row in saved.get("reports", [])
        )
        settings = settings_mapping()
        duty = None
        if "the-warriors-path" in core.selected:
            duty_provider = core.get("the-warriors-path.duty-active")
            duty = lambda cat, moon: duty_provider(cat, game)

        def start():
            roster = optional_callback(game, "native.gathering.journey-roster")
            with roster() if roster is not None else nullcontext():
                return gather()

        def gather():
            return begin(
                owner,
                game,
                expected_clan=expected_clan,
                expected_tick=expected_tick,
                rng=rng,
                auto=settings.get("auto gathering", False),
                den_choice=settings.get("lead_den_clan_event", {}),
                duty_active=duty,
                text_adjust=adjust,
            )

        actor = game.clan.your_cat
        if existing or actor.dead:
            return start()
        resident = living_player_group(game)
        player_rank = rank(actor)
        # A legacy world can still need new officials. Established Clans
        # only introduce the player to cats who are already on the roster.
        known = all(
            established(game.clan, str(clan.group_ID))
            for clan in game.clan.all_other_clans
        )
        scope = meeting(game, rng) if known else creating(owner, game, rng)
        with scope as lease:
            provider = core.get("core.foreign-population")
            for clan in game.clan.all_other_clans:
                for role in ("leader", "deputy", "medicine cat"):
                    if (
                        role in ("leader", "deputy")
                        and role == player_rank
                        and str(clan.group_ID) == resident
                    ):
                        continue
                    provider(actor, clan, role, 1, owner, game, rng, transaction=lease)
            return start()

    core.provide(
        "echoes-of-the-clans", "echoes-of-the-clans.native-begin-meeting", native_begin
    )
    from .calendar_entry import before_advance, after_advance

    def finish_auto(report):
        settings = settings_mapping()
        if not settings.get("auto gathering", False):
            return report
        from .autoplay import complete

        duty = None
        if "the-warriors-path" in core.selected:
            provider = core.get("the-warriors-path.duty-active")
            duty = lambda cat, moon: provider(cat, game)
        return complete(
            owner,
            game,
            report["id"],
            expected_clan=game.clan,
            expected_tick=tick(game),
            rng=rng,
            settings=settings,
            duty_active=duty,
        )

    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.before-advance",
        lambda *, expected_clan, expected_tick, worker_running: before_advance(
            game,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            worker_running=worker_running,
            begin=native_begin,
            seasonal=settings_mapping().get("seasonal gatherings") is True,
            auto_finish=finish_auto,
            deadline=lambda report: _hearing_deadline(
                owner, game, report, rng, event_factory
            ),
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.after-advance",
        lambda *, expected_clan, expected_tick: _after(
            owner,
            game,
            event_factory,
            expected_clan,
            expected_tick,
        ),
    )


def _hearing_deadline(owner, game, report, rng, event_factory):
    from .deadlines import before_advance
    from wilder_worlds_core.native_hearings import decide_background

    return before_advance(
        owner,
        game,
        report,
        rng=rng,
        event_factory=event_factory,
        decide_background=decide_background,
    )


def _after(owner, game, event_factory, expected_clan, expected_tick):
    from .calendar_entry import after_advance
    from .delivery import _deliver
    from .transaction import changing
    from .private_deaths import _advance
    from .private_lives import _advance as advance_life_news
    from .grief import deliver as deliver_grief

    def deliver_reports():
        # The whole news round rolls back together. Standalone deliveries
        # still take their own snapshot in delivery.deliver.
        return _deliver(owner, game, brook_record_life, event_factory, read(game))

    with changing(owner, game):
        result = after_advance(
            game,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            deliver=deliver_reports,
        )
        result += _advance(owner, game, event_factory=event_factory)
        result += advance_life_news(owner, game, event_factory=event_factory)
        result += deliver_grief(owner, game, event_factory=event_factory)
        return result
