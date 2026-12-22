from .state import (
    NEWS_HEADING,
    NO_PUBLIC_NEWS,
    read,
    ensure,
    current,
    living_player_group,
)
from wilder_worlds_core.gathering_privacy import needs_speaker
from .attendance import select, explain_absences
from .news import prepare as public_facts, announcements
from .death_news import collect as collect_deaths
from .territorial import (
    patrol_news as read_patrol_news,
    mark_reported,
    share_warnings,
    ambient as ambient_rules,
)
from .leadership import record_absences
from .social import social
from .disclosures import _prepare as prepare_disclosures
from .selection import tick, prepare as prepare_delegates, adopt
from .transaction import changing


def _adopt(report, owner, game, den_choice):
    return adopt(
        owner,
        game,
        report["id"],
        expected_clan=game.clan,
        expected_tick=tick(game),
        den_choice=den_choice,
    )


def begin(
    owner,
    game,
    *,
    expected_clan,
    expected_tick,
    rng,
    auto,
    den_choice=None,
    duty_active=None,
    text_adjust=None,
):
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
    ):
        raise ValueError("The active Gathering world changed")
    player = game.clan.your_cat
    if player is None or owner.all_cats.get(str(player.ID)) is not player:
        raise ValueError("Gathering creation needs the current registered player")
    with changing(owner, game, rng=rng) as check_world:
        report = _begin(
            owner,
            game,
            rng,
            auto=auto,
            den_choice=den_choice,
            duty_active=duty_active,
            text_adjust=text_adjust,
            check_world=check_world,
        )
        read(game)
        return report


def _begin(owner, game, rng, *, auto, den_choice, duty_active, text_adjust, check_world):
    import html

    state = ensure(game, auto=auto)
    moon = game.clan.age
    if state.get("pending"):
        return _adopt(current(game), owner, game, den_choice)
    existing = next(
        (
            r
            for r in state["reports"]
            if r.get("flow_version") == 2 and r["moon"] == moon
        ),
        None,
    )
    if existing:
        return _adopt(existing, owner, game, den_choice)
    from .patrol_evidence import collect as collect_patrols

    collect_patrols(game, state, moon)
    mc = game.clan.your_cat
    attendance, labels, logos, selection = select(
        owner, game, rng, duty_active=duty_active
    )
    resident = living_player_group(game)
    attends = any(row["id"] == str(mc.ID) for row in attendance.get(resident, []))
    facts = public_facts(
        owner,
        game,
        auto=auto,
        rng=rng,
        collect_deaths=lambda owner, game: collect_deaths(owner, game, check_world=check_world),
        check_world=check_world,
        text_adjust=text_adjust,
    )
    # A cough warning or cause of death belongs in Share news. A leader
    # who keeps quiet shouldn't be contradicted by the automatic bulletin.
    deaths = {str(cat.ID) for cat in owner.all_cats_list if cat.dead}
    facts = [fact for fact in facts if not needs_speaker(fact, deaths)]
    patrol_news = read_patrol_news(game, moon, attendance=attendance, labels=labels)
    lines = []
    for group in labels:
        leader = next(
            (c["name"] for c in attendance[group] if c["role"] == "leader"),
            next(
                (
                    c["name"] + " (deputy, speaking for the Clan)"
                    for c in attendance[group]
                    if c["role"] == "deputy"
                ),
                None,
            ),
        )
        news = [f["text"] for f in facts if f["group"] == group]
        if news:
            heading = (
                leader + " announces:"
                if leader
                else labels[group]
                + (" delegates announce:" if attendance[group] else " news:")
            )
            lines.append(
                html.escape(heading)
                + "<br>"
                + "<br>".join(
                    (html.escape(x) for x in announcements(news, owner, group))
                )
            )
    lines.extend(patrol_news)
    ambient = ambient_rules(game, state, moon, rng)
    ident = str(moon) + "|" + str(len(state["reports"]))
    report = {
        "id": ident,
        "created_tick": tick(game),
        "flow_version": 2,
        "moon": moon,
        "delivery_moon": moon + 1,
        "attended": attends,
        "attendance": attendance,
        "delegations": {g: [c["id"] for c in cs] for g, cs in attendance.items()},
        "labels": labels,
        "logos": logos,
        "facts": facts,
        "ambient": ambient,
        "resolved": not attends,
        "outcome": "",
        "delivered": False,
    }
    report["player_group"] = resident
    report["selection"] = selection
    report["patrol_news"] = patrol_news
    from .gathering_observations import connections

    report["seating_connections"] = connections(owner, game, report)
    report["summary"] = NEWS_HEADING
    if ambient:
        lines.append(
            "Seasonal and territorial agreements:<br>"
            + "<br>".join(html.escape(x["text"]) for x in ambient)
        )
    state["reports"].append(report)
    lines.extend(explain_absences(owner, game, report, duty_active=duty_active))
    mark_reported(game, moon, attendance=attendance, labels=labels)
    lines.extend(record_absences(owner, game, state, report))
    if str(mc.ID) not in selection.get(report["player_group"], {}).get("authority", []):
        social(owner, game, report, rng)
    warning = share_warnings(state, report)
    if warning:
        lines.append(warning)
    report["summary"] += "<br><br>".join(lines) or NO_PUBLIC_NEWS
    if attends:
        contacts = [
            i
            for g, ids in report["delegations"].items()
            if g != report["player_group"]
            for i in ids
        ]
        state["pending"] = {
            "moon": moon,
            "report_id": ident,
            "contact_id": rng.choice(contacts) if contacts else None,
            "choices": ["listen", "mediate", "speak", "auto"],
        }
    prepare_disclosures(report, owner, game)
    prepare_delegates(
        owner,
        game,
        report["id"],
        expected_clan=game.clan,
        expected_tick=tick(game),
        rng=rng,
        den_choice=den_choice,
        duty_active=duty_active,
        check_world=check_world,
    )
    return report
