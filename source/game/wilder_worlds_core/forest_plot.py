"""A deliberate night attack is distinct from an accidental Dark Forest patrol death."""
import random
from html import escape

from . import df_meetings, murder_actions
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank

LAST = "ww_forest_plot_tick"
BID = "ww_forest_deputy_bid"
BETRAYAL = "ww_forest_betrayal"


def unlocked(actor, owner, game):
    return (murder_actions.available(actor, owner, game) and not actor.dead
            and actor.joined_df and not actor.status.is_outsider and not actor.not_working()
            and "echoes-and-embers" in getattr(game._wilder_worlds_runtime, "selected", ()))


def feeling(cat, other, key):
    return getattr(cat.relationships.get(other.ID), key, 0)


def caution(cat):
    return str(cat.personality.trait).lower() in {
        "careful", "cautious", "suspicious", "wise", "observant", "wary", "clever"
    }


def strength(cat):
    skills = cat.skills
    tiers = [skill.tier for skill in (skills.primary, skills.secondary)
             if skill and getattr(skill.path, "name", "") == "FIGHTER"]
    return min(40, cat.experience / 8) + 9 * max(tiers, default=0)


def refusal(owner, game, actor, victim):
    if (actor is not game.clan.your_cat or not unlocked(actor, owner, game)
            or victim not in murder_actions.candidates(owner, game) or victim.dead
            or getattr(game, "_ww_weekly_turn_processing", False)):
        return "The cats are no longer available."
    if (getattr(game.clan, "murdered", None) or {}).get("moon") == game.clan.age:
        return "You have already attempted a murder this moon."
    if (actor.history.beginning or {}).get(LAST) == df_meetings.clock(game).tick:
        return "You have already tried this once this week."
    if victim.moons < 6 or victim.not_working():
        return "This cat cannot join you on a night patrol."
    attack = (victim.history.beginning or {}).get(BETRAYAL)
    if (isinstance(attack, dict) and attack.get("actor") == actor.ID
            and type(attack.get("moon")) is int and game.clan.age - attack["moon"] < 3):
        return f"“I remember what happened last time.” {victim.name} won’t go with you again yet."
    if feeling(victim, actor, "trust") < 20:
        return f"{victim.name} doesn’t trust you enough to follow you into the forest."
    return ""


def helpers(owner, game, actor, victim):
    for cat in owner.all_cats_list:
        if (cat is actor or cat is victim or cat.moons < 6 or cat.example
                or not df_meetings.present(cat, owner, game)):
            continue
        if not cat.dead and (cat.not_working() or not current_group(cat, game.clan)):
            continue
        if (cat.ID == actor.df_mentor or cat.ID in actor.mate
                or df_meetings.known(actor, cat, game)
                or current_group(actor, game.clan) == current_group(cat, game.clan)):
            yield cat


def consent(actor, victim, helper):
    base = 45 + feeling(helper, actor, "trust") * 0.5
    if helper.ID in actor.mate or actor.df_mentor == helper.ID:
        base += 20
    if str(helper.personality.trait).lower() in ("ambitious", "bloodthirsty", "vengeful"):
        base += 15
    return murder_actions.willingness(base, helper, victim)


def outcome(actor, victim, helper, rng):
    suspicious = 30 + 35 * caution(victim) - feeling(victim, actor, "trust") * 0.25
    wary = rng.randrange(100) < suspicious
    advantage = strength(actor) - strength(victim)
    if helper is not None:
        advantage += 10 + strength(helper) / 4
    if wary and rng.randrange(100) < 35:
        return "escaped"
    if rng.randrange(100) < max(5, min(92, (32 if wary else 65) + advantage)):
        return "strike"
    danger = max(0, -advantage)
    if rng.randrange(100) < min(45, 3 + danger * 0.65):
        return "counter"
    return "wound"


def fatal_blow(cat, opponent, game):
    from .leader_lives import counter

    leader = cat.status.is_leader
    if leader:
        lives = counter(cat, game)
        lives.remaining = max(0, lives.remaining - 1)
    cat.die()
    if cat.dead or leader:
        text = (f"{cat.name} died fighting in the Dark Forest." if cat.dead else
                f"{cat.name} lost a life in the Dark Forest.")
        cat.history.add_death(text, other_cat=opponent)
    return cat.dead


