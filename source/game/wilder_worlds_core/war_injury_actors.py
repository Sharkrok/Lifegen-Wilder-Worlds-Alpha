from dataclasses import dataclass

from . import clan_wars
from .foreign_population import valid
from .hearing_jurisdiction import current_group, member, official
from .rescue_rewards import available
from .services import optional_callback, rank


FRIEND = "gen_injury_war_battleinjury_ocnfriend"
DUEL = "gen_injury_war_battleinjury_mudfuradderfangduel"
LEADERS = "gen_injury_war_battleinjury_leadervsleader"
HESITATION = "gen_misc_failedmurder_war2"


@dataclass(frozen=True)
class Scene:
    rank: str
    replacements: tuple
    bonds: tuple


_SKIRMISH = (
    (
        "m_c",
        ("like", "trust"),
        -4,
        "cat_from and cat_to fought on opposite sides of the border.",
    ),
)
_MERCY = (
    (
        "m_c",
        ("trust", "respect"),
        5,
        "cat_from remembers the moment cat_to and cat_from both walked away from the fight.",
    ),
)
_SCENES = {
    HESITATION: Scene(
        "warrior",
        (
            (
                "During a battle with o_c_n, a Clanmate saw m_c hesitate to help r_c fight off an enemy warrior.",
                "During the battle with o_c_n, n_c:1 sees m_c hesitate while r_c fights n_c:0. "
                "Once the fighting eases, n_c:1 confronts m_c about leaving r_c without help.",
            ),
        ),
        (
            (
                "r_c",
                ("trust", "comfort"),
                -4,
                "cat_from fought cat_to during the battle.",
            ),
        ),
    ),
    FRIEND: Scene(
        "warrior",
        (("an enemy warrior", "n_c:0 of o_c_n"), ("the o_c_n warrior", "n_c:0")),
        (
            (
                "r_c",
                ("like", "trust"),
                -10,
                "cat_from fought cat_to after discovering the secret meeting.",
            ),
        ),
    ),
    "gen_misc_war_medcat_assist1": Scene(
        "medicine cat",
        (("the o_c_n medicine cat", "n_c:0, a medicine cat of o_c_n,"),),
        (
            (
                "m_c",
                ("trust", "respect"),
                8,
                "cat_from remembers the care shared with cat_to after the battle.",
            ),
        ),
    ),
    "gen_injury_war_showmercy1": Scene(
        "warrior", (("a o_c_n warrior", "n_c:0 of o_c_n"),), _MERCY
    ),
    "gen_injury_war_showmercy2": Scene(
        "warrior",
        (("an enemy warrior", "n_c:0"), ("the warrior's resolve", "n_c:0's resolve")),
        _MERCY,
    ),
    "gen_injury_war_battleinjury_infamouswarrior": Scene(
        "warrior",
        (("one of o_c_n's most feared warriors", "n_c:0 of o_c_n"),),
        _SKIRMISH,
    ),
    "gen_injury_war_minorinjury_doubt": Scene(
        "warrior",
        (("a o_c_n warrior", "n_c:0 of o_c_n"),),
        (
            (
                "r_c",
                ("trust",),
                -3,
                "cat_from and cat_to eyed each other warily across the battle.",
            ),
        ),
    ),
    "gen_injury_war_minorinjury_parentchild": Scene(
        "warrior",
        (("an enemy warrior", "n_c:0"),),
        (
            (
                "r_c",
                ("like", "trust"),
                -8,
                "cat_from remembers fighting cat_to in the battle.",
            ),
            *_SKIRMISH,
        ),
    ),
    "gen_injury_war_minorbattle_childparent": Scene(
        "warrior",
        (("an enemy warrior", "n_c:0"),),
        (
            (
                "r_c",
                ("like", "trust"),
                -8,
                "cat_from remembers fighting cat_to in the battle.",
            ),
            *_SKIRMISH,
        ),
    ),
    "gen_injury_war_stumble": Scene(
        "warrior",
        (("a o_c_n cat", "n_c:0 of o_c_n"), ("pride\ufffd", "pride,")),
        _SKIRMISH,
    ),
    "gen_injury_war_holdbackpunish": Scene(
        "warrior", (("a o_c_n cat", "n_c:0 of o_c_n"),), _SKIRMISH
    ),
    **{
        f"{LEADERS}{number}": Scene(
            "leader", (("o_c_n's leader", "n_c:0, leader of o_c_n,"),), _SKIRMISH
        )
        for number in (1, 2, 3)
    },
    f"{DUEL}1": Scene(
        "warrior",
        (
            (
                "To settle a piece of disputed land in the ongoing war with o_c_n, m_c is chosen to fight one-on-one with a o_c_n warrior. m_c loses the duel, and the strip of territory goes to o_c_n.",
                "m_c challenges n_c:0 of o_c_n one-on-one at the disputed border. n_c:0 wins the duel and forces m_c back to c_n.",
            ),
        ),
        _SKIRMISH,
    ),
    f"{DUEL}2": Scene(
        "warrior",
        (
            (
                "To settle a piece of disputed land in the ongoing war with o_c_n, m_c is chosen to fight one-on-one with a o_c_n warrior. m_c wins the duel, and the strip of territory goes to c_n.",
                "m_c challenges n_c:0 of o_c_n one-on-one at the disputed border. m_c wins the duel and holds the border until a c_n patrol arrives.",
            ),
        ),
        _SKIRMISH,
    ),
}


