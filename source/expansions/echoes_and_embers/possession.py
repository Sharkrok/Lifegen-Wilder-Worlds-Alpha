from functools import wraps
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import (
    current_group,
    member,
    official,
    shunned,
)
from wilder_worlds_core.leader_lives import counter
from wilder_worlds_core.services import rank, register_optional_callbacks
from .mentorship import OWNER, require

KEY = "brook_possession"
ACTIVE = frozenset(("hidden", "suspected", "exposed"))
EVIL = frozenset(
    (
        "bloodthirsty",
        "cold",
        "vengeful",
        "cruel",
        "malicious",
        "treacherous",
        "manipulative",
    )
)
LABELS = dict(
    observe="Watch the leader closely",
    examine="Ask for a medicine cat’s examination",
    council="Ask the Clan to remove the impostor",
    subdue="Restrain the impostor",
    rescue="Lead a spirit-guided rescue",
    ritual="Ask for a medicine cat vigil",
)


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def selected(game):
    return OWNER in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    )


def history(cat):
    return cat.history.beginning if isinstance(cat.history.beginning, dict) else {}


def read(host):
    row = history(host).get(KEY)
    if row is None:
        return None
    require(
        isinstance(row, dict)
        and row.get("schema") == 1
        and row.get("host_id") == host.ID
        and row.get("stage") in (*ACTIVE, "freed", "ended")
        and all(
            isinstance(row.get(k), str)
            for k in ("possessor_id", "group", "original_trait")
        )
        and all(
            type(row.get(k)) is int and row[k] >= 0 for k in ("started_tick", "clues")
        )
        and isinstance(row.get("actions"), dict)
        and isinstance(row.get("events"), list)
        and all(
            isinstance(row.get(k), list) and all(isinstance(v, str) for v in row[k])
            for k in ("known_ids", "identity_known_ids")
        ),
        "The saved leader investigation needs review.",
    )
    return row


def active(owner):
    return [
        (cat, row)
        for cat in owner.all_cats.values()
        if (row := read(cat)) is not None and row["stage"] in ACTIVE
    ]


def skill(cat, paths):
    return max(
        (
            getattr(s, "tier", 0) or 0
            for s in (
                getattr(cat.skills, "primary", None),
                getattr(cat.skills, "secondary", None),
            )
            if getattr(getattr(s, "path", None), "name", None) in paths
        ),
        default=0,
    )


def spirit_available(cat):
    from scripts.cat.enums import CatGroup

    return (
        cat is not None
        and cat.dead
        and cat.status.group == CatGroup.DARK_FOREST
        and not cat.faded
        and not history(cat).get("brook_soul_lost")
        and str(cat.personality.trait).lower() in EVIL
        and bool(
            rank(cat) in ("warrior", "deputy", "leader")
            or cat.graduated_df
            or history(cat).get("brook_dark_deputy")
            or history(cat).get("brook_dark_commander")
        )
    )


def life_loss(host, previous, remaining, owner, game, rng=random):
    group = current_group(host, game.clan)
    if (
        not selected(game)
        or not 0 < remaining < previous
        or group is None
        or official(owner, game.clan, group, "leader") is not host
        or rank(host) != "leader"
        or host.dead
        or host.faded
        or host.joined_df
        or str(host.personality.trait).lower() in EVIL
        or shunned(host, group)
        or host.history.beginning is not None
        and not isinstance(host.history.beginning, dict)
    ):
        return False
    old = history(host).get(KEY)

    if old is not None and (
        not isinstance(old, dict)
        or old.get("schema") != 1
        or old.get("stage") in ACTIVE
    ):
        return False
    occupied = {row["possessor_id"] for cat, row in active(owner)}
    spirits = [
        cat
        for cat in owner.all_cats.values()
        if spirit_available(cat) and cat.ID not in occupied
    ]
    if not spirits or rng.random() >= 0.01:
        return False
    spirit = rng.choice(spirits)
    row = dict(
        schema=1,
        host_id=host.ID,
        possessor_id=spirit.ID,
        group=group,
        started_tick=tick(game),
        lost_from=previous,
        lost_to=remaining,
        stage="hidden",
        clues=0,
        known_ids=[],
        identity_known_ids=[],
        events=[],
        actions={},
        isolated=False,
        dethroned=False,
        original_trait=str(host.personality.trait),
        last_tick=None,
        clue_moon=None,
    )
    if host.history.beginning is None:
        host.history.beginning = {}
    host.history.beginning[KEY] = row

    return True


