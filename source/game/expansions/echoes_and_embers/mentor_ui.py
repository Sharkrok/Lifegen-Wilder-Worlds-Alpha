from integration.quarter_moon.clock import Calendar
from . import mentorship

PENDING = "_ww_embers_mentor_entry"


def frame(cat, owner, game):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    clan = game.clan
    runtime = game._wilder_worlds_runtime
    mentorship.require(
        mentorship.OWNER in runtime.selected, "Echoes and Embers is unavailable"
    )
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        switch_get_value(Switch.cat) == cat.ID and owner.all_cats.get(cat.ID) is cat,
        "The selected cat changed; reopen the mentor screen",
    )
    from scripts.cat.enums import CatGroup

    mentorship.require(
        not cat.dead
        and not cat.graduated_df
        and mentorship.present(cat, CatGroup.DARK_FOREST),
        "This cat cannot choose a Dark Forest mentor",
    )
    cats = mentorship.population(owner)
    return (
        id(clan),
        id(clan.your_cat),
        id(runtime),
        frozenset(runtime.selected),
        Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)),
        tuple(id(value) for value in cats),
        mentorship.links(cats),
    )


def profile_button(screen, game):
    if screen.open_tab != "personal":
        return
    import pygame
    from scripts.cat.cats import Cat
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict

    dropdown = getattr(screen, "_ww_settings_scroll", None)
    size = (150, 34) if dropdown is not None else (172, 36)
    style = ButtonStyles.LADDER_MIDDLE if dropdown is not None else ButtonStyles.SQUOVAL
    screen._ww_embers_button = UISurfaceImageButton(
        ui_scale(pygame.Rect((2, 0) if dropdown is not None else (402, 559), size)),
        "Dark Forest mentor",
        get_button_dict(style, size),
        object_id="@buttonstyles_" + style.value,
        starting_height=2,
        manager=MANAGER,
        container=dropdown,
    )
    try:
        screen._ww_embers_profile_frame = frame(screen.the_cat, Cat, game)
    except ValueError:
        screen._ww_embers_profile_frame = None
    profile_refresh(screen, game)


def profile_refresh(screen, game):
    button = getattr(screen, "_ww_embers_button", None)
    if button is None:
        return
    from scripts.cat.cats import Cat

    try:
        valid = frame(screen.the_cat, Cat, game) == screen._ww_embers_profile_frame
    except ValueError:
        valid = False
    button.enable() if valid else button.disable()


def profile_event(screen, event, game):
    if screen.open_tab != "personal":
        return False
    button = getattr(screen, "_ww_embers_button", None)
    if button is not None and event.ui_element is button:
        from scripts.cat.cats import Cat
        from scripts.screens.enums import GameScreen

        try:
            current = frame(screen.the_cat, Cat, game)
            mentorship.require(
                current == screen._ww_embers_profile_frame,
                "The mentor context changed; reopen Cat Settings",
            )
        except ValueError:
            button.disable()
            return True
        setattr(game, PENDING, (screen.the_cat, current))
        screen.change_screen(GameScreen.CHOOSE_MENTOR)
        return True
    if event.ui_element is screen.change_mentor_button:
        clear_entry(game)
    return False


def profile_close(screen):
    button = getattr(screen, "_ww_embers_button", None)
    if button is not None:
        button.kill()
        screen._ww_embers_button = None


def clear_entry(game):
    if hasattr(game, PENDING):
        delattr(game, PENDING)


def enter(screen, game):
    entry = getattr(game, PENDING, None)
    clear_entry(game)
    screen._ww_embers_picker = entry is not None
    screen._ww_embers_requests = {}
    screen._ww_embers_frame = None
    screen._ww_embers_error = None
    if entry is None:
        return
    from scripts.cat.cats import Cat
    from scripts.game_structure.game.switches import Switch, switch_get_value

    screen.the_cat = Cat.all_cats[switch_get_value(Switch.cat)]
    try:
        mentorship.require(
            screen.the_cat is entry[0] and frame(screen.the_cat, Cat, game) == entry[1],
            "The mentor context changed; reopen Cat Settings",
        )
        refresh_capture(screen, game)
    except ValueError as exc:
        screen._ww_embers_error = str(exc)


