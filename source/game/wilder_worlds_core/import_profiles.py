import re
from itertools import combinations

COMPLETE_COPY_POLICY = "complete-same-game-v1"
COMPLETE_COPY_SELECTION = (
    "a-thousand-moons",
    "beneath-silverpelt",
    "beyond-the-borders",
    "colors-of-the-clans",
    "echoes-and-embers",
    "echoes-of-the-clans",
    "interwoven-fates",
    "the-warriors-path",
)
COMPLETE_COPY_PROVIDERS = frozenset(
    {
        "a-thousand-moons.import-records",
        "colors-of-the-clans.import-records",
        "colors-of-the-clans.copy-records",
        "echoes-of-the-clans.import-records",
        "interwoven-fates.import-records",
        "interwoven-fates.copy-records",
        "interwoven-fates.cross-clan-import-records",
        "the-warriors-path.import-records",
    }
)

# The working edition has no genetics engine. Only copy saves that explicitly
# record this selection, and keep every other owner's validation in place.
NON_GENETIC_SELECTION = tuple(
    item for item in COMPLETE_COPY_SELECTION if item != "colors-of-the-clans"
)
NON_GENETIC_PROVIDERS = frozenset(
    key for key in COMPLETE_COPY_PROVIDERS if not key.startswith("colors-of-the-clans.")
)
COPY_EDITIONS = {
    COMPLETE_COPY_POLICY: (COMPLETE_COPY_SELECTION, COMPLETE_COPY_PROVIDERS),
    "non-genetic-same-game-v1": (NON_GENETIC_SELECTION, NON_GENETIC_PROVIDERS),
}
for size in range(1, len(COMPLETE_COPY_SELECTION)):
    for selection in combinations(COMPLETE_COPY_SELECTION, size):
        if selection == NON_GENETIC_SELECTION:
            continue
        providers = frozenset(
            key for key in COMPLETE_COPY_PROVIDERS if key.split(".", 1)[0] in selection
        )
        COPY_EDITIONS["same-game-v1:" + ",".join(selection)] = (selection, providers)

ECHOES_CAPABILITIES = frozenset(
    "echoes-of-the-clans." + name
    for name in (
        "adopt-visit",
        "after-advance",
        "announcements",
        "attendance",
        "before-advance",
        "begin-meeting",
        "choose-diplomacy",
        "choose-disclosure",
        "choose-patrol-agenda",
        "commit-delegates",
        "commit-diplomacy",
        "conversation-news",
        "converse",
        "current-report",
        "deliver-reports",
        "end-visit",
        "enter-visit",
        "finish-visit",
        "heard-death",
        "import-records",
        "native-begin-meeting",
        "prepare-delegates",
        "prepare-disclosures",
        "public-facts",
        "queue-foreign-death",
        "respond",
        "saved-state",
        "toggle-delegates",
    )
)

INTERWOVEN_CAPABILITIES = frozenset(
    "interwoven-fates." + name
    for name in (
        "accept-declaration",
        "allegiance-error",
        "arrival-reports",
        "border-partner",
        "company-account",
        "confirmed-partners",
        "gathering-witness",
        "gathering-witness-candidates",
        "known-connections",
        "managed-courtship",
        "mate-known",
        "private-pair",
        "public-mates",
        "public-mating-pairs",
        "public-separation",
        "rescue-bond",
        "trial-appointments",
        "weekly-meeting-available",
        "weekly-meeting-complete",
        "weekly-meeting-options",
        "weekly-meeting-preview",
        "weekly-meeting-session",
        "weekly-meeting-start",
        "weekly-meeting-step",
        "qpr-offer",
        "qpr-respond",
        "qpr-end",
        "qpr-state",
        "import-records",
        "copy-records",
        "qpr-dialogue",
        "cross-clan-import-records",
    )
)

COLORS_CAPABILITIES = frozenset(
    "colors-of-the-clans." + name
    for name in (
        "genetic-founder",
        "genetic-inheritance",
        "genetic-phenotype",
        "genetic-probabilities",
        "coat-forecast",
        "plan-family-migration",
        "apply-family-migration",
        "native-birth",
        "validate-parents",
        "import-records",
        "copy-records",
        "new-coat-finish",
    )
)

WARRIOR_CAPABILITIES = frozenset(
    "the-warriors-path." + name
    for name in (
        "assessment",
        "promotion-assessment",
        "training-availability",
        "training-pairs",
        "weekly-activities",
        "training-session",
        "training-partner",
        "training-drills",
        "duty-active",
        "duty-patrol-allowed",
        "duty-summary",
        "duty-assign",
        "duty-expire",
        "duty-count",
        "import-records",
    )
)
LIFESPAN_CAPABILITIES = frozenset(
    "a-thousand-moons." + name
    for name in (
        "history-text",
        "history-category",
        "age-band",
        "age-ranges",
        "maximum-age",
        "at-lifespan-cap",
        "old-age-probability",
        "generated-age",
        "retirement-due",
        "recover-save",
        "validate-save",
        "activate-save",
        "import-records",
        "event-fields",
    )
)