def resolve(owner, game, actor, victim, helper, rng=random):
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import Switch, switch_set_value, switch_append_list_value
    from . import afterlife_deeds
    from .life_events import brook_record_life

    reason = refusal(owner, game, actor, victim)
    if reason:
        raise ValueError(reason)
    if helper is not None and helper not in helpers(owner, game, actor, victim):
        raise ValueError("That accomplice is no longer available.")
    now = df_meetings.clock(game)
    actor_group = current_group(actor, game.clan)
    victim_group = current_group(victim, game.clan)
    was_leader = victim.status.is_leader
    office = rank(victim)
    history_beginning(actor)[LAST] = now.tick
    switch_set_value(Switch.saved_clan, False)
    agreed = helper is not None and rng.randrange(100) < consent(actor, victim, helper)
    if agreed and not helper.dead:
        switch_append_list_value(Switch.accomplices, helper.ID)
    message = []
    if helper is not None:
        message.append(f"{helper.name} slips through the bracken at your side." if agreed else
                       f"“Leave me out of this.” {helper.name} turns away. You continue alone.")
    afterlife_deeds.attack(actor, helper, agreed)
    result = outcome(actor, victim, helper if agreed else None, rng)
    killed = False
    complication = None
    if result == "strike":
        killed = fatal_blow(victim, actor, game)
        if killed:
            actor.history.add_murder(actor.ID, victim)
            if was_leader:
                actor.history.murder["is_murderer"][-1]["leader_victim"] = True
            message.append(f"{victim.name} follows you into the mist. When you wake, {victim.name} is dead.")
        else:
            message.append(f"{victim.name} wakes with one fewer life." if was_leader else
                           f"Somehow {victim.name} survives the attack.")
    elif result == "escaped":
        message.append(f"“Why are you walking behind me?” {victim.name} vanishes before you can strike.")
    elif result == "counter":
        died = fatal_blow(actor, victim, game)
        complication = "death" if died else None
        message.append(f"{victim.name} turns on you. The last thing you see is the dark canopy."
                       if died else f"{victim.name} turns on you. You barely survive.")
    else:
        actor.get_injured("claw-wound", event_triggered=True)
        complication = "injury"
        message.append(f"{victim.name} catches your movement and fights back. You wake with claw marks.")
    if not killed:
        edge = victim.relationships.get(actor.ID) or victim.create_one_relationship(actor)
        history_beginning(victim)[BETRAYAL] = dict(moon=now.moon, actor=actor.ID)
        edge.trust -= 45
        edge.like -= 25
        if agreed and helper.ID in victim.relationships:
            victim.relationships[helper.ID].trust -= 25
    exposed = rng.randrange(100) < (65 if not killed else 10) + (20 if helper and not agreed else 0)
    if killed:
        actor.history.reveal_murder(victim, actor.ID, clan_reveal=exposed,
                                    aware_individuals=[helper] if agreed else [])
    if exposed:
        message.append("By dawn, word of your attack has reached camp.")
        if not actor.dead and not actor.status.is_shunned():
            actor.status.shun_from_group(group_ID=actor_group)
    if (killed and not exposed and agreed and not helper.dead and office in ("deputy", "leader")
            and current_group(helper, game.clan) == victim_group
            and (helper.ID in actor.mate or str(helper.personality.trait).lower() == "ambitious")):
        history_beginning(helper)[BID] = dict(group=victim_group, moon=now.moon, partner=actor.ID)
        message.append(f"“When they ask who should be deputy,” {helper.name} murmurs, “remember tonight.”")
    game.clan.murdered = dict(moon=now.moon, murderer=actor.ID, victim=victim.ID,
                             accomplice=[helper.ID if helper else None, agreed], success=killed,
                             discovered=exposed, complication=complication)
    cats = [actor, victim] + ([helper] if agreed else [])
    words = " ".join(message)
    brook_record_life(cats, now.moon, game.clan.name, "Dark Forest plot", words,
                      dict(ww_tick=now.tick, private=True, outcome=result, killed=killed, discovered=exposed),
                      key=f"forest-plot|{actor.ID}|{now.tick}", recipients=[actor.ID])
    event = Single_Event(escape(words), ["alert", "birth_death" if killed or actor.dead else "misc"],
                         [c.ID for c in cats])
    event._ww_event_unknown_fields = {"ww_forest_viewer": actor.ID}
    game.cur_events_list.insert(0, event)
    return result


def bid_weight(cat, leader, group, moon):
    """A recent accomplice can lobby for a vacancy, but still has to qualify."""
    book = getattr(getattr(cat, "history", None), "beginning", None)
    bid = book.get(BID) if isinstance(book, dict) else None
    if (not leader or not isinstance(bid, dict) or bid.get("group") != group
            or type(bid.get("moon")) is not int or not 0 <= moon - bid["moon"] <= 1):
        return 1.0
    support = feeling(leader, cat, "like") + feeling(leader, cat, "trust")
    if support < 0:
        return 1.0
    return 2.5 if support >= 50 or bid.get("partner") == leader.ID else 1.5


