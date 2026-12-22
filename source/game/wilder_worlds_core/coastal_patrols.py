from copy import deepcopy
from hashlib import sha256
from html import escape
from types import SimpleNamespace
import random

from . import hostile_border_injuries as cause
from .clan_relations import groups, score
from .clan_wars import active, target_group
from .hearing_jurisdiction import current_group
from .services import rank

IDENTIFIER = "ww_coastal_war_ambush"
MARKER = "ww_coastal_attack"
INTRO = (
    "On a narrow shore path, p_l spots the enemy warriors r_c:0 and r_c:1 moving to cut off "
    "the patrol. The war has brought them into c_n territory. There is still time "
    "to take the upper path away from the water; pushing past them risks a fight at the sea edge."
)
DECLINE = (
    "p_l takes the upper path before the enemy warriors can block it. The patrol "
    "abandons this outing and returns to warn the Clan about r_c:0 and r_c:1."
)
SUCCESS = (
    "r_c:0 and r_c:1 rush the patrol. p_l holds them back long enough to reach "
    "higher ground, and the patrol escapes the shore without bringing back a catch or herbs."
)
FAILURE = (
    "r_c:0 and r_c:1 attack at the water’s edge. They force p_l into deep water "
    "and strike whenever {PRONOUN/p_l/subject} tries to reach the shallows. "
    "p_l falls still in the water before the two warriors withdraw."
)
PAIR_FAILURE = (
    "r_c:0 blocks r_c on the narrow shore while r_c:1 drives p_l into deep water. "
    "r_c fights to reach p_l, but cannot get past r_c:0 before p_l falls still "
    "in the water. The attackers withdraw, leaving r_c to pull p_l ashore."
)


def authored(event):
    constraints = getattr(event, "lifegen_cat_constraints", None) or {}
    return (
        getattr(event, "patrol_id", None) == IDENTIFIER
        and event.intro_text == INTRO
        and event.decline_text == DECLINE
        and constraints.get("r_c:0", {}).get(MARKER) is True
        and [row.text for row in event.success_outcomes] == [SUCCESS]
        and [row.text for row in event.fail_outcomes] in ([FAILURE], [PAIR_FAILURE])
        and event.min_cats == 1
        and event.max_cats == 2
        and event.frequency == 0
        and all(
            not getattr(row, key, None)
            for row in (*event.success_outcomes, *event.fail_outcomes)
            for key in (
                "injury",
                "new_cat",
                "herbs",
                "prey",
                "accessory",
                "murder",
                "convert",
            )
        )
        and event.success_outcomes[0].dead_cats == []
        and event.fail_outcomes[0].dead_cats == ["p_l"]
    )


def context(patrol, game, owner):
    from .outdoor_incidents import _present
    from .field_conflict import capture
    from .wildlife_patrols import environment
    from integration.quarter_moon.clock import Calendar

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "the-warriors-path.weekly-activities" not in getattr(
        runtime, "capabilities", ()
    ):
        return None
    party = list(patrol.patrol_cats)
    actor = patrol.patrol_leader
    if (
        not 1 <= len(party) <= 2
        or len({id(cat) for cat in party}) != len(party)
        or actor not in party
    ):
        return None
    home = current_group(actor, game.clan)
    war = active(game.clan, home)
    enemy = war.opponent if war else None
    if home is None or enemy is None or score(game.clan, home, enemy) >= 7:
        return None
    if any(
        current_group(cat, game.clan) != home
        or cat.moons < 6
        or rank(cat) not in cause.COASTAL_ACTOR["status"]
        or not _present(cat, owner, game, recorded=True)
        for cat in party
    ):
        return None

    binding = getattr(patrol, "_ww_week_activity", None)
    if any("apprentice" in rank(cat) for cat in party) and (
        not isinstance(binding, dict)
        or {cat.ID for cat in binding["people"]} != {cat.ID for cat in party}
    ):
        return None
    territory = groups(game.clan)[home]
    view = environment(
        patrol, game, getattr(territory, "biome", ""), getattr(territory, "camp_bg", "")
    )
    if (
        view is None
        or view["biome"] != "beach"
        or view["water"] not in ("sea", "ocean")
    ):
        return None
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None and (
        route.get("category") != "clangen"
        or route.get("expedition")
        or route.get("residence", {}).get("group") != home
        or route.get("site", {}).get("category") != "water"
    ):
        return None
    tick = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
    return dict(
        group=home,
        target=enemy,
        tick=tick,
        party=party,
        conflict=capture(game, home, tick),
        site=deepcopy(route.get("site")) if route else None,
    )


