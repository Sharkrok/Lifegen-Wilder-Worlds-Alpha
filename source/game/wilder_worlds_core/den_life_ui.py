from html import escape
from . import den_life, feature_ui as ui, medicine_knowledge as medicine


def draw(view, reading, focus):
    from .name_cards import set_context

    view.list_choices = set()
    view.list_panel = view.search = view.search_frame = None
    left = ui.panel(view.window, (20, 132, 211, 450))
    right = ui.panel(view.window, (243, 132, 437, 450))
    view.widgets.extend((left, right))
    view.text((10, 8, 188, 35), "<b>In the den</b>", container=left)
    actor = view.game.clan.your_cat
    view.den_case = None
    history = []
    ids = []
    body = ""
    top = 9
    try:
        options, reason = den_life.cases(view.owner, view.game, patient_id=getattr(view, "den_patient", None))
        history = den_life.notes(actor)
        now = medicine.stamp(view.game).tick
        done = history and history[-1]["tick"] == now
        for n, row in enumerate(options):
            view.control((10, 44 + n * 38, 190, 32), row["title"], ("den_select", row["kind"]),
                         selected=row["kind"] == getattr(view, "den_topic", options[0]["kind"]), container=left)
        if history:
            view.control((10, 393, 190, 32), "Recent memories", ("den_select", "past"), container=left)
        if history and getattr(view, "den_topic", "") == "past":
            ids = [r["other"] for r in history if r.get("other")]
            body = "<b>Recent memories</b><br><br>" + "<br><br>".join(
                f"<b>{escape(r['title'])}</b><br>{escape(r['scene'])}<br>{escape(r['text'])}" for r in reversed(history))
        elif done:
            row = history[-1]
            body = f"<b>{escape(row['title'])}</b><br><br>{escape(row['scene'])}<br><br>{escape(row['text'])}"
            if row.get("practice"):
                body += "<br><br>" + escape(row["practice"])
            body += "<br><br><i>You can make another choice next week.</i>"
            ids = [row.get("other")]
            if row.get("herb"):
                view.control((18, 382, 400, 34), "Open herb guide", ("den_herb", row["herb"]), container=right)
        elif options:
            row = next((r for r in options if r["kind"] == getattr(view, "den_topic", None)), options[0])
            view.den_case = row
            ids = [row["other"]]
            body = f"<b>{escape(row['title'])}</b><br><br>{escape(row['scene'])}"
            if row.get("condition"):
                index, count, before, after = row["browse"]
                if count > 1:
                    top = 53
                    view.control((14, 10, 121, 32), "Previous", ("den_patient", before), container=right)
                    view.text((146, 9, 138, 35), f"Patient {index + 1} of {count}", container=right)
                    view.control((293, 10, 125, 32), "Next", ("den_patient", after), container=right)
                body += "<br><br><b>Under care</b>  " + escape(row["condition"]) + "<br><i>Visit Rounds or Treatments for clinical care.</i>"
            if row["kind"] in ("mentor", "pupil"):
                who = "You and your apprentice" if row["kind"] == "pupil" else "You"
                lesson = escape(row["answers"][0][0])
                body += f"<br><br><i>{who} can earn practice by choosing “{lesson}”.</i>"
            if row["kind"] == "stores":
                body += "<br><br><i>Reviewing stores earns practice. To gather herbs, send a patrol separately.</i>"
            for index, (label, _) in enumerate(row["answers"]):
                view.control((18, 335 + index * 48, 400, 34), label, ("den_answer", index), container=right)
        else:
            body = escape(reason)
    except ValueError as error:
        body = escape(str(error))
    if getattr(view, "den_topic", None) != "past" and ids and (cat := view.owner.all_cats.get(ids[0])) and not cat.dead and not cat.faded:
        import pygame
        from pygame_gui.elements import UIImage
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from .name_cards import bind_sprite

        rect = ui_scale(pygame.Rect(67, 276, 76, 76))
        portrait = UIImage(rect, pygame.transform.scale(cat.sprite, rect.size), manager=MANAGER, container=left)
        bind_sprite(portrait, cat)
        view.widgets.append(portrait)
        name = ui.text(left, (10, 352, 190, 34), escape(ui.fitted(cat.name, 174)), centered=True)
        view.widgets.append(name)
        set_context(name, (cat,))
    if view.feedback:
        body = escape(view.feedback) + "<br><br>" + body
    view.body = view.text((14, top, 407, (319 if view.den_case else 371) - top), body, container=right)
    set_context(view.body, (view.owner.all_cats[i] for i in ids if i in view.owner.all_cats), whole=False)
    if reading is not None:
        from integration.core_features.journal_ui import restore_reading_position
        restore_reading_position(view.body, reading)
    view.control((20, 594, 170, 32), "Close", ("close",))
    view.text((206, 594, 474, 34), "Choose one moment each week. This uses no outing slot.", small=True)
    if focus:
        ui.focus(view.actions, focus, fallback=("close",))
