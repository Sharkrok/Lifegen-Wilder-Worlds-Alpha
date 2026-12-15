from . import mate_declarations as declarations


def bind(window, game):
    from scripts.cat.cats import Cat

    current = declarations.pending(game, Cat.all_cats)
    window._ww_declaration_context = None
    window._ww_declaration_outcome = None
    if current is not None and current[1] is window.mate:
        row, proposer = current
        window._ww_declaration_context = dict(
            clan=game.clan,
            player=game.clan.your_cat,
            proposer=proposer,
            offer_id=row["id"],
        )
        from .mate_replies import line

        speech = line(proposer, row, "pending")
        if speech is not None:
            from html import escape
            from scripts.events_module.text_adjust import shorten_text_to_fit
            import pygame
            from scripts.ui.scale import ui_scale, ui_scale_offset, ui_scale_value
            from scripts.ui.generate_box import BoxStyles, get_box

            extra = ui_scale_value(50)
            bounds = window.get_abs_rect().inflate(0, extra)
            frame = window.box.get_abs_rect().inflate(0, extra)
            window.set_dimensions(bounds.size)
            window.set_position(bounds.topleft)
            window.box.set_dimensions(frame.size)
            window.box.set_position(frame.topleft)
            window.box.set_image(get_box(BoxStyles.ROUNDED_BOX, frame.size))
            window.begin_anew_button.set_relative_position(ui_scale_offset((55, 145)))
            window.mediator_button.set_relative_position(ui_scale_offset((160, 145)))
            label = shorten_text_to_fit(str(proposer.name), 210, 16)
            message_type = type(window.pick_path_message)
            window.pick_path_message.kill()
            window.pick_path_message = message_type(
                escape(label) + ":<br>" + escape(speech),
                ui_scale(pygame.Rect((20, 20), (260, 110))),
                container=window,
            )
            if label != str(proposer.name):
                window.pick_path_message.set_tooltip(
                    escape(str(proposer.name)), wrap_width=ui_scale_value(320)
                )
        if proposer.status.group_ID != game.clan.your_cat.status.group_ID:
            window.begin_anew_button.set_tooltip(
                "Begin your cross-Clan bond. Joining a Clan still requires its trials."
            )


def process(window, event, game):
    context = getattr(window, "_ww_declaration_context", None)
    if context is None:
        return False
    import pygame_gui

    if event.type != pygame_gui.UI_BUTTON_START_PRESS:
        return False
    button = getattr(event, "ui_element", None)
    if button is not window.begin_anew_button and button is not window.mediator_button:
        return False
    if not window.alive():
        return True
    from scripts.cat.cats import Cat

    accepted = button is window.begin_anew_button
    if declarations.answer(game, Cat.all_cats, **context, accept=accepted):
        window._ww_declaration_outcome = "accepted" if accepted else "declined"
    else:
        window._ww_declaration_outcome = "unavailable"
    window.kill()
    return True


def refresh(screen, game, *, force=False):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from integration.quarter_moon.milestone_choices import active_choice

    thread = getattr(screen, "events_thread", None)
    if thread is not None and thread.is_alive():
        return False
    if active_choice(screen) is not None or switch_get_value(Switch.window_open):
        return False
    previous = getattr(screen, "_ww_declaration_window", None)
    if previous is not None and not previous.alive():
        screen._ww_declaration_deferred = previous._ww_declaration_outcome is None
        screen._ww_declaration_window = None
    if getattr(screen, "_ww_declaration_deferred", False) and not force:
        return False
    from scripts.cat.cats import Cat

    current = declarations.pending(game, Cat.all_cats)
    if current is None:
        return False
    from scripts.ui.windows.mate_prompt import MateWindow

    screen._ww_declaration_deferred = False
    switch_set_value(Switch.new_mate, current[1])
    screen._ww_event_choice = screen._ww_declaration_window = MateWindow(
        "events screen"
    )
    return True
