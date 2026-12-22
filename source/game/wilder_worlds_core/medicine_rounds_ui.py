from html import escape
from . import medicine_rounds as life, feature_ui as ui


def draw(view, reading=None, focus=None):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from .name_cards import bind_sprite, set_context

    view.list_choices = set()
    view.list_panel = None
    left = ui.panel(view.window, (20, 132, 240, 452))
    right = ui.panel(view.window, (272, 132, 408, 452))
    view.widgets.extend((left, right))
    view._ww_rounds_proposal = None
    current = None
    try:
        current, reason = life.proposal(view.owner, view.game)
        memory = current["memory"] if current and current["completed"] else None
        crew = (memory["crew"] if memory else current["crew"]) if current else []
        title = "Rounds completed" if memory else "Patient rounds"
        view.text((12, 8, 218, 32), "<b>Your medicine-den team</b>", container=left)
        for n, identifier in enumerate(crew[:2]):
            cat = view.owner.all_cats.get(identifier)
            if cat is None:
                continue
            rect = ui_scale(pygame.Rect(18 + n * 106, 48, 82, 82))
            portrait = UIImage(
                rect,
                pygame.transform.scale(cat.sprite, rect.size),
                manager=MANAGER,
                container=left,
            )
            bind_sprite(portrait, cat)
            view.widgets.append(portrait)
            label = view.text(
                (8 + n * 106, 134, 104, 40),
                escape(ui.fitted(cat.name, 99)),
                container=left,
                small=True,
            )
            set_context(label, (cat,))
        patients = (
            memory["patients"] if memory else current["patients"] if current else []
        )
        listing = ui.scroll(left, (8, 185, 224, 250), max(250, len(patients) * 72))
        view.widgets.append(listing)
        view.list_panel = listing
        for n, row in enumerate(patients):
            cat = view.owner.all_cats.get(row["cat"])
            label = view.text(
                (4, n * 72, 196, 32),
                escape(str(cat.name) if cat else row["cat"]),
                container=listing,
            )
            if cat:
                set_context(label, (cat,))
            names = life.case_summary(row)
            view.text(
                (4, n * 72 + 32, 196, 40), escape(names), container=listing, small=True
            )
        if memory:
            body = (
                escape(memory["text"]) + "<br><br><b>General experience earned</b><br>"
            )
            for identifier, amount in memory["experience"].items():
                cat = view.owner.all_cats.get(identifier)
                body += (
                    escape(str(cat.name) if cat else identifier) + f": +{amount:g}<br>"
                )
            if memory.get("clinical_practice"):
                body += "<br><b>Healer practice earned</b><br>"
                for identifier, receipt in memory["clinical_practice"].items():
                    cat = view.owner.all_cats.get(identifier)
                    body += (
                        escape(str(cat.name) if cat else identifier)
                        + f": +{receipt['progress']['gain']:g}<br>"
                    )
            body += "<br>This week’s rounds are recorded. Recovery is evaluated when the week advances."
        elif current:
            view._ww_rounds_proposal = current
            timing = current["timing"]
            period = dict(dawn="Dawn", daytime="Day", dusk="Dusk", night="Night").get(
                timing["period"]
            )
            body = (
                "Examine the patients listed here with your assigned mentor. Both approaches give general experience, Healer practice and case-observation notes within their current limits."
                if current["pupil"]
                else "Review the patients listed here. Your actual apprentice can learn alongside you when present and available."
            )
            if period:
                body += "<br><br><b>Time: " + period + "</b><br>"
                body += (
                    "Continues the team’s clinic session; no second time slot is used."
                    if timing.get("session")
                    else "Fulfils your shared camp-duty assignment."
                    if timing["assignment"]
                    else "Uses one shared free time slot. Required mentor outings come first."
                )
            body += (
                "<br><br>Previous patients can return for follow-up checks. A checked, active and healable condition receives a small recovery bonus at the next week skip. "
                "Serious conditions can still persist or worsen. These rounds use no herbs or prey; prepared remedies are separate actions."
            )
            for n, (choice, label, reward) in enumerate(life.options(current)):
                forecast = life.practice_preview(
                    current, choice, view.game.clan.your_cat, view.owner, view.game
                )
                view.control(
                    (14, 326 + n * 52, 380, 32),
                    label,
                    ("rounds_choose", choice),
                    container=right,
                )
                view.text(
                    (18, 358 + n * 52, 374, 20),
                    f"+{forecast['experience_gain']:g} experience; +{forecast['gain']:g} Healer practice.",
                    container=right,
                    small=True,
                )
            body += "<br><br>Clinical practice shares a weekly allowance of 12 experience and 4 practice points. Skill and experience caps still apply."
        else:
            body = escape(reason)
        if len(crew) > 2:
            body = (
                "<b>Also attending</b><br>"
                + escape(
                    ", ".join(
                        str(view.owner.all_cats[i].name)
                        if i in view.owner.all_cats
                        else i
                        for i in crew[2:]
                    )
                )
                + "<br><br>"
                + body
            )
        if view.feedback:
            body = "<b>" + escape(view.feedback) + "</b><br><br>" + body
    except life.medicine.MedicineError as error:
        title = "Rounds unavailable"
        body = escape(str(error))
    view.text((14, 9, 380, 42), "<b>" + escape(title) + "</b>", container=right)
    view.body = view.text(
        (14, 57, 380, 258 if current and not current["completed"] else 375),
        body,
        container=right,
    )
    if current:
        row = current["memory"] if current["completed"] else current
        ids = list(
            dict.fromkeys(row["crew"] + [patient["cat"] for patient in row["patients"]])
        )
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
        (206, 594, 470, 34),
        "One patient-rounds session each week. Browsing uses no time.",
        small=True,
    )
    if focus:
        ui.focus(view.actions, focus, fallback=("close",))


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
    action = ui.keyboard(event, view.actions)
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
    elif action[0] == "rounds_choose":
        try:
            life.commit(view.owner, view.game, view._ww_rounds_proposal, action[1])
            view.feedback = ""
        except life.medicine.MedicineError as error:
            view.feedback = str(error)
    view.draw(focus=action)
    return True
