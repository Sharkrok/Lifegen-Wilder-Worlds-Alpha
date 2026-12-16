from copy import deepcopy

from wilder_worlds_core.patrol_evidence import FIELD, PRIVATE_VISITS, review as review_source, signature
from wilder_worlds_core.patrol_predators import LOCAL_BORDER_INTROS
from wilder_worlds_core import border_accounts, rogue_tracks
from wilder_worlds_core.rogue_track_sources import specification, VARIANTS, STATES
from .patrol_report_content import (
    REVIEWED, DISCOVERIES, NEIGHBOR_TERRITORY, SCENT_NEWS, training_accident,
)
from . import border_findings
from .territory_records import review
from .territorial import public_outcome


ROGUE_ENDINGS = frozenset(
    signature(ending["text"]) for ending in VARIANTS if ending["mode"] == "rogue"
)


def _border_encounter(game, record, source):
    encounter = record["patrol"].get(rogue_tracks.FIELD)
    if encounter is None:
        return None
    try:
        rogue_tracks.validate(encounter)
    except (ValueError, TypeError, KeyError):
        return None

    route = encounter["source"]
    if (
        encounter["uid"] != record["uid"]
        or encounter["world"] != str(game.clan.name)
        or encounter["group"] != source["group"]
        or encounter["tick"] != 4 * source["moon"] + source["week"]
        or set(encounter["people"]) != {cat["id"] for cat in source["participants"]}
        or route["event"] != source["patrol_id"]
        or source["path"] != "proceed"
        or type(source["success"]) is not bool
        or route["bank"] != ("success_outcomes" if source["success"] else "fail_outcomes")
    ):
        return None
    ending = specification(route["event"], route["bank"], route["index"])
    if not ending or signature(ending["text"]) != source["source_contract"]:
        return None

    # Knowing the name today doesn't tell us who knew it on patrol.
    witnesses = [encounter["recognition"][cat] for cat in source["witnesses"]]
    if any(cat["named"] for cat in witnesses):
        visitor = encounter["subject_name"]
    elif any(cat["recognized"] for cat in witnesses):
        visitor = "a rogue with a familiar scent"
    else:
        visitor = "an unfamiliar rogue"

    # A successful patrol can still lose the trail. Use the actual ending
    # to tell the other Clans whether anyone saw the rogue leave.
    if route["status"] == "A":
        return f"The patrol saw {visitor} cross back over the border."
    if route["status"] == "P":
        if ending["victim"]:
            return (
                f"A patrol member was hurt in a clash with {visitor}. "
                "The rogue disappeared into cover and may still be nearby."
            )
        return (
            f"The patrol followed the trail to {visitor}. "
            "No one saw the rogue leave our territory."
        )
    return None


