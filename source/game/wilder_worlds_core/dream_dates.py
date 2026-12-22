from copy import deepcopy
from dataclasses import dataclass
from functools import wraps
import random
import logging

from . import patrol_dispatch as dispatch
from .hearing_jurisdiction import current_group

SITE = "dark_forest_dream_date"
EVENTS = frozenset(("df_training", "protect_trainee", "help_fror_clanmate"))
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Visit:
    world: object
    player: object
    owner: object
    runtime: object
    selected: frozenset
    clock: object
    group: str
    cats: tuple


def lost(cat):
    return bool((cat.history.beginning or {}).get("brook_soul_lost"))


def prepare(game, owner, cats, slots, *, check_activity=True):

    world, cats = game.clan, tuple(cats)
    player = world.your_cat
    group = current_group(player, world)
    dispatch.require(
        not getattr(game, "_ww_weekly_turn_processing", False)
        and group is not None
        and owner.all_cats.get(player.ID) is player,
        "Choose a dream date from the current Clan between weekly turns.",
    )
    dispatch.require(
        len(cats) == 2
        and cats[0] is not cats[1]
        and all(owner.all_cats.get(cat.ID) is cat for cat in cats)
        and (player not in cats or cats[0] is player),
        "Choose two registered cats, with the player first when participating.",
    )
    dispatch.require(
        all(
            not cat.dead
            and not getattr(cat, "faded", False)
            and cat.in_camp
            and not cat.not_working()
            and cat.moons >= 14
            and cat.joined_df
            and not lost(cat)
            and current_group(cat, world) == group
            for cat in cats
        )
        and cats[0].is_dateable(cats[1])
        and cats[1].is_dateable(cats[0]),
        "Both date partners must be available adult Dark Forest members.",
    )
    dispatch.require(
        not check_activity
        or (
            not any(cat.ID in game.dated_cats for cat in cats)
            and (player not in cats or "4" not in slots)
        ),
        "A date partner has already used this week’s date opportunity.",
    )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    name = "the-warriors-path.participant-time-error"
    if check_activity and name in getattr(runtime, "capabilities", {}):
        reason = runtime.get(name)(owner, game, cats, "night")
        dispatch.require(
            not reason, reason or "A dream partner has no free night activity."
        )
    return Visit(
        world,
        player,
        owner,
        runtime,
        frozenset(runtime.selected) if runtime is not None else frozenset(),
        dispatch.clock(world),
        group,
        cats,
    )


def available(game, owner, cats, slots):
    try:
        prepare(game, owner, cats, slots)
    except (ValueError, AttributeError):
        return False
    return True


def checked(visit, game, cats, *, eligibility=True):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    dispatch.require(
        isinstance(visit, Visit)
        and game.clan is visit.world
        and game.clan.your_cat is visit.player
        and runtime is visit.runtime
        and (frozenset(runtime.selected) if runtime is not None else frozenset())
        == visit.selected
        and dispatch.clock(game.clan) == visit.clock
        and dispatch.category() == "date"
        and not getattr(game, "_ww_weekly_turn_processing", False)
        and len(cats) == 2
        and {id(cat) for cat in cats} == {id(cat) for cat in visit.cats}
        and all(visit.owner.all_cats.get(cat.ID) is cat for cat in visit.cats),
        "The dream date changed. Choose the cats again or reload the last save.",
    )
    if eligibility:
        prepare(game, visit.owner, visit.cats, (), check_activity=False)
    return visit


def spirit(cat, owner, cats):
    return (
        owner.all_cats.get(cat.ID) is cat
        and all(cat is not visitor for visitor in cats)
        and cat.dead
        and not getattr(cat, "faded", False)
        and cat.moons >= 6
        and str(cat.status.group) == "dark_forest"
        and not lost(cat)
    )


def authored(event):
    from integration.core_features.patrol_choices import contract

    return getattr(event, "_ww_dream_date", False) and getattr(
        event, "_ww_npc_patrol_contract", None
    ) == contract(event)


def choose(patrol, event, game, owner, native):
    from . import date_background

    if event.patrol_id in date_background.EVENTS:
        return date_background.choose(patrol, event, game, owner)
    if not authored(event):
        return native()
    visit = getattr(patrol, "_ww_dream_date", None)
    if visit is None:
        visit = prepare(game, owner, patrol.patrol_cats, (), check_activity=False)
    checked(visit, game, patrol.patrol_cats)
    cast = {"p_l": visit.cats[0], "y_c": visit.cats[0]}
    if event.patrol_id != "df_training":
        candidates = [
            cat for cat in owner.all_cats.values() if spirit(cat, owner, visit.cats)
        ]
        if not candidates:
            return None
        cast["r_c:0"] = random.choice(candidates)
    event._ww_dream_visit = visit
    event._ww_dream_witnesses = (
        *visit.cats,
        *((cast["r_c:0"],) if "r_c:0" in cast else ()),
    )
    return cast