def witnesses(owner, game, row):
    return [
        cat
        for cat in owner.all_cats.values()
        if member(cat, row["group"])
        and cat.in_camp
        and not cat.not_working()
        and cat.ID != row["host_id"]
    ]


def emit(
    host,
    row,
    owner,
    game,
    text,
    recipients,
    *,
    kind="Possession clue",
    identified=False,
):
    from scripts.event_class import Single_Event
    from wilder_worlds_core.life_events import brook_record_life

    recipients = list({cat.ID: cat for cat in recipients}.values())
    if not recipients:
        return
    ids = [cat.ID for cat in recipients]
    row["events"].append(dict(tick=tick(game), text=text, recipients=ids, kind=kind))
    participants = [host, *recipients]
    if identified and (spirit := owner.all_cats.get(row["possessor_id"])) is not None:
        participants.append(spirit)
    clan = str(groups(game.clan)[row["group"]].name).removesuffix("Clan") + "Clan"
    brook_record_life(
        participants,
        game.clan.age,
        clan,
        kind,
        text,
        dict(
            ww_tick=tick(game),
            private=kind != "Possession revealed",
            clan_group=row["group"],
        ),
        key=f"possession|{host.ID}|{row['started_tick']}|{len(row['events'])}",
        recipients=ids,
    )
    if game.clan.your_cat.ID in ids:
        game.cur_events_list.append(
            Single_Event(
                escape(text),
                ["misc"],
                list(dict.fromkeys(cat.ID for cat in participants)),
            )
        )


def clue(host, row, owner, game, cats):
    if not cats:
        return
    row["clues"] += 1
    lines = [
        f"{host.name} asks where the leader’s den is, then snaps that the question was a test.",
        f"{host.name} starts to introduce themself by a different name, stops, and refuses to explain.",
        f"{host.name} speaks in an unfamiliar cadence and angrily dismisses questions about the change.",
    ]
    text = lines[(row["clues"] - 1) % len(lines)]
    for cat in cats:
        if cat.ID not in row["known_ids"]:
            row["known_ids"].append(cat.ID)
        if cat is host:
            continue
        relation = cat.relationships.get(host.ID) or cat.create_one_relationship(host)
        relation.trust -= 4
        relation.log.append(text)
    if row["stage"] != "exposed":
        row["stage"] = "suspected"
    emit(host, row, owner, game, text, cats)


def free(host, row, owner, game, reason):
    cats = witnesses(owner, game, row)
    row.update(stage="freed", ended_tick=tick(game), isolated=False)
    if member(host, row["group"]):
        cats.append(host)
    text = reason + f" {host.name} regains control of their body."
    if row["dethroned"]:
        text += " Their removal from office remains in effect; rescuing them does not displace the successor."
    emit(host, row, owner, game, text, cats, kind="Leader rescued from possession")


