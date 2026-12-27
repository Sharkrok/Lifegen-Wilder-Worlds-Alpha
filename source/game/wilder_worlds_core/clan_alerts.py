"""Separate routine warnings from stories once delivery to this viewer is known."""
from html import escape
import re

HEADINGS = {
    "isolation": "Extra isolation nests",
    "defaults.warn_low_medcats": "Medicine den understaffed",
    "defaults.warn_no_medcats": "No medicine cat",
    "defaults.warn_low_freshkill": "Low prey",
    "defaults.warn_no_leader": "No leader",
    "defaults.warn_no_deputy": "No deputy",
}
# Older Events pages saved only the rendered text, without its translation key.
OLD = {
    "doesn't have enough healthy medicine cats!": "defaults.warn_low_medcats",
    "has no medicine cat!": "defaults.warn_no_medcats",
    "doesn't have enough prey for next moon!": "defaults.warn_low_freshkill",
    "has no leader!": "defaults.warn_no_leader",
    "has no deputy!": "defaults.warn_no_deputy",
}


def identify(event):
    text = event.text
    if (not isinstance(text, str) or event.cats_involved
            or not set(event.types) <= {"health", "misc", "alert"}):
        return None
    key = (getattr(event, "_ww_event_unknown_fields", None) or {}).get("ww_clan_warning")
    if isinstance(key, str) and key in HEADINGS:
        return key
    if text in HEADINGS:
        return text
    first = text.partition("!")[0].replace("’", "'") + "!"
    for suffix, code in OLD.items():
        if first.endswith(" " + suffix):
            name = first[:-len(suffix)].strip()
            if name == "c_n" or name.endswith("Clan"):
                return code
    return None


def collect(screen, game, events, tick):
    viewer = game.clan.your_cat
    viewpoint = (id(game.clan), viewer.ID)
    if getattr(screen, "_ww_alert_viewpoint", None) != viewpoint:
        screen._ww_alert_viewpoint = viewpoint
        screen._ww_read_alerts = set()
    ordinary, entries = [], {}
    for event in events:
        key = identify(event)
        if not key:
            ordinary.append(event)
            continue
        origin = getattr(event, "_ww_event_origin", None) or {}
        when = origin.get("tick") if isinstance(origin, dict) else None
        if type(when) is not int:
            when = tick
        if key not in entries or when >= entries[key][0]:
            entries[key] = (when, event.text)
    from .medical_care import OVERFLOW_NOTICE, wards
    if "overflow" in wards(game).values():
        entries["isolation"] = (tick, OVERFLOW_NOTICE)
    screen._ww_clan_alerts = entries
    screen._ww_read_alerts.intersection_update(identities(screen))
    return ordinary


def identities(screen):
    return {(key, when, text) for key, (when, text) in getattr(screen, "_ww_clan_alerts", {}).items()}


def refresh(screen):
    import pygame
    import pygame_gui
    from scripts.game_structure import image_cache
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui

    button = getattr(screen, "_ww_alert_button", None)
    if button is None or not button.alive():
        parent = screen.event_screen_container
        button = screen._ww_alert_button = ui.button(
            parent, (637, 153, 127, 31), "Clan Alerts",
            tooltip="Check for shortages, isolation or gaps in Clan leadership.",
        )
        rect = ui_scale(pygame.Rect(625, 158, 4, 22))
        icon = image_cache.load_image("resources/images/alert_mark.png")
        screen._ww_alert_mark = pygame_gui.elements.UIImage(
            rect, pygame.transform.scale(icon, rect.size), manager=MANAGER, container=parent,
        )
    unread = identities(screen) - getattr(screen, "_ww_read_alerts", set())
    screen._ww_alert_mark.show() if unread else screen._ww_alert_mark.hide()


def show(screen):
    import pygame
    import pygame_gui
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow
    from . import feature_ui as ui, name_cards

    class Alerts(GameWindow):
        def process_event(self, event):
            if ((event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is self.dismiss)
                    or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE)):
                self.kill()
                return True
            return super().process_event(event)

        def kill(self):
            if self.alive():
                switch_set_value(Switch.window_open, False)
                screen._ww_alert_window = None
            super().kill()

    notices = []
    for key, (_, text) in getattr(screen, "_ww_clan_alerts", {}).items():
        line = re.sub("<[^>]+>", "", text)
        if text in HEADINGS or "c_n" in line:
            line = "Check the Clan’s supplies and ranks for details."
        notices.append(f"<b>{HEADINGS[key]}</b><br>{escape(line)}")
    window = screen._ww_alert_window = Alerts(ui_scale(pygame.Rect(136, 152, 528, 396)))
    ui.text(window, (24, 10, 470, 40), "<b>Clan Alerts</b>", heading=True)
    panel = ui.inset(window, (20, 59, 466, 253))
    body = "<br><br>".join(notices) or "There are no Clan alerts in this report."
    name_cards.set_context(ui.text(panel, (12, 10, 442, 232), body), False)
    window.dismiss = ui.button(window, (179, 334, 150, 34), "Close")
    switch_set_value(Switch.window_open, True)
    screen._ww_read_alerts = identities(screen)
    screen._ww_alert_mark.hide()
