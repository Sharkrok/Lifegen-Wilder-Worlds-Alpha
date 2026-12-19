from integration.quarter_moon.clock import Calendar
from .services import optional_callback


def date_label(moon, tick=None):
    if tick is None:
        return "Moon " + str(moon) + " (week not recorded)"
    if type(tick) is not int or tick < 0 or tick // 4 != moon:
        raise ValueError("The recorded observation date needs review")
    return "Moon " + str(moon) + " - Week " + str(tick % 4 + 1) + " of 4"


def render_experiences(cat, moon):
    from html import escape
    from .personal_history import observations
    from .name_cards import environment
    from .name_mentions import bound, catalog, decorate, recorded_catalog

    rows = observations(cat, moon, with_cast=True, important_only=True)
    if not rows:
        return ""
    lines = [
        "<b>Important discoveries</b>",
        "Secrets, significant observations, and personal feelings shared with you.",
    ]
    _, cats = environment()
    for row in rows:
        people = {
            identifier: cats[identifier]
            for identifier in row["involved"]
            if identifier in cats
        }
        names = catalog(people)
        names.update(
            recorded_catalog(row["participants"], cats, involved=row["involved"])
        )
        description, _ = decorate(escape(row["description"]), names)
        lines.append(
            "<b>"
            + escape(row["kind"].replace("_", " "))
            + "</b> - "
            + date_label(row["moon"], row["tick"])
            + "<br>"
            + description
        )
    return bound("<br><br>".join(lines), {})


def render(cat, moon):
    intro = (
        "Secrets, important discoveries, and personal feelings your character has learned. "
        "Reading these notes does not share them with anyone."
    )
    beginning = cat.history.beginning
    book = (
        (beginning or {}).get("brook_personal_knowledge", {})
        if isinstance(beginning, dict)
        else {}
    )
    if (
        beginning is not None
        and not isinstance(beginning, dict)
        or not isinstance(book, dict)
        or type(book.get("version", 1)) is not int
        or book.get("version", 1) != 1
        or not isinstance(book.get("known", {}), dict)
    ):
        return intro + "<br><br>Your recorded discoveries could not be displayed."
    from .social_news import render as render_news

    body = "<br><br>".join(
        part
        for part in (
            render_experiences(cat, moon),
            render_news(cat, moon, important_only=True),
        )
        if part
    )
    return (
        intro
        + "<br><br>"
        + (body or "Your character has no recorded personal discoveries.")
    )


def open_knowledge(profile, game):
    provider = optional_callback(game, "native.profile.open-personal-knowledge")
    return provider() if provider is not None else PersonalKnowledge(profile, game)


class PersonalKnowledge:
    def __init__(self, profile, game):
        self.profile, self.game = profile, game
        self.clan, self.player = game.clan, game.clan.your_cat
        if profile.the_cat is not self.player:
            raise ValueError("Personal knowledge belongs to the current player.")
        self.runtime = game._wilder_worlds_runtime
        self.clock = Calendar.load(
            self.clan.age, getattr(self.clan, "_ww_weekly_clock", None)
        )
        self.group = str(self.player.status.group_ID)
        self.open_window()

    def same_frame(self):
        try:
            return (
                self.game.clan is self.clan
                and self.clan.your_cat is self.player
                and self.profile.the_cat is self.player
                and self.game._wilder_worlds_runtime is self.runtime
                and str(self.player.status.group_ID) == self.group
                and Calendar.load(
                    self.clan.age, getattr(self.clan, "_ww_weekly_clock", None)
                )
                == self.clock
            )
        except (ValueError, TypeError):
            return False

    def open_window(self):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale
        from scripts.ui.theme import get_text_box_theme
        from scripts.ui.windows.window_base_class import GameWindow

        self.window = GameWindow(ui_scale(pygame.Rect(70, 80, 660, 540)))
        original = self.window.process_event
        self.window.process_event = lambda event: (
            True if self.handle(event) else original(event)
        )
        self.heading = UITextBoxTweaked(
            "<b>What you know</b>",
            ui_scale(pygame.Rect(30, 10, 600, 40)),
            object_id=get_text_box_theme("#text_box_30_horizcenter"),
            manager=MANAGER,
            container=self.window,
        )
        self.body = UITextBoxTweaked(
            render(self.player, self.clock.moon),
            ui_scale(pygame.Rect(20, 62, 620, 448)),
            object_id=get_text_box_theme("#text_box_30_horizleft"),
            manager=MANAGER,
            container=self.window,
        )

    def handle(self, event):
        import pygame
        from integration.core_features.journal_ui import keyboard_enabled

        if getattr(event, "_ww_personal_knowledge_key", False):
            return True
        if not self.window.alive():
            return False
        if not self.same_frame():
            self.close()
            return True
        if event.type == pygame.KEYDOWN and keyboard_enabled(event):
            if event.key == pygame.K_ESCAPE:
                self.close()
                return True
            if event.key == pygame.K_TAB:
                from integration.core_features.modal import restore_focus

                restore_focus(self.window.back_button)
                return True
            if (
                event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                and self.window.back_button.is_focused
            ):
                self.close()
                return True
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                bar = self.body.scroll_bar
                if bar is not None:
                    direction = 1 if event.key == pygame.K_PAGEDOWN else -1
                    bar.set_scroll_from_start_percentage(
                        bar.start_percentage + direction * bar.visible_percentage
                    )
                return True
        return False

    def close(self):
        if self.window.alive():
            self.window.kill()

    def capture_display(self):
        from integration.core_features.journal_ui import reading_position

        return reading_position(self.body)

    def restore_display(self, state):
        from integration.core_features.journal_ui import restore_reading_position

        self.open_window()
        restore_reading_position(self.body, state)