def advance(owner, game, rng=random):
    if not selected(game):
        return
    now = tick(game)
    for host, row in active(owner):
        if row["last_tick"] == now:
            continue
        row["last_tick"] = now
        if host.dead or host.faded or not member(host, row["group"]):
            row.update(stage="ended", ended_tick=now, isolated=False)
            continue
        spirit = owner.all_cats.get(row["possessor_id"])
        if not spirit_available(spirit):
            free(
                host,
                row,
                owner,
                game,
                "The intruding spirit can no longer keep its hold.",
            )
            continue
        cats = witnesses(owner, game, row)
        if host is game.clan.your_cat and host.in_camp and not host.not_working():
            cats.append(host)
        for cat in cats:
            sight = skill(cat, {"GHOST"})
            if (
                sight < 2
                or cat.ID in row["known_ids"]
                and (sight < 3 or cat.ID in row["identity_known_ids"])
            ):
                continue
            if cat.ID not in row["known_ids"]:
                row["known_ids"].append(cat.ID)
            text = (
                f"You sense an intruding spirit pressing against your own thoughts."
                if cat is host
                else f"{cat.name} sees a second spirit moving behind {host.name}’s eyes."
            )
            if sight >= 3:
                row["identity_known_ids"].append(cat.ID)
                text += f" It is {spirit.name}, a dead Dark Forest cat."
            emit(
                host,
                row,
                owner,
                game,
                text,
                [cat],
                kind="Spirit seen",
                identified=sight >= 3,
            )
        if (
            not row["isolated"]
            and now - row["started_tick"] >= 8
            and row["clue_moon"] != game.clan.age
        ):
            row["clue_moon"] = game.clan.age
            if rng.random() < 0.55:
                clue(host, row, owner, game, cats)
        actor = game.clan.your_cat
        speakers = [
            cat
            for cat in cats
            if cat is not actor and cat.ID in row["identity_known_ids"]
        ]
        if (
            row["clues"] >= 3
            and actor in cats
            and actor.ID not in row["identity_known_ids"]
            and speakers
        ):
            speaker = rng.choice(speakers)
            if actor.ID not in row["known_ids"]:
                row["known_ids"].append(actor.ID)
            row["identity_known_ids"].append(actor.ID)
            emit(
                host,
                row,
                owner,
                game,
                f"{speaker.name} privately tells {actor.name} that {spirit.name}’s spirit is occupying {host.name}’s body.",
                [speaker, actor],
                kind="Possession warning",
                identified=True,
            )


def visible(actor, owner, game):
    group = current_group(actor, game.clan)
    return [
        (host, row)
        for host, row in active(owner)
        if group == row["group"] and actor.ID in row["known_ids"]
    ]


def helpers(owner, game, row, action):
    cats = witnesses(owner, game, row)
    if action in ("examine", "ritual"):
        return [cat for cat in cats if rank(cat) == "medicine cat"]
    return [cat for cat in cats if skill(cat, {"GHOST", "DREAM", "STAR"}) >= 2]


def options(actor, host, owner, game):
    row = read(host)
    if (
        not selected(game)
        or actor.dead
        or (host, row) not in visible(actor, owner, game)
    ):
        return []
    if actor is host:
        return ["resist"] if row["actions"].get("resist") != game.clan.age else []
    result = ["observe"] if not row["isolated"] else []
    if helpers(owner, game, row, "examine"):
        result.append("examine")
    if row["stage"] == "exposed":
        if not row["isolated"]:
            result.append("subdue")
            deputy = official(owner, game.clan, row["group"], "deputy")
            if (
                deputy is not None
                and not deputy.not_working()
                and not shunned(deputy, row["group"])
            ):
                result.append("council")
        result += [
            action
            for action in ("rescue", "ritual")
            if helpers(owner, game, row, action)
        ]
    return [action for action in result if row["actions"].get(action) != game.clan.age]


LABELS["resist"] = "Struggle against the intruding spirit"


def expose(actor, host, row, owner, game, healer):
    cats = witnesses(owner, game, row)
    row["stage"] = "exposed"
    row["known_ids"] = list(
        dict.fromkeys([*row["known_ids"], *(cat.ID for cat in cats)])
    )
    identified = [
        cat
        for cat in cats
        if skill(cat, {"GHOST"}) >= 3 or cat.ID in row["identity_known_ids"]
    ]
    spirit = owner.all_cats[row["possessor_id"]]
    name = (
        f"the dead Dark Forest cat {spirit.name}"
        if identified
        else "an intruding spirit"
    )
    text = f"{healer.name} brings the evidence before the Clan: {host.name}’s body is being controlled by {name}. The true cat must still be rescued."
    if identified:
        row["identity_known_ids"] = list(
            dict.fromkeys([*row["identity_known_ids"], *(cat.ID for cat in cats)])
        )
    emit(
        host,
        row,
        owner,
        game,
        text,
        cats,
        kind="Possession revealed",
        identified=bool(identified),
    )


