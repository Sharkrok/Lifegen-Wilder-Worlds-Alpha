from functools import wraps
from html import escape

from . import feature_ui as ui
from .clan_relations import groups
from .hearing_jurisdiction import current_group, member, official
from .services import optional_callback, rank


DENS = (
    ("leader", "Leader's den", "LEADER_DEN"),
    ("warriors", "Warriors' den", "WARRIOR_DEN"),
    ("medicine", "Medicine den", "MED_DEN"),
    ("clearing", "Clearing", "MEDIATION"),
)


def context(owner, game):

    player = game.clan.your_cat
    group = current_group(player, game.clan)
    if group is None or owner.all_cats.get(str(player.ID)) is not player:
        return dict(
            group=None,
            name="Your residence",
            player=player,
            residents=(),
            leader=None,
            deputy=None,
        )
    residence = groups(game.clan)[group]
    return dict(
        group=group,
        name=str(getattr(residence, "displayname", residence.name)),
        player=player,
        weekly=optional_callback(game, "native.territory.work") is not None,
        residents=tuple(cat for cat in owner.all_cats.values() if member(cat, group)),
        leader=official(owner, game.clan, group, "leader"),
        deputy=official(owner, game.clan, group, "deputy"),
    )


def den_text(value, den):
    player = value["player"]
    role = rank(player)
    if value["group"] is None:
        return "There are no Clan dens in your current residence. Use mapped locations to explore the places available to you."
    if den == "leader":
        leader, deputy = value["leader"], value["deputy"]
        names = [
            ("Leader: " + str(leader.name))
            if leader
            else "The Clan has no living leader."
        ]
        names.append(
            ("Deputy: " + str(deputy.name))
            if deputy
            else "The deputy position is vacant."
        )
        if player is leader:
            names.append(
                "Review Clan affairs, diplomacy and hearings here. Your deputy handles ordinary patrol coverage; review their plans before departure when you need to change them."
            )
        elif player is deputy:
            names.append(
                "Coordinate patrol coverage and bring matters requiring the leader’s decision to this den. The leader can revise your patrol plans."
            )
        elif value["weekly"]:
            names.append(
                "Visit for Clan affairs and hearings. Your own assignments and opportunities are listed under This week."
            )
        else:
            names.append("Visit for Clan affairs, diplomacy and hearings.")
        return "\n\n".join(names)
    if den == "warriors":
        if role in ("newborn", "kitten"):
            return "The warriors discuss the work of the Clan here. Your own nursery activities are available from Camp; a kit cannot assign patrols or train as a warrior."
        if role in ("leader", "deputy"):
            return "Review the day’s work and patrol coverage. The Clan focus screen shows the current shared priority and its effects. Patrol planning assigns real crews and time slots."
        if role == "apprentice":
            mentor = next(
                (cat for cat in value["residents"] if cat.ID == player.mentor), None
            )
            return (
                (str(mentor.name) + " is your mentor. ")
                if mentor
                else "You currently have no available mentor. "
            ) + (
                "Check This week for the duties your mentor has actually assigned. Joining a lesson keeps its assigned group, place and time."
                if value["weekly"]
                else "Your mentor supervises your apprenticeship and training."
            )
        if not value["weekly"]:
            return "The warriors discuss Clan work here. Visit to review the Clan’s shared focus and its effects."
        return "Check This week for assigned duties and available company. Complete required duties before arranging an outing in a free time slot; the cats you invite can refuse."
    if den == "medicine":
        healers = [
            str(cat.name)
            for cat in value["residents"]
            if cat.status.rank.is_any_medicine_rank()
        ]
        staffing = (
            ("Medicine cats: " + ", ".join(healers) + ".")
            if healers
            else "There is no living medicine cat in this Clan."
        )
        if player.status.rank.is_any_medicine_rank():
            work = "Open the den to review your Clan’s patients and herb stores. Care & knowledge offers treatment, study and instruction according to your training and the supplies actually available."
        elif player.illnesses or player.injuries:
            work = "Open the den and use Care & knowledge for your recovery moments and permitted care. Treatment and visits depend on your condition, including whether visitors could catch it."
        else:
            work = "Visit the den to see its public activity. Care & knowledge offers the care or learning you are qualified to attempt; visiting does not make you a medicine cat."
        return staffing + "\n\n" + work
    return "The clearing is a place for mediation and Clan relationships. Mediation requires the appropriate role and training; ordinary visits do not grant a mediator’s authority."


