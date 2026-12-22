from copy import deepcopy
from integration.quarter_moon.clock import Calendar
from .hearings import KEY, read, _crime_key, _tick, _changing, _emit
from .hearing_jurisdiction import (
    FOUNDING_GROUP,
    case_group,
    current_group,
    member,
    official,
    shunned,
)
from .probation_review import review as review_probation

ARCHIVE = "brook_murder_trial_archive"


def reopen(cat, game, reason, key, *, group=FOUNDING_GROUP, owner=None):

    row = read(cat, game.clan.age)
    if cat.history.beginning is None:
        cat.history.beginning = {}
    beginning = cat.history.beginning
    archive = beginning.get(ARCHIVE, [])
    if not isinstance(archive, list):
        raise ValueError("The hearing archive needs review")
    for item in archive:
        if (
            not isinstance(item, dict)
            or item.get("schema") != 1
            or type(item.get("archived_moon")) is not int
            or not 0 <= item["archived_moon"] <= game.clan.age
            or not isinstance(item.get("reason"), str)
            or not isinstance(item.get("case"), dict)
            or ARCHIVE in item["case"]
        ):
            raise ValueError("The hearing archive needs review")
    if not key:
        raise ValueError("A fresh hearing needs public crime evidence")
    if row is not None:
        archive.append(
            dict(
                schema=1, archived_moon=game.clan.age, reason=reason, case=deepcopy(row)
            )
        )
        beginning[ARCHIVE] = archive
    leader = (
        game.clan.leader
        if group == FOUNDING_GROUP
        else official(owner, game.clan, group, "leader")
    )
    fresh = dict(
        crime_key=key,
        stage="pending",
        opened_moon=game.clan.age,
        accused_id=str(cat.ID),
        leader_at_charge=cat is leader,
        hearings=[],
        clan_group=group,
    )
    if row and case_group(row) == group:
        for field in ("urgent", "demanded_at_gathering"):
            if field in row:
                fresh[field] = deepcopy(row[field])
    beginning[KEY] = fresh
    return fresh


def _announce(group, text, cats, game, event_factory):
    if current_group(game.clan.your_cat, game.clan) == group:
        _emit(text, cats, game, event_factory)


def _claims(cat, owner, game, event_factory, rng):
    group = current_group(cat, game.clan)
    if group is None:
        return
    beginning = cat.history.beginning or {}
    from .murder_confessions import public_accounts

    claims = public_accounts(cat, game.clan.age, group)
    if not isinstance(claims, list):
        raise ValueError("The saved confession evidence needs review")
    if not claims:
        return
    key = _crime_key(cat, game.clan.age, require_shunned=False, group=group)
    public = set(key.split("|"))
    for claim in claims:
        if not isinstance(claim, dict):
            raise ValueError("The saved confession evidence needs review")
        if (
            case_group(claim) != group
            or not claim.get("fabricated")
            or claim.get("verification") != "unverified_claim"
            or claim.get("crime_key") not in public
        ):
            continue
        last = claim.get("last_questioned_moon", -1)
        if type(last) is not int or not -1 <= last <= game.clan.age:
            raise ValueError("The saved questioning date needs review")
        if last == game.clan.age:
            continue
        claim["last_questioned_moon"] = game.clan.age
        witnesses = [
            c
            for c in owner.all_cats_list
            if c is not cat
            and member(c, group)
            and c.moons >= 12
            and not c.not_working()
            and not shunned(c, group)
        ]
        if not witnesses or rng.random() >= 0.04:
            continue
        witness = rng.choice(witnesses)
        claim.update(
            verification="disproved",
            disproved_moon=game.clan.age,
            disproved_by=str(witness.ID),
            disproof="The accused admitted inventing the allegation when questioned.",
        )
        relation = witness.relationships.get(cat.ID)
        if relation is not None:
            relation.trust = max(-100, relation.trust - 8)
            relation.respect = max(-100, getattr(relation, "respect", 0) - 5)
        row = read(cat, game.clan.age)
        if row and case_group(row) == group:
            if row.get("probation_status") == "active":
                row["probation_status"] = "revoked"
            if not shunned(cat, group):
                cat.status.shun_from_group()
            reopen(cat, game, "disproved_confession", key, group=group, owner=owner)
        _announce(
            group,
            f"“What you said about the victim… was it true?” {witness.name} asks. {cat.name} looks away. “No. That part was a lie. I made it up.”",
            [cat, witness, owner.fetch_cat(claim.get("victim_id"))],
            game,
            event_factory,
        )


