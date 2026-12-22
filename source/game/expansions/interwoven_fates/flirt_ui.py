from functools import wraps

from . import flirt_drama as rules
from . import flirt_runtime as runtime
from .ui import QPRWindow


FEELINGS = {
    "breach": (
        "We had an agreement. That hurt my trust in you.",
        "I need you to take our agreement seriously.",
    ),
    "hurt": (
        "I had started hoping there was something between us. Where do we stand?",
        "I know we made no promises, but I need some clarity.",
    ),
    "clarify": (
        "I do not want to make assumptions. What are you looking for?",
        "A flirt is not a promise. Let us be clear about that.",
    ),
    "comfortable": (
        "Our agreement allows this. We can still check in with each other.",
        "I am comfortable with our arrangement. Honesty still matters.",
    ),
}


class RelationshipMatters(QPRWindow):
    def __init__(self, target, *, resume=None):
        from scripts.game_structure import game

        self.incident_id = resume.get("incident") if resume is not None else None
        self.error = ""
        if resume is None:
            try:
                current = runtime.reveal_to_player(game, target)
                self.incident_id = current["id"] if current is not None else None
            except ValueError as error:
                self.error = str(error)
        self.open_window(
            target, (100, 65, 600, 570), "Relationship matters", resume=resume
        )

    def context_is_current(self):
        from scripts.game_structure import game

        return (
            super().context_is_current()
            and getattr(game, "_echoes_profile_context", None) is None
            and runtime.present(game, self.actor, self.target)
        )

    def focus_context(self):
        return self.incident_id

    def capture_display(self):
        return {**super().capture_display(), "incident": self.incident_id}

    def draw(self):
        if not self.admit_frame():
            return
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions, self.keyboard_focus = [], {}, None
        lines, actions = [str(self.target.name), ""], []
        try:
            value = runtime.state(self.actor)
            incident = value["incidents"].get(self.incident_id)
            if (
                incident
                and incident["status"] == "pending"
                and incident["player_known"]
            ):
                for event_id in incident["events"]:
                    event = value["flirts"][event_id]
                    if event["target"] == self.target.ID:
                        continue
                    other = Cat.all_cats.get(event["target"])
                    name = str(other.name) if other is not None else "another cat"
                    evidence = event["known"][self.target.ID]
                    if evidence["kind"] == "witness":
                        lines.append(f"I saw you flirting with {name}.")
                    else:
                        source = Cat.all_cats.get(evidence.get("source"))
                        speaker = (
                            str(source.name)
                            if source is not None
                            else "Someone who was there"
                        )
                        if source is other and source is not None:
                            if event["accepted"] is False:
                                lines.append(
                                    f"{speaker} told me they turned down your advance."
                                )
                            else:
                                lines.append(
                                    f"{speaker} told me you flirted with them."
                                )
                        else:
                            lines.append(
                                f"{speaker} told me about your advance toward {name}."
                            )
                lines.extend(
                    ("", FEELINGS[incident["feeling"]][rules.roll(incident["id"]) % 2])
                )
                if incident["snapshot"].get("prior_incidents"):
                    lines.append("We have talked about this before.")
                if incident["snapshot"].get("committed_elsewhere"):
                    lines.append("I have my own commitments to consider, too.")
                actions = [
                    ("Apologize", "apologize"),
                    ("Say you meant it casually", "explain"),
                    ("Discuss boundaries", "boundaries"),
                    ("Step back from flirting", "step_back"),
                ]
            else:
                pair = rules.pair(self.actor.ID, self.target.ID)
                agreement = value["agreements"].get(pair)
                if agreement:
                    lines.append(
                        "You both agreed to " + agreement["kind"] + " flirting."
                    )
                else:
                    lines.append("You have yet to agree on boundaries for flirting.")
                if pair in value["paused"]:
                    lines.append("You have stepped back from flirting with each other.")
                if runtime.pending(value, self.target):
                    actions.append(("Hear their concern", "next"))
                if self.actor.is_potential_mate(self.target, for_love_interest=True):
                    actions.append(("Ask about boundaries", "ask"))
                    offer = value["boundary_offers"].get(pair, {})
                    if offer.get("week") == runtime.native.tick(game) and offer.get(
                        "kind"
                    ) in ("exclusive", "nonexclusive"):
                        kind = offer["kind"]
                        actions.append((f"Agree to {kind} flirting", ("agree", kind)))
        except ValueError as error:
            self.error = str(error)
        if self.error:
            lines.append(self.error)
        self.draw_text(lines, 250)
        for index, (label, action) in enumerate(actions):
            self.button((20, 308 + index * 40, 540, 32), label, action)
        self.button((170, 466, 230, 30), "Close", "close")
        self.draw_keyboard_hint(510)

    def activate(self, action):
        from scripts.game_structure import game

        if action == "close":
            self.close()
            return True
        if not self.admit_frame():
            return True
        self.message = ""
        try:
            if action == "next":
                current = runtime.reveal_to_player(game, self.target)
                self.incident_id = current["id"] if current is not None else None
            elif action == "ask":
                kind = runtime.negotiate(game, self.target)
                self.offer_reply(kind)
            elif isinstance(action, tuple) and action[0] == "agree":
                runtime.negotiate(game, self.target, action[1])
            elif action in rules.RESPONSES:
                kind = runtime.respond(game, self.target, self.incident_id, action)
                self.incident_id = None
                if kind is not None:
                    self.offer_reply(kind)
                else:
                    self.message = (
                        "We can give each other some space."
                        if action == "step_back"
                        else "I need some time to think about what you said."
                    )
        except ValueError as error:
            self.message = str(error)
        self.draw()
        return True

    def offer_reply(self, kind):
        self.message = (
            "I need more time before making an agreement."
            if kind == "defer"
            else f"I would be comfortable with {kind} flirting. Do you agree?"
        )