def profile(runtime, *, source_kind="lifegen"):
    selected = frozenset(runtime.selected)
    if source_kind == "wilder-worlds-copy":
        for policy, (selection, required) in COPY_EDITIONS.items():
            if selected != frozenset(selection):
                continue
            if not required <= runtime.capabilities or any(
                not callable(runtime.get(key)) for key in required
            ):
                raise ValueError("Copy Save needs this edition's record validators.")
            return dict(policy=policy, selected_expansions=list(selection))
    if not selected:
        return dict(policy="core-only-v1", selected_expansions=[])
    if selected == frozenset({"echoes-of-the-clans"}):
        owned = frozenset(
            key
            for key in runtime.capabilities
            if key.startswith("echoes-of-the-clans.")
        )
        if owned != ECHOES_CAPABILITIES or any(
            not callable(runtime.get(key)) for key in owned
        ):
            raise ValueError(
                "Native Echoes import needs the reviewed Gathering and owned-record providers."
            )
        return dict(
            policy="echoes-gatherings-v1", selected_expansions=["echoes-of-the-clans"]
        )
    if selected == frozenset({"interwoven-fates"}):
        owned = frozenset(
            key for key in runtime.capabilities if key.startswith("interwoven-fates.")
        )
        if owned != INTERWOVEN_CAPABILITIES or any(
            not callable(runtime.get(key)) for key in owned
        ):
            raise ValueError(
                "Native Interwoven import needs the reviewed partnership and copy providers."
            )
        return dict(
            policy="interwoven-relationships-v3",
            selected_expansions=["interwoven-fates"],
        )
    if selected == frozenset({"colors-of-the-clans"}):
        owned = frozenset(
            key
            for key in runtime.capabilities
            if key.startswith("colors-of-the-clans.")
        )
        if owned != COLORS_CAPABILITIES or any(
            not callable(runtime.get(key)) for key in owned
        ):
            raise ValueError(
                "Native Colors import needs the reviewed genetics and recovery-copy providers."
            )
        return dict(
            policy="colors-genetics-v4", selected_expansions=["colors-of-the-clans"]
        )
    if selected == frozenset({"a-thousand-moons", "echoes-of-the-clans"}):
        for prefix, expected in (
            ("a-thousand-moons.", LIFESPAN_CAPABILITIES),
            ("echoes-of-the-clans.", ECHOES_CAPABILITIES),
        ):
            owned = frozenset(
                key for key in runtime.capabilities if key.startswith(prefix)
            )
            if owned != expected or any(
                not callable(runtime.get(key)) for key in owned
            ):
                raise ValueError(
                    "Native Echoes/lifespan import needs both complete reviewed expansion contracts."
                )
        return dict(
            policy="echoes-lifespan-v2",
            selected_expansions=["a-thousand-moons", "echoes-of-the-clans"],
        )
    if selected == frozenset({"a-thousand-moons", "the-warriors-path"}):
        for prefix, expected in (
            ("a-thousand-moons.", LIFESPAN_CAPABILITIES),
            ("the-warriors-path.", WARRIOR_CAPABILITIES),
        ):
            owned = frozenset(
                key for key in runtime.capabilities if key.startswith(prefix)
            )
            if owned != expected or any(
                not callable(runtime.get(key)) for key in owned
            ):
                raise ValueError(
                    "Native combined import needs both complete reviewed expansion contracts."
                )
        return dict(
            policy="warrior-lifespan-v2",
            selected_expansions=["a-thousand-moons", "the-warriors-path"],
        )
    if selected == frozenset({"a-thousand-moons"}):
        owned = frozenset(
            key for key in runtime.capabilities if key.startswith("a-thousand-moons.")
        )
        if owned != LIFESPAN_CAPABILITIES or any(
            not callable(runtime.get(key)) for key in owned
        ):
            raise ValueError(
                "Native import needs the reviewed forty-year lifespan, history and save-policy providers."
            )
        return dict(
            policy="lifespan-forty-years-v3", selected_expansions=["a-thousand-moons"]
        )
    if selected != frozenset({"the-warriors-path"}):
        raise ValueError(
            "Native import has not been validated for this expansion selection."
        )
    owned = frozenset(
        key for key in runtime.capabilities if key.startswith("the-warriors-path.")
    )
    if owned != WARRIOR_CAPABILITIES or any(
        not callable(runtime.get(key)) for key in owned
    ):
        raise ValueError(
            "Native import needs the reviewed Warrior training, assessment and duty providers."
        )
    return dict(
        policy="warrior-training-duty-v2", selected_expansions=["the-warriors-path"]
    )


