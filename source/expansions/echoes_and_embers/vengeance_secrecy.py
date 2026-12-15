from wilder_worlds_core.hearing_jurisdiction import member
from wilder_worlds_core.services import rank
from . import mentorship, vengeance_clans as clans, vengeance_origin
from .vengeance_aid_travel import tick

CAPABILITY = "echoes-and-embers.occupation-disclosures"


def initialize(state, owner, game):
    saved = state.get("secrecy")
    if saved is not None:
        return saved
    if state["stage"] != "occupation":
        return None
    leader, deputy = clans.offices(state, owner, game)
    if leader is None or leader.ID != state["villain_id"]:
        return None
    now = tick(game)
    witnesses = {
        c.ID
        for c in owner.all_cats_list
        if member(c, state["home_group"]) and clans.on_site(c, game)
    }
    for plan in state.get("battles", ()):
        if plan.get("attacker_won") and plan.get("villain_id") == leader.ID:
            for item in [*plan.get("casualties", ()), *plan.get("ousted", ())]:
                actor = owner.all_cats.get(item["id"])
                if actor is not None and not actor.dead:
                    witnesses.add(actor.ID)
    saved = state["secrecy"] = dict(
        version=1,
        id=state["trial_key"] + ":occupation:" + str(now),
        home_group=state["home_group"],
        tick=now,
        moon=game.clan.age,
        leader_id=leader.ID,
        leader_name=str(leader.name),
        deputy_id=deputy.ID if deputy else None,
        deputy_name=str(deputy.name) if deputy else None,
        clan_name=str(clans.name(state, game)),
        known={i: dict(tick=now, source="takeover") for i in sorted(witnesses)},
        published=None,
    )
    return saved


def read(state, game):
    saved = state.get("secrecy")
    if saved is None:
        return None
    mentorship.require(
        isinstance(saved, dict)
        and saved.get("version") == 1
        and isinstance(saved.get("id"), str)
        and saved.get("home_group") == state["home_group"]
        and type(saved.get("tick")) is int
        and 0 <= saved["tick"] <= tick(game)
        and isinstance(saved.get("known"), dict),
        "The saved occupation secrecy needs review",
    )
    for ident, receipt in saved["known"].items():
        mentorship.require(
            isinstance(ident, str)
            and isinstance(receipt, dict)
            and type(receipt.get("tick")) is int
            and saved["tick"] <= receipt["tick"] <= tick(game)
            and receipt.get("source")
            in ("takeover", "petition", "relief_orders", "Gathering"),
            "The occupation knowledge receipt needs review",
        )
    return saved


def tell(state, speaker, listeners, owner, game, *, source):
    saved = initialize(state, owner, game)
    if saved is None or speaker is None or speaker.ID not in saved["known"]:
        return False
    changed = False
    for listener in listeners:
        if (
            listener is None
            or listener.dead
            or listener.faded
            or listener.ID in saved["known"]
        ):
            continue
        saved["known"][listener.ID] = dict(
            tick=tick(game), source=source, speaker=speaker.ID
        )
        changed = True
    return changed


def stories(owner, game):
    for villain in owner.all_cats_list:
        registry = vengeance_origin.registry(villain, game.clan.age)
        if registry is None:
            continue
        for key, state in registry["campaigns"].items():
            saved = read(state, game)
            if saved is not None:
                yield villain, key, state, saved


def label(saved):
    name = saved["clan_name"]
    return name if name.endswith("Clan") else name + "Clan"


def description(saved):
    text = f"{saved['leader_name']} seized leadership of {label(saved)} by force"
    if saved["deputy_name"]:
        text += f" and installed {saved['deputy_name']} as deputy"
    return (
        text
        + ". Clanmates were threatened with retaliation if they told the other Clans."
    )


def filter_facts(owner, game, facts):

    for villain, key, state, saved in stories(owner, game):
        if (
            state["stage"] != "occupation"
            or saved["published"] is not None
            or villain.dead
            or clans.officer(state, owner, game) is not villain
        ):
            continue
        officials = {saved["leader_id"], saved["deputy_id"]}
        ousted = {
            r["id"]
            for plan in state.get("battles", ())
            if plan.get("attacker_won")
            for r in plan.get("ousted", ())
        }
        for index, fact in enumerate(facts):
            if fact.get("group") != state["home_group"]:
                continue
            identifiers = set(fact.get("ids", ()))
            if fact["key"].startswith("rank|") and officials.intersection(identifiers):
                actor = owner.all_cats.get(fact["ids"][0])
                if actor is not None and rank(actor) in ("leader", "deputy"):
                    facts[index] = dict(
                        fact,
                        text=f"{actor.name} is now the Clan's {rank(actor)}.",
                        ids=[actor.ID],
                    )
            elif fact["key"].startswith("death|") and ousted.intersection(identifiers):
                actor = owner.all_cats.get(fact["ids"][0])
                if actor is not None and actor.dead:
                    facts[index] = dict(fact, text=f"{actor.name} has died.")
    return facts