def opponent(actor, target, game):
    world = game.clan
    conflict = clan_wars.active(world, current_group(actor, world))
    if (
        conflict is not None
        and clan_wars.target_group(world, target) == conflict.opponent
    ):
        return conflict.opponent
    return None


def candidates(actor, group, rank, owner, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    if group is None or (away is not None and away(actor)):
        return []
    return [
        cat
        for cat in owner.all_cats.values()
        if valid(cat, actor, group, rank)
        and available(cat)
        and not cat.example
        and not cat.not_working()
        and not cat.status.is_lost(group)
        and (away is None or not away(cat))
    ]


def _friends(actor, other):
    outgoing = actor.relationships.get(other.ID)
    incoming = other.relationships.get(actor.ID)
    return (
        outgoing is not None
        and incoming is not None
        and min(outgoing.like, incoming.like) >= 15
        and min(outgoing.trust, incoming.trust) > 0
    )


def _cast(event, actor, group, owner, game):
    scene = _SCENES[event.event_id]
    if scene.rank == "leader":
        own = current_group(actor, game.clan)
        if actor is not official(owner, game.clan, own, "leader"):
            return []
        leader = official(owner, game.clan, group, "leader")
        return [
            cat
            for cat in candidates(actor, group, scene.rank, owner, game)
            if cat is leader
        ]
    pool = candidates(actor, group, scene.rank, owner, game)
    if event.event_id == FRIEND:
        return [cat for cat in pool if _friends(actor, cat)]
    return pool


def named(event):
    return event.event_id in _SCENES


def witnesses(actor, other, owner, game):

    group = current_group(actor, game.clan)
    away = optional_callback(game, "native.camp.away_on_journey")
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    return [
        cat
        for cat in owner.all_cats.values()
        if cat not in (actor, other)
        and member(cat, group)
        and cat.moons >= 12
        and rank(cat) in ("warrior", "deputy", "leader")
        and not cat.example
        and not cat.not_working()
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and not cat.status.is_shunned(group)
        and (
            physical(cat)
            if physical is not None
            else cat.in_camp and not (away and away(cat))
        )
    ]


def allowed(event, actor, target, owner, game):
    if "war" not in event.sub_type:
        return True
    group = opponent(actor, target, game)
    if event.event_id == HESITATION and not witnesses(
        actor, getattr(event, "random_cat", None), owner, game
    ):
        return False
    return group is not None and (
        not named(event) or bool(_cast(event, actor, group, owner, game))
    )


def bind(event, target, owner, game, choose):
    pool = _cast(
        event, event.main_cat, opponent(event.main_cat, target, game), owner, game
    )
    if not pool:
        return False
    observer = None
    if event.event_id == HESITATION:
        other = event.random_cat
        group = current_group(event.main_cat, game.clan)
        if other is event.main_cat or not member(other, group):
            return False
        local = witnesses(event.main_cat, other, owner, game)
        if not local:
            return False
        observer = choose(local)
    cat = choose(pool)
    event.new_cats.append([cat])
    event.all_involved_cat_ids.append(cat.ID)
    if observer is not None:
        event.new_cats.append([observer])
        event.all_involved_cat_ids.append(observer.ID)
        event.relationships = []
        event._ww_battle_hesitation = dict(
            schema=1,
            group=group,
            opponent=opponent(event.main_cat, target, game),
            actor=event.main_cat.ID,
            victim=event.random_cat.ID,
            enemy=cat.ID,
            witness=observer.ID,
        )
        if observer is game.clan.your_cat:
            event._ww_battle_hesitation["confronted"] = False
    if "other_clans" not in event.types:
        event.types.append("other_clans")
    for before, after in _SCENES[event.event_id].replacements:
        event.text = event.text.replace(before, after, 1)
    if observer is game.clan.your_cat:
        event.text = (
            "During the battle with o_c_n, you see m_c hesitate while r_c fights n_c:0. "
            "You have not spoken to anyone about what you saw; hesitation alone does not tell you why m_c held back."
        )
    return True


def relationships(event):
    scene = _SCENES.get(event.event_id)
    if scene is None:
        return []
    result = [
        dict(
            cats_from=[local],
            cats_to=["n_c:0"],
            values=list(fields),
            amount=amount,
            mutual=True,
            log={"cats_from": line, "cats_to": line},
        )
        for local, fields, amount, line in scene.bonds
    ]
    if event.event_id == HESITATION:
        context = getattr(event, "_ww_battle_hesitation", None)
        private = isinstance(context, dict) and context.get("confronted") is False
        result.append(
            dict(
                cats_from=["n_c:1"],
                cats_to=["m_c"],
                values=["trust", "respect"],
                amount=-4,
                mutual=False,
                log={
                    "cats_from": (
                        "cat_from saw cat_to hesitate to help r_c during the battle."
                        if private
                        else "cat_from saw cat_to hesitate to help r_c during the battle and confronted cat_to."
                    )
                },
            )
        )
    return result


def install_witness_recording(cls, owner, game):

    from functools import wraps
    from copy import deepcopy
    from .object_graph import Graph

    if cls.__dict__.get("_ww_hesitation_recording", False):
        return
    native = cls.execute_event

    @wraps(native)
    def execute(event, *args, **kwargs):
        if event.event_id != HESITATION:
            return native(event, *args, **kwargs)
        from .leadership_journey import savepoint, tick
        from .life_events import brook_record_life
        import random

        graph = Graph()
        graph.object(event)
        original = event.relationships
        before = len(game.cur_events_list)
        try:
            with savepoint(owner, game, random):
                event._ww_battle_hesitation = None
                result = native(event, *args, **kwargs)
                if len(game.cur_events_list) == before:
                    return result
                context = event._ww_battle_hesitation
                if not isinstance(context, dict):
                    raise ValueError("The battle account lost its actual observer.")
                from .battle_accounts import publish, recipients, history_kind

                context = publish(context, owner, game)
                notice = game.cur_events_list[before]
                people = [
                    owner.all_cats[context[key]]
                    for key in ("actor", "victim", "enemy", "witness")
                ]
                local = recipients(context)
                details = dict(
                    private=True,
                    ww_tick=tick(game),
                    battle_hesitation=deepcopy(context),
                    knowledge_note=dict(schema=1, kind="significant_witness"),
                )
                from .remembrance import short_public_narrative

                brook_record_life(
                    people,
                    game.clan.age,
                    "Wartime battle",
                    history_kind(context),
                    short_public_narrative(notice),
                    details,
                    key="battle-conduct|" + context["uid"],
                    recipients=local,
                    observers=local,
                )
                notice._ww_event_unknown_fields = {
                    **getattr(notice, "_ww_event_unknown_fields", {}),
                    "ww_battle_hesitation": deepcopy(context),
                }
                if game.clan.your_cat.ID not in local:
                    game.cur_events_list.remove(notice)
                return result
        except BaseException:
            graph.restore()
            raise
        finally:
            event.relationships = original

    cls.execute_event = execute
    cls._ww_hesitation_recording = True