def row(kind, *, pair=False):
    effects = [
        dict(
            cats_from=["patrol"],
            cats_to=["r_c:0", "r_c:1"],
            values=["like", "trust", "comfort"],
            amount=-10,
            log={"cats_from": "cat_from was attacked by cat_to on the coast."},
        ),
        dict(
            cats_from=["r_c:0", "r_c:1"],
            cats_to=["patrol"],
            values=["like", "respect"],
            amount=-5,
            log={"cats_from": "cat_from fought cat_to on the coast."},
        ),
    ]
    return dict(
        patrol_id=IDENTIFIER,
        biome=["beach"],
        camp=["any"],
        season=["any"],
        types=[kind],
        tags=[],
        frequency=0,
        min_cats=1,
        max_cats=2,
        min_max_status={},
        random_cats={"r_c:0": {MARKER: True}},
        intro_text=INTRO,
        decline_text=DECLINE,
        patrol_art="bord_general_intro",
        chance_of_success=75,
        success_outcomes=[
            dict(text=SUCCESS, frequency=4, exp=0, relationships=effects)
        ],
        fail_outcomes=[
            dict(
                text=PAIR_FAILURE if pair else FAILURE,
                frequency=4,
                exp=0,
                dead_cats=["p_l"],
                history_text={
                    "death": "m_c was forced into deep water by enemy warriors."
                },
                relationships=effects,
            )
        ],
    )


def augment(patrol, possible, game, owner, kind):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    if (
        kind not in ("hunting", "border", "med", "herb_gathering")
        or switch_get_value(Switch.patrol_category) != "clangen"
        or context(patrol, game, owner) is None
    ):
        return possible
    if any(event.patrol_id == IDENTIFIER for event in possible):
        return possible
    return [
        *possible,
        *patrol.generate_patrol_events(
            [
                row(
                    "herb_gathering" if kind == "med" else kind,
                    pair=len(patrol.patrol_cats) == 2,
                )
            ]
        ),
    ]


def choose_cast(patrol, event, game, owner):
    frame = context(patrol, game, owner)
    if frame is None:
        return {}
    if event.fail_outcomes[0].text != (
        PAIR_FAILURE if len(frame["party"]) == 2 else FAILURE
    ):
        return {}
    pool = cause.opponents(
        patrol.patrol_leader, frame["target"], owner, game, coastal=True
    )
    if len(pool) < 2:
        return {}
    attackers = random.sample(pool, 2)
    event._ww_coastal_frame = dict(
        frame, world=game.clan, player=game.clan.your_cat, attackers=attackers
    )
    return {"p_l": patrol.patrol_leader, "r_c:0": attackers[0], "r_c:1": attackers[1]}


def checked(patrol, game, owner):
    event = patrol.patrol_event
    frame = getattr(event, "_ww_coastal_frame", None)
    current = context(patrol, game, owner)
    if (
        not authored(event)
        or frame is None
        or current is None
        or frame["world"] is not game.clan
        or frame["player"] is not game.clan.your_cat
        or any(
            current[key] != frame[key]
            for key in ("group", "target", "tick", "conflict", "site")
        )
        or current["party"] != frame["party"]
        or tuple(event.chosen_lifegen_cats) != tuple(frame["attackers"])
        or any(
            cat
            not in cause.opponents(
                patrol.patrol_leader, frame["target"], owner, game, coastal=True
            )
            for cat in frame["attackers"]
        )
    ):
        raise ValueError(
            "The coastal encounter changed. Return to the patrol selection before continuing."
        )
    return frame


def history(patrol, text, game):
    if not authored(patrol.patrol_event):
        return text
    from .leader_lives import counter

    frame = patrol.patrol_event._ww_coastal_frame
    victim = patrol.patrol_leader
    opening = (
        "m_c lost a life after"
        if rank(victim) == "leader" and counter(victim, game).remaining > 0
        else "m_c died after"
    )
    return (
        opening
        + " being forced into deep water by "
        + " and ".join(str(cat.name) for cat in frame["attackers"])
        + "."
    )


def execute(outcome, patrol, game, owner, native):
    if not authored(patrol.patrol_event):
        return native()
    from .leader_lives import counter
    from .life_events import brook_record_life

    receipt = getattr(patrol, "_ww_coastal_execution", None)
    if receipt is not None:
        if receipt.get("outcome") is outcome and receipt.get("state") == "done":
            return receipt["result"]
        raise ValueError(
            "This coastal encounter already has a submitted outcome. Reload the last save if it was interrupted."
        )
    frame = checked(patrol, game, owner)
    victim = patrol.patrol_leader
    before = counter(victim, game).remaining if rank(victim) == "leader" else 0
    receipt = dict(outcome=outcome, state="executing")
    patrol._ww_coastal_execution = receipt
    result = native()
    after = counter(victim, game).remaining if before else 0
    witnesses = [cat for cat in frame["party"] if cat is not victim]
    if any(not cat.dead for cat in frame["party"]):
        from .clan_relations import change

        change(game, frame["group"], frame["target"], -3)
    if not outcome.success:
        adapter = SimpleNamespace(
            event_id=cause.COASTAL,
            main_cat=victim,
            _ww_hostile_border=dict(attackers=frame["attackers"], witnesses=witnesses),
            _ww_life_changes={
                victim.ID: dict(leader=bool(before), before=before, after=after)
            },
        )
        cause.record_attack(adapter, game)
    people = [*frame["party"], *frame["attackers"]]
    details = dict(
        private=True,
        source=cause.COASTAL,
        patrol=IDENTIFIER,
        group=frame["group"],
        target=frame["target"],
        conflict=deepcopy(frame["conflict"]),
        site=deepcopy(frame["site"]),
        actor=victim.ID,
        attackers=[cat.ID for cat in frame["attackers"]],
        witnesses=[cat.ID for cat in witnesses],
        actor_dead=victim.dead,
        life_change=dict(before=before, after=after),
        reported_tick=frame["tick"],
    )
    details["episode"] = (
        "patrol|"
        + str(frame["tick"])
        + "|"
        + "|".join(cat.ID for cat in frame["party"])
    )
    if victim.history.beginning is None:
        victim.history.beginning = {}
    victim.history.beginning.setdefault(cause.RECEIPTS, []).append(deepcopy(details))
    brook_record_life(
        people,
        game.clan.age,
        str(groups(game.clan)[frame["group"]].name).removesuffix("Clan") + "Clan coast",
        "Coastal attack",
        result[0],
        details,
        key=details["episode"],
        recipients=[cat.ID for cat in people],
        observers=[cat.ID for cat in people],
    )
    patrol._ww_coastal_resolved = dict(
        victim=victim.ID,
        dead=victim.dead,
        witnesses=[cat.ID for cat in frame["party"] if not cat.dead],
        group=frame["group"],
    )
    receipt.update(state="done", result=result)
    return result


