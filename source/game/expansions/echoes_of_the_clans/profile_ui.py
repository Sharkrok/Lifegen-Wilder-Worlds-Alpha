from .selection import _guard, tick
from .conversation import available, topics

READ_BUTTONS = (
    "previous_cat_button",
    "next_cat_button",
    "back_button",
    "backstory_tab_button",

    "relations_tab_button",

)


def context(game):
    saved = getattr(game, "_echoes_profile_context", None)
    if saved is None:
        return None
    from scripts.cat.cats import Cat

    report = _guard(Cat, game, saved["id"], saved["clan"], saved["tick"])
    if report.get("phase") != "active":
        raise ValueError("This Gathering profile visit has ended")
    return report


def open_profile(game, screen, scene, identifier):
    from .native_ui import _remember_active_views, gs_close, gv_ids
    from scripts.cat.cats import Cat
    from scripts.screens.enums import GameScreen
    from scripts.game_structure.game.switches import Switch, switch_set_value

    report = scene["report"]
    if identifier not in gv_ids(report) or Cat.fetch_cat(identifier) is None:
        raise ValueError("Only attending cats can be visited at this Gathering")
    focus = scene.get("keyboard_focus")
    game._echoes_profile_context = dict(
        id=report["id"],
        clan=game.clan,
        tick=tick(game),
        view=scene["view"],
        view_states=_remember_active_views(scene),
        roster_focus=identifier if focus == ("roster_buttons", identifier) else None,
    )
    gs_close(game)
    switch_set_value(Switch.cat, identifier)
    screen.change_screen(GameScreen.PROFILE)


def family_waiting(screen, game):
    if "interwoven-fates" not in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        return False
    from scripts.cat.cats import Cat
    from expansions.interwoven_fates.family_plans import gathering_aside

    return gathering_aside(game.clan.your_cat, screen.the_cat, Cat, game) is not None


def open_family(screen, game, resume=None):
    if not family_waiting(screen, game) and not (resume and resume.get("reply_to")):
        return
    from expansions.interwoven_fates.parentage_ui import ParentageWindow

    close(screen)
    screen._echoes_family = ParentageWindow(
        game.clan.your_cat, gathering_partner=screen.the_cat, resume=resume
    )


def buttons(screen, game):
    report = context(game)
    if report is None:
        return
    from scripts.cat.cats import Cat
    from .roster_groups import ALL, attendees

    visit = game._echoes_profile_context
    # Keep the arrows in the list the player opened, even when two Clans
    # have the same name. Other views can browse the whole Gathering.
    group = ALL
    if visit["view"] == "delegates":
        group = visit["view_states"]["delegates"]["roster_group"]
    ids = [
        row["id"]
        for rows in attendees(report, Cat, group).values()
        for row in rows
        if Cat.fetch_cat(row["id"]) is not None
    ]
    cat = getattr(screen, "the_cat", None)
    if cat is None or str(cat.ID) not in ids:
        raise ValueError("This profile is outside the Gathering")
    n = ids.index(str(cat.ID))
    screen.previous_cat = ids[(n - 1) % len(ids)]
    screen.next_cat = ids[(n + 1) % len(ids)]
    for key in ("previous_cat_button", "next_cat_button"):
        button = getattr(screen, key, None)
        if button:
            button.enable() if len(ids) > 1 else button.disable()
    for action in ("talk", "flirt", "insult"):
        button = screen.profile_elements.get(action)
        if button:
            button.enable() if available(
                report, game.clan.your_cat, cat, action
            ) or (action == "talk" and (
                available(report, game.clan.your_cat, cat, "moment") or family_waiting(screen, game)
            )) else button.disable()
    from pygame_gui.elements import UIButton

    allowed = [getattr(screen, key, None) for key in READ_BUTTONS]
    allowed += [
        screen.profile_elements.get(action)
        for action in ("talk", "flirt", "insult", "favourite_button")
    ]
    allowed += [getattr(screen, "_echoes_conversation_ok", None)]
    allowed += [getattr(screen,'_ww_family_names_button',None)]
    for button in list(vars(screen).values()) + list(screen.profile_elements.values()):
        if isinstance(button, UIButton) and not any(button is item for item in allowed):
            button.disable()


