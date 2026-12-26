"""Orders issued by the player's Dark Forest commander before an assault."""
from html import escape

from . import war, war_rules as rules, mentorship
from .war_targets import Target
from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.clan_relations import groups


def review(owner, game, group):
    from scripts.cat.enums import CatGroup

    state = war.reviewed_state(owner, game)
    actor = game.clan.your_cat
    target = Target(game, group)
    plan = state.get("campaign")
    living, recruits, spirits, threshold = rules.host(owner, game, CatGroup.DARK_FOREST)
    _, _, local, defenders, _ = rules.brook_dw_forces(owner, game, group)
    pool = rules.successors(target, owner)
    recent = max((state[k] for k in ("last_start", "last_battle") if state.get(k) is not None), default=-60)
    reason = ""
    if (mentorship.OWNER not in game._wilder_worlds_runtime.selected
            or actor.ID != state.get("commander_id") or not rules.available(actor)
            or not (actor.history.beginning or {}).get("brook_dark_commander")
            or getattr(game, "_ww_weekly_turn_processing", False)):
        reason = "Only the current commander can issue orders between turns."
    elif plan and rules.campaign_group(state) != group:
        reason = "The host is already marching against another Clan."
    elif not plan and game.clan.age - recent < 60:
        remaining = recent + 60 - game.clan.age
        reason = "The host needs one more moon to recover." if remaining == 1 else f"The host needs {remaining} more moons to recover."
    elif recruits + len(spirits) < threshold:
        reason = f"Gather {threshold - recruits - len(spirits)} more fighters first."
    elif target.at_war():
        reason = "This Clan is already at war."
    elif not rules.can_march(target, local, defenders, pool):
        reason = "You need two adult local fighters, two eligible successors and a defending force."
    return state, pool, reason, (living, recruits, len(spirits), threshold)


def issue(owner, game, group, leader, deputy, revision, actor):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from wilder_worlds_core.life_events import brook_record_life

    if game.clan.your_cat is not actor or group not in groups(game.clan):
        raise ValueError("The commander or target changed.")
    state, pool, reason, _ = review(owner, game, group)
    if reason:
        raise ValueError(reason)
    if (state["revision"] != revision or leader is deputy or leader not in pool or deputy not in pool):
        raise ValueError("The order has changed. Choose your officers again.")
    target = Target(game, group)
    if not state.get("campaign"):
        moon = game.clan.age
        state["last_start"] = moon
        state["campaign"] = dict(start_moon=moon, battle_moon=moon + 2, target_group=group)
        rules.brook_dw_notice(
            f"{actor.name} calls the Dark Forest to march against {target.name}Clan in two moons.",
            [actor], game, target.recorder(brook_record_life), "dark_forest_mobilization",
            {"battle_moon": moon + 2, "commander_id": actor.ID},
        )
    state["campaign"].update(leader=leader.ID, deputy=deputy.ID, ordered_by=actor.ID)
    rules.brook_dw_save(state, owner, game)
    switch_set_value(Switch.saved_clan, False)


class Orders:
    mode = "orders"

    def __init__(self, screen, game):
        import pygame
        from scripts.cat.cats import Cat
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.screen, self.game, self.owner = screen, game, Cat
        self.actor = game.clan.your_cat
        self.identity = (game.clan, self.actor, screen.the_cat, game._wilder_worlds_runtime)
        self.window = GameWindow(ui_scale(pygame.Rect(88, 80, 624, 520)))
        self.actions = {}
        self.targets = list(groups(game.clan))
        state = war.reviewed_state(Cat, game)
        self.group = rules.campaign_group(state)
        if self.group not in self.targets:
            self.group = self.targets[0]
        self.draw()

    def draw(self, message=""):
        if self.actions:
            self.panel.kill()
            self.actions.clear()
        self.panel = ui.inset(self.window, (10, 10, 594, 485))
        state, self.pool, reason, totals = review(self.owner, self.game, self.group)
        self.revision = state["revision"]
        living, recruits, spirits, threshold = totals
        self.pair = list(rules.choose_successors(self.pool, state.get("campaign") or {}, self.actor)
                         if len(self.pool) >= 2 else (None, None))
        target = Target(self.game, self.group)
        plan = state.get("campaign")
        when = "Battle two moons after the order"
        if plan:
            remaining = plan["battle_moon"] - self.game.clan.age
            when = "Battle this moon" if remaining <= 0 else "Battle next moon" if remaining == 1 else f"Battle in {remaining} moons"
        ui.text(self.panel, (10, 8, 574, 43), "<b>Dark Forest command</b>", heading=True, centered=True)
        ui.text(self.panel, (14, 58, 566, 76),
                f"{spirits} spirits and {recruits} living recruits against {living} Clan cats. "
                f"{recruits + spirits} ready, {threshold} required. StarClan may aid an outnumbered Clan.")
        ui.text(self.panel, (82, 137, 430, 38), escape(target.name) + "Clan", centered=True)
        self.labels = []
        for i, label in enumerate(("Leader", "Deputy")):
            self.labels.append(ui.text(self.panel, (73, 183 + i * 45, 448, 40), "", centered=True))
        self.show_names()
        for n in range(3):
            for x, direction in ((16, -1), (526, 1)):
                enabled = (not plan and len(self.targets) > 1) if n == 0 else len(self.pool) >= 2
                self.actions[ui.button(self.panel, (x, 137 + 45*n, 50, 33),
                                       "←" if direction < 0 else "→", enabled=enabled)] = (n, direction)
        ui.text(self.panel, (18, 282, 558, 135),
                escape(message or reason or when + ". If you win, your chosen Clanmates will take office. "
                       "If either becomes unavailable, the Forest will choose a replacement. "
                       "Spirits slain in battle fade forever."))
        self.actions[ui.button(self.panel, (20, 427, 155, 35), "Back")] = "close"
        self.actions[ui.button(self.panel, (312, 427, 260, 35), "Revise orders" if plan else "Declare war",
                               enabled=not reason)] = "commit"

    def show_names(self):
        for field, cat, label in zip(self.labels, self.pair, ("Leader", "Deputy")):
            name = escape(str(cat.name)) if cat else "No candidate"
            field.set_text(label + " · " + name + (" · Dark Forest" if cat and cat.joined_df else ""))

    def close(self):
        self.window.kill()
        self.screen._ww_profile_tools = None

    def handle(self, event):
        import pygame
        from integration.core_features.journal_ui import entry_pressed

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
            return True
        for button, action in list(self.actions.items()):
            if not button.is_enabled or not entry_pressed(event, button):
                continue
            if action == "close":
                self.close()
            elif action == "commit":
                try:
                    issue(self.owner, self.game, self.group, *self.pair, self.revision, self.actor)
                except ValueError as exc:
                    self.draw(str(exc))
                else:
                    self.close()
            else:
                n, step = action
                if n == 0:
                    self.group = self.targets[(self.targets.index(self.group) + step) % len(self.targets)]
                    self.draw()
                else:
                    i = n - 1
                    candidate = self.pool[(self.pool.index(self.pair[i]) + step) % len(self.pool)]
                    if candidate is self.pair[1-i]:
                        self.pair[1-i] = self.pair[i]
                    self.pair[i] = candidate
                    self.show_names()
            break
        return True
