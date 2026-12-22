from functools import wraps
from html import escape

from . import feature_ui as ui, patrol_authority as rules


def period(screen):
    return getattr(screen.patrol_obj, "_ww_activity_period", None) or "daytime"


def assigned(screen):
    return getattr(screen.patrol_obj, "_ww_week_activity", None) is not None


def patrol_buttons(screen, game, category):
    choices = ()
    if category == "clangen" and not assigned(screen):
        screen.patrol_type, choices = rules.patrol_choices(
            game, screen.current_patrol, screen.patrol_type
        )
    for button, kind in (("mouse", "hunting"), ("claws", "border"),
                         ("paw", "training"), ("herb", "med")):
        control = screen.elements[button]
        if kind in choices:
            control.enable()
        else:
            control.disable()


def notice(screen, text):
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.scale import ui_scale
    import pygame

    old = screen.elements.get("info")
    if not screen.current_patrol and "ww_danger_notice" in screen.elements:
        if old is not None:
            old.hide()
        return
    if old is not None:
        old.kill()
    screen.elements["info"] = UITextBoxTweaked(
        escape(text).replace(" - ", "<br>", 1),
        ui_scale(pygame.Rect(42, 108, 242, 49)),
        line_spacing=1,
        manager=MANAGER,
        object_id="#text_box_22_horizcenter",
        pre_parsing_enabled=False,
    )


def show(screen, text):
    import pygame
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.game_structure.game.switches import Switch, switch_set_value

    old = getattr(screen, "_ww_outing_replies", None)
    if old is not None and old.alive():
        old.kill()

    class RepliesWindow(GameWindow):
        def kill(window):
            super().kill()
            switch_set_value(Switch.window_open, False)
            button = screen.elements.get("patrol_start")
            if button is not None and button.alive():
                ui.focus({button: ("return",)}, ("return",))

    window = RepliesWindow(ui_scale(pygame.Rect(140, 135, 520, 420)))
    window.set_blocking(True)
    switch_set_value(Switch.window_open, True)
    ui.text(window, (20, 8, 470, 42), "<b>Outing invitations</b>", heading=True)
    ui.text(window, (20, 55, 470, 270), escape(text))
    window._ww_close = ui.button(window, (170, 350, 160, 32), "Back to patrols")
    screen._ww_outing_replies = window


def before_start(screen, owner, game):

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    category = switch_get_value(Switch.patrol_category)
    personal = rules.personal_category(game, category)
    if (
        (category != "clangen" and not personal)
        or assigned(screen)
        or category == "date"
        and getattr(screen.patrol_obj, "_ww_dream_date", None) is not None
    ):
        return True
    cats, kind, selected = (
        tuple(screen.current_patrol),
        screen.patrol_type,
        period(screen),
    )
    if personal and category == "date":
        reason = rules.date_error(owner, game, cats, selected, allow_npc=True)
        if reason:
            show(screen, reason)
        return not bool(reason)
    reason = rules.error(
        owner, game, cats, kind, selected, consent=False, personal=personal
    )
    if reason:
        show(screen, reason)
        return False
    if rules.dispatch(owner, game, cats, personal=personal) or (
        kind == "training" and not rules.practice(game, cats, kind, personal=personal)
    ):
        return True
    answers = rules.replies(game, cats, kind, selected, personal=personal)
    if any(row is None for row in answers):
        answers, changed = rules.invite(
            owner, game, cats, kind, selected, personal=personal
        )
        if changed:
            switch_set_value(Switch.saved_clan, False)
        screen.update_button()
        text = "\n\n".join(row["text"] for row in answers)
        text += (
            "\n\nEveryone agrees. Begin the outing when you are ready."
            if all(row["status"] == "approved" for row in answers)
            else "\n\nChoose willing companions, or try a different free time."
        )
        show(screen, text)
        return False
    if reason := rules.error(owner, game, cats, kind, selected, personal=personal):
        show(screen, "\n\n".join(row["text"] for row in answers) + "\n\n" + reason)
        return False
    return True


