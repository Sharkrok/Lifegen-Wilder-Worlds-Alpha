def register(core, *, owner, game, rng, event_factory):
    from . import register_rules
    from .availability import food_presence, physical_away
    from .ceremonies import blocked, initial_lives
    from wilder_worlds_core.role_management import ceremony_clan
    from .false_signs import deputy_weight
    from . import solo_signs, solo_signs_ui
    from .consultation_sources import sources as consultation_sources
    from wilder_worlds_core.services import register_optional_callbacks

    register_rules(core)
    register_optional_callbacks(
        game,
        {
            "native.profile.open-personal-knowledge": lambda: open_knowledge(
                owner, game, rng
            ),
            "native.moonplace.contact_blocked": lambda: blocked(owner, game),
            "native.leadership.initial_lives": lambda cat: initial_lives(
                cat, ceremony_clan(cat, game.clan), owner, game
            ),
            "native.gathering.journey-roster": lambda: food_presence(owner, game),
            "native.camp.away_on_journey": lambda cat: physical_away(cat, owner, game),
            "native.leadership.deputy_weight": lambda cat, group="1": deputy_weight(
                owner, game, cat, group=group
            ),
            "native.training.practice": lambda cats: solo_signs.practice(game, cats),
            "native.training.sign": lambda screen: solo_signs_ui.attach(screen, owner, game),
            "native.training.open-sign": lambda screen: solo_signs_ui.open_window(screen, owner, game),
            "native.omen.consultation-sources": lambda cat: consultation_sources(
                cat, owner, game
            ),
        },
    )
    core.provide(
        "beneath-silverpelt",
        "beneath-silverpelt.open-journal",
        lambda: open_journal(owner, game, rng, event_factory),
    )
    core.provide(
        "beneath-silverpelt",
        "beneath-silverpelt.open-knowledge",
        lambda: open_knowledge(owner, game, rng),
    )


def open_journal(owner, game, rng, event_factory):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from . import actions, interpretations
    from .controller import commit
    from .journal_ui import ProphecyJournal

    if getattr(game, "_ww_weekly_turn_processing", False):
        raise actions.BusyAction("Wait for the weekly turn to finish.")
    runtime = game._wilder_worlds_runtime
    if "beneath-silverpelt" not in runtime.selected:
        raise ValueError("Prophecies are not selected")
    get_saved = lambda: switch_get_value(Switch.saved_clan)
    set_saved = lambda value: switch_set_value(Switch.saved_clan, value)

    def review(expected):
        proposal = interpretations.plan(
            owner, game, expected, rng, selected=runtime.selected
        )
        return (
            False
            if proposal is None
            else commit(
                owner,
                game,
                proposal,
                rng,
                selected=runtime.selected,
                event_factory=event_factory,
                get_saved=get_saved,
                set_saved=set_saved,
            )
        )

    def execute(request):
        return actions.apply(
            owner,
            game,
            request,
            rng,
            event_factory=event_factory,
            get_saved=get_saved,
            set_saved=set_saved,
        )

    previous = getattr(game, "_ww_prophecy_journal", None)
    if previous is not None:
        previous.close()
    view = ProphecyJournal(owner, game, review=review, execute=execute)
    game._ww_prophecy_journal = view
    return view


def open_knowledge(owner, game, rng):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .journal_ui import ProphecyJournal
    from .knowledge_sharing import apply

    def share(request):
        return apply(
            owner,
            game,
            request,
            rng,
            get_saved=lambda: switch_get_value(Switch.saved_clan),
            set_saved=lambda value: switch_set_value(Switch.saved_clan, value),
        )

    return ProphecyJournal(owner, game, personal=True, share=share)


def enter_den(screen, game):
    import pygame
    from scripts.ui.scale import ui_scale
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import get_button_dict, ButtonStyles
    from scripts.game_structure.screen_settings import MANAGER

    leave_den(screen, game)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "beneath-silverpelt.open-journal" not in runtime.capabilities:
        return
    screen._ww_prophecy_frame = (game.clan, game.clan.your_cat, runtime)
    screen._ww_prophecy_entry = UISurfaceImageButton(
        ui_scale(pygame.Rect(500, 65, 205, 30)),
        "Prophecies and journeys",
        get_button_dict(ButtonStyles.SQUOVAL, (205, 30)),
        manager=MANAGER,
        object_id="@buttonstyles_squoval",
    )


def den_event(screen, event, game):
    import pygame, pygame_gui
    from .actions import BusyAction

    view = getattr(game, "_ww_prophecy_journal", None)
    if view is not None and view.window.alive():
        return True
    button = getattr(screen, "_ww_prophecy_entry", None)
    if (
        button is None
        or not button.alive()
        or getattr(event, "ui_element", None) is not button
    ):
        return False
    if event.type not in (
        pygame_gui.UI_BUTTON_START_PRESS,
        pygame_gui.UI_BUTTON_PRESSED,
    ):
        return False
    if event.type == pygame_gui.UI_BUTTON_START_PRESS:
        return True
    previous = getattr(screen, "_ww_prophecy_note", None)
    if previous is not None:
        previous.kill()
        screen._ww_prophecy_note = None
    frame = getattr(screen, "_ww_prophecy_frame", None)
    now = (game.clan, game.clan.your_cat, game._wilder_worlds_runtime)
    message = None
    if frame is None or any(a is not b for a, b in zip(frame, now)):
        message = "Reopen the medicine den to see the current prophecy controls."
    else:
        try:
            game._wilder_worlds_runtime.get("beneath-silverpelt.open-journal")()
        except BusyAction:
            message = "Wait for the weekly turn to finish."
        except (ValueError, RuntimeError):
            message = "This prophecy record needs review before it can be opened."
    if message:
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale
        from scripts.ui.theme import get_text_box_theme

        screen._ww_prophecy_note = UITextBoxTweaked(
            message,
            ui_scale(pygame.Rect(145, 20, 555, 40)),
            manager=MANAGER,
            object_id=get_text_box_theme("#text_box_30_horizcenter"),
        )
    return True


def leave_den(screen, game):
    for name in ("_ww_prophecy_entry", "_ww_prophecy_note"):
        widget = getattr(screen, name, None)
        if widget is not None:
            widget.kill()
        setattr(screen, name, None)
    screen._ww_prophecy_frame = None
    view = getattr(game, "_ww_prophecy_journal", None)
    if view is not None:
        view.close()
    game._ww_prophecy_journal = None


def capture_den_display(game, state):
    view = getattr(game, "_ww_prophecy_journal", None)
    if view is not None and view.window.alive() and view.same_frame():
        state["ww_prophecy_journal"] = view, view.capture_display()


def rebuild_den_display(screen, game, state):
    screen.screen_switches()
    saved = state.get("ww_prophecy_journal")
    if saved is not None:
        view, display = saved
        if view.same_frame():
            view.restore_display(display)
            game._ww_prophecy_journal = view


from wilder_worlds_core.personal_knowledge_ui import (
    attach_knowledge,
    knowledge_event,
    _bind_knowledge_window,
    close_knowledge,
    _history_body,
    capture_knowledge_display,
    _restore_profile_tab,
    restore_knowledge_display,
)
