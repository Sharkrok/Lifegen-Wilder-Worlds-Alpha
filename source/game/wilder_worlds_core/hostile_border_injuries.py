from copy import deepcopy
from hashlib import sha256

from integration.quarter_moon.clock import Calendar
from .clan_relations import score
from .clan_wars import target_group, at_war_with
from .hearing_jurisdiction import current_group
from .services import rank


IDENTIFIER = "gen_injury_catbite_anyotherclanhostileany1"
COASTAL = "bch_death_drown_any3"
TORN_EAR = "gen_injury_tornear_anymultistatus2"
EVENTS = frozenset((IDENTIFIER, COASTAL, TORN_EAR))
EAR_ORIGINAL = "m_c accidentally crossed the border on patrol and got {PRONOUN/m_c/poss} ear torn by an enemy warrior."
EAR_HISTORY = [
    dict(
        cats=["m_c"],
        scar="m_c's ear was torn when {PRONOUN/m_c/subject} accidentally crossed the border and was caught by an enemy warrior.",
        death="m_c died to an injury from an enemy warrior.",
    )
]
EAR_BOUND_HISTORY = [
    dict(
        cats=["m_c"],
        scar="r_c tore m_c’s ear when m_c strayed across the o_c_n border.",
        death="m_c died from a wound r_c inflicted at the o_c_n border.",
    )
]
RECEIPTS = "ww_hostile_border_incidents"
ORIGINAL_TEXT = (
    "On a border patrol near the o_c_n border, m_c could no longer take o_c_n's jeers and smirks. "
    "{PRONOUN/m_c/subject/CAP} lashed out at the first jeering cat {PRONOUN/m_c/subject} saw, although the "
    "hotheaded move ensured {PRONOUN/m_c/subject} didn't escape the skirmish without injury."
)
TEXT = (
    "While checking the o_c_n border, m_c encounters n_c:0. n_c:0 jeers at "
    "{PRONOUN/m_c/object}, and m_c lashes out. n_c:0 fights back, leaving m_c with a bite "
    "before the cats pull apart."
)
ACTOR = dict(
    age=["-kitten"],
    status=["any"],
    relationship_status=[],
    skill=[],
    not_skill=[],
    trait=[
        "troublesome",
        "fierce",
        "bloodthirsty",
        "cold",
        "bold",
        "daring",
        "righteous",
        "ambitious",
        "confident",
        "adventurous",
        "shameless",
        "vengeful",
        "arrogant",
        "competitive",
        "flamboyant",
        "rebellious",
    ],
    not_trait=[],
    backstory=[],
    dies=False,
    gender=[],
)
EAR_ACTOR = dict(ACTOR, age=["any"], status=["-kitten"], trait=[])
HISTORY = [
    dict(
        cats=["m_c"],
        scar="m_c was scarred in a fight against o_c_n.",
        death="m_c died from {PRONOUN/m_c/poss} wounds after a battle with o_c_n.",
    )
]
INJURY = [dict(cats=["m_c"], injuries=["cat bite"])]
REACTION = [
    dict(
        cats_from=["clan", "high_stable", "high_lawful"],
        cats_to=["m_c"],
        values=["respect"],
        amount=-5,
        log={
            "cats_from": "cat_from was unimpressed to hear that cat_to impulsively attacked another Clan's patrol."
        },
    )
]
BOUND_HISTORY = [
    dict(
        cats=["m_c"],
        scar="m_c was scarred by r_c during a fight at the o_c_n border.",
        death="m_c died from complications of a bite received in a fight with r_c at the o_c_n border.",
    )
]
COASTAL_ORIGINAL = "m_c drowned after being pushed out to sea by o_c_n warriors."
COASTAL_ACTOR = dict(
    age=["any"],
    status=[
        "apprentice",
        "warrior",
        "leader",
        "deputy",
        "mediator",
        "mediator apprentice",
        "medicine cat",
        "medicine cat apprentice",
    ],
    relationship_status=[],
    skill=[],
    not_skill=[],
    trait=[],
    not_trait=[],
    backstory=[],
    dies=True,
    gender=[],
)
COASTAL_HISTORY = [
    dict(cats=["m_c"], death="m_c was pushed out to sea by enemy warriors.")
]
COASTAL_BOUND_HISTORY = [
    dict(
        cats=["m_c"],
        death="m_c drowned after r_c and n_c:1 of o_c_n forced {PRONOUN/m_c/object} into deep water during a fight.",
    )
]
COASTAL_TEXT = (
    "At the shore in c_n territory, m_c is caught alone by n_c:0 and n_c:1 of o_c_n. "
    "During the fight, the warriors drive {PRONOUN/m_c/object} into water too deep to stand in "
    "and strike whenever {PRONOUN/m_c/subject} tries to reach the shallows. "
    "Exhausted by the struggle, m_c falls still in the water before the attackers withdraw."
)
COASTAL_PAIR_TEXT = (
    "On the coast in c_n territory, m_c and n_c:2 are ambushed by n_c:0 and n_c:1 of o_c_n. "
    "n_c:0 blocks n_c:2 while n_c:1 forces m_c into deep water. n_c:2 fights to reach "
    "{PRONOUN/m_c/object}, but cannot get past the other warrior in time. m_c falls still "
    "in the water before the attackers withdraw."
)
CONTRACT_MARKER = "_ww_hostile_source_contract"


