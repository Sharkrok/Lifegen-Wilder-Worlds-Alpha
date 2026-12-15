from functools import wraps
import random

from .hearing_jurisdiction import current_group
from .recovery_moments import present, contagious, tick

ROUTE = "_ww_camp_talk_route"
RETURN = "_ww_camp_talk_return"


def reason(cat, owner, game):
    from scripts.screens.enums import GameScreen

    player = game.clan.your_cat
    group = current_group(player, game.clan)
    if (
        cat is player
        or group is None
        or current_group(cat, game.clan) != group
        or any(not present(person, owner, game) for person in (cat, player))
    ):
        return "You both need to be present in the same Clan’s camp."
    if any(person.not_working() or contagious(person) for person in (cat, player)):
        return "Use the medicine den’s permitted recovery visits while rest or isolation is needed."
    if cat.talked_to:
        return "You have already talked with " + str(cat.name) + " this week."
    profile = game.all_screens.get(GameScreen.PROFILE)
    if profile is None or any(
        not profile.validate_talk(first, second)
        for first, second in ((cat, player), (player, cat))
    ):
        return "An ordinary conversation is not available between these cats right now."
    return ""


def begin(screen, cat, owner, game):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from scripts.screens.enums import GameScreen
    from .leadership_journey import savepoint

    error = reason(cat, owner, game)
    if error:
        raise ValueError(error)
    if getattr(game, "_ww_weekly_turn_processing", False):
        raise ValueError("Wait for this week to finish.")
    profile = game.all_screens[GameScreen.PROFILE]
    previous = profile.the_cat
    switches = {
        key: switch_get_value(key)
        for key in (Switch.cat, Switch.talk_category, Switch.cur_screen)
    }
    route = dict(
        world=game.clan,
        player=game.clan.your_cat,
        group=current_group(game.clan.your_cat, game.clan),
        tick=tick(game),
        partner=cat.ID,
        den=screen.name,
        origin=game.last_screen_forupdate,
        profile_origin=game.last_screen_forProfile,
        list_origin=game.last_list_forProfile,
        switches=switches,
        page=getattr(screen, "_ww_den_page", "work"),
        people=getattr(screen, "_ww_den_people_page", 0),
    )
    try:
        with savepoint(owner, game, random):
            profile.the_cat = cat
            cat.talked_to = True
            profile.affect_relationship("talk")
            switch_set_value(Switch.cat, cat.ID)
            switch_set_value(Switch.talk_category, "talk")
            setattr(game, ROUTE, route)
            screen.change_screen(GameScreen.TALK)
    except BaseException:
        for key, value in switches.items():
            switch_set_value(key, value)
        raise
    finally:
        profile.the_cat = previous


def current(route, game):
    return (
        isinstance(route, dict)
        and route.get("world") is game.clan
        and route.get("player") is game.clan.your_cat
        and route.get("tick") == tick(game)
        and route.get("group") == current_group(game.clan.your_cat, game.clan)
    )


def take_return(screen, game):
    value = game.__dict__.pop(RETURN, None)
    if not current(value, game) or value["den"] != screen.name:
        return None
    # The main loop has now closed Talk and entered the den. Restoring this
    # earlier would tell it to close the old Camp screen a second time.
    game.last_screen_forupdate = value["origin"]
    game.last_screen_forProfile = value["profile_origin"]
    game.last_list_forProfile = value["list_origin"]
    return value["page"], value["people"]


def install_talk(cls):
    if cls.__dict__.get("_ww_camp_talk_return_installed", False):
        return
    import pygame, pygame_gui
    from scripts.game_structure import game
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    handle = cls.handle_event

    @wraps(handle)
    def event(screen, event):
        route = getattr(game, ROUTE, None)
        leaving = (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element is screen.back_button
            or event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        )
        if (
            leaving
            and current(route, game)
            and getattr(screen.the_cat, "ID", None) == route["partner"]
            and not switch_get_value(Switch.window_open)
        ):
            game.__dict__.pop(ROUTE, None)
            setattr(game, RETURN, route)
            screen.change_screen(route["den"])
            for key, value in route["switches"].items():
                if key != Switch.cur_screen:
                    switch_set_value(key, value)
            return
        return handle(screen, event)

    cls.handle_event = event
    cls._ww_camp_talk_return_installed = True