def install(cls, owner, game, *, show_forest_plan=False):
    from functools import wraps
    from . import feature_ui as ui

    enter, leave, handle = cls.screen_switches, cls.exit_screen, cls.handle_event

    def place_plan(screen):
        from scripts.ui.scale import ui_scale_dimensions

        # Changing the plan rebuilds the portrait and descriptions, but keeps the buttons.
        offset = ui_scale_dimensions((0, 32))[1]
        fields = (
            "mentor_frame your_sprite methodtext attackmethod poisonmethod accidentmethod "
            "predatormethod locationtext camplocation territorylocation borderlocation "
            "timetext dawntime daytime nighttime randomiser_button confirm_mentor prev next "
            "methodheading methodinfo locationheading locationinfo timeheading timeinfo chancetext"
        )
        widgets = [getattr(screen, name, None) for name in fields.split()]
        for widget in [*widgets, *screen.selected_details.values()]:
            if widget and widget.alive() and not getattr(widget, "_ww_plan_placed", False):
                widget.set_relative_position(widget.relative_rect.move(0, offset).topleft)
                widget._ww_plan_placed = True

    @wraps(enter)
    def begin(screen, *args, **kwargs):
        result = enter(screen, *args, **kwargs)
        if screen.stage == "choose murder method":
            place_plan(screen)
        if show_forest_plan and screen.stage == "choose murder method" and unlocked(game.clan.your_cat, owner, game):
            screen._forest_entry = ui.button(None, (294, 121, 186, 33), "Dark Forest",
                                             tooltip="Plan a night attack with a Dark Forest ally or alone.")
        return result

    @wraps(leave)
    def end(screen, *args, **kwargs):
        for key in ("_forest_entry", "_forest_window"):
            widget = getattr(screen, key, None)
            if widget:
                widget.kill()
                setattr(screen, key, None)
        return leave(screen, *args, **kwargs)

    @wraps(handle)
    def events(screen, event):
        from integration.core_features.journal_ui import entry_pressed

        window = getattr(screen, "_forest_window", None)
        if window and window.alive():
            return window.handle(event)
        if show_forest_plan and entry_pressed(event, getattr(screen, "_forest_entry", None)):
            screen._forest_window = Plot(screen, owner, game)
            return True
        result = handle(screen, event)
        if screen.stage == "choose murder method" and getattr(event, "ui_element", None):
            place_plan(screen)
        return result

    cls.screen_switches, cls.exit_screen, cls.handle_event = begin, end, events


class Plot:
    def __init__(self, screen, owner, game):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from . import feature_ui as ui

        self.screen, self.owner, self.game = screen, owner, game
        self.actor = game.clan.your_cat
        self.victim = screen.cat_to_murder
        self.window = GameWindow(ui_scale(pygame.Rect(105, 120, 590, 430)))
        self.allies = [None, *helpers(owner, game, self.actor, self.victim)]
        self.index = 0
        ui.text(self.window, (10, 10, 560, 42), "<b>Into the Dark Forest</b>", heading=True, centered=True)
        reason = refusal(owner, game, self.actor, self.victim)
        risk = f"Invite {self.victim.name} to follow you in a dream tonight. "
        if caution(self.victim):
            risk += "They’re likely to notice something is wrong. "
        if strength(self.victim) > strength(self.actor):
            risk += "They have the advantage in a fight. "
        risk += "They could escape, expose you, wound you or kill you. A reluctant ally may refuse, leaving you alone."
        self.message = ui.text(self.window, (20, 64, 540, 148), escape(reason or risk))
        self.previous = ui.button(self.window, (22, 226, 50, 34), "←", enabled=len(self.allies)>1)
        self.next = ui.button(self.window, (505, 226, 50, 34), "→", enabled=len(self.allies)>1)
        self.label = ui.text(self.window, (76, 219, 424, 85), "", centered=True)
        self.cancel = ui.button(self.window, (24, 352, 180, 35), "Back")
        self.confirm = ui.button(self.window, (308, 352, 244, 35), "Attempt murder", enabled=not reason)
        self.describe()

    def describe(self):
        cat = self.allies[self.index]
        if cat is None:
            self.label.set_text("Go alone<br>Use the arrows to seek an accomplice." if len(self.allies)>1
                                else "Go alone<br>No known Dark Forest ally is available.")
        else:
            role = "Spirit" if cat.dead else "Living ally"
            self.label.set_text(f"{role} · {escape(str(cat.name))}<br>"
                                f"Chance of agreeing · {consent(self.actor, self.victim, cat)}%")

    def alive(self):
        return self.window.alive()

    def kill(self):
        self.window.kill()
        self.screen._forest_window = None

    def handle(self, event):
        import pygame
        from scripts.screens.enums import GameScreen
        from integration.core_features.journal_ui import entry_pressed

        if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE) or entry_pressed(event, self.cancel):
            self.kill()
        elif entry_pressed(event, self.previous) or entry_pressed(event, self.next):
            step = 1 if entry_pressed(event, self.next) else -1
            self.index = (self.index + step) % len(self.allies)
            self.describe()
        elif self.confirm.is_enabled and entry_pressed(event, self.confirm):
            if self.screen.cat_to_murder is not self.victim or self.screen.stage != "choose murder method":
                self.kill()
                return True
            try:
                resolve(self.owner, self.game, self.actor, self.victim, self.allies[self.index])
            except ValueError as error:
                self.message.set_text(escape(str(error)))
                self.confirm.disable()
                return True
            self.kill()
            self.screen.stage = "choose murder cat"
            self.screen.selected_cat = self.screen.cat_to_murder = None
            self.screen.current_page = 1
            self.screen.change_screen(GameScreen.EVENTS)
        return True
