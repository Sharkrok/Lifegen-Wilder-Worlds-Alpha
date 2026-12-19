from .history import brook_life_category, brook_life_history_text


def register_lifespan(core, *, rng):
    if not callable(getattr(rng, "random", None)) or not callable(
        getattr(rng, "randint", None)
    ):
        raise ValueError("Lifespan registration needs explicit randomness adapters")
    from .lifespan import (
        AGE_RANGES,
        MAX_MOONS,
        age_band,
        at_cap,
        generated_age,
        monthly_old_age_probability,
        retirement_due,
    )

    for name, provider in (
        ("age-band", age_band),
        ("age-ranges", lambda: AGE_RANGES),
        ("maximum-age", lambda: MAX_MOONS),
        ("at-lifespan-cap", at_cap),
        ("old-age-probability", monthly_old_age_probability),
        ("generated-age", lambda band: generated_age(band, rng)),
        (
            "retirement-due",
            lambda cat: retirement_due(
                cat.moons,
                str(cat.status.rank),
                rng,
                has_apprentices=bool(cat.apprentice),
                no_retire=cat.no_retire,
                dead=cat.dead,
            ),
        ),
    ):
        core.provide("a-thousand-moons", "a-thousand-moons." + name, provider)


def register_history(core, *, owner):
    if not callable(getattr(owner, "fetch_cat", None)):
        raise ValueError("History views require a cat lookup adapter")
    core.provide(
        "a-thousand-moons",
        "a-thousand-moons.history-text",
        lambda cat, category="major", *, viewer=None: brook_life_history_text(
            cat, category, owner=owner, viewer=viewer
        ),
    )
    core.provide(
        "a-thousand-moons", "a-thousand-moons.history-category", brook_life_category
    )


def register_import_review(core, *, game=None):
    from .import_records import issues
    from .event_records import recognized_for_game

    core.provide(
        "a-thousand-moons",
        "a-thousand-moons.event-fields",
        lambda record: recognized_for_game(record, game),
    )
    if game is None:
        provider = issues
    else:
        from integration.quarter_moon.clock import Calendar

        provider = lambda cats, *, save_directory=None: issues(
            cats,
            save_directory=save_directory,
            current_tick=Calendar.load(
                game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
            ).tick,
        )
    core.provide("a-thousand-moons", "a-thousand-moons.import-records", provider)
