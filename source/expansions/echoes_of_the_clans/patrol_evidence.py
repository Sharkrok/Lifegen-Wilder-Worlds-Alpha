from copy import deepcopy

from wilder_worlds_core.patrol_evidence import FIELD, review as review_source
from .patrol_report_content import REVIEWED, DISCOVERIES, NEIGHBOR_TERRITORY
from .territory_records import review
from .territorial import public_outcome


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
            if any(effects.get(key) for key in ("prey", "herbs")):
                topics.add("resources")
            if effects.get("other_clan_rep"):
                topics.add("diplomacy")
            contract = (source["patrol_id"], source["source_contract"])
            authored_topics = DISCOVERIES.get(contract, ())
            topics.update(authored_topics)
            annotation = REVIEWED.get(contract, ())
            territory = source["territory"]
            if contract in NEIGHBOR_TERRITORY:
                if source.get("intro_contract") != NEIGHBOR_TERRITORY[contract]:
                    annotation = ()
                else:
                    neighbor = source.get("neighbor")
                    territory = (
                        neighbor["name"].removesuffix("Clan") + "Clan territory"
                        if neighbor
                        else "Neighboring Clan territory"
                    )
                    topics.add("diplomacy")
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
                    outcome=public_outcome(source),
                    consequences=source["consequences"],
                    success=source["success"] is True,
                    antagonized=source["path"] == "antag",
                    public=True,
                    topics=sorted(topics),
                    effects=effects,
                    threats=threats,
                    reportable=bool(authored_topics),
                    reported_at=None,
                    source_journal=record["uid"],
                    source_contract=source["source_contract"],
                )
            )
            if "patrol_types" in source:
                additions[-1].update(
                    patrol_types=list(source["patrol_types"]), path=source["path"]
                )
            retained.add(identifier)
    if additions:
        planned = dict(
            state, patrol_reports=[*state.get("patrol_reports", []), *additions]
        )
        review(planned, moon)
        state["patrol_reports"] = planned["patrol_reports"]