def require_matching_reports(converted, reloaded, *, source_kind="lifegen"):
    first, second = converted.get("runtime_profile"), reloaded.get("runtime_profile")
    allowed = (
        dict(policy="core-only-v1", selected_expansions=[]),
        dict(
            policy="echoes-gatherings-v1", selected_expansions=["echoes-of-the-clans"]
        ),
        dict(
            policy="interwoven-partnerships-v1",
            selected_expansions=["interwoven-fates"],
        ),
        dict(
            policy="interwoven-partnerships-v2",
            selected_expansions=["interwoven-fates"],
        ),
        dict(
            policy="interwoven-relationships-v3",
            selected_expansions=["interwoven-fates"],
        ),
        dict(
            policy="warrior-training-duty-v2", selected_expansions=["the-warriors-path"]
        ),
        dict(
            policy="lifespan-forty-years-v2", selected_expansions=["a-thousand-moons"]
        ),
        dict(
            policy="warrior-lifespan-v1",
            selected_expansions=["a-thousand-moons", "the-warriors-path"],
        ),
        dict(
            policy="echoes-lifespan-v1",
            selected_expansions=["a-thousand-moons", "echoes-of-the-clans"],
        ),
        dict(
            policy="lifespan-forty-years-v3", selected_expansions=["a-thousand-moons"]
        ),
        dict(
            policy="warrior-lifespan-v2",
            selected_expansions=["a-thousand-moons", "the-warriors-path"],
        ),
        dict(
            policy="echoes-lifespan-v2",
            selected_expansions=["a-thousand-moons", "echoes-of-the-clans"],
        ),
        dict(policy="colors-genetics-v1", selected_expansions=["colors-of-the-clans"]),
        dict(policy="colors-genetics-v2", selected_expansions=["colors-of-the-clans"]),
        dict(policy="colors-genetics-v3", selected_expansions=["colors-of-the-clans"]),
        dict(policy="colors-genetics-v4", selected_expansions=["colors-of-the-clans"]),
    )
    if source_kind == "wilder-worlds-copy":
        allowed += tuple(
            dict(policy=policy, selected_expansions=list(selection))
            for policy, (selection, _) in COPY_EDITIONS.items()
        )
    if first not in allowed or second != first:
        raise ValueError(
            "The import runtime selection changed or could not be verified. The isolated copies were retained."
        )
    source = converted.get("runtime_source_snapshot")
    if (
        not isinstance(source, dict)
        or set(source) != {"modules", "sha256"}
        or type(source["modules"]) is not int
        or source["modules"] < 1
        or not isinstance(source["sha256"], str)
        or not re.fullmatch("[0-9a-f]{64}", source["sha256"])
        or reloaded.get("runtime_source_snapshot") != source
    ):
        raise ValueError(
            "The import runtime source changed or could not be verified. The isolated copies were retained."
        )
    return dict(first)


def record_issues(
    runtime, cats, *, save_directory=None, current_moon=None, source_kind="lifegen"
):
    selected_profile = profile(runtime, source_kind=source_kind)
    cats = tuple(cats)
    from .hearing_record_review import issues as hearing_issues

    found = hearing_issues(cats, current_moon=current_moon)
    from .death_episodes import issues as death_issues

    historical = None
    if save_directory is not None:
        from .historical_cats import HistoricalCats

        historical = HistoricalCats(save_directory).get
    found.extend(
        death_issues(cats, current_moon=current_moon, historical_lookup=historical)
    )
    if not selected_profile["selected_expansions"]:
        return found
    if "echoes-of-the-clans" in selected_profile["selected_expansions"]:
        found.extend(
            runtime.get("echoes-of-the-clans.import-records")(
                cats, save_directory=save_directory
            )
        )
    if "interwoven-fates" in selected_profile["selected_expansions"]:
        found.extend(
            runtime.get("interwoven-fates.import-records")(
                cats, save_directory=save_directory
            )
        )
        found.extend(
            runtime.get("interwoven-fates.cross-clan-import-records")(
                cats, save_directory=save_directory
            )
        )
    if "colors-of-the-clans" in selected_profile["selected_expansions"]:
        found.extend(
            runtime.get("colors-of-the-clans.import-records")(
                cats, save_directory=save_directory
            )
        )
    if "a-thousand-moons" in selected_profile["selected_expansions"]:
        found.extend(
            runtime.get("a-thousand-moons.import-records")(
                cats, save_directory=save_directory
            )
        )
    if "the-warriors-path" in selected_profile["selected_expansions"]:
        found.extend(runtime.get("the-warriors-path.import-records")(cats))
    return found
