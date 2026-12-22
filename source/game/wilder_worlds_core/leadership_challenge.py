from copy import deepcopy
from hashlib import sha256
import json

from . import leadership_challenge_votes as votes
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member, official, shunned
from .leadership_journey import tick
from .services import optional_callback

KEY = "ww_leadership_challenges"
ACTIVE = ("awaiting_gathering", "awaiting_petition")
STAGES = (*ACTIVE, "failed", "cancelled", "completed")


def journal(game):
    state = getattr(game.clan, "_ww_journal", None)
    if (
        state is None
        or state.clan != str(game.clan.name)
        or state.error
        or state.save_error
        or not isinstance(state.extra, dict)
    ):
        raise ValueError(
            "The Clan journal must be available before a leadership challenge can be recorded."
        )
    return state


def read(game):
    data = deepcopy(
        journal(game).extra.get(KEY, dict(schema=1, sequence=0, motions=[], notices={}))
    )
    now = tick(game)
    if (
        not isinstance(data, dict)
        or type(data.get("schema")) is not int
        or data["schema"] != 1
        or type(data.get("sequence")) is not int
        or data["sequence"] < 0
        or not isinstance(data.get("motions"), list)
        or not isinstance(data.get("notices"), dict)
    ):
        raise ValueError("The saved leadership challenges need review.")
    identifiers = set()
    active = set()
    for row in data["motions"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("id"), str)
            or row["id"] in identifiers
            or row.get("stage") not in STAGES
            or any(
                not isinstance(row.get(key), str) or not row[key]
                for key in ("group", "leader", "deputy", "proposer", "clan_name")
            )
            or any(
                type(row.get(key)) is not int or not 0 <= row[key] <= now
                for key in ("opened", "updated")
            )
            or not isinstance(row.get("tally"), dict)
            or not isinstance(row.get("events"), list)
            or not isinstance(row.get("names"), dict)
            or not isinstance(row.get("recusals"), dict)
            or not isinstance(row.get("reviews"), list)
        ):
            raise ValueError("The saved leadership challenge record needs review.")
        identifiers.add(row["id"])
        if row["stage"] in ACTIVE:
            if row["group"] in active:
                raise ValueError("Two active challenges claim the same Clan.")
            active.add(row["group"])
        for event in row["events"]:
            if (
                not isinstance(event, dict)
                or not isinstance(event.get("text"), str)
                or type(event.get("tick")) is not int
                or not row["opened"] <= event["tick"] <= now
            ):
                raise ValueError("The saved leadership challenge account needs review.")
        if "reviewed" in row and (
            type(row["reviewed"]) is not int
            or not row["opened"] <= row["reviewed"] <= now
        ):
            raise ValueError("The saved leadership review date needs review.")
    for group, row in data["notices"].items():
        if (
            not isinstance(group, str)
            or not isinstance(row, dict)
            or not isinstance(row.get("leader"), str)
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= now
        ):
            raise ValueError("The saved leadership notice needs review.")
    return data


def _write(game, data):
    state = journal(game)
    state.extra[KEY] = deepcopy(data)
    state.dirty = True


def officer(owner, game, group, role):
    cat = official(owner, game.clan, group, role)
    return (
        cat
        if (
            cat is not None
            and owner.all_cats.get(str(cat.ID)) is cat
            and str(cat.status.rank) == role
            and not shunned(cat, group)
        )
        else None
    )


def _eligible_deputy(cat, group):
    return bool(member(cat, group) and cat.moons >= 12 and not shunned(cat, group))


def _active(data, group):
    return next(
        (
            row
            for row in reversed(data["motions"])
            if row["group"] == group and row["stage"] in ACTIVE
        ),
        None,
    )


