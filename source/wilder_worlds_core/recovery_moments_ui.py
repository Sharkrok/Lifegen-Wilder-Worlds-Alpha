from html import escape
from . import recovery_moments as life, feature_ui as ui


def draw(view, reading=None, focus=None):
    from scripts.ui.generate_button import ButtonStyles

    view.list_choices = set()
    view.list_panel = None
    left = ui.panel(view.window, (20, 132, 240, 452))
    right = ui.panel(view.window, (272, 132, 408, 452))
    view.widgets.extend((left, right))
    past = getattr(view, "_ww_recovery_past", False)
    view._ww_recovery_proposal = None
    view._ww_recovery_reply = None
    shown_choices = []
    choice_action = "recovery_choose"
    try:
        moments = life.read(view.game.clan.your_cat)["moments"]
        rows = (
            [
                dict(kind=row["kind"], completed=True, memory=row)
                for row in reversed(moments)
            ]
            if past
            else life.proposals(view.owner, view.game)
        )
        keys = [
            str(row["memory"]["tick"]) + "|" + row["kind"] if past else row["kind"]
            for row in rows
        ]
        selected = getattr(view, "_ww_recovery_selected", None)
        if selected not in keys:
            selected = keys[0] if keys else None
        view._ww_recovery_selected = selected
        listing = ui.scroll(left, (8, 42, 224, 258), max(258, len(rows) * 78))
        view.widgets.append(listing)
        view.list_panel = listing
        view.text(
            (12, 8, 218, 32),
            "<b>" + ("Recovery memories" if past else "At your nest") + "</b>",
            container=left,
        )
        current = None
        for n, (key, row) in enumerate(zip(keys, rows)):
            memory = row.get("memory")
            title = memory["title"] if memory else row["title"]
            control = view.control(
                (3, n * 78, 199, 32),
                ui.fitted(title, 181),
                ("recovery_select", key),
                container=listing,
                selected=key == selected,
            )
            view.list_choices.add(control)
            name = (
                ("Week " + str(memory["tick"] + 1))
                if past
                else "Remembered this week"
                if memory
                else "Your recovery time"
                if row["kind"] == "rest"
                else str(view.owner.all_cats[row["partner"]].name)
            )
            if memory and memory.get("dialogue") and not past:
                name = (
                    "News heard this week"
                    if memory["dialogue"]["state"] == "awaiting_reply"
                    else "Replied this week"
                )
            caption = view.text(
                (6, n * 78 + 35, 196, 38), escape(name), container=listing
            )
            if not memory:
                from .name_cards import set_context

                set_context(caption, (view.owner.all_cats[row["partner"]],))
            if key == selected:
                current = row
        view.control(
            (8, 308, 224, 32),
            "Current moments" if past else "Recovery memories",
            ("recovery_past", not past),
            container=left,
        )
        if current:
            memory = current.get("memory")
            ids = (
                memory["participants"]
                if memory
                else list(
                    dict.fromkeys([view.game.clan.your_cat.ID, current["partner"]])
                )
            )
            import pygame
            from pygame_gui.elements import UIImage
            from scripts.game_structure.screen_settings import MANAGER
            from scripts.ui.scale import ui_scale

            for n, identifier in enumerate(ids[:2]):
                cat = view.owner.all_cats.get(identifier)
                if cat is None:
                    continue
                rect = ui_scale(pygame.Rect(18 + n * 105, 350, 75, 75))
                sprite = UIImage(
                    rect,
                    pygame.transform.scale(cat.sprite, rect.size),
                    manager=MANAGER,
                    container=left,
                )
                view.widgets.append(sprite)
                from .name_cards import bind_sprite

                bind_sprite(sprite, cat)
        title = (
            (current["memory"]["title"] if current["completed"] else current["title"])
            if current
            else "Time to recover"
        )
        if current and current["completed"]:
            memory = current["memory"]
            body = (
                escape(memory["text"])
                + "<br><br><i>"
                + escape(memory["choice"])
                + "</i>"
            )
            changes = memory["changes"].get(view.game.clan.your_cat.ID, {})
            if changes:
                body += "<br><br><b>Your relationship</b><br>" + ", ".join(
                    ("affection" if key == "like" else key) + f" {value:+g}"
                    for key, value in changes.items()
                    if value
                )
            if memory.get("dialogue"):
                from .recovery_dialogue import choices as reply_choices, continuation

                if not past:
                    shown_choices = reply_choices(memory, view.owner, view.game)
                    if shown_choices:
                        view._ww_recovery_reply = memory
                        choice_action = "recovery_reply"
                pending_here = (
                    past
                    and memory["dialogue"]["state"] == "awaiting_reply"
                    and memory["tick"] == life.tick(view.game)
                )
                body += "<br><br>" + escape(
                    "Return to Current moments to see whether this conversation can continue."
                    if pending_here
                    else continuation(
                        memory, view.owner, view.game, available=bool(shown_choices)
                    )
                )
            elif not past:
                body += "<br><br>This moment is remembered. Another opportunity may be available next week."
        elif current:
            view._ww_recovery_proposal = current
            body = escape(current["opening"])
            shown_choices = current["choices"]
        else:
            body = (
                "Your recovery moments will stay here after you are well."
                if past
                else "There is no visit or healer check-in available right now. An actual nearby friend or family member can visit; a working local medicine cat can discuss your care. You can keep resting without choosing a moment."
            )
        if view.feedback:
            body = "<b>" + escape(view.feedback) + "</b><br><br>" + body
        if shown_choices:
            choice_top = 260 if len(shown_choices) > 4 else 296
            for n, choice in enumerate(shown_choices):
                view.control(
                    (14, choice_top + n * 36, 380, 32),
                    choice["label"],
                    (choice_action, choice["id"]),
                    container=right,
                )
    except life.RecoveryError as error:
        title = "Recovery record unavailable"
        body = escape(str(error))
        current = None
        shown_choices = []
    view.text((14, 9, 380, 42), "<b>" + escape(title) + "</b>", container=right)
    body_height = (192 if len(shown_choices) > 4 else 228) if shown_choices else 378
    view.body = view.text((14, 57, 380, body_height), body, container=right)
    if current:
        from .name_cards import set_context

        ids = (
            current["memory"]["participants"]
            if current["completed"]
            else [view.game.clan.your_cat.ID, current["partner"]]
            + (
                [current["facts"]["colleague"]]
                if current["kind"] == "care" and current["facts"]["colleague"]
                else []
            )
        )
        facts = (
            current["memory"].get("facts", {})
            if current["completed"]
            else current["facts"]
        )
        if isinstance(facts.get("news"), dict):
            ids = list(
                dict.fromkeys(
                    [
                        *ids,
                        *facts["news"].get("actors", ()),
                        *facts["news"].get("chain", ()),
                    ]
                )
            )
        permission = facts.get("visitation", {}).get("doctor")
        if permission and permission not in ids:
            ids = [*ids, permission]
        set_context(
            view.body,
            (view.owner.all_cats[i] for i in ids if i in view.owner.all_cats),
            whole=False,
        )
    if reading is not None:
        from integration.core_features.journal_ui import restore_reading_position

        restore_reading_position(view.body, reading)
    view.control((20, 594, 170, 32), "Close", ("close",))
    view.text(
        (206, 594, 470, 34), "Rest supports healing at the next week skip.", small=True
    )
    if focus:
        ui.focus(
            view.actions,
            focus,
            fallback=("close",),
            reveal=lambda widget: (
                ui.reveal(view.list_panel, widget)
                if widget in view.list_choices
                else None
            ),
        )


