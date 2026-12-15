from copy import deepcopy

from integration.quarter_moon.recovery import Recovery
from . import ground_conditions


KEY = "ww_cold_recovery"
HEALTH_KEY = "ww_weekly_recovery"
SOURCES = frozenset(
    (
        "fst_injury_shivering_multiapprentice1",
        "bch_injury_shivering_multiapprentice1",
        "bch_injury_shivering_multiapprentice2",
        "gen_death_freeze_leafbare1",
        "gen_death_freeze_leafbare2",
        "gen_death_freeze_leafbarekit1",
        "fst_hunt_leafbare_kingfisher_storylorehunterclimberteacherlocked1",
        "wtlnd_hunt_leafbare_kingfisher_storylorehunterclimberteacherlocked1",
    )
)
SOURCES |= frozenset(
    "gen_med_gathering" + herb + "_leaf-bare" + str(size)
    for herb in ("blackberry", "burdock", "daisy", "dandelion")
    for size in (1, 2, 3)
)
SOURCES |= frozenset(("fst_hunt_leaf-bare_vanish1", "fst_hunt_leaffall_vanish1"))
SOURCES |= frozenset(("gen_bord_twocats_leafbare",))
SOURCES |= frozenset(
    (
        "pln_bord_leafbare_tunnel1",
        "pln_bord_leafbare_warriorpairtunnel1",
        "pln_bord_leafbare_warriorappenticepairtunnel1",
        "pln_bord_leafbare_warriorsolotunnel1",
        "pln_bord_leafbare_apprenticesolotunnel1",
        "pln_bord_leafbare_apprenticegrouptunnel1",
    )
)


def _episode(row):
    state = Recovery.load(row[HEALTH_KEY]["recovery"])
    return [state.kind, state.name, state.onset, state.quantile]


def record(cat, game, source, before, conditions):

    if not getattr(game, "_ww_weekly_health_enabled", False) or source not in SOURCES:
        return
    row = cat.injuries.get("shivering")
    if (
        before is not None
        or row is None
        or row["severity"] != "minor"
        or HEALTH_KEY not in row
        or cat.dead
    ):
        return
    episode = _episode(row)
    if episode[:2] != ["injury", "shivering"]:
        raise ValueError("Cold care must belong to its shivering episode.")
    if (
        not isinstance(conditions, dict)
        or not ground_conditions._valid(
            conditions, game, conditions.get("group"), conditions.get("tick")
        )
        or not 0 <= episode[2] - conditions["tick"] <= 1
    ):
        raise ValueError("Cold care requires the actual exposure observation.")
    row[KEY] = dict(
        schema=1,
        cat=cat.ID,
        source=source,
        episode=episode,
        actions=["shelter", "warmth"],
        ground=deepcopy(conditions),
    )


def context(cat, row, game):
    value = row.get(KEY)
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "cat", "source", "episode", "actions", "ground"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or value["cat"] != cat.ID
        or value["source"] not in SOURCES
        or value["actions"] != ["shelter", "warmth"]
        or HEALTH_KEY not in row
        or value["episode"] != _episode(row)
        or value["episode"][:2] != ["injury", "shivering"]
        or not isinstance(value["ground"], dict)
        or not ground_conditions._valid(
            value["ground"],
            game,
            value["ground"].get("group"),
            value["ground"].get("tick"),
        )
        or not 0 <= value["episode"][2] - value["ground"]["tick"] <= 1
    ):
        raise ValueError("The saved cold-exposure care record needs review.")
    return value


def mild(cat, row, game):
    return row.get("severity") == "minor" and context(cat, row, game) is not None


def risk_allowed(cat, condition, consequence, game):
    if condition != "shivering" or consequence != "frostbite":
        return True
    row = cat.injuries.get(condition)
    if row is None or not mild(cat, row, game):
        return True
    return context(cat, row, game)["ground"]["frozen"]


def risk_text(cat, condition, consequence, text, game):
    if condition == "shivering" and consequence == "frostbite":
        row = cat.injuries.get(condition)
        if row is not None and mild(cat, row, game):
            return (
                "Frostbite from m_c's earlier freezing exposure becomes apparent "
                "as {PRONOUN/m_c/subject} {VERB/m_c/recover/recovers} in shelter."
            )
    return text


def complication(cat, condition, consequence, existed, game):

    if condition != "shivering" or consequence != "frostbite" or existed:
        return
    row = cat.injuries.get(condition)
    if row is None or not mild(cat, row, game) or consequence not in cat.injuries:
        return
    history = cat.history.possible_history or {}
    if condition in history and consequence not in history:
        history[consequence] = deepcopy(history[condition])


SOURCES |= frozenset(
    (
        "fst_hunt_leaf-bare_oddbird",
        "fst_hunt_random_leafbaresoloapp1",
        "fst_hunt_random_leafbaresolowarrior1",
        "gen_hunt_harshleafbare",
        "lifegen_deputy_SQ1",
        "pln_bord_leafbare_longdistancemarking_group1",
    )
)

SOURCES |= frozenset(
    "mnt_hunt_newcat_leaf-barecatcry" + culture + "1"
    for culture in ("neutral", "hostile", "welcoming")
)