def attach_knowledge(profile, game):
    from pygame import Rect
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale

    previous = profile.profile_elements.pop("ww_knowledge", None)
    if previous is not None:
        previous.kill()
    if profile.the_cat is game.clan.your_cat:
        size = (114, 30)
        profile.profile_elements["ww_knowledge"] = UISurfaceImageButton(
            ui_scale(Rect((48, 658), size)),
            "What you know",
            get_button_dict(ButtonStyles.SQUOVAL, size),
            manager=MANAGER,
            object_id="@buttonstyles_squoval",
        )


def knowledge_event(profile, event, game):
    import pygame
    from integration.core_features.journal_ui import entry_pressed

    view = getattr(profile, "_ww_knowledge_window", None)
    if view is not None and view.window.alive():
        if profile.the_cat is not game.clan.your_cat or not view.same_frame():
            close_knowledge(profile)
        elif event.type == pygame.KEYDOWN:
            view.handle(event)
            event._ww_personal_knowledge_key = True
        return True
    button = profile.profile_elements.get("ww_knowledge")
    if profile.the_cat is game.clan.your_cat and entry_pressed(event, button):
        view = open_knowledge(profile, game)
        _bind_knowledge_window(profile, view)
        if event.type == pygame.KEYDOWN:
            event._ww_personal_knowledge_key = True
        return True
    return False


def _bind_knowledge_window(profile, view):
    from integration.core_features.modal import restore_focus

    window = view.window
    original_kill = window.kill
    profile._ww_knowledge_window = view

    def kill():
        original_kill()
        if (
            getattr(profile, "_ww_knowledge_window", None) is view
            and view.window is window
        ):
            profile._ww_knowledge_window = None
            if profile.the_cat is view.player and view.same_frame():
                restore_focus(profile.profile_elements.get("ww_knowledge"))

    window.kill = kill


def close_knowledge(profile):
    view = getattr(profile, "_ww_knowledge_window", None)
    if view is not None:
        profile._ww_knowledge_window = None
        view.close()


def _history_body(profile):
    name = (
        "history_text_box" if profile.open_sub_tab == "life events" else "display_notes"
    )
    return getattr(profile, name, None)


def capture_knowledge_display(profile):
    from integration.core_features.journal_ui import reading_position

    view = getattr(profile, "_ww_knowledge_window", None)
    if view is None or not view.window.alive() or not view.same_frame():
        return None
    tab = profile.open_tab
    detail = None
    if tab == "history":
        body = _history_body(profile)
        position = reading_position(body) if body is not None and body.alive() else None
        draft = None
        notes = getattr(profile, "notes_entry", None)
        if (
            profile.open_sub_tab == "user notes"
            and profile.editing_notes
            and notes is not None
            and notes.alive()
        ):
            draft = notes.get_text()
        detail = profile.open_sub_tab, position, draft
    elif tab == "conditions":
        detail = profile.conditions_page
    elif tab == "accessories":
        detail = profile.search_bar.get_text(), profile.page
    return view, view.capture_display(), tab, detail


def _restore_profile_tab(profile, tab, detail):
    from integration.core_features.journal_ui import restore_reading_position

    if tab == "history":
        profile.open_sub_tab, position, draft = detail
        if profile.open_sub_tab == "user notes":
            profile.editing_notes = draft is not None
        profile.toggle_history_tab(sub_tab_switch=True)
        if draft is not None:
            profile.notes_entry.set_text(draft)
        body = _history_body(profile)
        if position is not None and body is not None and body.alive():
            restore_reading_position(body, position)
        return

    if tab is None:
        if profile.open_tab is not None:
            profile.close_current_tab()
        return

    if profile.open_tab != tab:
        toggle = "toggle_your_tab" if tab == "your tab" else f"toggle_{tab}_tab"
        getattr(profile, toggle)()
    if tab == "conditions":
        profile.conditions_page = detail
        profile.display_conditions_page()
    elif tab == "accessories":
        query, profile.page = detail
        profile.search_bar.set_text(query)
        profile.previous_search_text = query
        profile.update_disabled_buttons_and_text()
        if profile.page > 0:
            profile.previous_page_button.enable()
        if profile.page + 1 >= profile.max_pages:
            profile.next_page_button.disable()


def restore_knowledge_display(profile, game, saved):
    if saved is None or profile.the_cat is not game.clan.your_cat:
        return
    view, display, tab, detail = saved
    if not view.same_frame():
        return
    _restore_profile_tab(profile, tab, detail)
    view.restore_display(display)
    _bind_knowledge_window(profile, view)