def patrol_headers(screen, game):
    """Keep the prey totals and the danger meter clear of the linked cats."""
    elements = screen.elements
    for name in ("instructions_frame", "prey_panel", "ww_danger_type_bg"):
        frame = elements.get(name)
        if frame is None or getattr(frame, "_ww_inset", False):
            continue
        frame.set_image(ui.inset_surface(frame.rect, 260))
        frame._ww_inset = True
        if name == "prey_panel":
            pile = game.clan.freshkill_pile
            elements["current_prey"].set_text(f"<b>Prey</b>  {round(pile.total_amount, 2)}")
            needed = round(pile.amount_food_needed(), 2)
            elements["needed_prey"].set_text(f"<b>Per moon</b>  {needed}")


def patrol_notes(screen, category, player):
    from .name_cards import set_context
    from .patrol_advice import suggestion

    team = screen.current_patrol
    kind = screen.patrol_type if category == "clangen" and not assigned(screen) else None
    for key, portrait in screen.cat_buttons.items():
        if not key.startswith(("able_cat", "patrol_cat")):
            continue
        cat = portrait.return_cat_object()
        action = "remove" if key.startswith("patrol_cat") else "add"
        tip = ("Click for the cat card. Double-click to add to the patrol."
               if action == "add" else "Click for the cat card. Double-click to remove from the patrol.")
        if kind and not cat.dead and cat.moons >= 6:
            title = escape(cat.experience_level_string)
            reason = suggestion(cat, kind, team, player)
            tip = "<br>".join(filter(None, ("Experience: " + title, reason, tip)))
        if tip != portrait.button.tool_tip_text:
            portrait.button.set_tooltip(tip)

    cat = screen.selected_cat
    bio = screen.elements.get("selected_bio")
    if cat is None or bio is None:
        return
    # A shortened name may also belong to a different cat in another Clan.
    set_context(screen.elements["selected_name"], [cat])
    for linked in ("mate", "app_mentor"):
        label = screen.elements.get(linked + "_name")
        if label is not None:
            set_context(label, [getattr(screen, linked)])
    set_context(bio, False)
    reason = ""
    if kind and (cat in team or cat in screen.able_cats):
        reason = suggestion(cat, kind, team, player)
    text = cat.get_info_block(patrol=True).rstrip()
    fields = text.split("<br>")
    if kind and len(fields) == 4:
        rank, trait, skills, level = fields
        text = "<br>".join((rank + " · " + trait, skills, "Experience: " + level))
        if reason:
            text += "<br><b>" + reason + "</b>"
    if text != bio.html_text:
        bio.set_text(text)


def dispatch_hint(screen, owner, game, category):
    actor = game.clan.your_cat
    if category != "clangen" or actor.dead or actor.status.is_outsider:
        return ""
    limit = rules.personal_limit(game, period(screen))
    personal = screen.elements.get("your_cat")
    if personal is not None and bool(personal.visible) == bool(limit):
        import pygame
        from scripts.ui.scale import ui_scale

        if limit:
            personal.hide()
        else:
            personal.show()
        # Keep the remaining category buttons centered above patrol types.
        left = 343 if limit else 323
        for index, key in enumerate(("cat_icon", "df_icon", "date_icon")):
            rect = ui_scale(pygame.Rect(left + 40 * index, 461, 34, 34))
            screen.elements[key].set_relative_position(rect.topleft)
    if not limit or actor in screen.current_patrol:
        return ""
    if rules.dispatch(owner, game, screen.current_patrol):
        if rules.too_young(actor):
            return "You can send a team. Join in at six moons."
        return "You can send a patrol. " + limit
    return limit