def project_public(patrol, value, owner):

    resolved = getattr(patrol, "_ww_coastal_resolved", None)
    if not authored(patrol.patrol_event) or not resolved:
        return
    if owner is None:
        from scripts.cat.cats import Cat as owner
    victim = owner.all_cats[resolved["victim"]]
    if not resolved["dead"] and value.get("success") is False:
        attackers = patrol.patrol_event._ww_coastal_frame["attackers"]
        value["public_outcome"] = (
            escape(str(victim.name))
            + " returns after being driven into deep water by "
            + " and ".join(escape(str(cat.name)) for cat in attackers)
            + ". The returning patrol reports the coastal attack."
        )
        return
    if not resolved["dead"] or resolved["witnesses"]:
        return
    value["public_outcome"] = (
        escape(str(victim.name))
        + " is found drowned on the coast after failing to return. No surviving witness can say what happened."
    )
    value["coastal_body_recovery"] = dict(
        schema=1, victim=victim.ID, group=resolved["group"]
    )


def body_report(value):
    if not isinstance(value, dict) or "coastal_body_recovery" not in value:
        return False
    body = value["coastal_body_recovery"]
    party = value.get("participants", ())
    return (
        isinstance(body, dict)
        and body.get("schema") == 1
        and body.get("group") == value.get("group")
        and value.get("patrol_id") == IDENTIFIER
        and value.get("path") == "proceed"
        and value.get("success") is False
        and value.get("source_contract") == sha256(FAILURE.encode()).hexdigest()
        and value.get("intro_contract") == sha256(INTRO.encode()).hexdigest()
        and len(party) == 1
        and party[0]["id"] == body.get("victim")
        and value.get("witnesses") == []
        and bool(value.get("public_outcome"))
        and value.get("effects", {}).get("dead_cats") == ["p_l"]
    )


def definition_for(event, contract):
    if not authored(event):
        return None
    return dict(
        contract=contract(event),
        choices=[
            dict(
                key="break_past",
                approach="confront",
                label="Break past the warriors",
                description="Try to reach the shore path through the enemy patrol; the fight can end in drowning.",
                route="proceed",
                risk_label="Shore fight",
                reviewed=True,
            ),
            dict(
                key="upper_path",
                approach="avoid",
                label="Take the upper path",
                description="Abandon this outing before they block the path, and return to warn your Clan.",
                route="not_proceed",
                risk_label="Withdraw",
                reviewed=True,
            ),
        ],
    )


def automatic_choice(patrol):

    if not authored(patrol.patrol_event):
        return "proceed"
    party = patrol.patrol_cats
    leader = patrol.patrol_leader
    reckless = (
        str(leader.personality.trait) in ("bloodthirsty", "vengeful")
        or getattr(leader.personality, "aggression", 0) >= 12
    )
    combatants = len(party) == 2 and all(
        rank(cat) in ("warrior", "deputy", "leader")
        and not cat.illnesses
        and not cat.injuries
        for cat in party
    )
    return "proceed" if reckless and combatants else "decline"


def decline_relationships(patrol, game, owner, native):
    if not authored(patrol.patrol_event):
        return native()
    checked(patrol, game, owner)
    patrol.chosen_lifegen_cats = list(patrol.patrol_event.chosen_lifegen_cats)
    from scripts.events_module.consequences import unpack_rel_block
    from integration.quarter_moon.rewards import scene_call

    effects = [
        dict(
            cats_from=["patrol"],
            cats_to=["r_c:0", "r_c:1"],
            values=["trust", "comfort"],
            amount=-2,
            log={
                "cats_from": "cat_from saw cat_to trying to block the patrol's shore path."
            },
        )
    ]
    return scene_call(
        game,
        unpack_rel_block,
        owner,
        effects,
        patrol,
        clan_group=current_group(patrol.patrol_leader, game.clan),
    )
