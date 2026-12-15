from math import isfinite
from .hearings import read, public_crimes, _crime_key, _tick, _changing, _emit
from .hearing_jurisdiction import (
    FOUNDING_GROUP,
    case_group,
    council_group,
    current_group,
    official,
    registered,
    member,
)
from .leader_lives import counter

ACTIONS = {"continue_shunning", "exile", "probation", "restore_leadership"}


def review_heard(row):
    votes = row.get("votes")
    allowed = row.get("allowed")
    if not isinstance(votes, list) or not isinstance(allowed, list):
        raise ValueError("The saved council choices need review")
    seen = set()
    for vote in votes:
        if (
            not isinstance(vote, dict)
            or not isinstance(vote.get("id"), str)
            or vote["id"] in seen
            or vote.get("vote")
            not in ("restore", "probation", "exile", "continue_shunning")
            or not isinstance(vote.get("role"), str)
            or any(
                type(vote.get(field)) not in (int, float) or not isfinite(vote[field])
                for field in ("score", "trust")
            )
        ):
            raise ValueError("The saved council vote needs review")
        seen.add(vote["id"])
        expected_vote = (
            "restore"
            if vote["score"] >= 45 and vote["trust"] >= 35
            else "probation"
            if vote["score"] >= 5
            else "exile"
            if vote["score"] < -25
            else "continue_shunning"
        )
        if vote["vote"] != expected_vote:
            raise ValueError("Saved council score and vote disagree")
    count = max(1, len(votes))
    officials = [v for v in votes if v["role"] in ("deputy", "medicine cat")]
    expected = ["continue_shunning", "exile"]
    if sum(v["vote"] in ("restore", "probation") for v in votes) / count >= 0.65:
        expected.append("probation")
    if (
        row["leader_at_charge"]
        and sum(v["vote"] == "restore" for v in votes) / count >= 0.85
        and officials
        and all(v["vote"] == "restore" for v in officials)
    ):
        expected.append("restore_leadership")
    if allowed != expected or row.get("rehabilitation_moons") not in (12, 24):
        raise ValueError("Saved council eligibility and choices disagree")


def _post_exile(
    cat, row, action, game, event_factory, become_kittypet, *, announce=True
):
    if (
        cat.dead
        or current_group(cat, game.clan) is not None
        or row.get("stage") != "resolved"
        or row.get("decision") != "exile"
        or row.get("post_exile_choice") != "pending"
    ):
        raise ValueError("This post-exile choice is unavailable")
    if action == "post_exile_kittypet":
        become_kittypet(cat)
        text = f"After being exiled for murder by a formal Clan trial, {cat.name} seeks shelter with Twolegs and chooses a new life as a kittypet."
        result = "kittypet"
    else:
        text = f"After the trial and exile, {cat.name} chooses to remain outside the Clan rather than seek a Twoleg home."
        result = "remain_outside"
    row["post_exile_choice"] = result
    row["post_exile_choice_moon"] = game.clan.age
    if announce:
        _emit(text, [cat], game, event_factory)


def decide(
    owner,
    game,
    identifier,
    action,
    *,
    expected_clan,
    expected_tick,
    event_factory,
    rng,
    rank_change,
    become_kittypet,
):
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or _tick(game) != expected_tick
    ):
        raise ValueError("The hearing decision world changed")
    actor = game.clan.your_cat
    cat = owner.all_cats.get(identifier)
    if (
        actor is None
        or owner.all_cats.get(str(actor.ID)) is not actor
        or actor.dead
        or cat is None
        or cat.dead
    ):
        raise ValueError("The hearing decision participants changed")
    row = read(cat, game.clan.age)
    if row is None:
        raise ValueError("There is no saved hearing decision")
    post = action in ("post_exile_kittypet", "post_exile_remain")
    if post:
        if actor is not cat:
            raise ValueError("The exiled player must choose their own future")
        result = "kittypet" if action == "post_exile_kittypet" else "remain_outside"
        if row.get("decision") == "exile" and row.get("post_exile_choice") == result:
            return row
        with _changing(owner, game, rng=rng):
            _post_exile(cat, row, action, game, event_factory, become_kittypet)
        return row
    group = council_group(owner, game, cat)
    return _apply(
        owner,
        game,
        cat,
        row,
        action,
        group,
        actor=actor,
        event_factory=event_factory,
        rng=rng,
        rank_change=rank_change,
        become_kittypet=become_kittypet,
    )