def unavailable(actor, owner, game, data=None):
    reason = votes.qualification(actor, owner, game)
    if reason:
        return reason
    data = read(game) if data is None else data
    group = current_group(actor, game.clan)
    if _active(data, group):
        return "This Clan already has a leadership challenge in progress."
    if any(
        row["group"] == group
        and row["stage"] == "failed"
        and tick(game) < row["updated"] + 12
        for row in data["motions"]
    ):
        return "The Clan must wait three moons after a failed motion before bringing another."
    deputy = officer(owner, game, group, "deputy")
    if not _eligible_deputy(deputy, group):
        return "A current, eligible deputy is needed before the remaining lives can be transferred."
    return ""


def preview(actor, owner, game):
    reason = unavailable(actor, owner, game)
    if reason:
        raise ValueError(reason)
    result = votes.tally(actor, owner, game)
    deputy = officer(owner, game, result["group"], "deputy")
    return dict(
        tick=tick(game),
        tally=result,
        deputy=str(deputy.ID),
        names={
            str(cat.ID): str(cat.name) for cat in votes.roster(owner, result["group"])
        },
    )


def _fingerprint(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=True).encode()
    ).hexdigest()


def _notice(row, game, owner, text):
    from .leadership_challenge_native import notice

    row["events"].append(dict(tick=tick(game), text=text))
    row["updated"] = tick(game)
    notice(row, game, owner, text)


def _finish(row, stage, game, owner, text):
    row["stage"] = stage
    _notice(row, game, owner, text)


def _public_kin(first, second):
    from integration.core_features.family_visibility import public_parents

    left, right = set(public_parents(first)), set(public_parents(second))
    return str(second.ID) in left or str(first.ID) in right or bool(left & right)


def _panel(row, owner, game):

    leader = owner.all_cats[row["leader"]]
    ballot = {item["cat"]: item["supports"] for item in row["tally"]["ballots"]}
    medics = [owner.all_cats[key] for key in row["tally"]["medicine_cats"]]
    public = votes.recorded_objections(leader, row["group"], game)
    for medic in medics:
        key = str(medic.ID)

        if (
            medic is not game.clan.your_cat
            and not ballot[key]
            and key not in row["recusals"]
            and getattr(medic.personality, "lawfulness", 8) >= 12
            and _public_kin(medic, leader)
            and sum(max(0, item.severity) for item in public if item.public) >= 3
        ):
            row["recusals"][key] = dict(
                tick=tick(game),
                reason="Declares an inability to judge their kin impartially.",
            )
    return tuple(cat for cat in medics if str(cat.ID) not in row["recusals"])


def _support(row, owner, game):

    leader, actor = owner.all_cats[row["leader"]], owner.all_cats.get(row["proposer"])
    members = votes.roster(owner, row["group"])
    evidence = votes.recorded_objections(leader, row["group"], game)
    ballots = [
        votes.vote(cat, leader, row["group"], evidence, proposer=actor, owner=owner, game=game)
        for cat in members
    ]
    row["tally"].update(
        members=[str(cat.ID) for cat in members],
        tick=tick(game),
        medicine_cats=[
            str(cat.ID) for cat in members if str(cat.status.rank) == "medicine cat"
        ],
        ballots=[
            dict(cat=b.cat, supports=b.supports, reason=b.reason) for b in ballots
        ],
        supporters=sum(b.supports for b in ballots),
        required=(3 * len(members) + 3) // 4,
        objections=[item.record() for item in evidence if item.public],
    )
    panel = _panel(row, owner, game)
    ballot = {b.cat: b.supports for b in ballots}
    row["tally"]["enough_support"] = (
        row["tally"]["supporters"] >= row["tally"]["required"]
    )
    row["tally"]["medicine_agree"] = bool(panel) and all(
        ballot[str(cat.ID)] for cat in panel
    )
    return row["tally"]["enough_support"] and row["tally"]["medicine_agree"]


