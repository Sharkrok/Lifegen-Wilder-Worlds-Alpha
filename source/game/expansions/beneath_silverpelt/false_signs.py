from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.life_events import brook_record_life

KEY = "ww_false_signs"
SCHEMERS = frozenset(
    (
        "bloodthirsty",
        "cunning",
        "sneaky",
        "ambitious",
        "shameless",
        "arrogant",
        "cold",
        "vengeful",
        "manipulative",
        "bullying",
        "bossy",
        "smug",
        "secretive",
    )
)
HEALER_TRAITS = frozenset(
    (
        "compassionate",
        "empathetic",
        "faithful",
        "wise",
        "gentle",
        "loving",
        "patient",
        "calm",
        "careful",
        "sweet",
    )
)
HEALER_PATHS = frozenset(
    ("HEALER", "STAR", "OMEN", "DREAM", "CLAIRVOYANT", "PROPHET", "GHOST")
)
REQUIRED = {"like": 70, "trust": 70, "comfort": 60}


def selected(game):
    return "beneath-silverpelt" in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    )


def clock(game):
    return Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))


def ledger(game):
    from integration.core_features import journal

    value = getattr(game.clan, "_ww_journal", None) or journal.load(
        game, from_save=False
    )
    if value.error or value.save_error:
        raise ValueError(
            "The saved journal needs review before a private plan can change."
        )
    return value


def read(state):
    value = state.extra.get(KEY, {"schema": 1, "last_moon": None, "plots": {}})
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("plots"), dict)
    ):
        raise ValueError("The saved private plans need review.")
    for uid, row in value["plots"].items():
        if (
            not isinstance(uid, str)
            or not isinstance(row, dict)
            or any(
                not isinstance(row.get(key), str)
                for key in ("actor", "relative", "group", "kinship")
            )
            or not isinstance(row.get("sessions"), list)
            or not isinstance(row.get("attempts"), int)
            or row.get("pending") is not None
            and not isinstance(row["pending"], dict)
        ):
            raise ValueError("A saved private plan needs review.")
    return deepcopy(value)


def qualified(cat):
    skills = getattr(cat, "skills", None)
    rank = str(getattr(cat.status.rank, "value", cat.status.rank))
    return (
        rank in ("medicine cat", "medicine cat apprentice")
        or str(cat.personality.trait).lower() in HEALER_TRAITS
        or any(
            getattr(getattr(skill, "path", None), "name", None) in HEALER_PATHS
            for skill in (
                getattr(skills, "primary", None),
                getattr(skills, "secondary", None),
            )
        )
    )


def family(owner, game):
    from integration.core_features.family_records import private_births
    from integration.core_features.family_visibility import hidden_edges, blood_parents

    cats = owner.all_cats
    births, uncertain = private_births(game)
    hidden = set(cats) if uncertain else hidden_edges(cats, births)
    parents = {
        str(cat.ID): frozenset(str(i) for i in blood_parents(cat, hidden))
        for cat in cats.values()
    }
    adopted = {
        str(cat.ID): frozenset(
            str(i) for i in getattr(cat, "adoptive_parents", ()) if i is not None
        )
        for cat in cats.values()
    }
    return parents, adopted


def kinship(actor, relative, cats, parents, adopted):

    a, b = str(actor.ID), str(relative.ID)
    if a == b:
        return None
    gap = actor.moons - relative.moons
    if parents.get(a, frozenset()) & parents.get(b, frozenset()):
        return ("older sibling", True) if gap > 6 else ("sibling", False)
    household_a = parents.get(a, frozenset()) | adopted.get(a, frozenset())
    household_b = parents.get(b, frozenset()) | adopted.get(b, frozenset())
    if (
        abs(gap) <= 6
        and household_a & household_b
        and (
            adopted.get(a, frozenset()) & household_b
            or adopted.get(b, frozenset()) & household_a
        )
    ):
        return "adoptive sibling", False
    if gap > 0:
        for parent in household_b:
            if parent == a or parent not in cats:
                continue
            parent_family = parents.get(parent, frozenset()) | adopted.get(
                parent, frozenset()
            )
            if household_a & parent_family:
                return "aunt or uncle", True
    return None


def opinion(actor, relative):
    relation = relative.relationships.get(str(actor.ID))
    return {field: getattr(relation, field, 0) for field in REQUIRED}