def close(screen):
    family = getattr(screen, "_echoes_family", None)
    if family is not None:
        family.close()
    screen._echoes_family = None
    window = getattr(screen, "_echoes_conversation", None)
    if window and window.alive():
        window.kill()
    screen._echoes_conversation = None
    screen._echoes_conversation_ok = None
    screen._echoes_conversation_body = None
    screen._echoes_conversation_row = None
    screen._echoes_topic_buttons = {}
    screen._echoes_topic_target = None


def bind_attendees(widget, report):
    from scripts.cat.cats import Cat
    from wilder_worlds_core.name_cards import set_context

    people = [Cat.all_cats[i] for group in report["delegations"].values()
              for i in group if i in Cat.all_cats]
    set_context(widget, people, whole=False)


def show_topics(screen, report, game, page=0, incident=None):
    from html import escape
    from scripts.cat.cats import Cat
    from .clearing import moments
    from .native_ui import gv_button, gv_text, gv_window

    player, target = game.clan.your_cat, screen.the_cat
    scenes = moments(report, player, target)
    if incident in scenes:
        story = scenes[incident]
        message = story[1].format(cat=target.name)
        choices = [(f"moment|{incident}|a", story[2]), (f"moment|{incident}|b", story[4]),
                   ("page|0", "Leave them be and change the subject")]
    else:
        message = f"Talk to {target.name}"
        choices = [("look|" + key, story[0]) for key, story in scenes.items()]
        if family_waiting(screen, game):
            choices.insert(0, ("family", "Family secrets"))
        options = topics(report, player, target, owner=Cat, game=game)
        if not options and available(report, player, target, "talk"):
            options = {"": "Ask how they’re doing"}
        choices.extend(("talk:" + key if key else "talk", label) for key, label in options.items())
        pages = (len(choices) + 4) // 5
        if pages > 1:
            page %= pages
            choices = choices[5 * page:5 * page + 5]
            choices.append((f"page|{(page + 1) % pages}", f"More topics  ({page + 1}/{pages})"))
    if not choices:
        return False
    close(screen)
    height = 208 + 44 * len(choices)
    window = gv_window((148, (700 - height) // 2, 504, height), "At the Gathering", dismissible=True)
    screen._echoes_conversation = window
    screen._echoes_conversation_body = gv_text(window, (18, 44, 468, 90), escape(message), True)
    bind_attendees(screen._echoes_conversation_body, report)
    screen._echoes_topic_target = target
    screen._echoes_topic_buttons = {
        gv_button(window, (34, 138 + n * 44, 436, 36), label): action
        for n, (action, label) in enumerate(choices)
    }
    screen._echoes_conversation_ok = gv_button(window, (177, height - 65, 150, 34), "Back")
    return True


def show_conversation(screen, row):
    from html import escape
    from scripts.game_structure import game
    from .native_ui import gv_button, gv_text, gv_window

    close(screen)
    waiting = family_waiting(screen, game)
    height = 324 if waiting else 260
    window = gv_window((170, (680 - height) // 2, 460, height), "At the Gathering", dismissible=True)
    screen._echoes_conversation = window
    screen._echoes_conversation_row = row
    message = escape(row["text"] + row.get("aside", ""))
    if row.get("friend_visit"):
        from expansions.interwoven_fates.weekly_meetings import visit_menu

        message += f"<br><br>Back in camp, open {visit_menu(game)}. Choose dusk or night when you’re both free."
    screen._echoes_conversation_body = gv_text(
        window, (15, 45, 430, 135), message
    )
    if waiting:
        gv_text(window, (15, 182, 430, 64),
                "You have a moment alone. You can also return through Talk before the Gathering ends.", True)
        screen._echoes_topic_target = screen.the_cat
        screen._echoes_topic_buttons = {
            gv_button(window, (38, 252, 184, 30), "Family secrets"): "family"
        }
        screen._echoes_conversation_ok = gv_button(window, (238, 252, 184, 30), "Continue")
    else:
        screen._echoes_conversation_ok = gv_button(window, (155, 188, 150, 30), "Continue")


def capture_display(screen, game):
    visit = getattr(game, "_echoes_profile_context", None)
    if visit is None:
        return None
    state = dict(
        visit=visit,
        cat=screen.the_cat.ID,
        tab=screen.open_tab,
        subtab=screen.open_sub_tab,
    )
    window = getattr(screen, "_echoes_conversation", None)
    if window is not None and window.alive():
        scrollbar = screen._echoes_conversation_body.scroll_bar
        state["conversation"] = screen._echoes_conversation_row
        state["topics"] = screen._echoes_conversation_row is None
        state["scroll"] = scrollbar.start_percentage if scrollbar is not None else 0
    family = getattr(screen, "_echoes_family", None)
    if family is not None and family.admit_frame():
        state["family"] = family.capture_display()
    return state


def restore_display(screen, game, state):
    if state is None or state["visit"] is not getattr(
        game, "_echoes_profile_context", None
    ):
        return
    if state["cat"] != screen.the_cat.ID:
        return
    report = context(game)
    tab = state["tab"]
    if tab == "history":
        screen.open_sub_tab = state["subtab"]
        screen.toggle_history_tab(sub_tab_switch=True)
    elif tab in ("relations",) and screen.open_tab != tab:
        getattr(screen, f"toggle_{tab}_tab")()
    if "family" in state:
        open_family(screen, game, state["family"])
        return
    if state.get("topics"):
        show_topics(screen, report, game)
        return
    row = state.get("conversation")
    if row is not None and any(
        item is row for item in report.get("social", ())
    ):
        show_conversation(screen, row)
        bind_attendees(screen._echoes_conversation_body, report)
        scrollbar = screen._echoes_conversation_body.scroll_bar
        if scrollbar is not None:
            scrollbar.set_scroll_from_start_percentage(state["scroll"])


def _return_to_gathering(screen, game):
    from scripts.screens.enums import GameScreen

    close(screen)
    game._echoes_profile_context["returning"] = True
    screen.change_screen(GameScreen.EVENTS)


def _after_conversation(screen, game, row):
    from scripts.cat.cats import Cat
    from wilder_worlds_core.services import optional_callback

    contact = optional_callback(game, "native.social.family.contact")
    if contact:
        contact(game.clan.your_cat, screen.the_cat, game, Cat, "Gathering")
    show_conversation(screen, row)


def handle(screen, event, game):
    report = context(game)
    if report is None:
        return False
    import pygame
    import pygame_gui
    from scripts.game_structure.game.settings import game_setting_get

    escape = (
        event.type == pygame.KEYDOWN
        and event.key == pygame.K_ESCAPE
        and game_setting_get("keybinds")
    )
    family = getattr(screen, "_echoes_family", None)
    if family is not None:
        if escape:
            family.close()
        else:
            family.handle(event)
        if not family.window.alive():
            screen._echoes_family = None
            buttons(screen, game)
        return True
    window = getattr(screen, "_echoes_conversation", None)
    if window is not None and window.alive():
        if escape:
            close(screen)
        elif event.type == pygame_gui.UI_BUTTON_START_PRESS:
            from .native_ui import service

            element = event.ui_element
            action = getattr(screen, "_echoes_topic_buttons", {}).get(element)
            if element is screen._echoes_conversation_ok or element is window.back_button:
                close(screen)
            elif action:
                target = screen._echoes_topic_target
                if target is screen.the_cat and action == "family":
                    open_family(screen, game)
                    return True
                if target is screen.the_cat and action.startswith(("page|", "look|")):
                    kind, key = action.split("|")
                    return show_topics(screen, report, game, int(key) if kind == "page" else 0,
                                       key if kind == "look" else None)
                close(screen)
                if target is screen.the_cat:
                    row = service(game, "converse", report["id"], str(target.ID), action)
                    if row:
                        _after_conversation(screen, game, row)
                        bind_attendees(screen._echoes_conversation_body, report)
                    elif action.startswith("talk:herbs."):
                        show_topics(screen, report, game)
                    buttons(screen, game)
        return True
    if escape:
        _return_to_gathering(screen, game)
        return True
    if event.type not in (
        pygame_gui.UI_BUTTON_START_PRESS,
        pygame_gui.UI_BUTTON_PRESSED,
    ):
        return False
    element = event.ui_element
    if element is getattr(screen, "back_button", None):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            _return_to_gathering(screen, game)
        return True
    for action in ("talk", "flirt", "insult"):
        if element is screen.profile_elements.get(action):
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                from .native_ui import service

                if action == "talk" and show_topics(screen, report, game):
                    return True
                row = service(
                    game, "converse", report["id"], str(screen.the_cat.ID), action
                )
                if row:
                    _after_conversation(screen, game, row)
                buttons(screen, game)
            return True
    if element is screen.profile_elements.get("favourite_button"):
        return False

    return not any(element is getattr(screen, key, None) for key in READ_BUTTONS)
