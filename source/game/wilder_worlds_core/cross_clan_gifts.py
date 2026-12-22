from collections import Counter
from functools import wraps
from html import escape

from .hearing_jurisdiction import current_group
from .relationship_effects import describe
from .services import history_beginning
from .player_feedback import Feedback

FIELDS = ("like", "trust", "respect", "comfort")
OFFERS = "ww_cross_clan_gift_offers"
ACCEPTED = frozenset(
    ("accept_neutral", "accept_like", "accept_favourite", "accept_dislike")
)
SUPPLEMENT = {
    "accept_neutral": ({"comfort": 1}, {"trust": 1}),
    "accept_like": ({"comfort": 1}, {"trust": 1}),
    "accept_favourite": ({"comfort": 2}, {"trust": 2}),
    "accept_dislike": ({"comfort": -1}, {}),
    "already_have": ({"comfort": 1}, {"comfort": 1}),
}


def snapshot(first, second):
    relation = first.relationships.get(second.ID)
    return {field: getattr(relation, field, 0) for field in FIELDS}


def same_offer(giver, recipient, item, game):
    from integration.quarter_moon.clock import Calendar

    now = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    book = history_beginning(giver)
    row = book.get(OFFERS)
    if row is not None and (
        not isinstance(row, dict)
        or set(row) != {"tick", "offers"}
        or type(row["tick"]) is not int
        or not 0 <= row["tick"] <= now
        or not isinstance(row["offers"], list)
        or any(not isinstance(key, str) or not key for key in row["offers"])
        or len(row["offers"]) != len(set(row["offers"]))
    ):
        raise ValueError("The saved cross-Clan gift offers need review")
    if row is None or row["tick"] != now:
        row = book[OFFERS] = dict(tick=now, offers=[])
    key = str(recipient.ID) + "|" + item
    if key in row["offers"]:
        return True
    row["offers"].append(key)
    return False


def context(screen, game):
    value = getattr(screen, "_ww_cross_gift_context", None)
    giver, recipient = game.clan.your_cat, screen.selected_cat
    if (
        not isinstance(value, dict)
        or giver is None
        or recipient is None
        or value.get("giver") != str(giver.ID)
        or value.get("recipient") != str(recipient.ID)
        or value.get("item") != screen.selected_accessory
    ):
        return None
    return value


def summary(value):
    from scripts.game_structure.constants import CONFIG

    return describe(value["changes"], CONFIG["relationship"]["value_change_amount"])


def detail(value):
    if value["repeated_offer"]:
        return "That same offer has already been acknowledged this week."
    names = list(map(escape, value["names"]))
    rows = []
    for index, changes in enumerate(value["changes"]):
        name, other = names[index], names[1 - index]
        for field, delta in changes.items():
            if not delta:
                continue
            direction = "more" if delta > 0 else "less"
            if field == "comfort":
                rows.append(f"{name} feels {direction} comfortable around {other}.")
            else:
                verb = {"like": "likes", "trust": "trusts", "respect": "respects"}[
                    field
                ]
                rows.append(f"{name} {verb} {other} {direction}.")
    return "<br>".join(rows) or "Neither cat's feelings changed."


def feedback(value):
    """Pair the compact reaction with the actual changes behind it."""
    labels = {
        "like": "Affection",
        "trust": "Trust",
        "respect": "Respect",
        "comfort": "Comfort",
    }
    rows = []
    for name, changes in zip(value["names"], value["changes"]):
        amounts = [
            labels[field] + " " + format(delta, "+")
            for field, delta in changes.items()
            if delta and field in labels
        ]
        if amounts:
            rows.append(escape(name) + ": " + "; ".join(amounts) + ".")
    explanation = detail(value)
    if rows:
        explanation += "<br><br><b>Changes</b><br>" + "<br>".join(rows)
    return Feedback(summary(value), explanation)