def start(actor, owner, game, expected):
    from .leadership_challenge_native import changing

    with changing(owner, game):
        current = preview(actor, owner, game)
        if _fingerprint(current) != _fingerprint(expected):
            raise ValueError(
                "The participants or their positions changed. Review the motion again."
            )
        data = read(game)
        result = current["tally"]
        data["sequence"] += 1
        row = dict(
            id=str(data["sequence"]),
            group=result["group"],
            leader=result["leader"],
            deputy=current["deputy"],
            proposer=str(actor.ID),
            clan_name=str(groups(game.clan)[result["group"]].name),
            opened=tick(game),
            updated=tick(game),
            stage="awaiting_gathering",
            tally=result,
            names=current["names"],
            recusals={},
            reviews=[],
            events=[],
        )
        data["motions"].append(row)
        supported = _support(row, owner, game)
        leader = owner.all_cats[row["leader"]]
        text = (
            f"{actor.name} brings a formal leadership challenge against {leader.name}. "
            f"{row['tally']['supporters']} of {len(result['members'])} Clan members support removal; "
            f"{result['required']} votes are required."
        )
        if supported:
            text += " The required medicine cats agree. The Clan will present its objections to the other leaders at a Gathering."
            _notice(row, game, owner, text)
        else:
            text += " The motion does not meet the required Clan and medicine-cat agreement. No lives or offices change."
            _finish(row, "failed", game, owner, text)
        _write(game, data)
        return deepcopy(row)


def private_accounts(actor, owner, game, row):
    """A leader can revisit their own conduct without identifying any voter."""
    from . import clan_customs as code

    group = row["group"]
    if (row["stage"] not in ACTIVE or actor is not game.clan.your_cat
            or actor.ID != row["leader"] or officer(owner, game, group, "leader") is not actor
            or _valid(row, owner, game)):
        return []
    accounts = []
    for entry in code.breaches(actor, group, game):
        cat = owner.all_cats.get(entry["witness"])
        if (current_group(cat, game.clan) != group or cat.moons < 6
                or entry["week"] > row["opened"]):
            continue
        key = code._key(game, entry)
        accounts.append(dict(
            key=key, entry=entry, name=str(cat.name),
            available=code._can_answer(entry, cat, owner, game),
        ))
    return accounts


def answer(actor, owner, game, identifier, key, choice):
    from . import clan_customs as code
    from .leadership_challenge_native import changing

    with changing(owner, game):
        row = next((r for r in read(game)["motions"] if r["id"] == identifier), None)
        if not row or not any(
            account["key"] == key and account["available"]
            for account in private_accounts(actor, owner, game, row)
        ):
            raise ValueError("You can’t discuss that incident here anymore.")
        code.answer(owner, game, ("answer", key, choice))
        # The next review will use the witness's current judgment. Keep the
        # conversation out of the public record and preserve the original tally.
        journal(game).dirty = True


def recuse(actor, owner, game, identifier):
    from .leadership_challenge_native import changing

    with changing(owner, game):
        data = read(game)
        row = next((row for row in data["motions"] if row["id"] == identifier), None)
        if (
            row is None
            or row["stage"] not in ACTIVE
            or not member(actor, row["group"])
            or actor is not game.clan.your_cat
            or owner.all_cats.get(str(actor.ID)) is not actor
            or str(actor.status.rank) != "medicine cat"
            or str(actor.ID) in row["recusals"]
            or not _public_kin(actor, owner.all_cats[row["leader"]])
        ):
            raise ValueError(
                "Only a medicine cat with a known kinship conflict can stand aside from this judgment."
            )
        row["recusals"][str(actor.ID)] = dict(
            tick=tick(game),
            reason="Declares an inability to judge their kin impartially.",
        )
        _notice(
            row,
            game,
            owner,
            f"{actor.name} declares that kinship prevents an impartial judgment and stands aside from the leadership challenge.",
        )
        _write(game, data)


