from wilder_worlds_core.services import rank, history_beginning, optional_callback
from wilder_worlds_core.hearing_jurisdiction import shunned


def _lost(cat, group):
    lost = getattr(cat.status, "is_lost", False)
    if callable(lost):
        return lost(group) if hasattr(cat.status, "get_standing_with_group") else lost()
    return lost


def grieving_official(cat):
    illnesses = getattr(cat, "illnesses", {})
    return bool(illnesses) and rank(cat) in ("leader", "deputy") and all(
        str(name).lower().replace("-", " ") in ("grief stricken", "heartbroken")
        for name in illnesses
    )


def _unwell(cat):
    # Grief can keep a leader off patrol without keeping them from the Gathering.
    # Check injuries separately so a broken leg still keeps them in camp.
    if grieving_official(cat):
        return any(
            condition.get("severity") != "minor"
            for condition in getattr(cat, "injuries", {}).values()
        )
    return bool(getattr(cat, "illnesses", {})) or cat.not_working()


def available(cat, moon, *, duty_active=None):
    if (
        not cat
        or cat.dead
        or getattr(cat, "example", False)
        or getattr(cat, "exiled", False)
        or getattr(cat, "outside", False)
        or cat.status.is_outsider
    ):
        return False
    group = str(cat.status.group_ID)
    if shunned(cat, group) or _lost(cat, group) or _unwell(cat):
        return False
    if duty_active is not None and duty_active(cat, moon):
        return False
    return cat.moons >= 6


def _last(cat):
    return int(history_beginning(cat).get("gathering_last_attended", -10000))


def absence_reason(cat, moon, *, duty_active=None):

    group = str(cat.status.group_ID)
    if shunned(cat, group):
        return "has been excluded from the Gathering"
    if _lost(cat, group):
        return "is away from the Clan and hasn't returned yet"
    if _unwell(cat):
        return "is recovering in camp and cannot make the journey"
    if duty_active is not None and duty_active(cat, moon):
        return "has a current duty in camp"
    return "has not arrived; no explanation has been given"


def explain_absences(owner, game, report, *, duty_active=None):

    from wilder_worlds_core.hearing_jurisdiction import official
    from html import escape

    lines = []
    receipts = {}
    for group, delegates in report["attendance"].items():
        present = {row["id"] for row in delegates}
        missing = []
        for role in ("leader", "deputy"):
            cat = official(owner, game.clan, group, role)
            if cat is None or str(cat.ID) in present:
                continue
            reason = absence_reason(cat, report["moon"], duty_active=duty_active)
            missing.append(
                dict(id=str(cat.ID), name=str(cat.name), role=role, reason=reason)
            )
        if not missing:
            continue
        receipts[group] = missing
        if not delegates:
            lines.append(
                escape(
                    "No delegates arrived from "
                    + report["labels"][group]
                    + ". Their reason is not known to you."
                )
            )
            continue
        speaker = next(
            (
                row
                for role in ("deputy", "medicine cat", "warrior", "mediator")
                for row in delegates
                if row["role"] == role
            ),
            delegates[0],
        )
        message = "; ".join(row["name"] + " " + row["reason"] for row in missing)
        lines.append(
            escape(
                speaker["name"]
                + " explains for "
                + report["labels"][group]
                + ": "
                + message
                + "."
            )
        )
    report["official_absence_explanations"] = receipts
    return lines


def _close(first, second):
    if not first or not second:
        return -100
    values = []
    for a, b in ((first, second), (second, first)):
        rel = a.relationships.get(b.ID)
        if rel:
            values.append(
                max(
                    getattr(rel, "like", 0),
                    getattr(rel, "trust", 0),
                    getattr(rel, "comfort", 0),
                )
            )
    return max(values, default=-100)


