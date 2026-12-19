from html import escape
from . import leader_counsel as counsel, feature_ui as ui
from . import leader_followup as followup


def updates(view, memory, body):

    now = counsel.news.tick(view.game)
    past = memory.get("followups", [])
    for row in past:
        moon, week = divmod(row["source"]["tick"], 4)
        body += f"<br><br><b>Follow-up: moon {moon}, week {week + 1}</b><br>" + escape(
            row["text"]
        )
        if row["reply_text"]:
            body += "<br><br>" + escape(row["reply_text"])
    if memory["source"]["tick"] == now:
        return body
    if (
        memory["source"]["issuer"] != view.game.clan.your_cat.ID
        and memory["reply"] is None
    ):
        return (
            body
            + "<br><br>You can answer the earlier decision before continuing with a fresh update."
        )
    if past and past[-1]["source"]["tick"] == now:
        latest = past[-1]
        if latest["reply"] is None:
            for n, (key, label) in enumerate(followup.replies(latest)):
                view.button(
                    (20 + n * 340, 518, 320, 32),
                    label,
                    ("counsel_update_reply", latest["source"]["uid"], key),
                )
        else:
            body += "<br><br>You have heard and answered this week’s update."
        return body
    try:
        shown = followup.proposal(memory, view.owner, view.game)
    except ValueError as error:
        return body + "<br><br><b>Follow-up</b><br>" + escape(str(error))
    view._ww_counsel_update = shown
    view.button(
        (20, 518, 660, 32), "Ask how things stand now", ("counsel_update_begin",)
    )
    return (
        body
        + "<br><br>An update is available from the cats involved. Asking for it does not change the Clan’s priority."
    )


