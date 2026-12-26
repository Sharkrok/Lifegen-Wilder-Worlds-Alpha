from functools import wraps
from html import escape

from .hearing_jurisdiction import current_group
from .services import optional_callback


def tier(cat):
    if cat is None or cat.dead or getattr(cat, "faded", False):
        return 0
    history = cat.history.beginning or {}
    if not isinstance(history, dict):
        return 0
    if history.get("brook_dark_commander"):
        return 4
    if history.get("brook_dark_deputy"):
        return 3
    if getattr(cat, "joined_df", False):
        return 2 if getattr(cat, "graduated_df", False) else 1
    return 0


def available(cat, owner, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        cat is not None
        and owner.all_cats.get(cat.ID) is cat
        and not getattr(cat, "example", False)
        and cat.moons > 0
        and current_group(cat, game.clan) is not None
        and not (away and away(cat))
    )


def candidates(owner, game, victim=None):
    actor = game.clan.your_cat
    if (
        not available(actor, owner, game)
        or victim is not None
        and not available(victim, owner, game)
    ):
        return []
    groups = (
        None
        if victim is None
        else {current_group(actor, game.clan), current_group(victim, game.clan)}
    )
    return [
        cat
        for cat in owner.all_cats_list
        if cat is not actor
        and cat is not victim
        and available(cat, owner, game)
        and (groups is None or current_group(cat, game.clan) in groups)
    ]


def success(chance, actor, accomplice, agreed):
    bonus = (0, 8, 14, 20, 26)[tier(actor)]
    if accomplice is not None and agreed:
        bonus += (0, 2, 4, 6, 8)[tier(accomplice)]
    return max(1, min(98, chance + bonus))


def discovery(screen, actor, accomplice, agreed, native):
    chance = max(2, min(18, native * 0.22))
    noisy = {
        "obnoxious",
        "careless",
        "foolish",
        "impulsive",
        "bold",
        "arrogant",
        "abrasive",
        "attention-seeking",
    }
    if str(actor.personality.trait).lower() in noisy:
        chance += 18
    if screen.location == "camp":
        chance += 8
    if screen.time == "day" and screen.method == "attack":
        chance += 7
    if accomplice is not None:
        relation = accomplice.relationships.get(actor.ID)
        if not agreed:
            chance += 35
        elif getattr(relation, "trust", 0) < 10 or getattr(relation, "like", 0) < 0:
            chance += 18
        if str(accomplice.personality.trait).lower() in noisy | {
            "treacherous",
            "deceitful",
            "fickle",
            "sneaky",
        }:
            chance += 12
    chance *= (1, 0.80, 0.65, 0.50, 0.35)[tier(actor)]
    if accomplice is not None and agreed:
        chance *= (1, 0.95, 0.90, 0.85, 0.80)[tier(accomplice)]
    return max(1, min(90, round(chance)))


def willingness(chance, accomplice, victim):
    if accomplice is None:
        return chance
    relation = accomplice.relationships.get(victim.ID)
    if relation is not None:
        chance -= max(0, getattr(relation, "like", 0) - 30) * 0.4
        chance -= max(0, getattr(relation, "romance", 0)) * 0.6
        if getattr(relation, "like", 0) < -30:
            chance += 15
    if str(accomplice.personality.trait).lower() in {
        "compassionate",
        "gentle",
        "loving",
        "faithful",
    }:
        chance -= 15
    return max(0, min(95, round(chance)))


def failure_narration(victim, accomplice, observed):
    """Describe the result without revealing more than the victim knows."""
    from dialogue.voices import temperament

    name = victim.name
    if not observed:
        return f"Your plan fails. {name} returns to the clearing as though nothing happened. You have to carry on with the rest of the day."
    others = f" and {accomplice.name}" if accomplice is not None else ""
    return {
        "quiet": f"{name} watches you{others} from a distance throughout the evening. Whatever happened, they are unwilling to come closer.",
        "blunt": f"Your attempt fails. {name} keeps a wary eye on you{others}, and warns you to stay away.",
        "wry": f"{name} tries to make a joke about the narrow escape. Their voice goes quiet when you{others} approach.",
    }.get(temperament(victim), f"Your attempt fails. {name} avoids you{others} for the rest of the evening, unsettled by what happened.")


def install(cls, owner, game):
    if cls.__dict__.get("_ww_murder_actions", False):
        return
    cls.get_valid_cats = lambda screen: candidates(owner, game)
    cls.get_valid_cats2 = lambda screen: candidates(owner, game, screen.cat_to_murder)
    native_success, native_discovery = cls.get_kill, cls.get_discover_chance
    native_willingness, native_action = cls.get_accomplice_chance, cls.change_cat

    @wraps(native_success)
    def calculate_success(screen, you, cat_to_murder, accomplice, accompliced):
        return success(
            native_success(screen, you, cat_to_murder, accomplice, accompliced),
            you,
            accomplice,
            accompliced,
        )

    @wraps(native_discovery)
    def calculate_discovery(screen, cat_to_murder, accomplice, accompliced):
        return discovery(
            screen,
            game.clan.your_cat,
            accomplice,
            accompliced,
            native_discovery(screen, cat_to_murder, accomplice, accompliced),
        )

    @wraps(native_willingness)
    def calculate_willingness(screen, you, accomplice, cat_to_murder):
        return willingness(
            native_willingness(screen, you, accomplice, cat_to_murder),
            accomplice,
            cat_to_murder,
        )

    @wraps(native_action)
    def act(screen, new_mentor=None, accomplice=None, accompliced=None):
        valid = screen.cat_to_murder in candidates(owner, game)
        if (
            not valid
            or accomplice is not None
            and accomplice not in candidates(owner, game, screen.cat_to_murder)
        ):
            screen.exit_screen()
            screen.current_page, screen.selected_cat = 1, None
            screen.stage = "choose accomplice" if valid else "choose murder cat"
            if not valid:
                screen.cat_to_murder = None
            screen.screen_switches()
            return False
        victim = screen.cat_to_murder
        leader = getattr(victim.status, "is_leader", False)
        history = game.clan.your_cat.history
        before = len((history.murder or {}).get("is_murderer", ())) if leader else 0
        result = native_action(screen, new_mentor, accomplice, accompliced)
        if leader:
            for row in (history.murder or {}).get("is_murderer", ())[before:]:
                if str(row.get("victim")) == str(victim.ID):
                    row["leader_victim"] = True
                    if not victim.dead:
                        row["attempted"] = True
        return result

    def selected(native, field):
        @wraps(native)
        def show(screen):
            result = native(screen)
            cat = screen.selected_cat
            group = current_group(cat, game.clan)
            widget = screen.selected_details.get(field)
            if (
                widget is not None
                and group is not None
                and group != current_group(game.clan.your_cat, game.clan)
            ):
                from .clan_relations import groups

                name = str(groups(game.clan)[group].name)
                name = name if name.endswith("Clan") else name + "Clan"
                widget.set_text(escape(name) + "<br>" + widget.html_text)
            return result

        return show

    cls.get_kill, cls.get_discover_chance = calculate_success, calculate_discovery
    cls.get_accomplice_chance, cls.change_cat = calculate_willingness, act
    cls.update_selected_cat = selected(cls.update_selected_cat, "selected_info")
    cls.update_selected_cat2 = selected(cls.update_selected_cat2, "selected_info_acc")
    if hasattr(cls, "handle_event"):
        from . import forest_plot
        forest_plot.install(cls, owner, game)
    cls._ww_murder_actions = True