def _probation(cat, row, owner, game, event_factory):
    current = game.clan.age
    group = case_group(row)
    status = review_probation(row, current, allow_legacy=True)
    if status == "legacy":
        row.update(
            probation_status="active", probation_served=0, probation_last_moon=current
        )
        status = review_probation(row, current)
    if status != "active":
        return
    required = row.get("rehabilitation_moons")
    served = row.get("probation_served")
    last = row.get("probation_last_moon")
    if not member(cat, group):
        row.update(probation_status="interrupted", probation_last_moon=current)
        return
    key = _crime_key(cat, current, require_shunned=False, group=group)
    if not key:
        row.update(probation_status="interrupted", probation_last_moon=current)
        return
    if key != row["crime_key"]:
        row.update(probation_status="revoked", probation_last_moon=current)
        cat.status.shun_from_group()
        reopen(cat, game, "changed_public_crimes", key, group=group, owner=owner)
        _announce(
            group,
            f"New evidence of murder comes to light. The Clan ends {cat.name}’s probation and shuns them again until another hearing.",
            [cat],
            game,
            event_factory,
        )
        return
    if last == current:
        return
    row["probation_last_moon"] = current
    supervisors = [
        c
        for c in owner.all_cats_list
        if c is not cat
        and c.moons >= 12
        and member(c, group)
        and not c.not_working()
        and not shunned(c, group)
        and str(getattr(c.status.rank, "value", c.status.rank))
        in ("warrior", "deputy", "medicine cat", "leader")
    ]
    row["probation_paused"] = not supervisors or cat.not_working()
    if row["probation_paused"]:
        return
    supervisor = sorted(supervisors, key=lambda c: str(c.ID))[served % len(supervisors)]
    row.update(probation_supervisor_id=str(supervisor.ID), probation_served=served + 1)
    relation = supervisor.relationships.get(cat.ID)
    if relation is not None and getattr(relation, "trust", 0) < 35:
        relation.trust = min(35, relation.trust + 1)
    if served + 1 == required:
        row.update(probation_status="completed", probation_completed_moon=current)
        _announce(
            group,
            f"After {required} moons of supervised work, {cat.name} can serve as a warrior without anyone watching over them. Each Clanmate must decide whether to trust them again.",
            [cat, supervisor],
            game,
            event_factory,
        )
    elif served == 0 or (served + 1) % 3 == 0:
        _announce(
            group,
            f"{supervisor.name} works alongside {cat.name} this moon. {cat.name} has now served {served + 1} of {required} moons of probation.",
            [cat, supervisor],
            game,
            event_factory,
        )


def advance(owner, game, *, expected_clan, expected_tick, event_factory, rng):
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or _tick(game) != expected_tick
    ):
        raise ValueError("The hearing progression world changed")
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    if not clock.moon_boundary:
        return
    # Empty histories have no testimony to question or cases to advance.
    # Leave malformed records to the regular validators inside the savepoint.
    from .murder_confessions import KEY as CONFESSIONS

    for cat in owner.all_cats_list:
        history = cat.history.beginning
        if history is not None and (
            not isinstance(history, dict) or KEY in history or CONFESSIONS in history
        ):
            break
    else:
        return
    with _changing(owner, game, rng=rng):
        for cat in owner.all_cats_list:
            _claims(cat, owner, game, event_factory, rng)
        for cat in owner.all_cats_list:
            row = read(cat, game.clan.age)
            if row is None:
                continue
            if row["stage"] == "continued":
                due = row.get("review_after")
                if type(due) is not int or due < row["opened_moon"]:
                    raise ValueError("The saved hearing review date needs review")
                group = case_group(row)
                if game.clan.age >= due and member(cat, group):
                    if key := _crime_key(cat, game.clan.age, group=group):
                        reopen(
                            cat, game, "scheduled_review", key, group=group, owner=owner
                        )
            elif row["stage"] == "resolved" and row.get("decision") == "probation":
                _probation(cat, row, owner, game, event_factory)
