from functools import wraps
from html import escape

from . import feature_ui as ui
from . import clan_focus
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member, official
from .patrol_authority import command
from .services import optional_callback, rank
from .den_navigation import back_screen


def present(cat, owner, game, *, check=None):
    group = current_group(game.clan.your_cat, game.clan)
    if (
        cat is None
        or owner.all_cats.get(cat.ID) is not cat
        or not member(cat, group)
        or not getattr(cat, "in_camp", False)
        or cat.status.is_lost(group)
        or cat.status.is_exiled(group)
    ):
        return False
    provider = optional_callback(game, "native.camp.physical-presence")
    if check is not None:
        return check(cat)
    if provider is not None:
        return provider()(cat)
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def company(owner, game):
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    role = rank(player)
    people = []
    provider = optional_callback(game, "native.camp.physical-presence")
    check = provider() if provider is not None else None
    for cat in owner.all_cats.values():
        if cat is player or not present(cat, owner, game, check=check):
            continue
        label = "Clanmate"
        priority = 5
        if getattr(player, "mentor", None) == cat.ID:
            label = "Your mentor"
            priority = 0
        elif getattr(cat, "mentor", None) == player.ID and "apprentice" in rank(cat):
            label = "Your apprentice"
            priority = 1
        elif role in ("leader", "deputy") and cat is official(
            owner, game.clan, group, "deputy" if role == "leader" else "leader"
        ):
            label = "Your deputy" if role == "leader" else "Your leader"
            priority = 2
        else:
            edge = player.relationships.get(cat.ID)
            if edge is not None and max(edge.like, edge.trust) >= 50:
                label = "Familiar company"
                priority = 3
        people.append(dict(cat=cat, label=label, priority=priority))
    return sorted(
        people, key=lambda row: (row["priority"], str(row["cat"].name), row["cat"].ID)
    )


def read(owner, game):
    from .territory_hub import context, den_text

    value = context(owner, game)
    player = value["player"]
    group = value["group"]
    role = rank(player)
    body = den_text(value, "warriors")
    provider = optional_callback(game, "native.territory.work")
    work = provider() if group is not None and provider is not None else None
    actions = []
    if work is not None:
        body += "\n\n" + work["text"]
        for index, action in enumerate(work["actions"]):
            label = action["label"]
            if index == 0 and role == "apprentice":
                label = "My mentor’s assignments"
            elif index == 0 and role == "warrior":
                label = (
                    "Duties & training"
                    if any(
                        getattr(c, "mentor", None) == player.ID
                        for c in value["residents"]
                    )
                    else "Duties & outings"
                )
            actions.append(dict(label=label, open=action["open"]))
    if group is not None and player.status.rank.is_any_medicine_rank():
        actions.append(dict(label="Go to medicine den", screen="MED_DEN"))
    elif group is not None and command(owner, game) in ("leader", "deputy"):
        actions.append(dict(label="Go to leader’s den", screen="LEADER_DEN"))
    return dict(
        group=group,
        role=role,
        name=value["name"],
        body=body,
        actions=actions[:3],
        people=company(owner, game),
        focus=clan_focus.read(game, group)["code"] if group is not None else None,
    )


