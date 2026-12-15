from copy import deepcopy

from .camp_incidents import OLDER, actor
from .ground_conditions import evidence


SOURCES = (
    (
        "bch_death_drown_any1",
        "2b11e6bcb9ffa8815cef4344ba4f5aaed9b98fb15682584eb0d000684a63e880",
        "surge",
        "m_c was washed out to sea.",
        ["no_body", "all_lives"],
    ),
    (
        "bch_death_abyss_any1",
        "a6d969889fb4a6ee78fc74879a9f95c30e66fe0a04b32f0cfa23eaa0a666d849",
        "current",
        "m_c was taken by a sea creature.",
        ["no_body"],
    ),
    (
        "bch_death_poison_any1",
        "feb3cac7a9703f4c0fd825e08e598e461d2dd2d1b2dfea9eb1b89304dd97e20b",
        "tainted_fish",
        "m_c was killed by a poisonous sea creature.",
        [],
    ),
)
TEXTS = {
    "surge": (
        "During the storm, m_c and r_c keep to a path above the shore, but a large wave "
        "breaks over the exposed ground. m_c loses footing and is swept beyond r_c's reach. "
        "r_c calls for help from higher ground, but the waves carry m_c out of sight."
    ),
    "current": (
        "Storm waves wash across the shore while m_c and r_c are passing. m_c slips into "
        "the water and struggles against a strong current. r_c races along the bank, "
        "unable to reach {PRONOUN/m_c/object} before {PRONOUN/m_c/subject} "
        "{VERB/m_c/disappear/disappears} beneath the waves."
    ),
    "tainted_fish": (
        "While foraging along the shore with r_c, m_c takes a bite from a fish washed "
        "up by the tide. Its stale taste makes {PRONOUN/m_c/object} stop eating, but "
        "stomach cramps soon leave {PRONOUN/m_c/object} feeling unwell. "
        "r_c stays close for the return to camp and a visit to the medicine den."
    ),
}
STORMS = frozenset(("Horrible Storms", "Severe Thunderstorm", "Hurricane"))
RESCUE = "bch_death_drown_any2"
RESCUE_ORIGINAL = "m_c was lost to the sea while trying to save r_c from drowning."
RESCUE_TRAITS = (
    "bold",
    "ambitious",
    "compassionate",
    "daring",
    "confident",
    "fierce",
    "loyal",
    "loving",
    "responsible",
)


def scenes():
    result = []
    for identifier, digest, kind, history, tags in SOURCES:
        fatal = kind != "tainted_fish"
        original = actor(age=OLDER if fatal else ("any",))
        original["dies"] = True
        result.append(
            dict(
                identifier=identifier,
                source_hash=digest,
                mode="coastal_incident",
                coastal_kind=kind,
                exposure="saltwater",
                fatal=fatal,
                source_m_c=original,
                source_r_c={},
                source_season=["any"],
                source_optional=dict(location=["beach"], sub_type=[]),
                source=dict(
                    history=[dict(cats=["m_c"], death=history)],
                    injury=[],
                    tags=tags,
                    relationships=[],
                ),
                text=TEXTS[kind],
                tags=deepcopy(tags) if fatal else [],
                injury=[] if fatal else [dict(cats=["m_c"], injuries=["stomachache"])],
                history=[
                    dict(
                        cats=["m_c"], death="m_c was swept out to sea by a storm wave."
                    )
                ]
                if kind == "surge"
                else [
                    dict(
                        cats=["m_c"],
                        death="m_c was pulled beneath storm waves by a strong current.",
                    )
                ]
                if kind == "current"
                else [],
                relationships=[]
                if fatal
                else [
                    dict(
                        cats_from=["m_c"],
                        cats_to=["r_c"],
                        mutual=True,
                        values=["trust", "comfort"],
                        amount=2,
                        log=dict(
                            cats_from="cat_to stayed with cat_from for the return to treatment after a piece of tainted fish."
                        ),
                    )
                ],
                category="birth_death" if fatal else "health",
                activity_kinds=["hunting", "border", "med"],
                onset=not fatal,
                onset_conditions=[] if fatal else ["stomachache"],
                suppress_additional=True,
            )
        )
    rescuer = actor(age=OLDER, traits=RESCUE_TRAITS)
    rescuer["dies"] = True
    support = [
        dict(
            cats_from=["r_c"],
            cats_to=["m_c"],
            values=["like", "trust", "respect"],
            amount=30,
            log=dict(cats_from="cat_to drowned trying to save r_c's life."),
        )
    ]
    gratitude = deepcopy(support)
    gratitude[0]["log"]["cats_from"] = (
        "cat_to entered the storm waves to help cat_from and was swept away."
    )
    result.append(
        dict(
            identifier=RESCUE,
            source_hash="10110083cf8854bb411be83171d8d6419a65e82b6b0dc5a0da4e4144b738f02b",
            mode="coastal_incident",
            coastal_kind="rescue",
            exposure="saltwater",
            fatal=True,
            source_m_c=rescuer,
            source_r_c=actor(),
            source_season=["any"],
            source_optional=dict(location=["beach"], sub_type=[]),
            source=dict(
                history=[
                    dict(
                        cats=["m_c"],
                        death="m_c was lost to the sea while trying to save r_c.",
                    )
                ],
                injury=[dict(cats=["r_c"], injuries=["water in their lungs", "shock"])],
                tags=["no_body", "all_lives"],
                relationships=support,
            ),
            text=(
                "During the storm, a breaking wave pulls r_c off the shore. m_c goes into the water "
                "to help, but the two are driven apart. r_c scrambles onto the bank, coughing up "
                "water; m_c is swept beyond reach and does not return."
            ),
            tags=["no_body", "all_lives"],
            injury=[dict(cats=["r_c"], injuries=["water in their lungs"])],
            history=[
                dict(
                    cats=["m_c"],
                    death="m_c was swept out to sea while trying to reach r_c during a storm.",
                ),
                dict(
                    cats=["r_c"],
                    death="m_c died from complications of water inhalation after the storm that swept r_c out to sea.",
                ),
            ],
            relationships=gratitude,
            category="birth_death",
            secondary_categories=["health"],
            activity_kinds=["hunting", "border", "med"],
            apprentice_companion=True,
            companion_conditions=["water in their lungs"],
            companion_incident=True,
            suppress_additional=True,
        )
    )
    return result


def environment(scene, subject, game, outing):
    value = evidence("saltwater", subject, game, outing)
    if value is None:
        return None
    conditions = value["conditions"]
    if scene["coastal_kind"] != "tainted_fish" and (
        not conditions["wet"]
        or not any(
            row["name"] in STORMS and row["model"] in ("legacy", "ongoing")
            for row in conditions["sources"]
        )
    ):
        return None
    return value