def occupants(value, den):

    people = value["residents"]
    player = value["player"]
    if den == "leader":
        return tuple(
            cat for cat in (value["leader"], value["deputy"]) if cat is not None
        )
    if den == "medicine":
        return tuple(cat for cat in people if cat.status.rank.is_any_medicine_rank())[
            :3
        ]
    if den == "clearing":
        return tuple(
            cat for cat in people if rank(cat) in ("mediator", "mediator apprentice")
        )[:3]
    if rank(player) == "apprentice":
        return (player,) + tuple(cat for cat in people if cat.ID == player.mentor)
    return tuple(
        sorted(
            (cat for cat in people if rank(cat) in ("warrior", "apprentice")),
            key=lambda cat: (cat is not player, str(cat.name)),
        )
    )[:3]


def open_window(screen, game, *, selected=None):
    from scripts.cat.cats import Cat

    old = getattr(screen, "_ww_territory_hub", None)
    if old is not None and old.alive():
        old.kill()
    screen._ww_territory_hub = TerritoryHub(screen, Cat, game, selected=selected)
    return screen._ww_territory_hub


def frame(game):
    from integration.quarter_moon.clock import Calendar

    player = game.clan.your_cat
    return (
        game.clan,
        player,
        game._wilder_worlds_runtime,
        current_group(player, game.clan),
        rank(player),
        player.dead,
        Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick,
    )


def install(cls):
    if cls.__dict__.get("_ww_territory_hub_installed", False):
        return
    from scripts.game_structure import game

    menu, change = cls.menu_button_pressed, cls.change_screen

    @wraps(menu)
    def pressed(screen, event):
        dropdown = screen.menu_buttons.get("dens")
        training = dropdown.child_button_dicts.get("Training hollow") if dropdown is not None else None
        if training is not None and getattr(event, "ui_element", None) is training:
            from scripts.screens.enums import GameScreen
            if screen.name == GameScreen.CAMP:
                screen._ww_open_training_hollow()
            else:
                game._ww_training_hollow_request = (game.clan, game.clan.your_cat)
                screen.change_screen(GameScreen.CAMP)
            return
        if dropdown is not None and event.ui_element is dropdown.child_button_dicts.get(
            "Camp & territory"
        ):
            open_window(screen, game)
            return
        return menu(screen, event)

    @wraps(change)
    def changing(screen, destination):
        view = getattr(screen, "_ww_territory_hub", None)
        if view is not None and view.alive():
            view.kill()
        return change(screen, destination)

    cls.menu_button_pressed, cls.change_screen = pressed, changing
    cls._ww_territory_hub_installed = True


