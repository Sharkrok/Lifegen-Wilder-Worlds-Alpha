from .state import (
    NEWS_HEADING,
    NO_PUBLIC_NEWS,
    read,
    ensure,
    current,
    living_player_group,
)
from .attendance import select, explain_absences
from .news import prepare as public_facts, announcements
from .death_news import collect as collect_deaths
from .territorial import (
    patrol_news as read_patrol_news,
    mark_reported,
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
    with changing(owner, game, rng=rng):
        report = _begin(
            owner,
            game,
            rng,
            auto=auto,
            den_choice=den_choice,
            duty_active=duty_active,
            text_adjust=text_adjust,
        )
        read(game)
        return report


def _begin(owner, game, rng, *, auto, den_choice, duty_active, text_adjust):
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
        collect_deaths=collect_deaths,
        text_adjust=text_adjust,
    )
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
    agreements = state.setdefault("agreements", [])
    for row in state.get("patrol_reports", []):
        if row.get("reported_at") != moon:
            continue
        for threat in row.get("threats", []):
            key = row["id"] + "|" + threat["species"]
            if "confirmed eliminated" != threat["status"] and (
                not any((a["key"] == key for a in agreements))
            ):
                agreements.append(
                    {
                        "key": key,
                        "species": threat["species"],
                        "territory": row["territory"],
                        "since": moon,
                        "until": moon + 3,
                        "groups": list(labels),
                    }
                )
    active = [a for a in agreements if a["until"] >= moon]
    if active:
        lines.append(
            "Diplomatic follow-through:<br>"
            + html.escape(
                "The Clans agree to exchange new sightings. Unresolved warnings remain open: "
                + ", ".join((a["species"] + " in " + a["territory"] for a in active))
                + ". No fresh sighting or elimination is implied."
            )
        )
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
    )
    return report
