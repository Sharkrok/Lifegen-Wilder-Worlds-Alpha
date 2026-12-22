from html import escape
import pygame
import pygame_gui
from scripts.cat.cats import Cat
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.game.switches import (
    Switch,
    switch_get_value,
    switch_set_value,
)
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from . import twoleg_food


class FoodWitnessWindow(GameWindow):
    def __init__(self, screen, game, row, actor, *, backend=twoleg_food, question=None):
        self.screen, self.game, self.clan = screen, game, game.clan
        self.backend = backend
        self.witness, self.identifier = game.clan.your_cat, row["id"]
        self.outcome = None
        super().__init__(ui_scale(pygame.Rect(180, 170, 440, 265)))
        self.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.message = UITextBoxTweaked(
            (
                f"You spot {escape(str(actor.name))} accepting food from a Twoleg.<br><br>"
                "Will you keep the encounter quiet or report it to the Clan?"
            )
            if question is None
            else escape(question(row, actor)).replace("\n", "<br>"),
            ui_scale(pygame.Rect(20, 20, 400, 155)),
            container=self,
            object_id="#text_box_30_horizleft",
        )
        labels = (
            backend.button_labels(row)
            if hasattr(backend, "button_labels")
            else ("Keep quiet", "Report to Clan")
        )
        if len(labels) == 3:
            self.buttons = [self.button((17 + i * 137, 195, 132, 30), label)
                            for i, label in enumerate(labels)]
        else:
            self.buttons = [self.button((25, 195, 180, 30), labels[0]),
                            self.button((235, 195, 180, 30), labels[1])]
        self.keep, self.report = self.buttons[:2]
        availability = getattr(backend, "choice_availability", None)
        if availability is not None:
            for button, reason in zip(
                self.buttons, availability(row, actor, Cat, game)
            ):
                if reason:
                    button.disable()

    def button(self, rect, label):
        return UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            label,
            get_button_dict(ButtonStyles.SQUOVAL, rect[2:]),
            object_id="@buttonstyles_squoval",
            container=self,
        )

    def kill(self):
        if self.alive():
            switch_set_value(Switch.window_open, False)
        super().kill()

    def process_event(self, event):
        if not self.alive():
            return False
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.kill()
            return True
        element = getattr(event, "ui_element", None)
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and element in self.buttons
            and element.is_enabled
        ):
            worker = getattr(self.screen, "events_thread", None)
            if worker is not None and worker.is_alive():
                return True
            selected = (dict(choice=self.buttons.index(element)) if len(self.buttons) == 3
                        else dict(report=element is self.report))
            self.outcome = self.backend.answer(
                self.game,
                Cat,
                clan=self.clan,
                witness=self.witness,
                identifier=self.identifier,
                **selected,
            )
            self.kill()
            if hasattr(self.screen, "update_display_events_lists"):
                self.screen.update_display_events_lists()
                self.screen.handle_tab_switch(self.screen.current_display)
                self.screen.save_button.reset_save()
            elif self.outcome and hasattr(self.backend, "refresh"):
                self.backend.refresh(self.screen, self.game, force=True)
            return True
        return super().process_event(event)


def refresh(
    screen, game, *, force=False, backend=twoleg_food, attribute="food", question=None
):
    from integration.quarter_moon.milestone_choices import active_choice

    worker = getattr(screen, "events_thread", None)
    if worker is not None and worker.is_alive():
        return False
    if active_choice(screen) is not None or switch_get_value(Switch.window_open):
        return False
    window_key, deferred_key = f"_ww_{attribute}_window", f"_ww_{attribute}_deferred"
    previous = getattr(screen, window_key, None)
    if previous is not None and not previous.alive():
        setattr(screen, deferred_key, previous.outcome is None)
        setattr(screen, window_key, None)
    if getattr(screen, deferred_key, False) and not force:
        return False
    current = backend.pending(game, Cat)
    if current is None:
        return False
    setattr(screen, deferred_key, False)
    screen._ww_event_choice = FoodWitnessWindow(
        screen, game, *current, backend=backend, question=question
    )
    setattr(screen, window_key, screen._ww_event_choice)
    return True
