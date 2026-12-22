from html import escape
from .archive import date_label
from .records import require


from wilder_worlds_core.personal_knowledge_ui import render_experiences


# Older saves validate the original report summaries word for word. Render
# the remembered reaction from the recorded kind, never from today's trust.
_REPLIES = {
    "named": (
        "Wait, you mean me? Tell me exactly what you saw. Then let me have my say.",
        "I heard my name. What did you see, {speaker}? I’d like a chance to answer.",
        "Hang on, {speaker}. If this is about me, I want to hear it from the beginning.",
    ),
    "supportive": (
        "I believe you, {speaker}. Want a second pair of eyes?",
        "I’m glad you told me. We can look into it together if you like.",
        "You don’t have to work this out alone. Where should we start?",
    ),
    "skeptical": (
        "That’s a lot to take on your word, {speaker}. What can I check for myself?",
        "Did anyone else see it? I’d like to hear what they have to say.",
        "I’ve heard your side. Give me something I can see with my own eyes.",
    ),
    "cautious": (
        "Give me a moment, {speaker}. Is there anything we could check together?",
        "What was the first thing you noticed? Let’s start there.",
        "I don’t know what to make of that yet. Who else might know something?",
    ),
}

_TOGETHER = {
    "named": "want a chance to tell their side, too.",
    "supportive": "offer to look into it together.",
    "skeptical": "want more than one cat’s word for it.",
    "cautious": "ask how they could check what happened.",
}


def spoken_replies(row):
    groups = {}
    for reply in row.get("responses", ()):
        groups.setdefault(reply["kind"], []).append(row["recipient_names"][reply["listener"]])
    for kind, names in groups.items():
        lines = _REPLIES[kind]
        line = lines[int(row["id"][:8], 16) % len(lines)].format(speaker=row["speaker_name"])
        if len(names) == 1:
            yield names[0] + " says, “" + line + "”"
        else:
            yield ", ".join(names[:-1]) + " and " + names[-1] + " " + _TOGETHER[kind]


def report(row, viewer, *, just_shared=False):
    when = date_label(row["tick"] // 4, row["tick"])
    if viewer == row["speaker"]:
        heading = "You shared an observation with " + ", ".join(
            row["recipient_names"][key] for key in row["recipients"]
        )
    else:
        heading = "Report from " + row["speaker_name"]
    replies = [escape(text) for text in spoken_replies(row)]
    details = [
        "<b>" + escape(heading) + "</b> - " + when,
        "First noticed " + date_label(row["discovered_moon"], row.get("discovered_tick"))
        + "<br>" + escape(row["description"]),
    ]
    return "<br><br>".join(replies + details if just_shared else details + replies)


def render(state, viewer, moon, *, tick=None, show_empty=True, just_shared=None):
    viewer = str(viewer)
    found = {}
    arcs = [*state["completed"], *([state["active"]] if state["active"] else [])]
    for arc in arcs:
        for row in arc.get("knowledge", []):
            if row.get("observer") != viewer or row.get("private") is not True:
                continue
            require(
                isinstance(row.get("key"), str)
                and bool(row["key"])
                and isinstance(row.get("description"), str)
                and bool(row["description"])
                and type(row.get("moon")) is int
                and arc["started"] <= row["moon"] <= moon,
                "personal discovery",
            )
            label = date_label(row["moon"], row.get("ww_tick"))
            value = (
                row["moon"],
                row.get("ww_tick"),
                arc["quest"]["title"],
                row["description"],
                label,
            )
            key = (arc["id"], row["key"])
            require(
                key not in found or found[key] == value,
                "conflicting personal discovery",
            )
            found[key] = value
    lines = [
        "What you’ve seen and heard stays private until you choose to tell someone."
    ]
    if not found and show_empty:
        lines.append("You have no recorded private discoveries.")
    for observed_moon, observed_tick, title, description, label in sorted(
        found.values(),
        key=lambda value: (
            value[0],
            value[1] if value[1] is not None else value[0] * 4,
        ),
        reverse=True,
    ):
        lines.append(
            "<b>" + escape(title) + "</b> - " + label + "<br>" + escape(description)
        )
    from .knowledge_sharing import validate, FIELD

    validate(state, moon, tick=tick)
    visible = [
        row
        for row in state.get(FIELD, [])
        if viewer in row["recipients"] or viewer == row["speaker"]
    ]
    previous = []
    for row in reversed(visible):
        if row["id"] == just_shared and viewer == row["speaker"]:
            lines.insert(0, report(row, viewer, just_shared=True))
        else:
            previous.append(report(row, viewer))
    if previous:
        lines.append("<b>Shared reports</b>")
        lines.extend(previous)
    return "<br><br>".join(lines)