def ready(row, actor, relative):
    return all(
        value >= REQUIRED[field] for field, value in opinion(actor, relative).items()
    ) and (not row["cultivation"] or len(set(row["sessions"])) >= 3)


def available(cat):
    return (
        cat is not None
        and not cat.dead
        and not getattr(cat, "faded", False)
        and getattr(cat, "in_camp", False)
    )


def pair(row, owner, game, edges, *, present=True):
    actor, relative = (
        owner.all_cats.get(row["actor"]),
        owner.all_cats.get(row["relative"]),
    )
    living = lambda cat: (
        cat is not None and not cat.dead and not getattr(cat, "faded", False)
    )
    if not (
        living(actor)
        and living(relative)
        and (not present or available(actor) and available(relative))
        and member(actor, row["group"])
        and member(relative, row["group"])
        and qualified(relative)
    ):
        return None
    connection = kinship(actor, relative, owner.all_cats, *edges)
    if connection != (row["kinship"], row["cultivation"]):
        return None
    return actor, relative


@contextmanager
def transaction(state, game, rng, *, get_saved=None, set_saved=None):

    before_extra, dirty = state.extra, state.dirty
    feed, previous_feed = game.cur_events_list, list(game.cur_events_list)
    random_state = rng.getstate()
    saved = get_saved() if get_saved else None
    touched = {}

    def touch(cat):
        if cat.ID in touched:
            return
        relations = dict(cat.relationships)
        values = {
            ident: dict(rel.__dict__, log=list(rel.log))
            for ident, rel in relations.items()
        }
        touched[cat.ID] = cat, cat.history.beginning, relations, values
        cat.history.beginning = (
            deepcopy(cat.history.beginning) if cat.history.beginning is not None else {}
        )

    try:
        yield touch
        if game.cur_events_list is not feed:
            raise ValueError("The event feed changed during a private conversation.")
        state.dirty = True
        if set_saved:
            set_saved(False)
    except Exception:
        state.extra, state.dirty = before_extra, dirty
        for cat, history, relations, values in touched.values():
            cat.history.beginning = history
            cat.relationships.clear()
            cat.relationships.update(relations)
            for ident, relation in relations.items():
                relation.__dict__.clear()
                relation.__dict__.update(values[ident])
        feed[:] = previous_feed
        game.cur_events_list = feed
        rng.setstate(random_state)
        if set_saved:
            set_saved(saved)
        raise


def remember(row, actor, relative, game, now, kind, text, touch, *, public=False):
    for cat in (actor, relative):
        touch(cat)
    details = dict(
        kinship=row["kinship"],
        cultivation_required=row["cultivation"],
        bond_sessions=len(set(row["sessions"])),
        target_opinion=opinion(actor, relative),
        required_opinion=dict(REQUIRED),
        attempt=row["attempts"],
        private=True,
        plot=row["id"],
    )
    if row["agreed"] is not None:
        details["pact_started"] = row["agreed"]
    brook_record_life(
        [actor, relative],
        now.moon,
        game.clan.name,
        kind,
        text,
        details,
        key=f"false-sign|{row['id']}|{now.tick}|{kind}",
    )
    player = game.clan.your_cat
    if (public and current_group(player, game.clan) == row["group"]) or player in (
        actor,
        relative,
    ):
        from scripts.event_class import Single_Event

        game.cur_events_list.append(
            Single_Event(text, ["relation", "misc"], [actor.ID, relative.ID])
        )


def cultivate(row, actor, relative, game, now, touch):
    if now.moon in row["sessions"]:
        return
    touch(actor)
    touch(relative)
    if str(actor.ID) not in relative.relationships:
        relative.create_one_relationship(actor)
    relation = relative.relationships[str(actor.ID)]
    for field, gain in (("like", 4), ("trust", 5), ("comfort", 4)):
        setattr(relation, field, min(100, getattr(relation, field) + gain))
    row["sessions"].append(now.moon)
    text = (
        f"{actor.name} spends time listening to {relative.name} and tending their family bond, "
        f"hoping that {relative.name} will one day support their ambitions."
    )
    relation.log.append(text)
    remember(row, actor, relative, game, now, "Cultivated family bond", text, touch)


