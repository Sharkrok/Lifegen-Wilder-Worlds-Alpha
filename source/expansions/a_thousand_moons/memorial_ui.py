def install(cls):
    if getattr(cls, "_ww_memorial_names", False):
        return
    from integration.core_features import name_inspiration_ui as ui
    from integration.core_features.names import suffixes

    original = ui.ideas
    original_paint = ui.paint
    original_event = cls.process_event
    original_update = cls.update

    def memorial_ideas(window):
        from scripts.game_structure import game

        runtime = getattr(game, "_wilder_worlds_runtime", None)
        if runtime is None or "a-thousand-moons" not in runtime.selected:
            return ()
        from scripts.cat.cats import Cat
        from .memorial_names import ideas as memorial

        if "echoes-of-the-clans" in runtime.selected:
            from expansions.echoes_of_the_clans.death_news import known_memory

            known = lambda cat, row: known_memory(cat, row, Cat, game)
        else:
            known = lambda cat, row: True
        window._ww_memorial_view_frame = frame()
        clock = window._ww_memorial_view_frame[3]
        window._ww_memorial_notice = ""
        try:
            if clock is None:
                raise ValueError("Saved calendar needs review")
            return memorial(
                window.the_cat,
                game.clan.your_cat,
                Cat.all_cats,
                clock.tick,
                known_loss=known,
                endings=suffixes(window.the_cat, window.specsuffic_hidden),
                limit=6,
            )
        except (ValueError, TypeError, KeyError, AttributeError):
            window._ww_memorial_notice = (
                "These memories need review before memorial names can be suggested."
            )
            return ()

    def ideas(window):
        return (
            memorial_ideas(window)
            if window._ww_name_category == "Memorial"
            else original(window)
        )

    def choice_key(idea):
        return idea.episode, idea.prefix, idea.suffix

    def capture_draft(window):
        choice = getattr(window, "_ww_memorial_choice", None)
        if choice is not None:
            return choice[1], choice_key(choice[0])
        if window._ww_name_category == "Memorial":
            return getattr(window, "_ww_memorial_view_frame", None), None
        return None

    def restore_draft(window, state):
        previous, selected = state
        if previous is None or previous[3] is None or previous != frame():
            return False
        if selected is not None:
            choice = next(
                (
                    idea
                    for idea in memorial_ideas(window)
                    if choice_key(idea) == selected
                ),
                None,
            )
            if choice is None:
                return False
            window._ww_memorial_choice = (choice, previous)
        return True

    def paint(window, rows):
        original_paint(window, rows)
        if window._ww_name_category == "Memorial" and not rows:
            window._ww_name_help.set_text(
                getattr(window, "_ww_memorial_notice", "")
                or "No memorial names are available. Ideas come from losses you and this cat both remember."
            )

    def frame():
        from scripts.game_structure import game
        from integration.quarter_moon.clock import Calendar

        clan = getattr(game, "clan", None)
        try:
            clock = (
                Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
                if clan is not None
                else None
            )
        except (ValueError, TypeError):
            clock = None
        return (
            clan,
            getattr(clan, "your_cat", None),
            getattr(game, "_wilder_worlds_runtime", None),
            clock,
        )

    def changed(window):
        previous = getattr(window, "_ww_memorial_view_frame", None)
        return (
            previous is not None
            and previous != frame()
            and (
                window._ww_name_category == "Memorial"
                or getattr(window, "_ww_memorial_choice", None) is not None
            )
        )

    def update(window, time_delta):
        if changed(window):
            window.kill()
            return
        return original_update(window, time_delta)

    def event(window, event):
        import pygame_gui
        from scripts.game_structure import game

        if not window.alive():
            return True
        if changed(window):
            window.kill()
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return original_event(window, event)
        choice = getattr(window, "_ww_memorial_choice", None)
        if (
            event.ui_element is window.done_button
            and choice is not None
            and window.prefix_entry_box.get_text() == choice[0].prefix
        ):
            from integration.quarter_moon.acute_boundary import world_lock

            lock = world_lock(game)
            if not lock.acquire(blocking=False):
                window._ww_name_help.set_text(
                    "Wait for the current turn before confirming a memorial name."
                )
                return True
            try:
                if (
                    not ui.current(window)
                    or frame() != choice[1]
                    or choice[0] not in memorial_ideas(window)
                ):
                    window._ww_name_help.set_text(
                        getattr(window, "_ww_memorial_notice", "")
                        or "The memorial choice changed. Request name ideas and choose again."
                    )
                    return True
                result = original_event(window, event)
                if str(window.the_cat.name) == choice[0].name:
                    window._ww_memorial_choice = None
                return result
            finally:
                lock.release()
        selected = (
            window._ww_name_ideas.get(getattr(event, "ui_element", None))
            if window._ww_name_category == "Memorial"
            else None
        )
        result = original_event(window, event)
        if (
            selected is not None
            and ui.current(window)
            and window.prefix_entry_box.get_text() == selected.prefix
        ):
            window._ww_memorial_choice = (selected, frame())
        return result

    cls.process_event = event
    cls.update = update
    cls.capture_name_draft_context = capture_draft
    cls.restore_name_draft_context = restore_draft
    ui.ideas = ideas
    ui.paint = paint
    if "Memorial" not in ui.CATEGORIES:
        ui.CATEGORIES = (*ui.CATEGORIES, "Memorial")
    cls._ww_memorial_names = True
