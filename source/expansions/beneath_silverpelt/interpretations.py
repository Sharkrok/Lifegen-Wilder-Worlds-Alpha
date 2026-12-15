from copy import deepcopy
from math import isfinite
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import rank as pp_rank
from .calling import CallPlan
from .catalog import templates
from .eligibility import SILVERPELT, INTERWOVEN, EMBERS
from . import records


def catalogue(selected):
    return [
        q
        for q in templates()
        if (q["family"] != "diplomacy" or INTERWOVEN in selected)
        and (
            q["family"] not in ("vengeance", "dark_war", "spirit_rescue")
            or EMBERS in selected
        )
    ]


def review_arc(arc, moon, *, tick=None):
    saved = arc.get("interpretations", {})
    records.require(isinstance(saved, dict), "interpretations")
    for key, row in saved.items():
        records.require(
            isinstance(key, str) and "|" in key and isinstance(row, dict),
            "interpretation row",
        )
        ident, stage = key.rsplit("|", 1)
        records.require(
            bool(ident)
            and stage in records.STAGES
            and row.get("cat") == ident
            and row.get("stage") == stage
            and row.get("rank") in ("medicine cat", "medicine cat apprentice")
            and all(isinstance(row.get(k), str) and row[k] for k in ("name", "text"))
            and type(row.get("score")) in (int, float)
            and isfinite(row["score"])
            and 0.05 <= row["score"] <= 0.95
            and row.get("quality") in ("close", "partial", "tangential", "mistaken")
            and type(row.get("moon")) is int
            and arc["started"] <= row["moon"] <= min(moon, arc.get("concluded", moon))
            and not any(k in row for k in ("version", "schema")),
            "interpretation identity/date/format",
        )
        if "ww_tick" in row:
            records.require(
                type(row["ww_tick"]) is int
                and row["ww_tick"] >= 0
                and row["ww_tick"] // 4 == row["moon"]
                and row["ww_tick"] <= (moon * 4 + 3 if tick is None else tick),
                "interpretation week",
            )


def readers(owner, game):
    clan = game.clan
    group = current_group(clan.your_cat, clan)
    return tuple(
        cat
        for cat in owner.all_cats_list
        if member(cat, group)
        and pp_rank(cat) in ("medicine cat", "medicine cat apprentice")
    )


def read(owner, game, state, *, selected):
    if SILVERPELT not in selected:
        return []
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    records.validate(state, str(game.clan.name), clock.moon)
    active = state["active"]
    if not active:
        return []
    review_arc(active, clock.moon, tick=clock.tick)
    saved = active.get("interpretations", {})
    return [
        deepcopy(saved[str(cat.ID) + "|" + active["stage"]])
        for cat in readers(owner, game)
        if str(cat.ID) + "|" + active["stage"] in saved
    ]


def plan(owner, game, state, rng, *, selected):
    selected = frozenset(selected)
    if SILVERPELT not in selected:
        return None
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    records.validate(state, str(clan.name), clock.moon)
    if not state["active"]:
        return None
    review_arc(state["active"], clock.moon, tick=clock.tick)
    updated = deepcopy(state)
    old_keys = set(updated["active"].get("interpretations", {}))
    _, changed = _fill(owner, game, updated, catalogue=catalogue(selected))
    if not changed:
        return None
    for key, row in updated["active"]["interpretations"].items():
        if key not in old_keys:
            row["ww_tick"] = clock.tick
    review_arc(updated["active"], clock.moon, tick=clock.tick)
    before = rng.getstate()
    return CallPlan(
        clan,
        (clock.moon, deepcopy(getattr(clan, "_ww_weekly_clock", None))),
        selected,
        state["revision"],
        updated,
        [],
        before,
        before,
        origin="interpretations",
        player=clan.your_cat,
        leader=getattr(clan, "leader", None),
        runtime=getattr(game, "_wilder_worlds_runtime", None),
    )


