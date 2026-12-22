def register_attendance(core, *, owner, game, rng):
    from .attendance import select

    if (
        not hasattr(owner, "all_cats_list")
        or not callable(getattr(owner, "fetch_cat", None))
        or not callable(getattr(rng, "shuffle", None))
    ):
        raise ValueError(
            "Gathering attendance requires a cat repository and explicit RNG"
        )

    def attendance():
        duty = None
        if "the-warriors-path" in core.selected:
            provider = core.get("the-warriors-path.duty-active")
            duty = lambda cat, moon: provider(cat, game)
        return select(owner, game, rng, duty_active=duty)

    core.provide("echoes-of-the-clans", "echoes-of-the-clans.attendance", attendance)


def register_reports(core, *, owner, game, event_factory, record):
    from .state import read, current
    from .delivery import deliver

    if not callable(event_factory) or not callable(record):
        raise ValueError(
            "Gathering delivery requires explicit native event and history adapters"
        )
    core.provide(
        "echoes-of-the-clans", "echoes-of-the-clans.saved-state", lambda: read(game)
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.current-report",
        lambda identifier=None: current(game, identifier),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.deliver-reports",
        lambda: deliver(owner, game, event_factory=event_factory, record=record),
    )

    def heard_death(listener, subject, episode):
        from .death_news import episode as current_episode
        from .grief import deliver as deliver_grief
        from wilder_worlds_core.conversation_deaths import valid_receipt

        cause = owner.all_cats.get(subject)
        if (
            listener is game.clan.your_cat
            and cause is not None
            and cause.dead
            and current_episode(cause) == episode
            and valid_receipt(listener.history.beginning, listener.ID, episode)
        ):
            return deliver_grief(
                owner,
                game,
                event_factory=event_factory,
                only={episode},
                recipient_ids={listener.ID},
                process_reports=False,
            )
        return []

    core.provide("echoes-of-the-clans", "echoes-of-the-clans.heard-death", heard_death)