def install_profile(owner):
    import pygame
    import pygame_gui
    from scripts.game_structure import game
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.game_structure.game.switches import Switch, switch_get_value
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale

    build, toggle = owner.build_profile, owner.toggle_relations_tab
    close_tab, clear, leave = (
        owner.close_current_tab,
        owner.clear_profile,
        owner.exit_screen,
    )
    handle = owner.handle_event
    prepare_display, rebuild_display = (
        owner.display_change_prepare_rebuild,
        owner.display_change_rebuild,
    )

    def admitted(screen):
        clan = getattr(game, "clan", None)
        return (
            clan is not None
            and screen.the_cat is not clan.your_cat
            and getattr(game, "_echoes_profile_context", None) is None
            and runtime.present(game, clan.your_cat, screen.the_cat)
        )

    def refresh(screen):
        if screen.open_tab != "relations" or not admitted(screen):
            return
        if not game.clan.your_cat.is_potential_mate(
            screen.the_cat, for_love_interest=True
        ):
            try:
                if not runtime.pending(
                    runtime.state(game.clan.your_cat), screen.the_cat
                ):
                    return
            except ValueError:
                return
        size = (172, 30)
        screen._ww_flirt_entry = UISurfaceImageButton(
            ui_scale(pygame.Rect((314, 502), size)),
            "Relationship matters",
            get_button_dict(ButtonStyles.SQUOVAL, size),
            object_id="@buttonstyles_squoval",
            starting_height=2,
            tool_tip_text="Discuss recent flirting and relationship boundaries.",
        )

    def close_widgets(screen):
        window = getattr(screen, "_ww_flirt_window", None)
        if window is not None:
            window.close()
            screen._ww_flirt_window = None
        entry = getattr(screen, "_ww_flirt_entry", None)
        if entry is not None:
            entry.kill()
            screen._ww_flirt_entry = None

    @wraps(build)
    def build_profile(screen):
        close_widgets(screen)
        result = build(screen)
        if getattr(screen, "_ww_flirt_entry", None) is None:
            refresh(screen)
        return result

    @wraps(toggle)
    def personal(screen):
        result = toggle(screen)
        refresh(screen)
        return result

    def close_first(method):
        @wraps(method)
        def close(screen, *args, **kwargs):
            close_widgets(screen)
            return method(screen, *args, **kwargs)

        return close

    @wraps(handle)
    def event(screen, incoming):
        window = getattr(screen, "_ww_flirt_window", None)
        if window is not None and window.window.alive():
            if (
                incoming.type == pygame.KEYDOWN
                and incoming.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                window.close()
            else:
                window.handle(incoming)
            return
        if (
            incoming.type == pygame_gui.UI_BUTTON_START_PRESS
            and not switch_get_value(Switch.window_open)
            and admitted(screen)
        ):
            element = incoming.ui_element
            entry = getattr(screen, "_ww_flirt_entry", None)
            flirt = screen.profile_elements.get("flirt")
            blocked = False
            if flirt is not None and element is flirt and flirt.is_enabled:
                try:
                    blocked = runtime.guard_auto(game, screen.the_cat)
                except ValueError:
                    pass
            if (entry is not None and element is entry and entry.is_enabled) or blocked:
                screen._ww_flirt_window = RelationshipMatters(screen.the_cat)
                return
        return handle(screen, incoming)

    def prepare(screen, view):
        prepare_display(screen, view)
        window = getattr(screen, "_ww_flirt_window", None)
        if window is not None and window.admit_frame():
            view["ww_flirt_dialog"] = window, window.capture_display(), screen.open_tab

    def rebuild(screen, view):
        rebuild_display(screen, view)
        saved = view.get("ww_flirt_dialog")
        if saved is None:
            return
        window, state, previous_tab = saved
        if screen.the_cat is window.target and window.context_is_current():
            if previous_tab == "relations" and screen.open_tab != "relations":
                screen.toggle_relations_tab()
            screen._ww_flirt_window = RelationshipMatters(screen.the_cat, resume=state)

    owner.build_profile = build_profile
    owner.toggle_relations_tab = personal
    owner.close_current_tab = close_first(close_tab)
    owner.clear_profile = close_first(clear)
    owner.exit_screen = close_first(leave)
    owner.handle_event = event
    owner.display_change_prepare_rebuild = prepare
    owner.display_change_rebuild = rebuild
