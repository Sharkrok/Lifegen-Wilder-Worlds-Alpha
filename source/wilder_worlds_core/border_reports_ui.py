from html import escape
from . import border_reports as reports, feature_ui as ui


def date(tick):
    moon, week = divmod(tick, 4)
    return f"Moon {moon}, Week {week + 1}"


def draw(view, focus=None):
    left = ui.panel(view, (20, 234, 210, 274))
    right = ui.panel(view, (242, 234, 438, 274))
    view.widgets.extend((left, right))
    view._ww_border_selected = None
    view._ww_border_responses = {}
    view._ww_border_followup = None
    actor = view.game.clan.your_cat
    context = [actor]
    try:
        rows = reports.entries(view.owner, view.game)
        selected = getattr(view, "border_key", None)
        if selected not in {row["key"] for row in rows}:
            selected = rows[0]["key"] if rows else None
        view.border_key = selected
        listing = ui.scroll(left, (8, 8, 194, 255), max(255, len(rows) * 78))
        view.widgets.append(listing)
        for n, row in enumerate(rows):
            record = row["memory"] or row["shown"]
            reporter = view.owner.all_cats[record["reporter"]]
            label = (
                ("Your account" if reporter is actor else str(reporter.name))
                + " • "
                + date(record["source"]["incident"]["tick"])
            )
            button = ui.button(
                listing,
                (3, n * 78, 170, 32),
                ui.fitted(label, 154),
                selected=row["key"] == selected,
                tooltip=label,
            )
            view.widgets.append(button)
            view.actions[button] = ("border_select", row["key"])
            state = (
                "Not yet shared"
                if row["shown"] is not None and reporter is actor
                else "Account offered"
                if row["shown"] is not None
                else "Response heard"
                if row["memory"]["decision"]
                else "Report heard"
            )
            view.text(listing, (7, n * 78 + 34, 164, 38), escape(state), small=True)
            if row["key"] == selected:
                view._ww_border_selected = row
        current = view._ww_border_selected
        title = "Border accounts"
        body = (
            "Report a border incident you witnessed, or hear a willing witness if you hold office. "
            "A confidence stays private until you choose to share it. Only cats actually present receive an announcement."
        )
        if current:
            record = current["memory"] or current["shown"]
            source = record["source"]
            officer = view.owner.all_cats[record["officer"]]
            reporter = view.owner.all_cats[record["reporter"]]
            context.extend((officer, reporter))
            if current["memory"] is None:
                if reporter is actor:
                    title = (
                        "Give your account"
                        if officer is not actor
                        else "Review your account as an officer"
                    )
                    body = "<b>To " + escape(str(officer.name)) + "</b><br><br>"
                    body += escape(
                        reports.facts.opening(source, reporter, view.owner)
                    ).replace("\n", "<br>")
                    if source["mode"] == "confidence":
                        body += "<br><br><b>This reveals a private confidence.</b> You are reporting what you were told. "
                        body += (
                            "You promised to keep it private. "
                            if source.get("promised")
                            else ""
                        )
                        body += "The original speaker can react if they actually learn that you disclosed it."
                    elif source["mode"] == "office":
                        body += "<br><br>The earlier reporter and original source remain named. Relaying this does not make you an eyewitness."
                    if officer is not actor:
                        body += "<br><br>This speaks to the named officer. An officer may warn camp about a reported attack; ordinary accounts remain private unless disclosed."
                    label = (
                        "Give the report"
                        if officer is not actor
                        else "Record this account"
                    )
                else:
                    title = "An account is offered"
                    body = (
                        escape(str(reporter.name))
                        + " wants to speak with you about a border incident. Hear the account before deciding how to respond."
                    )
                    label = "Hear " + str(reporter.name)
                view.button((20, 518, 660, 32), label, ("border_hear",))
            else:
                title = "Border report • " + date(record["tick"])
                body = escape(record["text"]).replace("\n", "<br>")
                context.extend(
                    view.owner.all_cats[i]
                    for i in reports.facts.described(source)
                    if i in view.owner.all_cats
                )
                decision = record["decision"]
                if decision:
                    response = record.get("later_reply", {}).get(
                        "text", decision["text"]
                    )
                    body += "<br><br><b>Response heard</b><br>" + escape(
                        response
                    ).replace("\n", "<br>")
                elif record["officer"] == actor.ID:
                    choices = reports.response_choices(record, view.owner, view.game)
                    for n, (key, label) in enumerate(choices):
                        expected = reports.response_snapshot(
                            record, key, view.owner, view.game
                        )
                        view._ww_border_responses[key] = expected
                        audience = ", ".join(expected["names"])
                        view.button(
                            (20 + n * 225, 518, 210, 32),
                            label,
                            ("border_respond", key),
                            tooltip="Cats who will hear this response: " + audience,
                        )
                    body += "<br><br>Keep it within this discussion, speak to the hunter if available, or address cats currently in camp. "
                    body += "A public warning identifies the reporter and preserves whether the source was firsthand or relayed."
                    if not any(key == "announce" for key, _ in choices):
                        body += "<br><br>The leader is available. Bring the account to them before making a camp announcement."
                else:
                    body += "<br><br>You have not heard a response to this report yet."
                    try:
                        expected = reports.followup_snapshot(
                            record, view.owner, view.game
                        )
                    except ValueError:
                        expected = None
                    if expected is not None:
                        view._ww_border_followup = expected
                        view.button(
                            (20, 518, 660, 32),
                            "Ask " + str(officer.name) + " about the response",
                            ("border_followup",),
                        )
        if view.notice:
            body += "<br><br><b>" + escape(view.notice) + "</b>"
    except ValueError as error:
        title = "Border accounts unavailable"
        body = escape(str(error))
        current = None
    view.text(right, (14, 8, 410, 38), "<b>" + escape(title) + "</b>")
    view.details = view.text(right, (14, 49, 410, 207), body)
    from .name_cards import set_context

    set_context(
        view.details, list({cat.ID: cat for cat in context}.values()), whole=False
    )
    view.button((20, 567, 200, 36), "Expedition reports", ("mode", "reports"))
    view.button((230, 567, 220, 36), "Consultations", ("mode", "counsel"))
    view.button((460, 567, 220, 36), "Close", ("close",))
    view.text(
        view,
        (22, 609, 650, 22),
        "Opening this list shares nothing. Reports retain their actual source.",
        small=True,
        centered=True,
    )
    ui.focus(view.actions, focus, fallback=("mode", "border"))


def handle(view, action):
    current = getattr(view, "_ww_border_selected", None)
    if action[0] == "border_select":
        view.border_key = action[1]
        view.notice = ""
    elif action[0] == "border_hear":
        if current is None or current["shown"] is None:
            raise ValueError("Choose an account that has not been heard.")
        row = reports.begin(view.owner, view.game, current["shown"])
        view.border_key = row["id"]
        view.notice = "The named officer has heard the account."
    elif action[0] == "border_respond":
        if current is None or current["memory"] is None:
            raise ValueError("Hear the source before responding.")
        expected = view._ww_border_responses.get(action[1])
        if expected is None:
            raise ValueError("Review the available responses again.")
        reports.respond(view.owner, view.game, current["key"], action[1], expected)
        view.notice = ""
    elif action[0] == "border_followup":
        if current is None or view._ww_border_followup is None:
            raise ValueError("Review the available officer again.")
        view.notice = reports.followup(
            view.owner, view.game, current["key"], view._ww_border_followup
        )
    view.draw()