def _original(identifier):
    return {TORN_EAR: EAR_ORIGINAL, IDENTIFIER: ORIGINAL_TEXT, COASTAL: COASTAL_ORIGINAL}[identifier]


def _bound_history(identifier):
    return {TORN_EAR: EAR_BOUND_HISTORY, IDENTIFIER: BOUND_HISTORY, COASTAL: COASTAL_BOUND_HISTORY}[identifier]


def contract(event):
    coastal = event.event_id == COASTAL
    if event.event_id not in EVENTS:
        return False
    ear = event.event_id == TORN_EAR
    original = _original(event.event_id)
    history = EAR_HISTORY if ear else COASTAL_HISTORY if coastal else HISTORY
    bound = _bound_history(event.event_id)
    reactions = REACTION if event.event_id == IDENTIFIER else []
    injury = [dict(cats=["m_c"], injuries=["torn ear"])] if ear else INJURY
    clan = (dict(current_rep=["hostile", "neutral"], changed=-1) if ear
            else dict(current_rep=["hostile"], changed=-3))

    consequences = (
        event.history == history
        and event.relationships == reactions
        or getattr(event, CONTRACT_MARKER, None)
        == sha256(original.encode()).hexdigest()
        and event.history == bound
        and event.relationships == []
    )
    return (
        event.text_template == original
        and event.m_c == (EAR_ACTOR if ear else COASTAL_ACTOR if coastal else ACTOR)
        and not event.r_c
        and event.location == (["beach"] if coastal else ["any"])
        and event.season == ["any"]
        and event.sub_type == (["war"] if coastal else [])
        and not event.tags
        and event.injury == ([] if coastal else injury)
        and consequences
        and event.other_clan == clan
        and not any(
            getattr(event, key, None)
            for key in (
                "new_cat_attributes",
                "new_accessory",
                "new_gender",
                "outsider",
                "supplies",
                "future_event",
                "exclude_involved",
                "faith_effect",
            )
        )
    )


