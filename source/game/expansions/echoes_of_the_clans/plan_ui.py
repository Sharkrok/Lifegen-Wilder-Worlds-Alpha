from wilder_worlds_core.clan_foundation import calendar_moon
from html import escape

from wilder_worlds_core import feature_ui as ui
from .state import read
from .patrol_agendas import KEY, LABELS, deadline, options, question

FILTERS = {
    "open": "Open requests",
    "received": "Reports received",
    "unconfirmed": "Unconfirmed",
}


def draw(game, scene):
    from scripts.cat.cats import Cat

    report = scene["report"]
    left = ui.panel(scene["window"], (14, 122, 198, 458))
    right = ui.panel(scene["window"], (224, 122, 520, 458))
    selected = scene.get("plan_filter", "open")
    if selected not in FILTERS:
        selected = "open"
    scene["plan_filter"] = selected
    scene["plan_buttons"] = {}
    scene["plan_filters"] = {}
    plans = (read(game) or {}).get(KEY, ())
    ui.text(left, (12, 8, 174, 32), "<b>Plans and reports</b>")
    for n, (key, label) in enumerate(FILTERS.items()):
        count = sum(row["status"] == key for row in plans)
        caption = f"{label} ({count})"
        button = ui.button(
            left,
            (10, 47 + n * 40, 178, 32),
            ui.fitted(caption, 156),
            selected=key == selected,
            tooltip=caption,
        )
        scene["plan_filters"][id(button)] = key
        scene["plan_buttons"][key] = button
    choices = options(Cat, game, report)
    if choices:
        ui.text(left, (12, 206, 174, 64), "<b>Arrange a report</b><br>For a later Gathering")
    for n, (kind, _, partner) in enumerate(choices):
        topic = question(game, report, kind, partner=partner)
        button = ui.button(
            left, (10, 284 + n * 40, 178, 32), LABELS[kind],
            tooltip=(
                f"{report['labels'][partner]} asks: {topic} "
                f"Send the patrol by moon {calendar_moon(game.clan, report['moon'] + 2)}."
            ),
        )
        scene["actions"][id(button)] = ("choose-patrol-agenda", (kind,))
        scene["plan_buttons"]["request_" + kind] = button
    ui.text(right, (14, 8, 492, 54), "<b>" + FILTERS[selected] + "</b>")
    rows = sorted(
        (row for row in plans if row["status"] == selected),
        key=lambda row: row["created_tick"],
        reverse=True,
    )
    text = ""
    for row in rows:
        text += ("<br><br>" if text else "") + "<b>" + escape(row["title"]) + "</b><br>"
        text += escape(
            row["clan"] + " and " + row["partner_clan"] + " • " + row["context"]
        )
        text += "<br><br>" + escape(
            f"{row['requester']['name']} asked {row['official']['name']} "
            f"in moon {calendar_moon(game.clan, row['created_tick'] // 4)}."
        )
        text += "<br>" + escape(row.get("question") or "Please " + row["task"] + ".")
        text += "<br><br><b>Patrol contact</b><br>" + escape(row["coordinator"]["name"])
        if selected == "received":
            text += "<br><br><b>Report shared</b><br>" + escape(row["receipt"]["text"])
        elif selected == "unconfirmed":
            text += "<br><br>" + escape(
                row.get(
                    "closed_reason",
                    "No matching returning patrol report was brought to the Gathering within two moons.",
                )
            )
        else:
            text += "<br><br><b>Next step</b><br>"
            if game.clan.age <= row["due_moon"]:
                text += escape(deadline(row, game.clan))
                if "scout_report" in row:
                    text += " Pick that spot on the patrol map."
                else:
                    text += " A regular patrol counts."
                if "the-warriors-path" in game._wilder_worlds_runtime.selected:
                    text += " Check This week to see who's going out."
            else:
                text += f"Only patrols sent by moon {calendar_moon(game.clan, row['due_moon'])} count."
            text += " The Clans will share any reports the next time they meet."
    if not rows:
        text = {
            "open": "No patrol reports are currently requested.",
            "received": "No requested reports have been shared yet.",
            "unconfirmed": "No requests have ended without a confirmed report.",
        }[selected]
    if choices:
        text += "<br><br>Choose a report to bring back. Hover over a button to see what the other Clan wants to know."
    elif not any(row["status"] == "open" for row in plans):
        text += "<br><br>Only attending leaders and deputies can make plans. Both Clans need someone there, and they won't ask the same question twice in a season."
    scene["body_rect"] = (238, 192, 492, 376)
    scene["body_text"] = ui.text(right, (14, 70, 492, 376), text)