def _valid(row, owner, game):
    leader = officer(owner, game, row["group"], "leader")
    deputy = officer(owner, game, row["group"], "deputy")
    if leader is None or str(leader.ID) != row["leader"]:
        return "The challenged leader no longer holds this Clan’s office."
    if (
        deputy is None
        or str(deputy.ID) != row["deputy"]
        or not _eligible_deputy(deputy, row["group"])
    ):
        return "The deputy named in the motion is no longer eligible to receive the remaining lives."
    proposer = owner.all_cats.get(row["proposer"])
    if not member(proposer, row["group"]) or shunned(proposer, row["group"]):
        return "The cat who brought the motion is no longer an eligible member of this Clan."
    return ""


def _review(row, owner, game, delegations, identifier):
    if row["stage"] != "awaiting_gathering" or tick(game) <= row["opened"]:
        return ""
    if _valid(row, owner, game):
        return ""
    leaders = []
    for group in groups(game.clan):
        if group == row["group"]:
            continue
        cat = officer(owner, game, group, "leader")
        if (
            cat is None
            or cat.not_working()
            or (
                delegations is not None
                and str(cat.ID) not in delegations.get(group, ())
            )
        ):
            return ""
        leaders.append(cat)
    if not leaders:
        return ""
    if delegations is not None and not any(
        member(owner.all_cats.get(key), row["group"])
        and key != row["leader"]
        and owner.all_cats[key].moons >= 6
        for key in delegations.get(row["group"], ())
    ):
        return ""
    if not _support(row, owner, game):
        text = "The leadership challenge no longer has the required Clan and medicine-cat support. The motion ends without changing any lives or offices."
        _finish(row, "failed", game, owner, text)
        return text
    leader = owner.all_cats[row["leader"]]
    evidence = votes.recorded_objections(leader, row["group"], game)

    evidence += (
        votes.Objection(
            "clan-motion|" + row["id"],
            str(leader.ID),
            row["group"],
            3,
            "Three quarters of the Clan and the required medicine cats publicly support removal.",
            "clan_vote",
            True,
            (),
        ),
    )
    ballot = [
        votes.vote(cat, leader, row["group"], evidence, presented=True)
        for cat in leaders
    ]
    presenter = (
        owner.all_cats[row["proposer"]]
        if delegations is None
        else next(
            owner.all_cats[key]
            for key in delegations.get(row["group"], ())
            if key != row["leader"]
            and member(owner.all_cats.get(key), row["group"])
            and owner.all_cats[key].moons >= 6
        )
    )
    row["reviews"].append(
        dict(
            gathering=identifier,
            tick=tick(game),
            presenter=str(presenter.ID),
            ballots=[
                dict(cat=b.cat, supports=b.supports, reason=b.reason) for b in ballot
            ],
        )
    )
    from .leadership_challenge_native import review_relationships

    review_relationships(presenter, leaders, ballot)
    row["names"].update({str(cat.ID): str(cat.name) for cat in (*leaders, presenter)})
    names = ", ".join(str(cat.name) for cat in leaders)
    if all(b.supports for b in ballot):
        row.update(stage="awaiting_petition", reviewed=tick(game))
        text = f"{names} review the Clan’s objections and all agree to remove {leader.name}. The medicine cats must now petition StarClan to transfer the remaining lives to the deputy."
        _notice(row, game, owner, text)
    else:
        text = f"The other leaders can’t agree on removing {leader.name}. The motion fails and everyone keeps their rank and lives."
        _finish(row, "failed", game, owner, text)
    return text


def gathering(owner, game, report):

    from .leadership_challenge_native import changing

    if not report.get("selection_committed") or report.get("superseded"):
        return ()
    data = read(game)
    if not any(row["stage"] == "awaiting_gathering" for row in data["motions"]):
        return ()
    with changing(owner, game):
        texts = tuple(
            text
            for row in data["motions"]
            if (
                text := _review(
                    row, owner, game, report["delegations"], str(report["id"])
                )
            )
        )
        if texts:
            from html import escape

            report["leadership_challenges"] = list(texts)
            report["summary"] += "<br><br>" + "<br><br>".join(
                escape(text) for text in texts
            )
            _write(game, data)
        return texts