def install(cls):
    if cls.__dict__.get("_ww_den_work_installed", False):
        return
    from .clan_focus_ui import environment, frame
    from .den_navigation import remember_profile_visit, restore_profile_visit
    import pygame, pygame_gui, i18n
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.screens.enums import GameScreen
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale

    owner, game = environment()
    enter, leave, handle, on_use = (
        cls.screen_switches,
        cls.exit_screen,
        cls.handle_event,
        cls.on_use,
    )
    capture, rebuild = cls.display_change_save, cls.display_change_rebuild

    def focus_widgets(screen):
        items = [
            screen.focus_frame,
            screen.base_image,
            screen.focus_text,
            screen.save_button,
            screen.help_button,
        ]
        for name in ("focus", "focus_buttons", "focus_information"):
            items.extend(getattr(screen, name, {}).values())
        return list(
            dict.fromkeys(item for item in items if item is not None and item.alive())
        )

    def clean(screen):
        for widget in getattr(screen, "_ww_den_widgets", []):
            widget.kill()
        screen._ww_den_widgets = []
        screen._ww_den_actions = {}
        screen._ww_den_details = None

    def draw(screen, page):
        previous = ui.focused(getattr(screen, "_ww_den_actions", {}))
        clean(screen)
        screen._ww_den_page = page
        for widget in focus_widgets(screen):
            (widget.show if page == "focus" else widget.hide)()
        screen._ww_den_actions = {screen.back_button: ("back",)}
        for index, (key, label) in enumerate(
            (("work", "Clan work"), ("focus", "Clan focus"))
        ):
            control = ui.button(
                None, (190 + index * 190, 25, 180, 30), label, selected=key == page
            )
            screen._ww_den_widgets.append(control)
            screen._ww_den_actions[control] = ("tab", key)
        if page == "focus":
            ui.focus(screen._ww_den_actions, previous, fallback=("tab", "focus"))
            return
        model = read(owner, game)
        screen._ww_den_model = model
        heading = ui.text(
            None,
            (140, 70, 520, 40),
            "<b>Warriors’ den</b>",
            heading=True,
            centered=True,
        )
        caption = ui.text(
            None,
            (130, 111, 540, 30),
            escape(model["name"])
            + " • "
            + escape(str(game.clan.your_cat.name))
            + " • "
            + escape(model["role"]),
            centered=True,
            small=True,
        )
        left = ui.panel(None, (30, 150, 355, 480))
        right = ui.panel(None, (400, 150, 370, 480))
        screen._ww_den_widgets.extend((heading, caption, left, right))
        ui.text(left, (14, 8, 325, 36), "<b>Your Clan’s work</b>")
        focus = (
            "Shared priority: " + i18n.t("settings." + model["focus"])
            if model["focus"]
            else "Your current residence has no Clan priority."
        )
        body = focus + "\n\n" + model["body"]
        screen._ww_den_details = ui.text(
            left, (14, 47, 325, 279), escape(body).replace("\n", "<br>")
        )
        from .name_cards import set_context, bind_sprite

        set_context(
            screen._ww_den_details, [row["cat"] for row in model["people"]], whole=False
        )
        for index, action in enumerate(model["actions"]):
            control = ui.button(left, (14, 340 + index * 42, 325, 34), action["label"])
            screen._ww_den_actions[control] = ("work", index)
        ui.text(right, (14, 8, 340, 36), "<b>Cats available in camp</b>")
        pages = max(1, (len(model["people"]) + 2) // 3)
        screen._ww_den_people_page = min(
            getattr(screen, "_ww_den_people_page", 0), pages - 1
        )
        rows = model["people"][
            screen._ww_den_people_page * 3 : screen._ww_den_people_page * 3 + 3
        ]
        for index, row in enumerate(rows):
            cat = row["cat"]
            y = 48 + index * 124
            rect = ui_scale(pygame.Rect(14, y + 6, 92, 92))
            portrait = pygame_gui.elements.UIImage(
                rect,
                pygame.transform.scale(cat.sprite, rect.size),
                manager=MANAGER,
                container=right,
            )
            bind_sprite(portrait, cat)
            label = ui.text(
                right,
                (110, y + 5, 240, 28),
                "<b>" + escape(ui.fitted(str(cat.name), 225)) + "</b>",
                small=True,
            )
            set_context(label, [cat], whole=True)
            ui.text(
                right,
                (110, y + 34, 240, 28),
                escape(row["label"]) + " • " + escape(rank(cat)),
                small=True,
            )
            control = ui.button(right, (114, y + 68, 108, 30), "View cat")
            screen._ww_den_actions[control] = ("cat", cat.ID)
            from .camp_conversation import reason as talk_reason

            reason = talk_reason(cat, owner, game)
            control = ui.button(
                right,
                (230, y + 68, 108, 30),
                "Talked" if cat.talked_to else "Talk",
                enabled=not reason,
                tooltip=reason
                or "Talk here about known news, training or current plans.",
            )
            screen._ww_den_actions[control] = ("talk", cat.ID)
        if not rows:
            ui.text(
                right,
                (18, 65, 330, 110),
                "There is no other Clanmate available in camp right now.",
            )
        if pages > 1:
            for delta, label, x in ((-1, "Previous", 14), (1, "Next", 254)):
                control = ui.button(
                    right,
                    (x, 435, 100, 28),
                    label,
                    enabled=0 <= screen._ww_den_people_page + delta < pages,
                )
                screen._ww_den_actions[control] = ("people", delta)
            ui.text(
                right,
                (128, 435, 110, 28),
                str(screen._ww_den_people_page + 1) + " / " + str(pages),
                small=True,
                centered=True,
            )
        if getattr(screen, "_ww_den_notice", ""):
            screen._ww_den_details.set_text(escape(screen._ww_den_notice))
        ui.focus(screen._ww_den_actions, previous, fallback=("tab", "work"))

    @wraps(enter)
    def entered(screen, *args, **kwargs):
        restore_profile_visit(screen, game)
        result = enter(screen, *args, **kwargs)
        for control in screen._ww_focus_work:
            control.kill()
        screen._ww_focus_work = {}
        screen._ww_den_identity = frame(owner, game)
        from .camp_conversation import take_return

        returned = take_return(screen, game)
        screen._ww_den_people_page = returned[1] if returned else 0
        screen._ww_den_notice = ""
        draw(screen, returned[0] if returned else "work")
        return result

    @wraps(leave)
    def left(screen, *args, **kwargs):
        clean(screen)
        return leave(screen, *args, **kwargs)

    @wraps(handle)
    def handled(screen, event):
        if frame(owner, game) != screen._ww_den_identity:
            screen.exit_screen()
            screen.screen_switches()
            return
        if screen.focus_picker is not None and screen.focus_picker.alive():
            return handle(screen, event)
        actions = dict(screen._ww_den_actions)
        if screen._ww_den_page == "focus":
            for control in (*screen.focus_buttons.values(), screen.save_button):
                actions[control] = ("native", control)
        elif ui.page_details(event, screen._ww_den_details):
            return
        action = ui.keyboard(event, actions)
        if action is None and event.type == pygame_gui.UI_BUTTON_START_PRESS:
            control = getattr(event, "ui_element", None)
            if control in actions and control.is_enabled:
                action = actions[control]
        if action is None:
            return handle(screen, event)
        try:
            if action[0] == "tab":
                draw(screen, action[1])
            elif action[0] == "people":
                screen._ww_den_people_page += action[1]
                draw(screen, "work")
            elif action[0] == "back":
                screen.change_screen(back_screen(screen, game))
            elif action[0] == "native":
                return handle(
                    screen,
                    pygame.event.Event(
                        pygame_gui.UI_BUTTON_START_PRESS, ui_element=action[1]
                    ),
                )
            elif action[0] == "work":
                selected = screen._ww_den_model["actions"][action[1]]
                if "screen" in selected:
                    screen.change_screen(getattr(GameScreen, selected["screen"]))
                else:
                    selected["open"](screen)
            elif action[0] == "cat":
                cat = owner.all_cats.get(action[1])
                if not present(cat, owner, game):
                    raise ValueError("That cat is no longer available in camp.")
                remember_profile_visit(screen, game)
                switch_set_value(Switch.cat, cat.ID)
                screen.change_screen(GameScreen.PROFILE)
            elif action[0] == "talk":
                from .camp_conversation import begin

                begin(screen, owner.all_cats.get(action[1]), owner, game)
        except ValueError as error:
            screen._ww_den_notice = str(error)
            draw(screen, "work")

    @wraps(on_use)
    def used(screen):
        return on_use(screen)

    def saved(screen):
        state = capture(screen)
        state["ww_den_work"] = (screen._ww_den_page, screen._ww_den_people_page)
        return state

    def rebuilt(screen, state):
        result = rebuild(screen, state)
        page, people = state.get("ww_den_work", ("work", 0))
        screen._ww_den_people_page = people
        draw(screen, page)
        return result

    cls.screen_switches, cls.exit_screen, cls.handle_event, cls.on_use = (
        entered,
        left,
        handled,
        used,
    )
    cls.display_change_save, cls.display_change_rebuild = saved, rebuilt
    cls._ww_den_work_installed = True
