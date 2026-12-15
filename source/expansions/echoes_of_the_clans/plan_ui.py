from html import escape

from wilder_worlds_core import feature_ui as ui
from .state import read
from .patrol_agendas import KEY, LABELS, options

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
    ui.text(
        left, (12, 206, 174, 64), "<b>Arrange a report</b><br>For a later Gathering"
    )
    for n, kind in enumerate(LABELS):
        enabled = any(row[0] == kind for row in choices)
        button = ui.button(
            left, (10, 284 + n * 40, 178, 32), LABELS[kind], enabled=enabled
        )
        if enabled:
            title = next(row[1] for row in choices if row[0] == kind)
            button.set_tooltip(title)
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
        text += "<br><br><b>Responsible official</b><br>" + escape(
            row["coordinator"]["name"]
        )
        text += "<br><br><b>Request</b><br>" + escape("Please " + row["task"] + ".")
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
            text += "<br><br><b>Next step</b><br>Bring a returning " + escape(
                LABELS[row["kind"]].lower()
            )
            text += " to one of the next two Gatherings. "
            text += (
                "Your normal patrol can provide the report. You can review planned groups in This week."
                if "the-warriors-path" in game._wilder_worlds_runtime.selected
                else "Your normal patrol can provide the report."
            )
    if not rows:
        text = {
            "open": "No patrol reports are currently requested.",
            "received": "No requested reports have been shared yet.",
            "unconfirmed": "No requests have ended without a confirmed report.",
        }[selected]
    if choices:
        text += "<br><br>As a Clan official, choose a report to arrange with the other delegation. The responsible official will follow up at a later Gathering."
    elif not any(row["status"] == "open" for row in plans):
        text += "<br><br>New requests need a Clan official from each delegation and a seasonal topic that has not been discussed recently."
    scene["body_rect"] = (238, 192, 492, 376)
    scene["body_text"] = ui.text(right, (14, 70, 492, 376), text)
