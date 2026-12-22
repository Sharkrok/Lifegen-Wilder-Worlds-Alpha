from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.omen_consultations import fact
from . import records, knowledge_sharing


def sources(speaker, owner, game):
    if (
        owner.all_cats.get(speaker.ID) is not speaker
        or speaker.dead
        or getattr(speaker, "faded", False)
    ):
        return []
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    state = records.read(
        tuple(owner.all_cats.values()), str(game.clan.name), clock.moon
    )
    knowledge_sharing.validate(state, clock.moon, tick=clock.tick)
    result = []
    arcs = [*state["completed"], *([state["active"]] if state["active"] else [])]
    for arc in arcs:
        started = arc.get("ww_started_tick")
        if (
            type(started) is not int
            or not 0 <= clock.tick - started <= 12
            or speaker.ID not in arc.get("original_receivers", ())
        ):
            continue

        for index, entry in enumerate(arc["journal"]):
            old_name = entry.get("names", {}).get(speaker.ID)
            if not isinstance(old_name, str):
                continue
            expected = (
                old_name
                + ' receives a dream from StarClan: "'
                + arc["quest"]["omen"]
                + '" The meaning is uncertain, but the signs point toward '
                + arc["quest"]["destination"]
                + "."
            )
            if (
                entry.get("kind") == "prophecy"
                and entry.get("ids") == [speaker.ID]
                and entry.get("moon") == arc["started"]
                and entry.get("text") == expected
            ):
                result.append(
                    fact(
                        speaker.ID,
                        str(game.clan.name),
                        started,
                        "dream",
                        arc["quest"]["omen"],
                        dict(
                            provider="beneath-silverpelt",
                            arc=arc["id"],
                            journal_entry=index,
                            originator=speaker.ID,
                            method="received dream",
                        ),
                        private=True,
                        firsthand=True,
                    )
                )
                break
    for report in state.get(knowledge_sharing.FIELD, ()):
        if (
            speaker.ID not in report["recipients"]
            or not report["key"].startswith("lie|")
            or not 0 <= clock.tick - report["tick"] <= 12
        ):
            continue
        _, original = knowledge_sharing.source(
            state, report["arc"], report["key"], report["speaker"], clock.moon
        )
        if report["speaker"] not in owner.all_cats:
            continue

        result.append(
            fact(
                speaker.ID,
                str(game.clan.name),
                report["tick"],
                "report",
                original["description"],
                dict(
                    provider="beneath-silverpelt",
                    arc=report["arc"],
                    report=report["id"],
                    observation=report["key"],
                    originator=report["speaker"],
                    original_tick=report.get("discovered_tick"),
                    method="received sign report",
                ),
                private=True,
                firsthand=False,
            )
        )
    return result