def install(screen_class, game):
    if screen_class.__dict__.get("_ww_cross_clan_gifts", False):
        return
    native_change = screen_class.relationship_changes
    native_display = screen_class.get_reaction_display
    native_draw = screen_class.screen_switches
    native_reset = screen_class.reset_gift_selection
    native_handle = getattr(screen_class, "handle_event", None)
    native_exit = getattr(screen_class, "exit_screen", None)

    def controls(screen):
        actions = {}
        for name in ("back_button", "gift_again_button"):
            control = getattr(screen, name, None)
            if control is not None:
                actions[control] = ("native", control)
        control = getattr(screen, "_ww_gift_changes_button", None)
        if control is not None:
            actions[control] = ("changes",)
        return actions

    def clear_details(screen):
        dialog = getattr(screen, "_ww_gift_feedback_dialog", None)
        if dialog is not None:
            dialog.close()
        screen._ww_gift_feedback_dialog = None
        control = getattr(screen, "_ww_gift_changes_button", None)
        if control is not None:
            control.kill()
        screen._ww_gift_changes_button = None

    def complete(screen, result, before):
        screen._ww_cross_gift_context = None
        giver, recipient, item = (
            game.clan.your_cat,
            screen.selected_cat,
            screen.selected_accessory,
        )
        if (
            not isinstance(result, tuple)
            or len(result) != 3
            or result[2] != item
            or str(giver.status.group_ID) == str(recipient.status.group_ID)
        ):
            return None
        one, two = current_group(giver, game.clan), current_group(recipient, game.clan)
        if one is None or two is None or one == two:
            return None
        reaction = result[1]
        after = Counter(giver.pelt.inventory), Counter(recipient.pelt.inventory)
        transferred = (
            before[0][item] - after[0][item] == after[1][item] - before[1][item] == 1
        )
        duplicate = (
            reaction == "already_have"
            and before == after
            and before[0][item] > 0
            and before[1][item] > 0
        )
        if not (reaction in ACCEPTED and transferred or duplicate):
            return None
        prior = [snapshot(giver, recipient), snapshot(recipient, giver)]
        repeated = duplicate and same_offer(giver, recipient, item, game)
        if not repeated:
            native_change(screen, reaction)
            for first, second, changes in (
                (giver, recipient, SUPPLEMENT[reaction][0]),
                (recipient, giver, SUPPLEMENT[reaction][1]),
            ):
                relation = first.relationships.get(
                    second.ID
                ) or first.create_one_relationship(second)
                for field, delta in changes.items():
                    setattr(relation, field, getattr(relation, field) + delta)
        # Relationship setters can amplify a gain or clamp it at the limit.
        # Report the before/after difference so the feedback matches the save.
        actual = [
            {field: after[field] - old[field] for field in FIELDS}
            for old, after in zip(
                prior, (snapshot(giver, recipient), snapshot(recipient, giver))
            )
        ]
        value = dict(
            giver=str(giver.ID),
            recipient=str(recipient.ID),
            item=item,
            reaction=reaction,
            names=[str(giver.name), str(recipient.name)],
            changes=actual,
            repeated_offer=bool(repeated),
            transferred=bool(transferred),
        )
        if not repeated:
            text = (
                f"{giver.name} gave {recipient.name} a gift: {item.replace('_', ' ').lower()}."
                if transferred
                else f"{giver.name} offered {recipient.name} a gift, but {recipient.name} already owned one."
            )
            for first, second in ((giver, recipient), (recipient, giver)):
                first.relationships[second.ID].log.append(
                    escape(text) + " " + summary(value)
                )
        screen._ww_cross_gift_context = value
        return value

    @wraps(native_change)
    def change(screen, reaction):
        value = context(screen, game)
        if value is not None and value["reaction"] == reaction:
            return
        return native_change(screen, reaction)

    @wraps(native_display)
    def display(screen, pos, neutral, neg):
        value = context(screen, game)
        return (
            summary(value)
            if value is not None
            else native_display(screen, pos, neutral, neg)
        )

    @wraps(native_draw)
    def draw(screen, *args, **kwargs):
        clear_details(screen)
        result = native_draw(screen, *args, **kwargs)
        value = context(screen, game)
        if value is not None and screen.stage == "gift reaction":
            import pygame
            from scripts.game_structure import image_cache
            from scripts.ui.scale import ui_scale_value

            text = summary(value)
            style = (
                "pos"
                if "positive" in text
                else "neg"
                if "negative" in text
                else "neutral"
            )
            image = image_cache.load_image(
                f"resources/images/giftreaction_{style}.png"
            ).convert_alpha()
            screen.reaction_icon.set_image(
                pygame.transform.scale(image, screen.reaction_icon.get_abs_rect().size)
            )
            screen.reaction.set_tooltip(
                feedback(value).details, wrap_width=ui_scale_value(360)
            )
            if native_handle is not None:
                from . import feature_ui as ui

                screen._ww_gift_changes_button = ui.button(
                    None,
                    (660, 25, 110, 30),
                    "Changes",
                    tooltip="Review what changed after this gift.",
                )
        return result

    if native_handle is not None:

        @wraps(native_handle)
        def handle(screen, event):
            import pygame
            import pygame_gui
            from . import feature_ui as ui
            from .feedback_ui import FeedbackDialog

            dialog = getattr(screen, "_ww_gift_feedback_dialog", None)
            if dialog is not None and dialog.window.alive():
                dialog.handle(event)
                return True
            actions = controls(screen)
            action = ui.keyboard(event, actions)
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                action = actions.get(getattr(event, "ui_element", None))
            if action == ("changes",):
                value = context(screen, game)
                if value is not None:
                    screen._ww_gift_feedback_dialog = FeedbackDialog(
                        feedback(value),
                        on_close=lambda: ui.focus(controls(screen), ("changes",)),
                    )
                return True
            if (
                action is not None
                and action[0] == "native"
                and event.type == pygame.KEYDOWN
            ):
                event = pygame.event.Event(
                    pygame_gui.UI_BUTTON_START_PRESS, ui_element=action[1]
                )
            return native_handle(screen, event)

        screen_class.handle_event = handle

    if native_exit is not None:

        @wraps(native_exit)
        def exit_screen(screen, *args, **kwargs):
            clear_details(screen)
            return native_exit(screen, *args, **kwargs)

        screen_class.exit_screen = exit_screen

    @wraps(native_reset)
    def reset(screen, *args, **kwargs):
        screen._ww_cross_gift_context = None
        return native_reset(screen, *args, **kwargs)

    screen_class._ww_complete_gift_effects = complete
    screen_class.relationship_changes = change
    screen_class.get_reaction_display = display
    screen_class.screen_switches = draw
    screen_class.reset_gift_selection = reset
    screen_class._ww_cross_clan_gifts = True