def install_screen(cls, owner, game):
    if cls.__dict__.get("_ww_patrol_authority_ui", False):
        return
    from scripts.game_structure.game.switches import Switch, switch_get_value

    update, choose, handle, exiting = (
        cls.update_button,
        cls.handle_choose_cats_events,
        cls.handle_event,
        cls.exit_screen,
    )

    @wraps(update)
    def updated(screen):
        result = update(screen)
        if screen.patrol_stage != "choose_cats":
            return result
        category = switch_get_value(Switch.patrol_category)
        patrol_headers(screen, game)
        patrol_notes(screen, category, game.clan.your_cat)
        if assigned(screen):
            return result
        personal = rules.personal_category(game, category)
        if (
            category == "date"
            and getattr(screen.patrol_obj, "_ww_dream_date", None) is not None
        ):
            return result
        if category != "clangen" and not personal:
            screen.elements["patrol_start"].set_text("Go on patrol")
            return result
        if personal and category == "date":
            screen.elements["patrol_start"].set_text(
                "Go on date"
                if game.clan.your_cat in screen.current_patrol
                else "Start date"
            )
            if len(screen.current_patrol) < 2:
                screen.elements["patrol_start"].disable()
                return result
            reason = rules.date_error(
                owner, game, tuple(screen.current_patrol), period(screen), allow_npc=True,
            )
            if reason:
                screen.elements["patrol_start"].disable()
                notice(screen, reason)
            return result
        screen.elements["patrol_start"].set_text("Go on patrol")
        hint = dispatch_hint(screen, owner, game, category)
        reason = rules.error(
            owner,
            game,
            tuple(screen.current_patrol),
            screen.patrol_type,
            period(screen),
            consent=False,
            personal=personal,
        )
        if reason and reason.startswith("Only the Clan") and (
            rules.manual_patrols() or str(game.clan.your_cat.status.rank) in ("leader", "deputy")
        ):
            reason = "Check the cats in this patrol."
        if "preview_hint" in screen.elements:
            preview_hint(screen, hint if not screen.current_patrol else "")
        if reason:
            screen.elements["patrol_start"].disable()
            if not screen.current_patrol and "ww_danger_notice" in screen.elements:
                screen.elements["info"].hide()
            else:
                notice(screen, reason)
        elif (
            not rules.dispatch(owner, game, screen.current_patrol, personal=personal)
        ) and (screen.patrol_type != "training" or rules.practice(
            game, screen.current_patrol, screen.patrol_type, personal=personal
        )):
            answers = rules.replies(
                game,
                screen.current_patrol,
                screen.patrol_type,
                period(screen),
                personal=personal,
            )
            label = (
                "Ask companions"
                if any(row is None for row in answers)
                else "Review replies"
                if any(row["status"] == "declined" for row in answers)
                else "Go on outing"
            )
            screen.elements["patrol_start"].set_text(label)
            notice(
                screen,
                "Go alone or invite a Clanmate." if not answers
                else "Ask your companions to join you." if label == "Ask companions"
                else "Someone declined. Pick a new group." if label == "Review replies"
                else "Everyone’s ready to go.",
            )
        else:
            screen.elements["patrol_start"].set_text("Go on patrol")
            if hint:
                label = {
                    "hunting": "Hunting", "border": "Border patrol",
                    "med": "Herb gathering", "general": "Random patrol",
                }.get(screen.patrol_type, "Patrol")
                notice(screen, label + " - " + hint)
        return result

    @wraps(choose)
    def choosing(screen, event):
        import pygame_gui

        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and getattr(event, "ui_element", None)
            is screen.elements.get("patrol_start")
            and not before_start(screen, owner, game)
        ):
            return
        return choose(screen, event)

    @wraps(handle)
    def handling(screen, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        window = getattr(screen, "_ww_outing_replies", None)
        if window is not None and window.alive():
            action = ui.keyboard(event, {window._ww_close: ("close",)})
            if (
                action
                or event.type == pygame_gui.UI_BUTTON_START_PRESS
                and getattr(event, "ui_element", None) is window._ww_close
                or event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                window.kill()
            return
        return handle(screen, event)

    @wraps(exiting)
    def exit_screen(screen):
        window = getattr(screen, "_ww_outing_replies", None)
        if window is not None and window.alive():
            window.kill()
        screen._ww_outing_replies = None
        return exiting(screen)

    cls.update_button, cls.handle_choose_cats_events = updated, choosing
    cls.handle_event, cls.exit_screen = handling, exit_screen
    cls._ww_patrol_authority_ui = True

SORTS = ("Age", "Rank", "Favorites")
RANKS = ("leader", "deputy", "medicine cat", "mediator", "warrior", "queen",
         "medicine cat apprentice", "mediator apprentice", "queen's apprentice",
         "apprentice", "elder")


def sort_roster(screen):
    mode = getattr(screen, "_ww_order", "")
    if not mode:
        return

    def order(cat):
        if mode == "Age":
            return cat.moons, str(cat.name)
        if mode == "Rank":
            role = str(cat.status.rank)
            return RANKS.index(role) if role in RANKS else len(RANKS), -cat.moons
        return not cat.favourite, str(cat.name)

    screen.able_cats.sort(key=order, reverse=screen._ww_reverse)


def filter_text(screen):
    mode = getattr(screen, "_ww_order", None)
    return "Filter able cats" if not mode else "Filter by " + mode.lower()


def roster_controls(screen):
    from scripts.ui.generate_button import ButtonStyles

    screen.elements["roster_filter"] = ui.button(
        None, (69, 595, 188, 32), filter_text(screen),
        style=ButtonStyles.DROPDOWN,
        tooltip="Order able cats by age, rank or favorites. Pick the same option to reverse it.",
    )


def close_filter(screen):
    menu = screen.elements.pop("roster_options", None)
    if menu is not None:
        menu.kill()
        screen.elements["roster_filter"].unselect()
    screen._ww_filter_choices = {}


def sort_pressed(screen, event):
    import pygame
    import pygame_gui
    from pygame_gui.core import UIContainer
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.generate_button import ButtonStyles
    from scripts.ui.scale import ui_scale

    if event.type != pygame_gui.UI_BUTTON_START_PRESS:
        return False
    if event.ui_element is screen.elements.get("roster_filter"):
        if "roster_options" in screen.elements:
            close_filter(screen)
            return True
        # The roster is at the bottom of the screen. Open up over the cats.
        menu = UIContainer(ui_scale(pygame.Rect(69, 467, 188, 128)), manager=MANAGER, starting_height=20)
        screen.elements["roster_options"] = menu
        screen.elements["roster_filter"].select()
        screen._ww_filter_choices = {}
        for index, mode in enumerate((*SORTS, None)):
            choice = ui.button(
                menu, (0, index * 32, 188, 32), mode or "Reset filter",
                style=ButtonStyles.DROPDOWN,
                selected=bool(mode and mode == getattr(screen, "_ww_order", None)),
            )
            screen._ww_filter_choices[choice] = mode
        return True
    if "roster_options" not in screen.elements:
        return False
    choices = screen._ww_filter_choices
    close_filter(screen)
    if event.ui_element not in choices:
        return False
    mode = choices[event.ui_element]
    previous = getattr(screen, "_ww_order", None)
    screen._ww_reverse = not screen._ww_reverse if mode and mode == previous else mode == "Age"
    screen._ww_order = mode
    screen.elements["roster_filter"].set_text(filter_text(screen))
    screen.current_page = 1
    screen.update_cat_images_buttons()
    screen.update_button()
    return True


def preview_hint(screen, hint=""):
    if screen.selected_cat is not None:
        return
    text = "<b>Cat controls</b><br><br>Click to see a cat’s card.<br>Double-click to add or remove them."
    if hint:
        text += "<br><br>" + escape(hint)
    previous = screen.elements.get("preview_hint")
    if previous is not None:
        if previous.html_text == text:
            return
        previous.kill()
    box = (317, 150, 166, 183) if hint else (317, 176, 166, 135)
    screen.elements["preview_hint"] = ui.text(None, box, text, centered=True, small=True)


def linked_bounds(side, center, inset, *, left):
    if left:
        return side.left, max(side.width, center.left + inset - side.left)
    start = min(side.left, center.right - inset)
    return start, side.right - start


def linked_frame(screen, image, *, left):
    """Keep the original portrait frame and extend its striped edge to the main frame."""
    import pygame
    import pygame_gui
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale

    side = ui_scale(pygame.Rect(103 if left else 532, 166, 166, 170))
    center = screen.elements["cat_frame"].relative_rect
    inset = ui_scale(pygame.Rect(0, 0, 6, 1)).width
    x, width = linked_bounds(side, center, inset, left=left)
    surface = pygame.Surface((width, side.height), pygame.SRCALPHA)
    surface.blit(image, (0 if left else width - side.width, 0))
    gap = width - side.width
    if gap > 0:
        stripe = image.subsurface((image.get_width() - 1 if left else 0, 0, 1, image.get_height()))
        surface.blit(pygame.transform.scale(stripe, (gap, side.height)), (side.width if left else 0, 0))
    rect = surface.get_rect(topleft=(x, side.y))
    frame = pygame_gui.elements.UIImage(rect, surface, manager=MANAGER)
    frame.disable()
    return frame