def generate(patrol, game, native, rows):

    explicit = getattr(patrol, "_ww_dream_date", None)
    if (
        explicit is None
        and isinstance(rows, (list, tuple))
        and rows
        and not any(row["patrol_id"] in EVENTS for row in rows)
    ):
        return native(rows)

    from . import npc_patrol_narration as narration
    from .dream_date_narration import SCENES, PLAYER_SCENES
    from integration.core_features.patrol_choices import contract
    from scripts.cat.cats import Cat

    physical = getattr(patrol, "_ww_territory_route", None) is not None
    result = []
    for row in rows:
        name = row["patrol_id"]
        if name not in EVENTS:
            if explicit is None:
                result.extend(native([row]))
            continue
        if physical or dispatch.category() != "date":
            continue
        try:
            visit = (
                checked(explicit, game, patrol.patrol_cats)
                if explicit is not None
                else prepare(game, Cat, patrol.patrol_cats, (), check_activity=False)
            )
        except ValueError:
            if explicit is not None:
                raise
            continue

        narration.date_scene(row)
        scene = PLAYER_SCENES[name] if visit.player in visit.cats else SCENES[name]
        adapted = narration.adapt(row, scene)
        adapted["random_cats"] = {"y_c": {"rank": ["df_trainee"]}}
        if name != "df_training":
            adapted["random_cats"]["r_c:0"] = {"rank": ["df"]}
        for event in patrol._ww_dispatch_native_generate_patrol_events([adapted]):
            event._ww_npc_patrol_scene = scene
            event._ww_dream_date = True
            event._ww_npc_patrol_contract = contract(event)
            result.append(event)
    return result


def relationships(patrol, game, owner):

    event = patrol.patrol_event
    if event.patrol_id == "df_training":
        return {}
    from integration.quarter_moon.rewards import scene_call
    from scripts.events_module.consequences import unpack_rel_block

    blocks = [
        dict(
            cats_from=["p_l", "r_c"],
            cats_to=["r_c:0"],
            values=["like", "trust"],
            amount=-4,
            log={
                "cats_from": "cat_from distrusted cat_to after threats in the Dark Forest."
            },
        ),
        dict(
            cats_from=["r_c:0"],
            cats_to=["p_l", "r_c"],
            values=["like"],
            amount=-3,
            log={
                "cats_from": "cat_from resented cat_to after their confrontation in the Dark Forest."
            },
        ),
    ]
    return scene_call(
        game,
        unpack_rel_block,
        owner,
        blocks,
        patrol,
        clan_group=event._ww_dream_visit.group,
    )


def publish(patrol, game, path, result):
    from types import SimpleNamespace
    from .personal_history import remember
    from .personal_knowledge import KEY

    event = patrol.patrol_event
    visit = event._ww_dream_visit
    checked(visit, game, patrol.patrol_cats, eligibility=False)
    witnesses = event._ww_dream_witnesses
    key = f"dream-date|{visit.clock.tick}|{event.patrol_id}|" + "|".join(
        cat.ID for cat in visit.cats
    )
    row = dict(
        key=key,
        kind="Dark Forest date",
        moon=visit.clock.tick // 4,
        involved=[cat.ID for cat in witnesses],
        text=result[0],
        knowledge_witnesses=dict(schema=1, ids=[cat.ID for cat in witnesses]),
        details=dict(
            ww_tick=visit.clock.tick, choice=path, source_event=event.patrol_id
        ),
    )
    pending = []
    for cat in witnesses:
        holder = SimpleNamespace(
            ID=cat.ID,
            history=SimpleNamespace(beginning=deepcopy(cat.history.beginning)),
        )
        if not remember(holder, row, row["moon"]):
            raise ValueError(
                "A dream witness’s private history needs review before saving."
            )
        pending.append((cat, holder.history.beginning[KEY]))
    from .df_meetings import remember as remember_meeting

    remember_meeting(witnesses, game, "dream-date:" + event.patrol_id)
    for cat, knowledge in pending:
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = knowledge