def act(actor, host, action, owner, game, rng=random):
    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish.",
    )
    require(
        owner.all_cats.get(actor.ID) is actor
        and owner.all_cats.get(host.ID) is host
        and action in options(actor, host, owner, game),
        "This investigation approach is no longer available.",
    )
    from wilder_worlds_core.leadership_journey import savepoint

    with savepoint(owner, game, rng):
        row = read(host)
        row["actions"][action] = game.clan.age
        if action == "resist":
            if rng.random() < (0.30 if row["isolated"] else 0.10):
                free(
                    host,
                    row,
                    owner,
                    game,
                    "You force the intruding spirit out of your thoughts.",
                )
            else:
                emit(
                    host,
                    row,
                    owner,
                    game,
                    "You fight for control, but the intruding spirit forces you back. Your body remains beyond your reach.",
                    [actor],
                )
        elif action == "observe":
            clue(host, row, owner, game, [actor])
        elif action == "examine":
            healer = helpers(owner, game, row, action)[0]
            if row["clues"] >= 4 or any(
                skill(cat, {"GHOST"}) >= 2 for cat in witnesses(owner, game, row)
            ):
                expose(actor, host, row, owner, game, healer)
            else:
                row["clues"] += 1
                emit(
                    host,
                    row,
                    owner,
                    game,
                    f"{healer.name} finds no ordinary fever to explain the changes in {host.name}, but cannot yet explain their cause.",
                    [actor, healer],
                )
        elif action in ("council", "subdue"):
            cats = witnesses(owner, game, row)
            voters = [cat for cat in cats if cat.moons >= 12]
            support = sum(
                getattr(cat.relationships.get(actor.ID), "trust", 0) + row["clues"] * 15
                >= getattr(cat.relationships.get(host.ID), "trust", 0)
                for cat in voters
            )
            success = (
                bool(voters) and support > len(voters) / 2
                if action == "council"
                else rng.random() < min(0.9, 0.45 + actor.experience / 1000)
            )
            if not success:
                emit(
                    host,
                    row,
                    owner,
                    game,
                    "The attempt to remove the impostor fails. The Clan remains divided; the evidence is preserved.",
                    cats,
                )
            else:
                row["isolated"] = True
                if action == "council":
                    from scripts.cat.enums import CatRank

                    deputy = official(owner, game.clan, row["group"], "deputy")
                    counter(host, game).remaining = 0

                    row = read(host)
                    require(
                        host.rank_change(CatRank.WARRIOR, new_thought=False)
                        is not False,
                        "The leader could not leave office.",
                    )
                    if host is game.clan.leader:
                        game.clan.leader = None
                    row["dethroned"] = True
                    text = f"The Clan removes the impostor from office and guards {host.name} while seeking the true cat. {deputy.name} must complete the normal leadership journey before receiving lives."
                else:
                    text = f"The impostor in {host.name}’s body is restrained under guard. "
                    deputy = official(owner, game.clan, row["group"], "deputy")
                    text += (
                        f"{deputy.name} must act for the Clan while the true leader awaits rescue."
                        if deputy is not None
                        and not deputy.not_working()
                        and not shunned(deputy, row["group"])
                        else "The Clan must arrange who will speak for it while the true leader awaits rescue."
                    )
                emit(host, row, owner, game, text, cats, kind="Impostor restrained")
        elif action in ("rescue", "ritual"):
            cats = helpers(owner, game, row, action)
            if rng.random() < min(
                0.9, 0.4 + 0.08 * len(cats) + (0.25 if row["isolated"] else 0)
            ):
                free(
                    host,
                    row,
                    owner,
                    game,
                    "The spirit-guided rescue succeeds."
                    if action == "rescue"
                    else "The medicine cats’ vigil breaks the spirit’s hold.",
                )
            else:
                emit(
                    host,
                    row,
                    owner,
                    game,
                    "The intruding spirit resists. The rescuers withdraw exhausted; the true leader is still trapped.",
                    [actor, *cats],
                )
    return read(host)["stage"]


def after_turn(game):
    from scripts.cat.cats import Cat

    advance(Cat, game)


def install(owner, game):
    register_optional_callbacks(
        game,
        {
            "native.leader.life-loss": lambda cat, before, after: life_loss(
                cat, before, after, owner, game
            )
        },
    )
    if not owner.__dict__.get("_ww_possession_restraint", False):
        native = owner.not_working

        @wraps(native)
        def not_working(cat):
            row = history(cat).get(KEY)
            return bool(
                isinstance(row, dict)
                and row.get("stage") in ACTIVE
                and row.get("isolated")
            ) or native(cat)

        owner.not_working = not_working
        owner._ww_possession_restraint = True