def _apply(
    owner,
    game,
    cat,
    row,
    action,
    group,
    *,
    actor,
    event_factory,
    rng,
    rank_change,
    become_kittypet,
    announce=True,
):
    if case_group(row) != group:
        raise ValueError("This hearing belongs to another Clan")
    if action not in ACTIONS:
        raise ValueError("Unsupported hearing decision")
    if row["stage"] in ("resolved", "continued"):
        if row.get("decision") == action:
            return row
        raise ValueError("This hearing already has a different decision")
    if row["stage"] != "heard" or row["crime_key"] != _crime_key(
        cat, game.clan.age, group=group
    ):
        raise ValueError("The hearing evidence changed before the decision")
    from .hearing_evidence import POLICY

    if row.get("evidence_policy") != POLICY:
        raise ValueError(
            "Review the legacy evidence publicly before deciding this case"
        )
    review_heard(row)
    if row["rehabilitation_moons"] != (
        12 if len(public_crimes(cat, group=group)) == 1 else 24
    ):
        raise ValueError("The rehabilitation duration and public evidence disagree")
    if action not in row["allowed"]:
        raise ValueError("The council has not supported this decision")
    isleader = cat is official(owner, game.clan, group, "leader")
    lives = counter(cat, game)
    if action == "restore_leadership" and (not isleader or lives.remaining <= 0):
        raise ValueError("The former leadership office needs review")
    with _changing(owner, game, rng=rng):
        if isleader and group != FOUNDING_GROUP and action in ("exile", "probation"):
            lives.remaining = 0
            row = read(cat, game.clan.age)
        row.update(stage="resolved", decision=action, decision_moon=game.clan.age)
        if action == "continue_shunning":
            row.update(stage="continued", review_after=game.clan.age + 3)
            text = f"The trial concludes that {cat.name} remains shunned. The council requires further evidence and will review the case after three moons."
        elif action == "exile":
            cat.status.exile_from_group()
            if group == FOUNDING_GROUP:
                if isleader:
                    game.clan.leader = None
                    game.clan.leader_lives = 0
                if cat is game.clan.deputy:
                    game.clan.deputy = None
            text = f"After hearing the evidence and Clan opinions, the council exiles {cat.name} for murder. Their office is vacant."
            row["post_exile_choice"] = "pending"
        else:
            cat.status.unshun_from_group(group_ID=group)
            rank_change(cat, "leader" if action == "restore_leadership" else "warrior")
            if action == "restore_leadership":
                text = f"Only after a formal trial and overwhelming support, the Clan restores {cat.name} to leadership. The murder is not erased from their history, and rebuilding trust remains necessary."
            else:
                if group == FOUNDING_GROUP:
                    if isleader:
                        game.clan.leader = None
                        game.clan.leader_lives = 0
                    if cat is game.clan.deputy:
                        game.clan.deputy = None
                row.update(
                    probation_until=game.clan.age + row["rehabilitation_moons"],
                    probation_status="active",
                    probation_served=0,
                    probation_last_moon=game.clan.age,
                )
                text = f"The trial permits {cat.name} to remain as a supervised warrior on probation for {row['rehabilitation_moons']} moons. They do not regain their former office."
        if announce:
            _emit(
                text,
                [cat, official(owner, game.clan, group, "deputy")],
                game,
                event_factory,
            )
        if action == "exile" and cat is not actor:
            future = (
                "post_exile_kittypet" if rng.random() < 0.25 else "post_exile_remain"
            )
            _post_exile(
                cat,
                row,
                future,
                game,
                event_factory,
                become_kittypet,
                announce=announce,
            )
    return row


def decide_background(
    owner,
    game,
    identifier,
    *,
    group,
    expected_clan,
    expected_tick,
    event_factory,
    rng,
    rank_change,
    become_kittypet,
):

    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or _tick(game) != expected_tick
    ):
        raise ValueError("The background hearing world changed")
    actor = game.clan.your_cat
    cat = owner.all_cats.get(identifier)
    if (
        not isinstance(group, str)
        or not registered(game.clan, group)
        or current_group(actor, game.clan) == group
        or not member(cat, group)
    ):
        raise ValueError("This council is not an unrepresented Clan")
    row = read(cat, game.clan.age)
    if (
        row is None
        or case_group(row) != group
        or row.get("urgent") is not True
        or not isinstance(row.get("demanded_at_gathering"), str)
        or not row["demanded_at_gathering"]
    ):
        raise ValueError("A background council needs a recorded Gathering demand")
    if row["stage"] in ("resolved", "continued"):
        return row
    if official(owner, game.clan, group, "leader") is not cat or row[
        "crime_key"
    ] != _crime_key(cat, game.clan.age, group=group):
        raise ValueError("The background leadership evidence changed")
    from .hearings import _prepare_retained

    with _changing(owner, game, rng=rng):
        _prepare_retained(cat, owner, game, event_factory, announce=False)
        review_heard(row)
        votes = row["votes"]
        count = max(1, len(votes))

        action = (
            "restore_leadership"
            if "restore_leadership" in row["allowed"]
            else "exile"
            if sum(v["vote"] == "exile" for v in votes) > count / 2
            else "probation"
            if "probation" in row["allowed"]
            else "continue_shunning"
        )
        name = str(cat.name)
        row = _apply(
            owner,
            game,
            cat,
            row,
            action,
            group,
            actor=actor,
            event_factory=event_factory,
            rng=rng,
            rank_change=rank_change,
            become_kittypet=become_kittypet,
            announce=False,
        )
        row["automatic_council"] = dict(
            schema=1,
            name=name,
            group=group,
            accused=str(cat.ID),
            moon=game.clan.age,
            decision=action,
        )
    return row
