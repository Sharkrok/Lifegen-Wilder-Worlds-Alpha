from html import escape
from .leadership import review_report

KEY = "brook_gatherings"
PHASES = frozenset(
    ("selection", "invitation", "active", "farewell", "completed", "absent")
)
NEWS_HEADING = "Witnessed reports and significant announcements:<br>"
NO_PUBLIC_NEWS = "No new public developments were recorded."


def player_group(report):

    return report.get("player_group", "1")


def living_player_group(game):
    player = game.clan.your_cat
    if player is None or player.dead or player.status.is_outsider:
        return None
    group = str(player.status.group_ID)
    if group == "1" or any(
        str(clan.group_ID) == group for clan in game.clan.all_other_clans
    ):
        return group
    return None


def news_summary(report):

    from wilder_worlds_core.gathering_privacy import summary as public_summary

    summary = public_summary(report).removeprefix(
        "Select a Clan symbol below to see its attending cats and their roles.<br><br>"
    )
    if summary == NEWS_HEADING.removesuffix("<br>"):
        summary = NEWS_HEADING + NO_PUBLIC_NEWS
    verdict = report.get("hearing_outcome")
    if verdict:
        summary += "<br><br>" + escape(verdict)
    return summary


def operational_summary(report):

    from wilder_worlds_core.gathering_privacy import visible_facts

    requests = {}
    found = {}
    for fact in visible_facts(report):
        if not isinstance(fact, dict):
            continue
        key, text = fact.get("key"), fact.get("text")
        if (
            isinstance(key, str)
            and key.startswith(("expedition|", "expedition-commission|"))
            and isinstance(text, str)
            and text
        ):
            target = requests if key.startswith("expedition-commission|") else found
            target.setdefault(key, text)
    if report.get("hearing_outcome"):
        found["hearing"] = report["hearing_outcome"]
    for note in report.get("agenda_updates", ()):
        if isinstance(note, dict) and isinstance(note.get("text"), str) and note["text"]:
            found.setdefault(("agenda", note["text"]), note["text"])
    sections = ["<b>Expedition</b><br>" + escape(text) for text in requests.values()]
    sections.extend(escape(text) for text in found.values())
    return "<br><br>".join(sections)


def _moon(value, current):
    if type(value) is not int or not 0 <= value <= current:
        raise ValueError("The saved Gathering date needs review")


