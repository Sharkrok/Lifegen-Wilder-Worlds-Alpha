from hashlib import sha256
from typing import NamedTuple

from .hearing_jurisdiction import current_group
from .services import optional_callback


class Scene(NamedTuple):
    source_hash: str
    history: str
    condition: str
    text: str
    tags: tuple = ()
    minimum_moons: int = 0


SCENES = {
    "gen_death_badprey_any1": Scene(
        "593f8c638da2c8c56b5579629ec3d65ce3fa97fafd20dee6460f2f3fc89cd456",
        "m_c died after eating tainted fresh-kill.",
        "stomachache",
        "After eating a piece of stale prey, m_c develops stomach cramps and loses "
        "{PRONOUN/m_c/poss} appetite.",
        minimum_moons=2,
    ),
    "gen_death_mysteryillness1": Scene(
        "47a0ae755dd7dc53f4caccc68eb30615497cc2b7a3431d10d41ac44a7b731b5c",
        "m_c contracted a mysterious illness and died.",
        "running nose",
        "A running nose and repeated sneezes leave m_c feeling miserable. "
        "{PRONOUN/m_c/subject/CAP} {VERB/m_c/curl/curls} up for a rest.",
    ),
    "gen_death_mysteryillness2": Scene(
        "b0a476cd59a9c387c91331572b7e67881cf341526c2cb88c366f9344b0fa989a",
        "m_c contracted a mysterious illness and died.",
        "whitecough",
        "m_c develops a persistent cough that interrupts {PRONOUN/m_c/poss} sleep. "
        "{PRONOUN/m_c/subject/CAP} {VERB/m_c/begin/begins} taking more frequent rests.",
        tags=("clan:medicine cat",),
    ),
}
MARKER = "_ww_clinical_onset_review"
_ACTOR = dict(
    age=["any"],
    status=["any"],
    relationship_status=[],
    skill=[],
    not_skill=[],
    trait=[],
    not_trait=[],
    backstory=[],
    dies=True,
    gender=[],
)
HEAT_ILLNESSES = frozenset(("heat exhaustion", "heat stroke"))


def heat_notice(cat, illness, original, game):
    if illness not in HEAT_ILLNESSES or not original.startswith("m_c spent too long out in the sun."):
        return original
    from integration.quarter_moon.clock import Calendar
    from .services import rank

    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)).tick
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.weekly-activities"
    board = runtime.get(key)(game) if key in getattr(runtime, "capabilities", ()) else None
    trips = []
    if board and cat.moons >= 6:
        for bucket in ("previous", "previous_personal", "plans", "personal_outings"):
            for trip in board.get(bucket, ()):
                if (trip["status"] == "completed" and cat.ID in trip["participants"]
                        and trip["group"] == cat.status.group_ID and 0 <= now - trip["tick"] <= 1
                        and trip.get("period") in ("dawn", "daytime", "dusk")
                        and trip["kind"] in ("hunting", "border", "training", "med")
                        and (trip["kind"] == "training" or trip.get("response") == "proceed")):
                    trips.append(trip)
    if trips:
        last = max(trips, key=lambda row: (row["tick"], ("dawn", "daytime", "dusk").index(row["period"])))
        patrols = {row["period"] for row in trips if row["tick"] == last["tick"] and row["kind"] != "training"}
        if len(patrols) > 1:
            reason = "Barely back from one patrol, m_c sets out on another without stopping to cool off."
        else:
            reason = {
                "hunting": "One more mouse, then home. By the time m_c gives up the chase, the heat has taken its toll.",
                "border": "On border patrol, m_c insists on checking the last stretch of scent markers before stopping for shade.",
                "training": "Determined to get a tricky move right, m_c keeps practicing in the sun long after the ground grows hot.",
                "med": "Intent on finding one last sprig of herbs, m_c spends too long searching in the open sun.",
            }[last["kind"]]
    else:
        reasons = [
            "m_c falls asleep in a patch of shade. By the time the sun creeps over the nest, the air is stifling.",
            "m_c settles down to groom in the sun. A cool breeze dies away, but m_c stays put.",
        ]
        if cat.moons < 1:
            reasons = ["The sun beats down on the nest. Buried in the warm bedding, m_c starts to squirm and pant."]
        elif cat.moons < 6:
            reasons = [
                "m_c spends the hottest part of the day chasing a butterfly instead of resting in the shade.",
                "A beetle disappears into a crack in a sunbaked stone. m_c crouches over it for ages, waiting for it to come out.",
            ]
        elif cat.in_camp and rank(cat) in ("apprentice", "warrior", "deputy", "leader"):
            reasons.extend((
                "m_c keeps working on a gap in the camp wall through the hottest part of the day.",
                "m_c spends the afternoon dragging old bedding out of the dens without taking a break in the shade.",
            ))
        seed = f"{cat.ID}|{now}|{illness}".encode()
        reason = reasons[sha256(seed).digest()[0] % len(reasons)]
    return f"{reason} m_c now has {illness}."