def propose(row, actor, relative, game, now, rng, touch, *, accepted=None):
    if row.get("proposal_moon") == now.moon:
        raise ValueError("This relative has already answered a proposal this moon.")
    row["proposal_moon"] = now.moon
    row["attempts"] += 1
    chance = max(
        0.10,
        min(
            0.80,
            0.40
            + opinion(actor, relative)["trust"] / 250
            + (8 - getattr(relative.personality, "lawfulness", 8)) / 40,
        ),
    )
    agreement = ready(row, actor, relative) and (
        rng.random() < chance if accepted is None else accepted
    )
    if agreement:
        row["agreed"] = now.moon
    text = (
        f"{actor.name} asks {relative.name} to invent signs from StarClan supporting their future as deputy and leader. "
        + (
            f"{relative.name} agrees to the secret pact."
            if agreement
            else f"{relative.name} refuses to promise false signs."
        )
    )
    remember(
        row,
        actor,
        relative,
        game,
        now,
        "False-sign pact" if agreement else "False-sign refusal",
        text,
        touch,
    )


def endorse(row, actor, relative, game, now, touch):
    if not ready(row, actor, relative) or actor.moons < 12 or relative.moons < 6:
        raise ValueError("The family bond or ages no longer support this plan.")
    row["endorsed"] = now.moon
    touch(relative)
    relative.history.beginning.setdefault("brook_symbolic_schemes", []).append(
        dict(
            id=row["id"],
            candidate=str(actor.ID),
            relative=str(relative.ID),
            clan_group=row["group"],
            moon=now.moon,
            ww_tick=now.tick,
            fabricated=True,
            revealed_to_clan=False,
        )
    )

    private = f"{relative.name} stages a sign from StarClan to support {actor.name}, fulfilling their secret family pact."
    remember(row, actor, relative, game, now, "Staged StarClan sign", private, touch)
    player = game.clan.your_cat
    if current_group(player, game.clan) == row["group"]:
        from scripts.event_class import Single_Event

        claim = f"{relative.name} reports a sign from StarClan: {actor.name} may have a future as deputy and leader."
        game.cur_events_list.append(
            Single_Event(claim, ["misc"], [actor.ID, relative.ID])
        )


def invite(row, who, kind, actor, relative, game, now, touch):
    row["pending"] = dict(who=str(who.ID), kind=kind, moon=now.moon)

    other = relative if who is actor else actor
    remember(
        row,
        actor,
        relative,
        game,
        now,
        "Private family invitation",
        f"{other.name} wants a private word. You can answer in What you know on your profile.",
        touch,
    )


def advance(owner, game, rng):
    if not selected(game):
        return False
    now = clock(game)
    if not now.moon_boundary:
        return False
    state = ledger(game)
    with state.lock:
        value = read(state)
        if value["last_moon"] == now.moon:
            return False
        edges = family(owner, game)
        roster = [
            cat
            for cat in owner.all_cats.values()
            if available(cat) and current_group(cat, game.clan) is not None
        ]
        player = game.clan.your_cat
        with transaction(state, game, rng) as touch:
            for actor in roster:
                if (
                    actor.moons < 1
                    or str(actor.personality.trait).lower() not in SCHEMERS
                ):
                    continue
                group = current_group(actor, game.clan)
                for relative in roster:
                    if not member(relative, group) or not qualified(relative):
                        continue
                    connection = kinship(actor, relative, owner.all_cats, *edges)
                    if connection is None:
                        continue
                    uid = sha256(
                        f"{group}|{actor.ID}|{relative.ID}".encode()
                    ).hexdigest()[:24]
                    value["plots"].setdefault(
                        uid,
                        dict(
                            id=uid,
                            actor=str(actor.ID),
                            relative=str(relative.ID),
                            group=group,
                            kinship=connection[0],
                            cultivation=connection[1],
                            started=now.moon,
                            sessions=[],
                            attempts=0,
                            agreed=None,
                            endorsed=None,
                            pending=None,
                        ),
                    )
            for row in value["plots"].values():
                participants = pair(row, owner, game, edges)
                if participants is None:
                    continue
                actor, relative = participants
                request = row["pending"]
                if request is not None:
                    if request["moon"] >= now.moon:
                        continue
                    row["pending"] = None
                if row["endorsed"] is not None:
                    continue
                if row["agreed"] is not None:
                    if (
                        ready(row, actor, relative)
                        and actor.moons >= 12
                        and relative.moons >= 6
                    ):
                        if relative is player:
                            invite(
                                row,
                                player,
                                "endorse",
                                actor,
                                relative,
                                game,
                                now,
                                touch,
                            )
                        else:
                            endorse(row, actor, relative, game, now, touch)
                    continue
                if row["cultivation"] and not ready(row, actor, relative):
                    feelings = opinion(actor, relative)
                    if (
                        feelings["like"] < 0
                        or feelings["trust"] < 0
                        or rng.random() >= 0.35
                    ):
                        continue
                    if player in participants:
                        invite(
                            row, player, "cultivate", actor, relative, game, now, touch
                        )
                    else:
                        cultivate(row, actor, relative, game, now, touch)
                elif ready(row, actor, relative):
                    if player in participants:
                        invite(
                            row,
                            player,
                            "propose" if player is actor else "agree",
                            actor,
                            relative,
                            game,
                            now,
                            touch,
                        )
                    else:
                        propose(row, actor, relative, game, now, rng, touch)
            value["last_moon"] = now.moon
            state.extra = dict(state.extra, **{KEY: value})
    return True