def review(value, current, player_id):
    if not isinstance(value, dict) or not isinstance(value.get("reports", []), list):
        raise ValueError("The saved Gathering state needs review")
    if any(key in value for key in ("schema", "version")):
        raise ValueError("Unsupported Gathering state version")
    if "auto" in value and type(value["auto"]) is not bool:
        raise ValueError("The saved Gathering preference needs review")
    identities = set()
    reports = value.get("reports", [])
    for row in reports:
        if not isinstance(row, dict):
            raise ValueError("The saved Gathering report needs review")

        if "flow_version" not in row:
            continue
        if type(row["flow_version"]) is not int or row["flow_version"] != 2:
            raise ValueError("Unsupported Gathering flow version")
        identifier = row.get("id")
        if (
            not isinstance(identifier, str)
            or not identifier
            or identifier in identities
        ):
            raise ValueError("The saved Gathering report identity needs review")
        identities.add(identifier)
        _moon(row.get("moon"), current)
        if (
            type(row.get("delivery_moon")) is not int
            or row["delivery_moon"] < row["moon"]
        ):
            raise ValueError("The saved Gathering delivery date needs review")
        if any(
            type(row.get(key)) is not bool
            for key in ("attended", "resolved", "delivered")
        ):
            raise ValueError("The saved Gathering outcome needs review")
        if row["delivered"] and not row["resolved"]:
            raise ValueError("An unresolved Gathering was marked delivered")
        if not isinstance(row.get("summary"), str) or not isinstance(
            row.get("delegations"), dict
        ):
            raise ValueError("The saved Gathering report contents need review")
        if "hearing_outcome" in row and (
            not row["resolved"]
            or not isinstance(row["hearing_outcome"], str)
            or not row["hearing_outcome"]
        ):
            raise ValueError("The saved Gathering hearing outcome needs review")
        members = set()
        for group, ids in row["delegations"].items():
            if (
                not isinstance(group, str)
                or not group
                or not isinstance(ids, list)
                or any(not isinstance(i, str) or not i or i in members for i in ids)
                or len(set(ids)) != len(ids)
            ):
                raise ValueError("The saved Gathering delegation needs review")
            members.update(ids)
        if "player_group" in row:
            group = row["player_group"]
            if group is not None and (
                not isinstance(group, str) or group not in row["delegations"]
            ):
                raise ValueError("The saved Gathering player Clan needs review")
            if row["attended"] and row.get("mc_id", player_id) not in row[
                "delegations"
            ].get(group, []):
                raise ValueError(
                    "The saved Gathering player is missing from their delegation"
                )
        review_report(row)
        if "visit_version" in row and (
            type(row["visit_version"]) is not int or row["visit_version"] != 1
        ):
            raise ValueError("Unsupported Gathering visit version")
        if "mc_id" in row and (not isinstance(row["mc_id"], str) or not row["mc_id"]):
            raise ValueError("The saved Gathering player identity needs review")
        if "phase" in row and row["phase"] not in PHASES:
            raise ValueError("Unsupported Gathering visit phase")
        if "retained_visit" in row:
            origin = row["retained_visit"]
            if (
                not isinstance(origin, dict)
                or set(origin) != {"schema", "moon"}
                or type(origin["schema"]) is not int
                or origin["schema"] != 1
                or type(origin["moon"]) is not int
                or origin["moon"] != row["moon"]
                or row.get("visit_version") != 1
                or row.get("selection_committed") is not True
            ):
                raise ValueError("Unsupported retained Gathering visit origin")
        for flag in ("selection_pending", "selection_committed", "diplomacy_committed"):
            if flag in row and type(row[flag]) is not bool:
                raise ValueError("The saved Gathering selection flag needs review")
        if "disclosures" in row or "shared_disclosures" in row:
            from .disclosures import review as review_disclosures

            review_disclosures(row)
        receipts = set()
        if not isinstance(row.get("player_interactions", []), list):
            raise ValueError("Saved Gathering conversations need review")
        for exchange in row.get("player_interactions", []):
            if (
                not isinstance(exchange, dict)
                or any(key in exchange for key in ("schema", "version"))
                or exchange.get("action") not in ("talk", "flirt", "insult")
                or not isinstance(exchange.get("ids"), list)
                or len(exchange["ids"]) != 2
                or any(
                    not isinstance(identifier, str) or identifier not in members
                    for identifier in exchange["ids"]
                )
                or exchange["ids"][0] == exchange["ids"][1]
                or not isinstance(exchange.get("text"), str)
            ):
                raise ValueError("Unsupported saved Gathering conversation")
            receipt = tuple(exchange["ids"]) + (exchange["action"],)
            if receipt in receipts:
                raise ValueError("Duplicate saved Gathering conversation")
            receipts.add(receipt)
        if "medical_lessons" in row:
            from .medical_lessons import review as review_medical_lessons

            review_medical_lessons(row, current)
        for key in ("social", "life_events"):
            if not isinstance(row.get(key, []), list):
                raise ValueError("The saved Gathering events need review")
            for event in row.get(key, []):
                if (
                    not isinstance(event, dict)
                    or not isinstance(event.get("text"), str)
                    or not isinstance(event.get("ids"), list)
                    or any(not isinstance(i, str) or not i for i in event["ids"])
                    or key == "life_events"
                    and not isinstance(event.get("kind"), str)
                ):
                    raise ValueError("The saved Gathering event needs review")
    pending = value.get("pending")
    if pending is not None:
        if not isinstance(pending, dict):
            raise ValueError("The saved Gathering choice needs review")
        _moon(pending.get("moon"), current)
        matches = (
            [row for row in reports if row.get("id") == pending["report_id"]]
            if "report_id" in pending
            else [row for row in reports if row.get("moon") == pending["moon"]]
        )
        if len(matches) != 1 or matches[0].get("moon") != pending["moon"]:
            raise ValueError("The pending Gathering report is missing or ambiguous")
        if matches[0].get("mc_id", player_id) != player_id:
            raise ValueError("The pending Gathering belongs to another player")
    if "patrol_agendas" in value or any("agenda_prepared" in row for row in reports):
        from .patrol_agendas import review as review_agendas

        review_agendas(value, current)
    return value


def read(game):
    player = game.clan.your_cat
    beginning = player.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        raise ValueError("The player history needs review")
    if beginning is None or KEY not in beginning:
        return None
    return review(beginning[KEY], game.clan.age, str(player.ID))


def ensure(game, *, auto):
    if type(auto) is not bool:
        raise ValueError("Gathering auto preference must be explicit")
    value = read(game)
    if value is None:
        if game.clan.your_cat.history.beginning is None:
            game.clan.your_cat.history.beginning = {}
        value = {"auto": auto, "reports": [], "last_optional_attendance": -100}
        game.clan.your_cat.history.beginning[KEY] = value
    value["auto"] = auto
    value.setdefault("reports", [])
    value.setdefault("last_optional_attendance", -100)
    return value


def current(game, identifier=None):
    value = read(game)
    if value is None:
        return None
    reports = value.get("reports", [])
    if identifier is not None:
        return next((row for row in reports if row.get("id") == identifier), None)
    pending = value.get("pending")
    if pending:
        if "report_id" in pending:
            return next(row for row in reports if row.get("id") == pending["report_id"])
        return next(row for row in reports if row.get("moon") == pending["moon"])
    return reports[-1] if reports else None