def prepare(owner, game, report):
    if (
        not report.get("selection_committed")
        or type(report.get("created_tick")) is not int
    ):
        return []
    rows = []
    for villain, key, state, saved in stories(owner, game):
        if saved["published"] is not None:
            continue
        for group, attendance in report.get("attendance", {}).items():
            speaker = next(
                (r for r in attendance if r["role"] == "leader"),
                next((r for r in attendance if r["role"] == "deputy"), None),
            )
            if (
                speaker is None
                or speaker["id"] not in saved["known"]
                or saved["known"][speaker["id"]]["tick"] > report["created_tick"]
            ):
                continue
            actor = owner.all_cats.get(speaker["id"])
            if (
                actor is None
                or actor.dead
                or actor.faded
                or str(actor.status.group_ID) != group
            ):
                continue
            rows.append(
                dict(
                    key="occupation|" + saved["id"] + "|" + group + "|" + report["id"],
                    label="the takeover in " + label(saved),
                    text=f"{speaker['name']} tells the Gathering that "
                    + description(saved),
                    speaker_id=speaker["id"],
                    decision=None,
                    kind="occupation",
                    player_choice=speaker["id"] == game.clan.your_cat.ID
                    and group == report.get("player_group"),
                    occupation=dict(
                        villain_id=villain.ID,
                        trial_key=key,
                        event_id=saved["id"],
                        source_group=group,
                        prepared_tick=report["created_tick"],
                    ),
                )
            )
    return rows


def resolve(owner, game, report):

    if (
        not report.get("resolved")
        or not report.get("selection_committed")
        or report.get("phase") not in ("absent", "completed", "farewell")
    ):
        return False
    changed = False
    rows = {r["key"]: r for r in report.get("disclosures", ())}
    for key in report.get("shared_disclosures", ()):
        row = rows.get(key, {})
        if row.get("kind") != "occupation" or row.get("decision") != "shared":
            continue
        data = row.get("occupation", {})
        villain = owner.all_cats.get(data.get("villain_id"))
        registry = (
            vengeance_origin.registry(villain, game.clan.age) if villain else None
        )
        state = registry["campaigns"].get(data.get("trial_key")) if registry else None
        saved = read(state, game) if state else None
        group = data.get("source_group")
        if (
            saved is None
            or saved["id"] != data.get("event_id")
            or saved["published"] is not None
        ):
            continue
        witness = saved["known"].get(row.get("speaker_id"))
        if (
            witness is None
            or witness["tick"] > data.get("prepared_tick", -1)
            or data.get("prepared_tick") != report.get("created_tick")
            or row["speaker_id"] not in report.get("delegations", {}).get(group, ())
            or not any(
                r["id"] == row["speaker_id"] and r["role"] in ("leader", "deputy")
                for r in report.get("attendance", {}).get(group, ())
            )
        ):
            continue
        heard = list(
            dict.fromkeys(i for ids in report["delegations"].values() for i in ids)
        )
        reactions = []
        homes = {i: g for g, ids in report["delegations"].items() for i in ids}
        ruler = owner.all_cats.get(saved["leader_id"])
        for ident in heard:
            actor = owner.all_cats.get(ident)
            if (
                ident in saved["known"]
                or actor is None
                or actor.dead
                or ruler is None
                or ruler.dead
                or ident == ruler.ID
                or homes[ident] == saved["home_group"]
            ):
                continue
            rel = actor.relationships.get(ruler.ID) or actor.create_one_relationship(
                ruler
            )
            trust, respect = rel.trust, rel.respect
            rel.trust -= 6
            rel.respect += (
                3
                if str(actor.personality.trait) in ("bloodthirsty", "ambitious", "cold")
                else -4
            )
            reactions.append(
                dict(
                    actor=actor.ID,
                    target=ruler.ID,
                    trust=rel.trust - trust,
                    respect=rel.respect - respect,
                )
            )
        speaker = owner.all_cats.get(row["speaker_id"])
        if (
            ruler is not None
            and not ruler.dead
            and ruler.ID in heard
            and speaker is not None
            and not speaker.dead
            and speaker is not ruler
        ):
            rel = ruler.relationships.get(speaker.ID) or ruler.create_one_relationship(
                speaker
            )
            trust, like = rel.trust, rel.like
            rel.trust -= 8
            rel.like -= 6
            reactions.append(
                dict(
                    actor=ruler.ID,
                    target=speaker.ID,
                    trust=rel.trust - trust,
                    like=rel.like - like,
                )
            )
        saved["published"] = dict(
            report=report["id"],
            moon=report["moon"],
            tick=tick(game),
            speaker=row["speaker_id"],
            witnesses=heard,
            reactions=reactions,
        )
        for ident in heard:
            saved["known"].setdefault(
                ident, dict(tick=tick(game), source="Gathering", report=report["id"])
            )
        changed = True
    return changed


def dispatch(owner, game, action, report):
    if action == "prepare":
        return prepare(owner, game, report)
    if action == "resolve":
        return resolve(owner, game, report)
    raise ValueError("Unknown occupation disclosure action")