def interpretation_score(cat, state):
    reasoning = ancestral = 0
    skills = getattr(cat, "skills", None)
    for skill in (getattr(skills, "primary", None), getattr(skills, "secondary", None)):
        if not skill or getattr(skill, "interest_only", False):
            continue
        strength = min(1, max(0, float(getattr(skill, "points", 0)) / 29))
        path = str(getattr(getattr(skill, "path", None), "name", "")).upper()
        if path in (
            "CLEVER",
            "THINKER",
            "INSIGHTFUL",
            "SENSE",
            "SCHOLAR",
            "LORE",
            "PROPHET",
        ):
            reasoning = max(reasoning, strength)
        if path in ("STAR", "OMEN", "DREAM", "CLAIRVOYANT", "PROPHET", "GHOST"):
            ancestral = max(ancestral, strength)
    trait = str(cat.personality.trait).lower()
    temperament = (
        0.06
        if trait
        in (
            "wise",
            "thoughtful",
            "careful",
            "patient",
            "inquisitive",
            "curious",
            "logical",
        )
        else -0.06
        if trait in ("oblivious", "impulsive", "childish")
        else 0
    )
    received = participated = 0
    for past in state.get("completed", []):
        if str(cat.ID) in past.get(
            "original_receivers", past.get("receivers", [past.get("receiver")])
        ):
            received += 1
        elif str(cat.ID) in list(
            map(str, past.get("participants", past.get("party", [])))
        ):
            participated += 1
    return max(
        0.05,
        min(
            0.95,
            0.12
            + 0.25 * min(1, max(0, float(cat.experience) / 321))
            + 0.35 * reasoning
            + 0.15 * ancestral
            + temperament
            + min(0.06, 0.015 * received)
            + min(0.03, 0.0075 * participated),
        ),
    )


def _fill(owner, game, state, *, catalogue):
    import hashlib, random

    active = state.get("active")
    if not active:
        return [], False
    rows = []
    changed = False
    for cat in readers(owner, game):
        key = str(cat.ID) + "|" + active["stage"]
        saved = active.setdefault("interpretations", {})
        if key not in saved:
            rng = random.Random(
                int.from_bytes(
                    hashlib.sha256((active["id"] + "|" + key).encode()).digest()[:8],
                    "big",
                )
            )
            score = interpretation_score(cat, state)
            roll = rng.random()
            q = active["quest"]
            if roll < score:
                text = rng.choice(
                    [
                        "The images may be asking us to "
                        + q["objective"]
                        + ". I would compare what we learn with the signs before deciding.",
                        "My best reading points toward "
                        + q["destination"]
                        + ". Perhaps we must "
                        + q["solution"]
                        + ". It is a possibility, not a promise.",
                    ]
                )
                quality = "close"
            elif score < 0.3 and rng.random() < 0.4:
                text = rng.choice(
                    [
                        "Perhaps StarClan wants us to tidy the herb store. There are certainly enough mysterious shapes in there.",
                        "Could the terrible danger be an empty prey pile? I understand most things better after a meal.",
                        "I tried reading the shapes in my bedding. So far they seem to predict that I should go back to sleep.",
                    ]
                )
                quality = "tangential"
            elif roll < min(0.95, score + 0.35):
                text = rng.choice(
                    [
                        "Someone may need help beyond the familiar paths. I cannot yet tell who, or what the warning asks of us.",
                        "The dream seems to join an old trouble to something still ahead. I need more evidence before naming either.",
                        "It might concern the cats already touched by our Clan’s troubles. The images do not tell me how their stories meet.",
                    ]
                )
                quality = "partial"
            else:
                alternatives = [
                    other for other in catalogue if other["family"] != q["family"]
                ]
                other = rng.choice(alternatives)
                text = (
                    "I wonder if it means we should "
                    + other["objective"]
                    + ". That would explain some of the images, though I cannot fit them all together."
                )
                quality = "mistaken"
            saved[key] = {
                "cat": str(cat.ID),
                "name": str(cat.name),
                "rank": pp_rank(cat),
                "moon": int(game.clan.age),
                "stage": active["stage"],
                "text": text,
                "score": score,
                "quality": quality,
            }
            changed = True
        rows.append(saved[key])
    return rows, changed
