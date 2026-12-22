from functools import wraps

from integration.quarter_moon.clock import Calendar
from integration.quarter_moon.rewards import amount
from wilder_worlds_core import moonplace_visits as visits


KEY = "ww_borders_moonplace_guidance"
GHOST_SITE = "starclan_moonplace"
GHOST_EVENT = "life_sc_patrol_rad1"
GHOST_FAITH = [{"faith_cat": ["r_c:0"], "amount": 0.5}]
REASSURANCE = (
    "You do not have to have all the answers tonight. "
    "Listen to the cats who trust you, and take the next step together."
)


def available(owner, game, frame):
    _, actor, clock, _ = frame
    if not visits.current_visit(owner, game, frame):
        return False
    receipts = actor.history.beginning.get(KEY, {})
    return isinstance(receipts, dict) and str(clock.tick) not in receipts


def ghost_visitors(owner, game, guide):
    clan = game.clan
    if (
        clan is None
        or guide is None
        or clan.your_cat is not guide
        or getattr(game, "_ww_weekly_turn_processing", False)
    ):
        return ()
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    if (
        clock.week != 2
        or owner.all_cats.get(guide.ID) is not guide
        or not visits.npc_guide_available(guide)
    ):
        return ()
    try:
        if visits.contact_blocked(game):
            return ()
    except ValueError:
        return ()
    group = visits.schedule_group(guide, clan)
    visitors = []
    for actor in owner.all_cats.values():
        if not visits.present(owner, actor, group):
            continue
        try:
            rows = visits.attendance(actor, through=clock)
        except ValueError:
            continue
        if not rows:
            continue
        visit = rows[-1]
        if (
            visit.get("source"),
            visit["guide"],
            visit["moon"],
            visit["week"],
            visit["group"],
        ) == ("npc", guide.ID, clock.moon, clock.week, group):
            visitors.append(actor)
    return tuple(visitors)


def faith_after(game, actor):
    before = actor.faith
    low, high = actor.faith_lock_ranges.get(actor.lock_faith, (-9, 9))
    if not actor.no_faith and low <= before < high:
        return min(high, before + amount(game, 0.5))
    return before


def install_ghost_faith(outcome_class, game):
    original = outcome_class._handle_faith_changes

    @wraps(original)
    def apply(outcome, patrol):
        context = getattr(patrol, "_ww_territory_route", None)
        if context is None or context["site"]["id"] != GHOST_SITE:
            return original(outcome, patrol)
        if not outcome.faith_effects:
            return ""
        if (
            patrol.patrol_event.patrol_id != GHOST_EVENT
            or outcome.faith_effects != GHOST_FAITH
        ):
            raise ValueError("The Moonplace guidance outcome needs review.")
        actor = patrol.patrol_event._ww_location_actors["r_c:0"]
        actor.faith = faith_after(game, actor)
        return " "

    outcome_class._handle_faith_changes = apply


def dialogue_finished(screen):
    return not screen.text_frames or (
        screen.text_index == len(screen.text_frames) - 1
        and screen.frame_index == len(screen.text_frames[-1]) - 1
    )


def enter(screen, owner, game, frame, *, restore_control=False):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale

    enabled = available(owner, game, frame)
    if enabled or restore_control:
        screen._ww_guidance_frame = frame if enabled else None
        screen._ww_guidance_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((145, 25), (190, 30))),
            "Ask for guidance",
            get_button_dict(ButtonStyles.SQUOVAL, (190, 30)),
            object_id="@buttonstyles_squoval",
            manager=MANAGER,
        )
        if not enabled or not dialogue_finished(screen):
            screen._ww_guidance_button.disable()


def refresh(screen):
    if (
        getattr(screen, "_ww_guidance_frame", None) is not None
        and not screen._ww_guidance_button.is_enabled
        and dialogue_finished(screen)
    ):
        screen._ww_guidance_button.enable()


def leave(screen):
    button = getattr(screen, "_ww_guidance_button", None)
    if button is not None:
        button.kill()
        screen._ww_guidance_button = None
        screen._ww_guidance_frame = None


def handle(screen, event, owner, game):
    import pygame
    import pygame_gui
    from scripts.game_structure.game.switches import Switch, switch_set_value

    button = getattr(screen, "_ww_guidance_button", None)
    if button is None:
        return False
    if (
        event.type == pygame.MOUSEBUTTONDOWN
        and hasattr(event, "pos")
        and button.get_abs_rect().collidepoint(event.pos)
    ):
        return True
    if event.type != pygame_gui.UI_BUTTON_START_PRESS or event.ui_element is not button:
        return False
    frame = screen._ww_guidance_frame
    if not button.is_enabled or frame is None or not dialogue_finished(screen):
        return True
    if not available(owner, game, frame):
        screen._ww_guidance_frame = None
        button.disable()
        return True

    _, actor, clock, guide = frame
    before, after = actor.faith, faith_after(game, actor)
    beginning = actor.history.beginning
    receipts = {
        **beginning.get(KEY, {}),
        str(clock.tick): {"guide": guide.ID, "faith_gain": after - before},
    }
    texts = [*screen.texts, REASSURANCE]
    frames = [REASSURANCE[:index] for index in range(1, len(REASSURANCE) + 1)]
    actor.history.beginning = {**beginning, KEY: receipts}
    actor.faith = after
    switch_set_value(Switch.saved_clan, False)

    screen.texts = texts
    screen.text_frames.append(frames)
    screen.text_index = len(screen.texts) - 1
    screen.frame_index = 0
    screen.paw.visible = False
    screen._ww_guidance_frame = None
    button.disable()
    return True