def register_news(
    core, *, owner, game, rng, collect_deaths=None, auto_setting, text_adjust
):
    from .news import prepare, announcements
    from .death_news import queue_outsider_death
    from .conversation_news import facts as conversation_facts

    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.conversation-news",
        lambda speaker: conversation_facts(speaker, owner, game),
    )
    if collect_deaths is None:
        from .death_news import collect

        collect_deaths = collect
    if any(
        not callable(adapter) for adapter in (collect_deaths, auto_setting, text_adjust)
    ):
        raise ValueError(
            "Gathering news requires explicit death, preference and text adapters"
        )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.public-facts",
        lambda: prepare(
            owner,
            game,
            auto=auto_setting(),
            rng=rng,
            collect_deaths=collect_deaths,
            text_adjust=text_adjust,
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.queue-foreign-death",
        lambda cat, group: queue_outsider_death(
            owner, game, cat, group, auto=auto_setting()
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.announcements",
        lambda rows, group: announcements(rows, owner, group),
    )


def register_selection(core, *, owner, game, rng, den_choice_setting):
    from .selection import prepare, commit, toggle

    if not callable(den_choice_setting):
        raise ValueError("Gathering selection needs an explicit den-choice adapter")

    def duty():
        if "the-warriors-path" not in core.selected:
            return None
        provider = core.get("the-warriors-path.duty-active")
        return lambda cat, moon: provider(cat, game)

    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.prepare-delegates",
        lambda identifier, *, expected_clan, expected_tick: prepare(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            rng=rng,
            den_choice=den_choice_setting(),
            duty_active=duty(),
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.commit-delegates",
        lambda identifier, *, expected_clan, expected_tick: commit(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            rng=rng,
            den_choice=den_choice_setting(),
            duty_active=duty(),
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.toggle-delegates",
        lambda identifier, mentor, *, expected_clan, expected_tick: toggle(
            owner,
            game,
            identifier,
            mentor,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )


def register_diplomacy(core, *, owner, game, settings_mapping):
    from .diplomacy import choose, commit

    if not callable(settings_mapping):
        raise ValueError(
            "Gathering diplomacy needs an explicit native settings mapping adapter"
        )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.choose-diplomacy",
        lambda identifier, group, action, *, expected_clan, expected_tick: choose(
            owner,
            game,
            identifier,
            group,
            action,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.commit-diplomacy",
        lambda identifier, *, expected_clan, expected_tick: commit(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            settings=settings_mapping(),
        ),
    )


def register_visit_choices(core, *, owner, game, rng, den_choice_setting):
    from .disclosures import prepare, choose
    from .response import resolve
    from .selection import adopt

    if not callable(den_choice_setting):
        raise ValueError("Gathering adoption needs an explicit den-choice adapter")
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.prepare-disclosures",
        lambda identifier, *, expected_clan, expected_tick: prepare(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.choose-disclosure",
        lambda identifier, key, share, *, expected_clan, expected_tick: choose(
            owner,
            game,
            identifier,
            key,
            share,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.respond",
        lambda identifier, action, context=None, *, expected_clan, expected_tick: (
            resolve(
                owner,
                game,
                identifier,
                action,
                expected_clan=expected_clan,
                expected_tick=expected_tick,
                rng=rng,
                context=context,
            )
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.adopt-visit",
        lambda identifier, *, expected_clan, expected_tick: adopt(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            den_choice=den_choice_setting(),
        ),
    )


def register_meetings(
    core, *, owner, game, rng, auto_setting, den_choice_setting, text_adjust
):
    from .meeting import begin

    if any(
        not callable(adapter)
        for adapter in (auto_setting, den_choice_setting, text_adjust)
    ):
        raise ValueError(
            "Gathering creation needs explicit native preference and text adapters"
        )

    def create(*, expected_clan, expected_tick):
        duty = None
        if "the-warriors-path" in core.selected:
            provider = core.get("the-warriors-path.duty-active")
            duty = lambda cat, moon: provider(cat, game)
        return begin(
            owner,
            game,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            rng=rng,
            auto=auto_setting(),
            den_choice=den_choice_setting(),
            duty_active=duty,
            text_adjust=text_adjust,
        )

    core.provide("echoes-of-the-clans", "echoes-of-the-clans.begin-meeting", create)


def register_visit_lifecycle(core, *, owner, game, rng, settings_mapping):
    from .visit import enter, end, finish
    from .conversation import converse

    if not callable(settings_mapping):
        raise ValueError("Gathering visit closure needs the native settings mapping")
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.converse",
        lambda identifier, target, action, *, expected_clan, expected_tick: converse(
            owner,
            game,
            identifier,
            target,
            action,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.enter-visit",
        lambda identifier, *, expected_clan, expected_tick: enter(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.end-visit",
        lambda identifier, *, expected_clan, expected_tick: end(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            rng=rng,
            settings=settings_mapping(),
        ),
    )
    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.finish-visit",
        lambda identifier, *, expected_clan, expected_tick: finish(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )


def register_rules(
    core, *, owner, game, rng, settings_mapping, text_adjust, event_factory, record
):

    if not callable(settings_mapping):
        raise ValueError("Gatherings need explicit native settings")
    auto = lambda: settings_mapping().get("auto gathering", False)
    den = lambda: settings_mapping().get("lead_den_clan_event", {})
    register_attendance(core, owner=owner, game=game, rng=rng)
    register_reports(
        core, owner=owner, game=game, event_factory=event_factory, record=record
    )
    register_news(
        core,
        owner=owner,
        game=game,
        rng=rng,
        auto_setting=auto,
        text_adjust=text_adjust,
    )
    register_selection(core, owner=owner, game=game, rng=rng, den_choice_setting=den)
    register_diplomacy(core, owner=owner, game=game, settings_mapping=settings_mapping)
    register_visit_choices(
        core, owner=owner, game=game, rng=rng, den_choice_setting=den
    )
    register_meetings(
        core,
        owner=owner,
        game=game,
        rng=rng,
        auto_setting=auto,
        den_choice_setting=den,
        text_adjust=text_adjust,
    )
    register_visit_lifecycle(
        core, owner=owner, game=game, rng=rng, settings_mapping=settings_mapping
    )
    from .patrol_agendas import choose as choose_agenda

    core.provide(
        "echoes-of-the-clans",
        "echoes-of-the-clans.choose-patrol-agenda",
        lambda identifier, kind, *, expected_clan, expected_tick: choose_agenda(
            owner,
            game,
            identifier,
            kind,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
        ),
    )