def collect(game, state, moon):
    journal = getattr(game.clan, "_ww_journal", None)
    if journal is None or journal.error:
        return
    retained = {row["id"] for row in state.get("patrol_reports", [])}
    additions = []
    with journal.lock:
        records = tuple(journal.records.values())
        for record in records:
            patrol = record.get("patrol", {})
            source = patrol.get(FIELD)
            if not isinstance(source, dict) or source.get("schema") != 1:
                continue
            review_source(source)
            identifier = "journal|" + record["uid"]
            if (
                identifier in retained
                or source["moon"] > moon
                or source.get("public") is not True
                or source["patrol_id"] in PRIVATE_VISITS
                or border_accounts.private(source)
            ):
                continue
            if (
                source.get("patrol_id") != patrol.get("id")
                or source.get("path") != patrol.get("path")
                or source.get("success") != patrol.get("success")
            ):
                raise ValueError("Saved patrol outcome identity needs review")
            effects = deepcopy(source["effects"])
            topics = set()
            if any(effects.get(key) for key in ("dead_cats", "lost_cats", "injury")):
                topics.add("health")
            if effects.get("new_cat"):
                topics.add("outsiders")
            if any(effects.get(key) for key in ("prey", "herbs", "gathered")):
                topics.add("resources")
            if effects.get("other_clan_rep"):
                topics.add("diplomacy")
            contract = (source["patrol_id"], source["source_contract"])
            authored_topics = DISCOVERIES.get(contract, ())
            annotation = REVIEWED.get(contract, ())
            local_intro = LOCAL_BORDER_INTROS.get(source["patrol_id"])
            if local_intro and source.get("intro_contract") != local_intro:
                annotation = ()
                authored_topics = ()
            account = public_outcome(source)
            encounter = border_accounts.account(source)
            if encounter:
                authored_topics, account = encounter
            # A routine visit can answer a request without making Clan news.
            finding = border_findings.finding(source)
            border_kind = None
            if finding:
                border_kind, account, authored_topics = finding
            accident = training_accident(source)
            if accident:
                account = accident
                authored_topics = ("territory", "hazard", "training")
            crossed = False
            if local_intro and source.get("intro_contract") == local_intro:
                trail = SCENT_NEWS.get(source["source_contract"])
                if trail:
                    authored_topics, brief, crossed = trail
                    neighbor = source.get("neighbor")
                    other = (
                        neighbor["name"].removesuffix("Clan") + "Clan"
                        if neighbor else "a neighboring Clan"
                    )
                    account = source.get("public_outcome") or brief.format(neighbor=other)
            if rogue_tracks.FIELD in patrol or (
                source["patrol_id"] in STATES and source["source_contract"] in ROGUE_ENDINGS
            ):
                encounter = _border_encounter(game, record, source)
                if encounter is None:
                    continue
                authored_topics = ("territory", "outsiders")
                account = source.get("public_outcome") or encounter
            topics.update(authored_topics)
            territory = source["territory"]
            if contract in NEIGHBOR_TERRITORY:
                if source.get("intro_contract") != NEIGHBOR_TERRITORY[contract]:
                    annotation = ()
                else:
                    crossed = True
                    topics.add("diplomacy")
            if crossed:
                neighbor = source.get("neighbor")
                territory = (
                    neighbor["name"].removesuffix("Clan") + "Clan territory"
                    if neighbor
                    else "Neighboring Clan territory"
                )
            threats = [
                dict(species=species, status=status) for species, status in annotation
            ]
            if threats:
                topics.add("predator")
            additions.append(
                dict(
                    id=identifier,
                    moon=source["moon"],
                    week=source["week"],
                    group=source["group"],
                    clan=source["clan"],
                    territory=territory,
                    season=source["season"],
                    patrol_id=source["patrol_id"],
                    leader_id=source["leader_id"],
                    participants=deepcopy(source["participants"]),
                    outcome=account,
                    consequences=source["consequences"],
                    success=source["success"] is True,
                    antagonized=source["path"] == "antag",
                    public=True,
                    topics=sorted(topics),
                    effects=effects,
                    threats=threats,
                    reportable=bool(authored_topics) and border_kind != "renewed",
                    reported_at=None,
                    source_journal=record["uid"],
                    source_contract=source["source_contract"],
                )
            )
            if "border_site" in source and not crossed:
                additions[-1].update(
                    border_site=source["border_site"], border_kind=source["border_kind"]
                )
            if border_accounts.far_border(source):
                additions[-1]["intro_contract"] = source["intro_contract"]
            if "patrol_types" in source:
                additions[-1].update(
                    patrol_types=list(source["patrol_types"]), path=source["path"]
                )
            neighbor = source.get("neighbor")
            if (
                neighbor and neighbor["group"] != source["group"]
                and "border" in source.get("patrol_types", ())
            ):
                additions[-1]["border_group"] = neighbor["group"]
                if border_kind in border_findings.MARKS:
                    additions[-1]["boundary"] = border_kind
            retained.add(identifier)
    if additions:
        planned = dict(
            state, patrol_reports=[*state.get("patrol_reports", []), *additions]
        )
        review(planned, moon)
        state["patrol_reports"] = planned["patrol_reports"]