def draw(view, focus=None):
    left = ui.panel(view, (20, 234, 210, 274))
    right = ui.panel(view, (242, 234, 438, 274))
    view.widgets.extend((left, right))
    view._ww_counsel_selected = None
    view._ww_counsel_update = None
    try:
        rows = counsel.entries(view.owner, view.game)
        selected = getattr(view, "counsel_key", None)
        if selected not in {row["key"] for row in rows}:
            selected = rows[0]["key"] if rows else None
        view.counsel_key = selected
        listing = ui.scroll(left, (8, 8, 194, 255), max(255, len(rows) * 72))
        view.widgets.append(listing)
        for n, row in enumerate(rows):
            widget = ui.button(
                listing,
                (3, n * 72, 170, 32),
                ui.fitted(row["title"], 154),
                selected=row["key"] == selected,
                tooltip=row["title"],
            )
            view.widgets.append(widget)
            view.actions[widget] = ("counsel_select", row["key"])
            memory = row["memory"]
            state = (
                "Available report"
                if memory is None
                else "Decision recorded"
                if memory["stage"] == "decided"
                else "Report heard"
            )
            if (
                memory
                and memory.get("followups")
                and memory["followups"][-1]["source"]["tick"]
                == counsel.news.tick(view.game)
            ):
                state = "Update heard this week"
            view.text(listing, (7, n * 72 + 34, 164, 34), escape(state), small=True)
            if row["key"] == selected:
                view._ww_counsel_selected = row
        current = view._ww_counsel_selected
        title = current["title"] if current else "No current consultation"
        body = (
            "A present officer or healer can discuss the Clan’s actual food or care needs. "
            "A medicine cat can bring a case report; a leader can hear it and decide a priority. "
            "Routine patrol coverage and expedition follow-ups keep their own crew and time."
        )
        if current:
            memory = current["memory"]
            source = memory["source"] if memory else current["proposal"]
            if memory is None:
                actor = view.game.clan.your_cat
                people = [source["names"][i] for i in source["crew"] if i != actor.ID]
                body = (
                    escape(", ".join(people))
                    + " "
                    + ("is" if len(people) == 1 else "are")
                    + " available for a discussion. Hear the report before deciding what to do."
                )
                if source["kind"] == "care" and source["reporter"] == actor.ID:
                    body += " You can describe the current care needs from your medicine work."
                view.button((20, 518, 660, 32), "Hear the report", ("counsel_begin",))
            else:
                body = escape(memory["text"]).replace("\n", "<br>")
                if source["food"] is not None:
                    supply = source["food"]
                    body += "<br><br><b>Food supply at the briefing</b><br>" + escape(
                        f"Available food value: {supply['stock']:g}. Estimated weekly ration: {supply['weekly_need']:g}. Larger prey feeds more cats than smaller prey."
                    )
                if memory.get("reply_text"):
                    body += "<br><br>" + escape(memory["reply_text"])
                if memory["stage"] == "briefed":
                    if current["proposal"] != source:
                        body += "<br><br><b>The situation has changed.</b> Hear the current report before choosing a priority."
                        if current["proposal"] is not None:
                            view.button(
                                (20, 518, 660, 32),
                                "Hear the updated report",
                                ("counsel_begin",),
                            )
                    else:
                        options = counsel.choices(memory, view.owner, view.game)
                        for n, (key, label) in enumerate(options):
                            width = 320 if len(options) > 1 else 660
                            view.button(
                                (20 + n * 340, 518, width, 32),
                                label,
                                ("counsel_decide", key),
                            )
                        body += "<br><br>Your choice sets or confirms a Clan priority. "
                        body += (
                            escape(source["names"][source["issuer"]])
                            + " decides the request. "
                            if source["issuer"] != view.game.clan.your_cat.ID
                            else ""
                        )
                        body += "Existing orders can prevent a change this week."
                elif (
                    source["issuer"] != view.game.clan.your_cat.ID
                    and memory["reply"] is None
                ):
                    for n, (key, label) in enumerate(
                        (
                            ("thanks", "Thank them"),
                            ("understood", "Acknowledge the decision"),
                            ("concern", "Explain your concern"),
                        )
                    ):
                        view.button(
                            (20 + n * 225, 518, 210, 32), label, ("counsel_reply", key)
                        )
                decision = memory.get("decision")
                if decision:
                    label = decision["after_label"]
                    body += (
                        "<br><br><b>Recorded priority</b>: "
                        + escape(label[:1].upper() + label[1:])
                        + "."
                    )
                    body = updates(view, memory, body)
                if source["tick"] != counsel.news.tick(view.game):
                    moon, week = divmod(source["tick"], 4)
                    body = (
                        f"<i>Discussion from moon {moon}, week {week + 1}.</i><br><br>"
                        + body
                    )
        if view.notice:
            body += "<br><br><b>" + escape(view.notice) + "</b>"
    except ValueError as error:
        title = "Consultation unavailable"
        body = escape(str(error))
        current = None
    view.text(right, (14, 8, 410, 38), "<b>" + escape(title) + "</b>")
    view.details = view.text(right, (14, 49, 410, 207), body)
    if current:
        source = (current["memory"] or {}).get("source") or current["proposal"]
        from .name_cards import set_context

        set_context(
            view.details,
            [
                view.owner.all_cats[i]
                for i in source["names"]
                if i in view.owner.all_cats
            ],
            whole=False,
        )
    view.button((20, 567, 200, 36), "Expedition reports", ("mode", "reports"))
    view.button((230, 567, 220, 36), "Warriors’ den", ("counsel_focus",))
    view.button((460, 567, 220, 36), "Close", ("close",))
    view.text(
        view,
        (22, 609, 650, 22),
        "Hearing a report does not set a priority. One decision per concern each week.",
        small=True,
        centered=True,
    )
    ui.focus(view.actions, focus, fallback=("mode", "counsel"))


def handle(view, action):
    current = getattr(view, "_ww_counsel_selected", None)
    if action[0] == "counsel_select":
        view.counsel_key = action[1]
        view.notice = ""
    elif action[0] == "counsel_focus":
        from scripts.screens.enums import GameScreen

        view.kill()
        view.screen.change_screen(GameScreen.WARRIOR_DEN)
        return
    elif action[0] == "counsel_begin":
        if current is None or current["proposal"] is None:
            raise ValueError("There is no current report to hear.")
        counsel.begin(view.owner, view.game, current["proposal"])
        view.notice = ""
    elif action[0] == "counsel_decide":
        if current is None:
            raise ValueError("Select a current consultation.")
        counsel.decide(view.owner, view.game, current["key"], action[1])
        view.notice = ""
    elif action[0] == "counsel_reply":
        if current is None:
            raise ValueError("Select the discussion you want to answer.")
        counsel.reply(view.owner, view.game, current["key"], action[1])
        view.notice = ""
    elif action[0] == "counsel_update_begin":
        shown = getattr(view, "_ww_counsel_update", None)
        if current is None or shown is None:
            raise ValueError("Select an available update to hear.")
        followup.hear(view.owner, view.game, current["key"], shown)
        view.notice = ""
    elif action[0] == "counsel_update_reply":
        if current is None:
            raise ValueError("Select the update you want to answer.")
        followup.reply(view.owner, view.game, current["key"], action[1], action[2])
        view.notice = ""
    view.draw()