def select(owner, game, rng, *, duty_active=None):
    import math

    moon = game.clan.age
    groups = [("1", game.clan)] + [
        (str(c.group_ID), c) for c in game.clan.all_other_clans
    ]
    previous = (game.clan.your_cat.history.beginning or {}).get("brook_gatherings", {})
    for old in previous.get("reports", []):
        if old.get("moon", moon) >= moon:
            continue
        for rows in old.get("attendance", {}).values():
            for row in rows:
                cat = owner.fetch_cat(row["id"])
                if cat:
                    history_beginning(cat)["gathering_last_attended"] = max(
                        _last(cat), int(old["moon"])
                    )
    attendance = {}
    labels = {}
    logos = {}
    selection = {}
    for group, clan in groups:
        name = str(clan.name)
        labels[group] = name if name.endswith("Clan") else name + "Clan"
        symbol = optional_callback(game, "gathering.symbol")
        logos[group] = (
            symbol(clan) if symbol is not None else getattr(clan, "chosen_symbol", None)
        )
        members = [
            c
            for c in owner.all_cats_list
            if str(c.status.group_ID) == group
            and (not c.dead)
            and (not getattr(c, "example", False))
        ]
        roster = [c for c in members if available(c, moon, duty_active=duty_active)]
        officials = [c for c in roster if rank(c) in ("leader", "deputy")]
        medics = [c for c in roster if rank(c) == "medicine cat"]
        medical_apps = [c for c in roster if rank(c) == "medicine cat apprentice"]
        medical_mentors = {str(getattr(c, "mentor", None)) for c in medical_apps}
        rng.shuffle(medics)

        medics.sort(key=lambda cat: (str(cat.ID) not in medical_mentors, _last(cat)))
        medics = medics[:2]
        required = officials + medics
        medical_apps = [
            c
            for c in medical_apps
            if str(getattr(c, "mentor", None)) in {str(m.ID) for m in medics}
        ]
        required += medical_apps
        # Rule out mentors whose apprentices attended recently before choosing
        # substitutes. Otherwise an apprentice can end up with no way to go.
        blocked = {
            str(c.mentor)
            for c in roster
            if rank(c) == "apprentice" and moon - _last(c) < 3
        }
        rotating = [
            c
            for c in roster
            if rank(c) in ("warrior", "mediator")
            and moon - _last(c) >= 3
            and str(c.ID) not in blocked
        ]
        warriors = [c for c in rotating if rank(c) == "warrior"]
        apprentices = [
            c for c in roster if rank(c) == "apprentice" and moon - _last(c) >= 3
        ]
        assigned = {str(c.ID): [] for c in rotating}
        escorts = {}
        for apprentice in apprentices:
            mentor = owner.fetch_cat(getattr(apprentice, "mentor", None))
            if mentor in officials or mentor in warriors:
                escort = mentor
            elif mentor in members and _unwell(mentor):
                substitutes = [
                    w
                    for w in warriors
                    if max(_close(w, apprentice), _close(w, mentor)) >= 40
                ]
                escort = max(
                    substitutes,
                    key=lambda w: (
                        max(_close(w, apprentice), _close(w, mentor)),
                        -len(assigned[str(w.ID)]),
                    ),
                    default=None,
                )
            else:
                escort = None
            if escort:
                escorts[str(apprentice.ID)] = str(escort.ID)
                if escort in officials:
                    required.append(apprentice)
                else:
                    assigned[str(escort.ID)].append(apprentice)
        bundles = [
            {
                "mentor": str(cat.ID),
                "ids": [str(cat.ID)] + [str(c.ID) for c in assigned[str(cat.ID)]],
                "name": str(cat.name),
                "last": max([_last(cat)] + [_last(c) for c in assigned[str(cat.ID)]]),
            }
            for cat in rotating
        ]
        rng.shuffle(bundles)
        bundles.sort(key=lambda b: b["last"])
        capacity = 12 + max(0, math.ceil((len(members) - 80) / 20)) * 2
        capacity = max(capacity, len(required))
        chosen = []
        count = len(required)
        for bundle in bundles:
            if count + len(bundle["ids"]) <= capacity:
                chosen.append(bundle["mentor"])
                count += len(bundle["ids"])
        required = list({str(c.ID): c for c in required}.values())
        ids = [str(c.ID) for c in required] + [
            i for b in bundles if b["mentor"] in chosen for i in b["ids"]
        ]
        attendance[group] = [
            {
                "id": i,
                "name": str(owner.fetch_cat(i).name),
                "role": rank(owner.fetch_cat(i)),
            }
            for i in ids
        ]
        selection[group] = {
            "required": [str(c.ID) for c in required],
            "bundles": bundles,
            "chosen": chosen,
            "capacity": capacity,
            "escorts": escorts,
            "authority": [str(c.ID) for c in officials],
        }
    return (attendance, labels, logos, selection)