def pending(owner, game):
    state = ledger(game)
    value = read(state)
    edges, now = family(owner, game), clock(game)
    rows = [
        row
        for row in value["plots"].values()
        if row["pending"] is not None
        and row["pending"].get("who") == str(game.clan.your_cat.ID)
        and row["pending"].get("moon") == now.moon
        and pair(row, owner, game, edges) is not None
    ]
    return value, rows


def respond(owner, game, expected, uid, accept, rng, *, get_saved, set_saved):
    if getattr(game, "_ww_weekly_turn_processing", False) or not selected(game):
        raise ValueError("Wait for the weekly turn to finish.")
    state, now = ledger(game), clock(game)
    with state.lock:
        value, choices = pending(owner, game)
        if value != expected or uid not in {row["id"] for row in choices}:
            raise ValueError("The invitation changed. Review your private plans again.")
        row = value["plots"][uid]
        actor, relative = pair(row, owner, game, family(owner, game))
        kind = row["pending"]["kind"]
        if kind != "cultivate" and not ready(row, actor, relative):
            raise ValueError("The family bond has changed; this plan cannot go ahead.")
        if kind == "cultivate" and any(
            opinion(actor, relative)[field] < 0 for field in ("like", "trust")
        ):
            raise ValueError(
                "This relative is no longer willing to spend that time together."
            )
        with transaction(
            state, game, rng, get_saved=get_saved, set_saved=set_saved
        ) as touch:
            row["pending"] = None
            if not accept:
                remember(
                    row,
                    actor,
                    relative,
                    game,
                    now,
                    "Declined family plan",
                    f"{game.clan.your_cat.name} declines the private family plan. Nothing is promised or announced.",
                    touch,
                )
            elif kind == "cultivate":
                cultivate(row, actor, relative, game, now, touch)
            elif kind in ("propose", "agree"):
                propose(
                    row,
                    actor,
                    relative,
                    game,
                    now,
                    rng,
                    touch,
                    accepted=True if kind == "agree" else None,
                )
            elif kind == "endorse" and row["agreed"] is not None:
                endorse(row, actor, relative, game, now, touch)
            else:
                raise ValueError("The invitation is no longer available.")
            state.extra = dict(state.extra, **{KEY: value})
    return True


def deputy_weight(owner, game, cat, *, group="1"):

    if not selected(game):
        return 1.0
    state = getattr(game.clan, "_ww_journal", None)
    if state is None or state.error or state.save_error:
        return 1.0
    value = read(state)
    edges = family(owner, game)
    for row in value["plots"].values():
        if (
            row["actor"] != str(cat.ID)
            or row["group"] != group
            or row["endorsed"] is None
        ):
            continue
        participants = pair(row, owner, game, edges, present=False)
        if participants is None or not ready(row, *participants) or cat.moons < 12:
            continue
        relative = participants[1]
        claims = (relative.history.beginning or {}).get("brook_symbolic_schemes", ())
        if any(
            claim.get("id") == row["id"]
            and claim.get("fabricated") is True
            and claim.get("revealed_to_clan") is not True
            for claim in claims
        ):
            return 2.0
    return 1.0