def event(view, event):
    import pygame, pygame_gui
    from scripts.game_structure.game.settings import game_setting_get

    if (
        event.type == pygame.KEYDOWN
        and event.key == pygame.K_ESCAPE
        and game_setting_get("keybinds")
    ):
        view.close()
        return True
    if ui.page_details(event, view.body):
        return True
    action = ui.keyboard(
        event,
        view.actions,
        reveal=lambda widget: (
            ui.reveal(view.list_panel, widget) if widget in view.list_choices else None
        ),
    )
    if action is None:
        if event.type != pygame_gui.UI_BUTTON_PRESSED:
            return False
        element = getattr(event, "ui_element", None)
        action = view.actions.get(element)
        if action is None or not element.is_enabled:
            return False
    if action[0] == "close":
        view.close()
        return True
    if action[0] == "tab":
        view.tab = action[1]
        view.query = ""
        view.feedback = ""
    elif action[0] == "care":
        view.care_kind = action[1]
        view.query = ""
        view.feedback = ""
    elif action[0] == "recovery_select":
        view._ww_recovery_selected = action[1]
        view.feedback = ""
    elif action[0] == "recovery_past":
        view._ww_recovery_past = action[1]
        view._ww_recovery_selected = None
        view.feedback = ""
    elif action[0] == "recovery_choose":
        try:
            life.commit(view.owner, view.game, view._ww_recovery_proposal, action[1])
            view.feedback = ""
        except life.RecoveryError as error:
            view.feedback = str(error)
    elif action[0] == "recovery_reply":
        try:
            from .recovery_dialogue import answer

            answer(view.owner, view.game, view._ww_recovery_reply, action[1])
            view.feedback = ""
        except life.RecoveryError as error:
            view.feedback = str(error)
    view.draw(focus=action)
    return True