def _window_class():
    import pygame, pygame_gui
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.screens.enums import GameScreen

    class Window(GameWindow):
        def __init__(self, screen, owner, game, *, selected=None):
            self.screen, self.owner, self.game = screen, owner, game
            self.identity = frame(game)
            self.group = current_group(game.clan.your_cat, game.clan)
            self.selected = selected or (
                "medicine"
                if game.clan.your_cat.status.rank.is_any_medicine_rank()
                else "leader"
                if rank(game.clan.your_cat) == "leader"
                else "warriors"
            )
            self.widgets = []
            self.actions = {}
            self.notice = ""
            super().__init__(ui_scale(pygame.Rect(40, 25, 720, 650)))
            switch_set_value(Switch.window_open, True)
            self.draw()

        def current(self):
            return self.identity == frame(self.game)

        def kill(self):
            was_alive = self.alive()
            super().kill()
            if was_alive:
                switch_set_value(Switch.window_open, False)

        def update(self, delta):
            if self.alive() and not self.current():
                self.kill()
                return
            return super().update(delta)

        def text(self, container, rect, value, **kwargs):
            widget = ui.text(container, rect, value, **kwargs)
            self.widgets.append(widget)
            return widget

        def button(self, container, rect, label, action, **kwargs):
            widget = ui.button(container, rect, label, **kwargs)
            self.widgets.append(widget)
            self.actions[widget] = action
            return widget

        def draw(self):
            previous = ui.focused(self.actions)
            for widget in self.widgets:
                widget.kill()
            self.widgets = []
            self.actions = {}
            value = context(self.owner, self.game)
            self.text(
                self,
                (20, 5, 660, 40),
                "<b>Territory & camp</b>",
                heading=True,
                centered=True,
            )
            self.text(
                self,
                (22, 48, 650, 28),
                escape(value["name"])
                + " • "
                + escape(str(value["player"].name))
                + " • "
                + escape(rank(value["player"])),
                centered=True,
                small=True,
            )
            left = ui.panel(self, (20, 90, 216, 430))
            right = ui.panel(self, (248, 90, 432, 430))
            self.widgets.extend((left, right))
            self.text(left, (12, 10, 192, 32), "<b>Camp & dens</b>")
            for n, (key, label, route) in enumerate(DENS):
                self.button(
                    left,
                    (12, 53 + n * 54, 192, 36),
                    label,
                    ("den", key),
                    selected=self.selected == key,
                )
            self.button(
                left,
                (12, 292, 192, 36),
                "This week",
                ("den", "work"),
                selected=self.selected == "work",
                enabled=optional_callback(self.game, "native.territory.work")
                is not None,
            )
            self.button(left, (12, 350, 192, 36), "Camp", ("screen", "CAMP"))
            self.callbacks = {}
            if self.selected == "work":
                provider = optional_callback(self.game, "native.territory.work")
                work = (
                    provider()
                    if provider is not None
                    else dict(
                        text="There is no weekly activity board in this game.",
                        actions=(),
                    )
                )
                heading = "Your work this week"
                body = work["text"]
                for n, item in enumerate(work["actions"]):
                    self.callbacks[str(n)] = item["open"]
                    self.button(
                        right,
                        (14, 298 + n * 42, 400, 34),
                        item["label"],
                        ("work", str(n)),
                    )
                shown = tuple(work.get("people", ()))[:3]
                height = 132
            else:
                key, label, route = next(row for row in DENS if row[0] == self.selected)
                heading = label
                body = den_text(value, self.selected)
                height = 172
                shown = occupants(value, self.selected)
                self.button(
                    right,
                    (14, 350, 400, 36),
                    "Visit " + label.lower(),
                    ("screen", route),
                    enabled=value["group"] is not None,
                )
            self.text(right, (14, 10, 400, 38), "<b>" + escape(heading) + "</b>")
            from .name_cards import set_context, bind_sprite

            self.portraits = []
            spacing = 120
            left = (432 - len(shown) * spacing) // 2
            for index, cat in enumerate(shown):
                x = left + index * spacing
                rect = ui_scale(pygame.Rect(x + 20, 50, 80, 80))
                portrait = pygame_gui.elements.UIImage(
                    rect,
                    pygame.transform.scale(cat.sprite, rect.size),
                    manager=self.ui_manager,
                    container=right,
                )
                bind_sprite(portrait, cat)
                self.widgets.append(portrait)
                self.portraits.append((portrait, cat))
                self.text(
                    right,
                    (x, 131, spacing, 26),
                    escape(ui.fitted(str(cat.name), spacing - 8)),
                    small=True,
                    centered=True,
                )
            top = 163 if shown else 53
            self.details = self.text(
                right,
                (14, top, 400, height if shown else height + 110),
                escape(body).replace("\n", "<br>"),
            )
            set_context(self.details, value["residents"], whole=False)
            mapped = optional_callback(self.game, "native.territory.open_map")
            self.button(
                self,
                (20, 538, 325, 36),
                "Mapped locations & routes",
                ("map",),
                enabled=mapped is not None,
                tooltip="Habitats, seasonal resources, current dangers, notes and surveys."
                if mapped
                else "Location exploration is not enabled in this game.",
            )
            self.button(self, (355, 538, 325, 36), "Close", ("close",))
            self.text(
                self,
                (22, 585, 650, 30),
                "Choose a den for its work, or open a location for its resources and reports.",
                small=True,
                centered=True,
            )
            if self.notice:
                self.details.set_text(escape(self.notice))
            ui.focus(self.actions, previous, fallback=("close",))

        def process_event(self, event):
            if not self.current():
                self.kill()
                return True
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                self.kill()
                return True
            if ui.page_details(event, self.details):
                return True
            action = ui.keyboard(event, self.actions)
            if action is None and event.type == pygame_gui.UI_BUTTON_START_PRESS:
                control = getattr(event, "ui_element", None)
                if control in self.actions and control.is_enabled:
                    action = self.actions[control]
            if action is None:
                return super().process_event(event)
            try:
                if action[0] == "den":
                    self.selected = action[1]
                    self.notice = ""
                    self.draw()
                elif action[0] == "close":
                    self.kill()
                elif action[0] == "screen":
                    if (
                        action[1] != "CAMP"
                        and context(self.owner, self.game)["group"] is None
                    ):
                        raise ValueError("Your current residence has no Clan den.")
                    self.kill()
                    self.screen.change_screen(getattr(GameScreen, action[1]))
                elif action[0] == "map":
                    callback = optional_callback(self.game, "native.territory.open_map")
                    if callback is None:
                        raise ValueError(
                            "Mapped locations are unavailable in this game."
                        )
                    self.kill()
                    callback(self.screen)
                elif action[0] == "work":
                    callback = self.callbacks[action[1]]
                    self.kill()
                    callback(self.screen)
            except ValueError as error:
                view = (
                    self
                    if self.alive()
                    else open_window(self.screen, self.game, selected=self.selected)
                )
                view.notice = str(error)
                view.draw()
            return True

    return Window


def TerritoryHub(*args, **kwargs):
    return _window_class()(*args, **kwargs)