def install(cls, game, owner):
    setup = cls.setup_patrol

    @wraps(setup)
    def start(self, cats, kind):
        visit = getattr(self, "_ww_dream_date", None)
        if visit is None:
            return setup(self, cats, kind)
        from .object_graph import Graph

        checked(visit, game, cats)
        slots, saved, set_saved = dispatch._switch_state()
        prepare(game, owner, visit.cats, slots)
        dispatch.require(
            getattr(self, "_ww_territory_route", None) is None,
            "Choose either a dream or a territory destination.",
        )
        before = Graph()
        before.object(self)
        for values in (game.dated_cats, game.patrolled, type(self).used_patrols, slots):
            before.visit(values)
        rng = random.getstate()
        try:
            result = setup(self, cats, kind)
            dispatch.require(
                authored(self.patrol_event), "Choose a dream encounter for this date."
            )
            return result
        except BaseException:
            before.restore()
            random.setstate(rng)
            set_saved(saved)
            raise

    cls.setup_patrol = start


def execute(self, game, owner, native, path="proceed"):
    event = self.patrol_event
    if not authored(event):
        return native(path)
    receipt = getattr(self, "_ww_dream_result", None)
    visit = checked(
        event._ww_dream_visit, game, self.patrol_cats, eligibility=receipt is None
    )
    witnesses = event._ww_dream_witnesses
    dispatch.require(
        event.patrol_id == "df_training"
        or (len(witnesses) == 3 and spirit(witnesses[2], owner, visit.cats)),
        "The spirit at this dream encounter is no longer available.",
    )
    dispatch.require(
        tuple(getattr(event, "chosen_lifegen_cats", ())) == witnesses[2:],
        "The dream encounter’s supporting cats changed.",
    )
    if receipt is not None:
        dispatch.require(
            receipt["event"] is event and receipt["path"] == path,
            "Choose a new date instead of changing its completed choice.",
        )
        dispatch.require(
            receipt["state"] in ("pending", "done"),
            "This dream was interrupted. Reload the last save.",
        )
    else:
        previous = getattr(game, "_ww_pending_dream_date", None)
        dispatch.require(
            not previous
            or previous[0].patrol_event._ww_dream_visit.world is not game.clan,
            "Finish the previous dream date or reload the last save.",
        )
        receipt = dict(event=event, path=path, state="executing")
        self._ww_dream_result = receipt
        game._ww_pending_dream_date = (self, receipt)
        try:
            self.chosen_lifegen_cats = list(event.chosen_lifegen_cats)
            result = native(path)
            changes = relationships(self, game, owner)
            merged = dict(result[2] or {})
            for cat, text in changes.items():
                merged[cat] = (merged[cat] + "\n" if merged.get(cat) else "") + text
            receipt.update(
                result=(result[0], result[1], merged, result[3]), state="pending"
            )
        except BaseException:
            receipt["state"] = "failed"
            raise
    if receipt["state"] == "pending":
        finish(self, game, receipt)
    return receipt["result"]


def finish(patrol, game, receipt):
    publish(patrol, game, receipt["path"], receipt["result"])
    from integration.core_features.patrol_results import append_result

    try:
        patrol._ww_patrol_record = append_result(
            game,
            patrol,
            receipt["path"],
            receipt["result"],
            patrol.patrol_event._ww_dream_witnesses,
            getattr(patrol, "_ww_patrol_success", None),
        )
    except Exception:
        logger.exception("Completed dream date could not be archived")
    patrol._ww_patrol_choice = None
    receipt["state"] = "done"
    game._ww_pending_dream_date = None


def record_patrol(native):
    from integration.core_features.patrol_results import record_patrol as record_native

    ordinary = record_native(native)

    @wraps(native)
    def record(self, path="proceed"):
        if not authored(self.patrol_event):
            from . import date_background

            if getattr(self.patrol_event, "patrol_id", None) in date_background.EVENTS:
                from scripts.game_structure import game
                from scripts.cat.cats import Cat

                return date_background.execute(
                    self, game, Cat, lambda route: ordinary(self, route), path
                )
            return ordinary(self, path)
        from scripts.game_structure import game
        from scripts.cat.cats import Cat

        return execute(self, game, Cat, lambda route: native(self, route), path)

    return record


def before_save(game):
    pending = getattr(game, "_ww_pending_dream_date", None)
    if pending and pending[0].patrol_event._ww_dream_visit.world is game.clan:
        patrol, receipt = pending
        dispatch.require(
            receipt["state"] == "pending",
            "The dream date was interrupted. Reload the last save before saving.",
        )
        finish(patrol, game, receipt)