def _tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def _context(event, actor, target, owner, game):
    from .outdoor_incidents import _present

    group = current_group(actor, game.clan) if actor is not None else None
    neighbor = target_group(game.clan, target)
    coastal = event.event_id == COASTAL
    if (
        not contract(event)
        or group is None
        or neighbor is None
        or group == neighbor
        or score(game.clan, group, neighbor) >= (18 if event.event_id == TORN_EAR else 7)
        or not coastal
        and ("torn ear" if event.event_id == TORN_EAR else "cat bite") in actor.injuries
        or getattr(actor, "example", False)
        or getattr(actor.status, "is_outsider", False)
        or event.event_id == IDENTIFIER
        and actor.personality.trait not in ACTOR["trait"]
        or actor.moons < 6
        or rank(actor)
        not in (
            COASTAL_ACTOR["status"]
            if coastal
            else ("warrior", "deputy", "leader", "apprentice")
        )
        or not _present(actor, owner, game, recorded=True)
    ):
        return None
    if coastal and not at_war_with(game.clan, group, neighbor):
        return None
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capabilities = getattr(runtime, "capabilities", ())
    outing = None
    if "the-warriors-path.weekly-activities" in capabilities:
        if coastal:
            return None
        key = "the-warriors-path.outdoor-context"
        if key not in capabilities:
            return None
        for partner in owner.all_cats.values():
            if current_group(partner, game.clan) == group:
                options = dict(
                    kinds=("hunting", "border", "med") if coastal else ("border",),
                    allow_joined=True,
                )
                if not coastal:
                    options["border_target"] = neighbor
                outing = runtime.get(key)(actor, partner, game, **options)
                if outing is not None:
                    break
        if outing is None:
            return None
    elif "apprentice" in rank(actor) or not _present(actor, owner, game):
        return None
    episode = outing["id"] if outing is not None else str(_tick(game))
    rows = (actor.history.beginning or {}).get(RECEIPTS, [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Saved border injury history needs review")
    if any(row.get("episode") == episode for row in rows):
        return None
    context = dict(
        group=group, target=neighbor, outing=deepcopy(outing), episode=episode
    )
    if event.event_id == TORN_EAR:
        destination = (outing or {}).get("destination") or {}
        site = (outing or {}).get("field_site")
        if site and (site["group"] != group or site["category"] != "border"
                     or site["id"] != destination.get("id")):
            return None
        if outing and "beyond-the-borders.patrol-prepare" in capabilities and not destination.get("name"):
            return None
        context["area"] = _area(game, group, destination)
    if coastal:
        from .field_conflict import capture, recorded

        conflict = (
            recorded(outing, game, group)
            if outing is not None
            else capture(game, group, _tick(game))
        )
        if (
            conflict is None
            or conflict["war"] != neighbor
            or conflict["relations"].get(neighbor, 30) >= 7
        ):
            return None
        party = (outing or {}).get("participants", [actor.ID])

        if (
            not isinstance(party, list)
            or party.count(actor.ID) != 1
            or not 1 <= len(party) <= 2
        ):
            return None
        companions = []
        for identifier in party:
            if identifier == actor.ID:
                continue
            cat = owner.all_cats.get(identifier)
            if current_group(cat, game.clan) != group or not _present(
                cat, owner, game, recorded=True
            ):
                return None
            companions.append(cat)
        context.update(conflict=conflict, companions=companions)
        from .ground_conditions import evidence

        ground = evidence("saltwater", actor, game, outing)
        if ground is None or ground["conditions"]["biome"] != "beach":
            return None

        site = (outing or {}).get("field_site")
        if site is not None:
            if (
                site.get("schema") != 1
                or site.get("group") != group
                or site.get("id") != (outing.get("destination") or {}).get("id")
            ):
                return None
            coastal_site = (
                site.get("water_body") in ("sea", "ocean")
                and site.get("significant_water") is True
                or site.get("id") == "river_edge"
                and site.get("category") == "water"
                and site.get("biome") == "beach"
            )
            if not coastal_site or site.get("category") == "camp":
                return None
        elif outing is not None and (
            "beyond-the-borders.patrol-prepare" in capabilities
            or outing.get("destination")
        ):
            return None
        context["ground"] = ground
    return context


def _area(game, group, destination):
    from html import escape
    from .clan_relations import groups

    name = destination.get("name")
    if name and " border - " not in name:
        return escape(name)
    clan = groups(game.clan)[group]
    biome = str(getattr(clan, "override_biome", None) or getattr(clan, "biome", "")).lower()
    area = {
        "forest": "the edge of the woods",
        "plains": "the tall grass at the edge of the moor",
        "mountainous": "the rocky slope",
        "beach": "the tideline",
        "desert": "the dry wash",
        "wetlands": "the reed beds",
    }.get(biome, "the bend in the boundary trail")
    if name:
        direction = escape(name.split(" border - ")[0].lower())
        return f"{area} on the {direction} border"
    return area


def opponents(actor, group, owner, game, *, coastal=False):
    from .foreign_short_cast import usable
    from .foreign_population import select

    known, pool = select(actor, group, "warrior", 1, owner.all_cats)

    def willing(cat):
        personality = cat.personality
        return (
            str(personality.trait) == "bloodthirsty"
            or getattr(personality, "aggression", 0) >= 12
            and getattr(personality, "lawfulness", 16) <= 6
        )

    return [
        cat
        for cat in (*known, *pool)
        if usable(cat, group, game)
        and (not coastal or cat is not game.clan.your_cat and willing(cat))
    ]


def available(event, actor, target, owner, game):
    frame = _context(event, actor, target, owner, game)
    coastal = event.event_id == COASTAL
    return frame is not None and len(
        opponents(actor, frame["target"], owner, game, coastal=coastal)
    ) >= (2 if coastal else 1)


def bind(event, target, owner, game, rng):
    from .foreign_short_cast import history_place
    from .outdoor_incidents import _present

    frame = _context(event, event.main_cat, target, owner, game)
    if frame is None:
        return False
    pool = opponents(
        event.main_cat, frame["target"], owner, game, coastal=event.event_id == COASTAL
    )
    if not pool:
        return False
    visitor = rng.choice(pool)
    if not any(visitor is cat for cat in pool):
        return False
    attackers = [visitor]
    if event.event_id == COASTAL:
        remaining = [cat for cat in pool if cat is not visitor]
        if not remaining:
            return False
        second = rng.choice(remaining)
        if not any(second is cat for cat in remaining):
            return False
        attackers.append(second)
    frame["place"] = history_place(event.event_id, event.main_cat, visitor, game)
    if frame["place"] is None:
        return False
    witnesses = []
    if event.event_id == COASTAL:
        witnesses = frame.pop("companions")
    if frame["outing"] is not None and event.event_id != COASTAL:
        witnesses = [
            cat
            for identifier in frame["outing"]["participants"]
            if (cat := owner.all_cats.get(identifier)) is not None
            and cat is not event.main_cat
            and current_group(cat, game.clan) == frame["group"]
            and _present(cat, owner, game, recorded=True)
        ]
    event.new_cats.extend([cat] for cat in attackers)
    if event.event_id == COASTAL and witnesses:
        event.new_cats.append(witnesses)
    disapproving = (
        []
        if event.event_id != IDENTIFIER
        else [
            cat
            for cat in witnesses
            if cat.personality.stability > 8 and cat.personality.lawfulness > 8
        ]
    )
    if disapproving:
        event.new_cats.append(disapproving)
    event.all_involved_cat_ids.extend(
        cat.ID
        for cat in (*attackers, *witnesses)
        if cat.ID not in event.all_involved_cat_ids
    )
    if event.event_id == TORN_EAR:
        area = frame["area"]
        frame["place"]["label"] += " — " + area
        boundary = "scent line" if "border" in area.lower() else "border"
        event.text = (
            f"While patrolling near {area}, m_c strays across the {boundary} into o_c_n territory. "
            "n_c:0, a warrior of o_c_n, lashes out and tears {PRONOUN/m_c/poss} ear."
        )
    elif event.event_id == COASTAL:
        event.text = COASTAL_PAIR_TEXT if witnesses else COASTAL_TEXT
    else:
        event.text = TEXT
    event.relationships = []
    event.history = deepcopy(_bound_history(event.event_id))
    setattr(event, CONTRACT_MARKER, sha256(_original(event.event_id).encode()).hexdigest())
    event._ww_hostile_border = dict(
        frame,
        opponent=visitor,
        attackers=attackers,
        witnesses=witnesses,
        disapproving=disapproving,
    )
    return True


def relationships(event):
    frame = getattr(event, "_ww_hostile_border", None)
    if frame is None:
        return []
    if event.event_id == COASTAL:
        result = []
        for attacker in ("n_c:0", "n_c:1"):
            result.extend(
                [
                    dict(
                        cats_from=["m_c"],
                        cats_to=[attacker],
                        values=["like", "trust", "comfort", "respect"],
                        amount=-25,
                        log={"cats_from": event.text},
                    ),
                    dict(
                        cats_from=[attacker],
                        cats_to=["m_c"],
                        values=["like", "trust", "respect"],
                        amount=-5,
                        log={"cats_from": event.text},
                    ),
                ]
            )
        if frame["witnesses"]:
            result.append(
                dict(
                    cats_from=["n_c:2"],
                    cats_to=["n_c:0", "n_c:1"],
                    values=["like", "trust", "comfort", "respect"],
                    amount=-10,
                    log={"cats_from": event.text},
                )
            )
        return result
    result = [
        dict(
            cats_from=[first],
            cats_to=[second],
            values=["like", "trust", "comfort"],
            amount=-10 if event.event_id == TORN_EAR and first == "m_c" else -5,
            log={"cats_from": event.text},
        )
        for first, second in (("m_c", "n_c:0"), ("n_c:0", "m_c"))
    ]
    if frame["disapproving"]:
        result.append(
            dict(
                cats_from=["n_c:1"],
                cats_to=["m_c"],
                values=["respect"],
                amount=-5,
                log={
                    "cats_from": "cat_from saw cat_to impulsively attack another Clan's warrior at the border."
                },
            )
        )
    return result


def remember(event, game):
    from .life_events import brook_record_life

    frame = getattr(event, "_ww_hostile_border", None)
    if frame is None:
        return
    actor, visitor = event.main_cat, frame["opponent"]
    row = {
        key: deepcopy(frame[key])
        for key in ("group", "target", "outing", "episode", "place")
    }
    original = _original(event.event_id)
    row.update(
        source=event.event_id,
        source_hash=sha256(original.encode()).hexdigest(),
        actor=actor.ID,
        opponent=visitor.ID,
        witnesses=[cat.ID for cat in frame["witnesses"]],
        reported_tick=_tick(game),
    )
    if event.event_id == COASTAL:
        row.update(
            attackers=[cat.ID for cat in frame["attackers"]],
            ground=deepcopy(frame["ground"]),
            conflict=deepcopy(frame["conflict"]),
            private=True,
            actor_dead=actor.dead,
            life_change=deepcopy(getattr(event, "_ww_life_changes", {}).get(actor.ID)),
        )
    if actor.history.beginning is None:
        actor.history.beginning = {}
    actor.history.beginning.setdefault(RECEIPTS, []).append(row)
    people = [actor, *frame["attackers"], *frame["witnesses"]]
    kind = "Coastal attack" if event.event_id == COASTAL else "Border fight"
    key = "coastal_attack" if event.event_id == COASTAL else "border_fight"
    brook_record_life(
        people,
        game.clan.age,
        row["place"]["label"],
        kind,
        event.text,
        row,
        key=f"{key}|{actor.ID}|{frame['episode']}",
        recipients=[cat.ID for cat in people],
        observers=[cat.ID for cat in people],
    )
    notice = game.cur_events_list[-1]
    if event.event_id == COASTAL:
        coastal_notice(event, notice, game, row)
        return
    notice._ww_event_unknown_fields = {
        **getattr(notice, "_ww_event_unknown_fields", {}),
        "ww_hostile_border_incident": deepcopy(row),
    }


def coastal_notice(event, notice, game, row, owner=None):
    from html import escape
    from .leader_event_privacy import FIELD, text
    from .hearing_jurisdiction import member
    from .services import optional_callback

    if owner is None:
        from scripts.cat.cats import Cat as owner
    frame = event._ww_hostile_border
    actor = event.main_cat
    full = text(notice.text)
    if reported(event):
        speaker = (
            actor
            if not actor.dead
            else next(cat for cat in frame["witnesses"] if not cat.dead)
        )
        account = (
            full
            if actor.dead
            else escape(str(actor.name))
            + " survives an attack by "
            + " and ".join(escape(str(cat.name)) for cat in frame["attackers"])
            + " on the "
            + escape(frame["place"]["label"])
            + "."
        )
        public = (
            account
            + " "
            + escape(str(speaker.name))
            + " returns and reports the attack."
        )
        visible_ids = list(event.all_involved_cat_ids)
    else:
        public = (
            escape(str(actor.name))
            + " is found drowned on the "
            + escape(frame["place"]["label"])
            + ". No surviving witness can say what happened."
        )
        visible_ids = [actor.ID]

    people = [actor, *frame["attackers"], *frame["witnesses"]]
    viewer = game.clan.your_cat
    firsthand = any(viewer is cat for cat in people)
    rendered = full if firsthand else public
    notice.text = rendered
    notice.cats_involved = (
        list(event.all_involved_cat_ids) if firsthand else visible_ids
    )
    if not firsthand and not reported(event) and hasattr(notice, "cat_dict"):
        notice.cat_dict = {
            key: cat for key, cat in notice.cat_dict.items() if cat is actor
        }
    readers = (
        [str(cat.ID) for cat in people]
        if firsthand
        else [
            str(cat.ID)
            for cat in owner.all_cats.values()
            if member(cat, frame["group"])
        ]
    )
    notice._ww_event_unknown_fields = {
        **getattr(notice, "_ww_event_unknown_fields", {}),
        FIELD: dict(
            schema=1,
            source=event.event_id,
            subject=actor.ID,
            readers=readers,
            text_sha256=sha256(rendered.encode()).hexdigest(),
        ),
        "ww_hostile_border_incident": dict(
            source=event.event_id,
            actor=actor.ID,
            group=frame["group"],
            place=deepcopy(frame["place"]),
            reported=reported(event),
            actor_dead=actor.dead,
        ),
    }


def death_history(event, native, game=None):

    frame = getattr(event, "_ww_hostile_border", None)
    if event.event_id != COASTAL or frame is None:
        return native()
    partner, history = event.random_cat, event.history
    try:
        event.random_cat = frame["opponent"]
        text = COASTAL_BOUND_HISTORY[0]["death"].replace(
            "n_c:1", str(frame["attackers"][1].name)
        )
        change = getattr(event, "_ww_life_changes", {}).get(event.main_cat.ID, {})
        if change.get("leader") and not event.main_cat.dead:
            text = text.replace("m_c drowned after", "m_c lost a life after")
        event.history = [dict(cats=["m_c"], death=text)]
        result = native()
        if game is not None:
            record_attack(event, game)
        return result
    finally:
        event.random_cat, event.history = partner, history


def reported(event):
    frame = getattr(event, "_ww_hostile_border", None)
    return (
        event.event_id != COASTAL
        or frame is None
        or not event.main_cat.dead
        or any(not cat.dead for cat in frame["witnesses"])
    )


def record_attack(event, game):

    frame = event._ww_hostile_border
    if frame.get("cause_recorded"):
        return
    victim = event.main_cat
    change = getattr(event, "_ww_life_changes", {}).get(victim.ID, {})
    lost = change.get("before", 0) - change.get("after", 0)
    if not victim.dead and not (change.get("leader") is True and lost > 0):
        return
    from .object_graph import Graph

    graph = Graph()
    graph.visit(frame)
    for cat in (victim, *frame["attackers"]):
        graph.object(cat)
        graph.object(cat.history)
    try:
        known = [cat.ID for cat in (victim, *frame["attackers"], *frame["witnesses"])]
        for attacker in frame["attackers"]:
            if victim.dead:
                attacker.history.add_murder(attacker.ID, victim)
                attacker.history.reveal_murder(
                    victim, attacker.ID, aware_individuals=known
                )
            else:
                if attacker.history.beginning is None:
                    attacker.history.beginning = {}
                attacker.history.beginning.setdefault(
                    "ww_surviving_leader_attacks", []
                ).append(
                    dict(
                        victim_id=victim.ID,
                        event=event.event_id,
                        moon=game.clan.age,
                        tick=_tick(game),
                        lives_lost=lost,
                    )
                )
        frame["cause_recorded"] = True
    except BaseException:
        graph.restore()
        raise