def heat_illness_active(cat):
    return any(
        name in getattr(cat, field, {})
        for field in ("illnesses", "injuries")
        for name in HEAT_ILLNESSES
    )


def acquisition_allowed(cat, name):

    return name != "heat exhaustion" or not any(
        "heat stroke" in getattr(cat, field, {}) for field in ("illnesses", "injuries")
    )


def acquire(cat, name, potential_scars, *, illnesses, injuries, allow_additional=True):

    if name in illnesses:
        if not acquisition_allowed(cat, name):
            return None
        return cat.get_ill(name)
    if name in injuries:
        if not allow_additional:
            return cat.get_injured(
                name, potential_scars=potential_scars, allow_additional=False
            )
        return cat.get_injured(name, potential_scars=potential_scars)
    raise ValueError("Unknown event condition: " + str(name))


def normalize(event):
    scene = SCENES.get(event.event_id)
    if (
        scene is None
        or not isinstance(event.text_template, str)
        or sha256(event.text_template.encode()).hexdigest() != scene.source_hash
        or event.m_c != _ACTOR
        or tuple(event.tags) != scene.tags
        or event.history != [dict(cats=["m_c"], death=scene.history)]
        or any(
            getattr(event, key, None)
            for key in (
                "r_c",
                "sub_type",
                "injury",
                "relationships",
                "new_cat_attributes",
                "new_accessory",
                "new_gender",
                "outsider",
                "other_clan",
                "supplies",
                "future_event",
                "exclude_involved",
            )
        )
    ):
        return False
    event.m_c = dict(event.m_c, dies=False)
    event.text = event.text_template = scene.text
    event.history = []

    event.tags = []
    setattr(event, MARKER, scene.source_hash)
    return True


def allowed(event, cat, owner, game):
    scene = SCENES.get(event.event_id)
    if scene is None:
        return True
    if (
        getattr(event, MARKER, None) != scene.source_hash
        or event.text_template != scene.text
        or event.m_c.get("dies") is not False
        or cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
        or cat.moons < scene.minimum_moons
        or scene.condition in cat.illnesses
    ):
        return False
    group = current_group(cat, game.clan)
    if group is None or cat.status.is_lost(group):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def execute(event, owner, game, native, *args, **kwargs):
    if event.event_id not in SCENES:
        return native(*args, **kwargs)
    if not allowed(event, event.main_cat, owner, game):
        return None
    event.types[:] = [kind for kind in event.types if kind != "birth_death"]
    if "health" not in event.types:
        event.types.append("health")
    return native(*args, **kwargs)


def start(event):
    scene = SCENES.get(event.event_id)
    if scene is not None and getattr(event, MARKER, None) == scene.source_hash:
        event.main_cat.get_ill(scene.condition, event_triggered=True)