def capture_display_entry(screen, state):
    if screen._ww_embers_picker:
        state[PENDING] = (screen.the_cat, screen._ww_embers_frame)


def rebuild_display(screen, state, game):
    entry = state.get(PENDING)
    if entry is not None:
        setattr(game, PENDING, entry)
    screen.screen_switches()


def restore_display_selection(screen, state):
    if not screen._ww_embers_picker:
        return
    selected = state.get("selected_mentor")
    request = screen._ww_embers_requests.get(getattr(selected, "ID", None))
    if request is None or request.mentor is not selected:
        state["selected_mentor"] = None


def refresh_capture(screen, game):
    from scripts.cat.cats import Cat

    runtime = game._wilder_worlds_runtime
    current = frame(screen.the_cat, Cat, game)
    options = runtime.get("echoes-and-embers.mentor-options")(screen.the_cat)
    requests = {
        cat.ID: runtime.get("echoes-and-embers.mentor-plan")(screen.the_cat, cat)
        for cat in options
    }
    screen._ww_embers_frame = current
    screen._ww_embers_requests = requests
    screen._ww_embers_error = None


def valid(screen, game):
    from scripts.cat.cats import Cat

    try:
        mentorship.require(
            frame(screen.the_cat, Cat, game) == screen._ww_embers_frame,
            "The mentor context changed; reopen the mentor screen",
        )
        return True
    except ValueError as exc:
        screen._ww_embers_error = str(exc)
        return False


def options(screen, game):
    if not valid(screen, game):
        return []
    return [request.mentor for request in screen._ww_embers_requests.values()]


def change(screen, mentor, game):
    if not valid(screen, game):
        return
    request = screen._ww_embers_requests.get(getattr(mentor, "ID", None))
    try:
        mentorship.require(
            request is not None and request.mentor is mentor,
            "Choose an eligible Dark Forest mentor",
        )
        game._wilder_worlds_runtime.get("echoes-and-embers.mentor-commit")(request)
    except ValueError as exc:
        screen._ww_embers_error = str(exc)
        return
    screen.mentor = mentor
    screen.current_mentor_text.set_text("Dark Forest mentor: " + str(mentor.name))
    refresh_capture(screen, game)


def present(screen, game, *, opening=False):
    screen.heading.set_text("Choose a Dark Forest mentor")
    screen.current_mentor_text.set_text(
        "Dark Forest mentor: " + (str(screen.mentor.name) if screen.mentor else "None")
    )
    screen.next_cat_button.disable()
    screen.previous_cat_button.disable()
    if opening:
        screen.info.set_text(
            "Choose an eligible Dark Forest mentor. Your normal Clan mentor stays the same."
        )
        screen.confirm_mentor.set_text("Set mentor")
        screen.remove_mentor.set_text("Current mentor")
        screen.current_mentor_warning.set_text("Already their mentor.")
        screen.no_mentor_warning.set_text("Choose a Dark Forest mentor.")
        screen.show_only_no_current_app_mentors = False
        screen.show_only_no_former_app_mentors = False
        screen.filter_container.hide()


def buttons(screen, game):
    if not valid(screen, game) or screen._ww_embers_error:
        screen.confirm_mentor.disable()
        screen.remove_mentor.disable()
        screen.info.set_text(screen._ww_embers_error or "Reopen the mentor screen.")
    elif (
        screen.selected_mentor and screen.selected_mentor.ID == screen.the_cat.df_mentor
    ):
        screen.remove_mentor.disable()


def leave(screen, game):
    clear_entry(game)
    screen._ww_embers_picker = False
    screen._ww_embers_requests = {}
    screen._ww_embers_frame = None