def _petition(row, owner, game):
    if tick(game) <= row["reviewed"]:
        return
    if not _support(row, owner, game):
        _finish(
            row,
            "failed",
            game,
            owner,
            "Before the petition, the challenge loses the required Clan and medicine-cat support. No lives or offices change.",
        )
        return

    previous = {item["cat"] for item in row["reviews"][-1]["ballots"]}
    current = {
        str(cat.ID)
        for group in groups(game.clan)
        if group != row["group"]
        if (cat := officer(owner, game, group, "leader")) is not None
    }
    if current != previous or len(current) != len(groups(game.clan)) - 1:
        row["stage"] = "awaiting_gathering"
        _notice(
            row,
            game,
            owner,
            "An office among the other Clans’ leaders has changed. The challenge must be reviewed by the current leaders before a petition can proceed.",
        )
        return
    panel = _panel(row, owner, game)
    deputy = owner.all_cats[row["deputy"]]
    if deputy.not_working() or any(cat.not_working() for cat in panel):
        return
    from .leadership_challenge_native import handover

    remaining = handover(row, owner, game, panel)
    row.update(lives_transferred=remaining, new_leader_name=str(deputy.name))
    medics = ", ".join(str(cat.name) for cat in panel)
    _finish(
        row,
        "completed",
        game,
        owner,
        f"{medics} petition StarClan after the Clan vote and the other leaders’ agreement. "
        f"StarClan strips {row['names'][row['leader']]} of their {remaining} remaining "
        f"{'life' if remaining == 1 else 'lives'} and gives {'it' if remaining == 1 else 'them'} to {deputy.name}. "
        "The former leader returns to warrior duties. The deputy is now the Clan’s actual leader; a new deputy must be appointed.",
    )


def advance(owner, game):

    from .leadership_challenge_native import changing, availability_notice

    data = read(game)
    candidates = []
    for group in groups(game.clan):
        if _active(data, group):
            continue
        # Count opposition once for a quiet Clan. Individual eligibility still
        # uses the same rules as a challenge started by the player.
        leader = officer(owner, game, group, "leader")
        if leader is None:
            continue
        members = votes.roster(owner, group)
        if not votes.enough_opposition(members, leader):
            continue
        for actor in sorted(members, key=lambda cat: str(cat.ID)):
            if not unavailable(actor, owner, game, data):
                candidates.append((group, actor))
                break
    if not candidates and not any(row["stage"] in ACTIVE for row in data["motions"]):
        return
    with changing(owner, game):
        for row in data["motions"]:
            if row["stage"] not in ACTIVE:
                continue
            reason = _valid(row, owner, game)
            if reason:
                _finish(
                    row,
                    "cancelled",
                    game,
                    owner,
                    "The leadership challenge ends: "
                    + reason
                    + " Ordinary succession remains in effect.",
                )
            elif row["stage"] == "awaiting_petition":
                _petition(row, owner, game)
            elif (
                tick(game) % 4 == 0
                and optional_callback(game, "native.leadership.gathering_review")
                is None
            ):
                _review(row, owner, game, None, "monthly-council|" + str(tick(game)))
        for group, actor in candidates:
            leader = officer(owner, game, group, "leader")
            if leader is None:
                continue
            player = game.clan.your_cat
            if current_group(player, game.clan) == group and not votes.qualification(
                player, owner, game
            ):
                if data["notices"].get(group, {}).get("leader") != str(leader.ID):
                    data["notices"][group] = dict(
                        leader=str(leader.ID), tick=tick(game)
                    )
                    availability_notice(actor, leader, owner, game)
            else:
                _write(game, data)
                start(actor, owner, game, preview(actor, owner, game))
                data = read(game)
        _write(game, data)
