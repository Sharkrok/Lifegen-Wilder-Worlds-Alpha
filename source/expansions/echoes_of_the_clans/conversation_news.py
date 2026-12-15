from wilder_worlds_core import social_news as news
from .state import read

PREFIXES = {"rank": "role", "litter": "litter", "death": "death"}


def facts(speaker, owner, game):
    saved = read(game)
    if saved is None:
        return []
    result = []
    for report in saved.get("reports", ()):
        when = report.get("created_tick")
        if (
            report.get("flow_version") != 2
            or not report.get("resolved")
            or report.get("visit_version") == 1
            and report.get("phase") not in ("farewell", "completed", "absent")
            or type(when) is not int
            or when // 4 != report["moon"]
            or not 0 <= news.tick(game) - when <= news.MAX_NEWS_AGE
        ):
            continue
        delegations = report["delegations"]
        attendance = report.get("attendance", {})
        if not any(speaker.ID in identifiers for identifiers in delegations.values()):
            continue
        for item in report.get("facts", ()):
            if not isinstance(item, dict) or not isinstance(item.get("key"), str):
                continue
            topic = PREFIXES.get(item["key"].split("|", 1)[0])
            group = item.get("group")
            if (
                topic is None
                or group not in delegations
                or not isinstance(item.get("text"), str)
                or not item["text"]
            ):
                continue
            people = attendance.get(group, ())
            announcer = next(
                (
                    person
                    for role in ("leader", "deputy")
                    for person in people
                    if isinstance(person, dict)
                    and person.get("role") == role
                    and person.get("id") in delegations[group]
                    and isinstance(person.get("name"), str)
                ),
                None,
            )
            if announcer is None:
                continue
            identifiers = item.get("ids")
            if (
                not isinstance(identifiers, list)
                or not identifiers
                or len(set(identifiers)) != len(identifiers)
                or any(
                    not isinstance(i, str) or i not in owner.all_cats
                    for i in identifiers
                )
            ):
                continue
            if not any(
                isinstance(person, dict) and person.get("id") == speaker.ID
                for delegates in attendance.values()
                for person in delegates
            ):
                continue
            source = dict(
                kind="announcement",
                world=str(game.clan.name),
                gathering=report["id"],
                group=group,
                fact=item["key"],
                source_contract=news.seal(dict(fact=item, announcer=announcer)),
                tick=when,
            )
            if topic == "death" and isinstance(item.get("ww_death_episode"), str):
                from wilder_worlds_core.death_record_review import token_subject

                try:
                    subject = token_subject(item["ww_death_episode"])
                except ValueError:
                    continue
                if subject not in identifiers:
                    continue
                source["death"] = dict(
                    subject=subject, episode=item["ww_death_episode"]
                )
            fact = dict(
                schema=1,
                uid=news.seal(source),
                origin=source,
                world=str(game.clan.name),
                kind="announcement",
                private=False,
                tick=when,
                actors=list(dict.fromkeys([announcer["id"], *identifiers])),
                title="News from the Gathering",
                statement="At the Gathering, "
                + announcer["name"]
                + " announced: "
                + item["text"],
                source_text="I was at that Gathering and heard the announcement.",
                chain=[],
                firsthand=True,
                topic=topic,
            )
            if "death" in source:
                fact["death"] = dict(source["death"])
            if news.valid(fact, game, owner):
                result.append(fact)
    return result
