from wilder_worlds_core import social_news as news
from wilder_worlds_core.gathering_privacy import visible_facts
from .state import read

PREFIXES = {"rank": "role", "litter": "litter", "death": "death"}


def audience(report):
    # A place in the proposed delegation isn't proof the cat went.
    # Check the final roll for that same Clan, even if the cat has moved since.
    attendance = report.get("attendance")
    if not isinstance(attendance, dict):
        return []
    heard = {}
    for group, delegates in report["delegations"].items():
        people = attendance.get(group)
        if not isinstance(people, list):
            continue
        for person in people:
            if not isinstance(person, dict):
                continue
            identifier = person.get("id")
            if identifier in delegates:
                heard[identifier] = None
    return list(heard)


def announced_cause(report, item, announcer):
    """Only the decision for this death and this speaker can supply an answer."""
    key = item["key"] + "|cause"
    if key not in (report.get("shared_disclosures") or ()):
        return None
    rows = [row for row in report.get("disclosures", ())
            if isinstance(row, dict) and row.get("key") == key]
    if len(rows) != 1:
        return None
    row = rows[0]
    if (row.get("speaker_id") != announcer["id"] or row.get("kind") != "death_cause"
            or row.get("decision") != "shared"):
        return None
    text = row.get("text")
    name = item["text"].removesuffix(" has died.")
    if isinstance(text, str) and name and text.startswith(name + " died from ") and text.endswith("."):
        return text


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
            or report.get("superseded")
            or report.get("selection_pending")
            or report.get("visit_version") == 1
            and report.get("phase") not in ("farewell", "completed", "absent")
            or type(when) is not int
            or when // 4 != report["moon"]
            or not 0 <= news.tick(game) - when <= news.MAX_NEWS_AGE
        ):
            continue
        delegations = report["delegations"]
        attendance = report.get("attendance", {})
        listeners = audience(report)
        if speaker.ID not in listeners:
            continue
        # Conversations and the Gathering bulletin share the same privacy rules.
        rows = [item for item in report.get("facts", ()) if isinstance(item, dict)]
        for item in visible_facts(dict(report, facts=rows)):
            if not isinstance(item.get("key"), str):
                continue
            topic = PREFIXES.get(item["key"].split("|", 1)[0])
            group = item.get("group")
            if (
                topic is None
                or not isinstance(group, str)
                or group not in delegations
                or not isinstance(item.get("text"), str)
                or not item["text"]
            ):
                continue
            people = attendance.get(group, ())
            if not isinstance(people, list):
                continue
            announcer = next(
                (
                    person
                    for role in ("leader", "deputy")
                    for person in people
                    if isinstance(person, dict)
                    and person.get("role") == role
                    and person.get("id") in delegations[group]
                    and isinstance(person.get("name"), str)
                    and person["name"].strip()
                ),
                None,
            )
            if announcer is None:
                continue
            identifiers = item.get("ids")
            if (
                not isinstance(identifiers, list)
                or not identifiers
                or any(not isinstance(i, str) or i not in owner.all_cats for i in identifiers)
                or len(set(identifiers)) != len(identifiers)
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
            speaking = speaker.ID == announcer["id"]
            labels = report.get("labels")
            clan = labels.get(group) if isinstance(labels, dict) else None
            if not isinstance(clan, str) or not clan.strip():
                clan = None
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
                statement=(
                    "I told the Clans at the Gathering. " + item["text"]
                    if speaking
                    else f"At the Gathering, {announcer['name']} announced: " + item["text"]
                ),
                source_text=(
                    "I was the one who told the other Clans."
                    if speaking
                    else f"I heard {announcer['name']} say it at the Gathering."
                ),
                witnesses=list(listeners),
                announcer=announcer["id"],
                announcement=item["text"],
                announced_by=announcer["name"],
                announcing_clan=clan,
                chain=[],
                firsthand=True,
                topic=topic,
            )
            if topic == "litter":
                from .news import announcement_names

                names = announcement_names(item, owner.all_cats)
                fact["litter_size"] = len(identifiers)
                fact["actors"].extend(i for i in names if i in owner.all_cats and i not in fact["actors"])
                fact["account_names"] = {announcer["id"]: announcer["name"], **names}
            if "death" in source:
                fact["death"] = dict(source["death"])
                if cause := announced_cause(report, item, announcer):
                    fact["public_cause"] = cause
            if news.valid(fact, game, owner):
                result.append(fact)
    return result
