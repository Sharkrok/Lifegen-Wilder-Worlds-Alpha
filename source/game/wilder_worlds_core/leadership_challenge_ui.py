from . import leadership_challenge as challenge
from .hearing_jurisdiction import current_group

MODES = ("leadership", "challenge_preview", "challenge_record", "challenge_reply")


def public_reasons(tally):
    lines = []
    for item in tally.get("objections", ()):
        if (item.get("public") is not True or item.get("group") != tally["group"]
                or item.get("leader") != tally["leader"] or not item.get("summary")):
            continue
        label = "Objection" if item["severity"] > 0 else "In defense"
        lines.append(f"{label} · {item['summary']}")
    if not lines:
        return "No public incidents are on record. Clanmates can still judge their own experiences."
    return "\n".join(lines)


def record_text(row):
    tally = row["tally"]
    lines = [
        f"{row['names'][row['proposer']]} challenged {row['names'][row['leader']]}",
        "Latest Clan vote",
        f"{tally['supporters']} of {len(tally['members'])} support removal. "
        f"The motion needs {tally['required']}. Individual votes are private.",
        public_reasons(tally),
    ]
    if row["recusals"]:
        lines.append("Stood aside because of kinship · " + ", ".join(
            row["names"].get(key, "A medicine cat") for key in row["recusals"]))
    if row["stage"] == "awaiting_gathering":
        lines.append("The Clan is waiting for the other leaders to hear the motion at a Gathering.")
    elif row["stage"] == "failed" and len(row["events"]) == 1:
        lines.append("The Clan and its medicine cats didn’t give enough support. You can try again in three moons.")
    lines.extend(event["text"] for event in row["events"][1:])
    return "\n\n".join(lines)


def draw_reply(window, accounts):
    from . import clan_customs as code

    window.button((25, 415, 205, 30), "Back to motion", "leadership_record", window.source)
    if not accounts:
        window.text((20, 55, 650, 100), "There’s no one to speak with about this motion right now.")
        return
    window.pages_by_view.setdefault(window.mode, 0)
    account, = window.page_rows(accounts, 1) if len(accounts) > 1 else accounts
    entry = account["entry"]
    name = account["name"]
    age = challenge.tick(window.game) - entry["week"]
    when = "This week" if not age else "Last week" if age == 1 else f"{age} weeks ago"
    lines = [
        f"Between you and {name}",
        f"{when} · {code.RULES[entry['rule']][0]}",
        code.breach_text(entry),
        f"{name} said, “{code._REACTIONS[entry['rule'], False]}”",
    ]
    if "reply" in entry:
        reply = entry["reply"]
        lines.append("You apologized." if reply["choice"] == "apology" else "You explained yourself.")
        lines.append(f"{name} replied, “{reply['words']}”")
    elif account["available"]:
        lines.append("This stays between you two. They can still disagree with you when the Clan votes again.")
        for x, label, choice in ((25, "Apologize", "apology"), (350, "Explain yourself", "explain")):
            window.button((x, 356, 315, 30), label, "leadership_answer",
                          (window.source, account["key"], choice))
    else:
        lines.append("Try again when you’re both in camp.")
    window.text((20, 55, 650, 291), "\n\n".join(lines))


def draw(window):
    from scripts.cat.cats import Cat

    game, actor = window.game, window.actor
    data = challenge.read(game)
    group = current_group(actor, game.clan)
    if window.mode == "leadership":
        window.pages_by_view.setdefault("leadership", 0)
        reason = challenge.unavailable(actor, Cat, game, data)
        rows = [row for row in reversed(data["motions"]) if row["group"] == group]
        defending = any(r["leader"] == actor.ID and r["stage"] in challenge.ACTIVE for r in rows)
        if defending:
            reason = "Your leadership is being challenged. Open the motion to see what the Clan heard and whether there’s anyone you can talk to privately."
        window.text(
            (20, 55, 650, 100),
            reason
            or "You may bring a formal motion. Removal needs three quarters of the Clan, the required medicine cats, "
            "and all the other leaders. Opening this page does not start a vote.",
        )
        if not reason:
            window.button((35, 163, 620, 30), "Review a new motion", "leadership_preview")
        if not rows:
            window.text(
                (20, 220, 650, 160),
                "There are no recorded leadership challenges in your current Clan.",
            )
        for index, row in enumerate(window.page_rows(rows, 3) if len(rows) > 3 else rows):
            label = f"{row['names'][row['leader']]} — {row['stage'].replace('_', ' ')}"
            from scripts.events_module.text_adjust import shorten_text_to_fit

            window.button(
                (35, 235 + index * 52, 620, 30),
                shorten_text_to_fit(label, 580, 16, font_type="clangen"),
                "leadership_record",
                row["id"],
                tooltip=label,
            )
    elif window.mode == "challenge_preview":
        source = window.source
        leader = Cat.all_cats[source["tally"]["leader"]]
        deputy = Cat.all_cats[source["deputy"]]
        window.text(
            (20, 55, 650, 340),
            f"Bring a leadership challenge against {leader.name}?\n\n"
            f"The motion requires {source['tally']['required']} of {len(source['tally']['members'])} Clan members, "
            "including the full medicine cats who can judge impartially. The deputy cannot initiate this motion.\n\n"
            f"{public_reasons(source['tally'])}\n\n"
            f"If the other leaders agree at a Gathering, the medicine cats will ask StarClan to pass the remaining lives to {deputy.name}. "
            "If the motion fails, the Clan must wait three moons to try again.",
        )
        window.button((25, 415, 315, 30), "Bring the motion", "leadership_start")
        window.button((350, 415, 315, 30), "Back", "leadership")
    else:
        row = next(
            (item for item in data["motions"] if item["id"] == window.source), None
        )
        if row is None or row["group"] != group:
            raise ValueError("This challenge does not belong to your current Clan.")
        accounts = challenge.private_accounts(actor, Cat, game, row)
        if window.mode == "challenge_reply":
            draw_reply(window, accounts)
            return
        window.text((20, 55, 650, 340), record_text(row))
        window.button((25, 415, 315, 30), "Leadership motions", "leadership")
        if accounts:
            window.button((350, 415, 315, 30), "Talk in private", "leadership_reply", row["id"])
        elif (
            row["stage"] in challenge.ACTIVE
            and str(actor.status.rank) == "medicine cat"
            and str(actor.ID) not in row["recusals"]
            and row["leader"] in Cat.all_cats
            and challenge._public_kin(actor, Cat.all_cats[row["leader"]])
        ):
            window.button(
                (350, 415, 315, 30),
                "Stand aside: kinship",
                "leadership_recuse",
                row["id"],
            )


def act(window, action, arg):
    if not action.startswith("leadership"):
        return False
    from scripts.cat.cats import Cat

    if action == "leadership":
        window.mode = "leadership"
        window.source = None
    elif action == "leadership_preview":
        window.source = challenge.preview(window.actor, Cat, window.game)
        window.mode = "challenge_preview"
    elif action == "leadership_start":
        if window.mode != "challenge_preview" or not isinstance(window.source, dict):
            raise ValueError("Review the motion before bringing it to the Clan.")
        row = challenge.start(window.actor, Cat, window.game, window.source)
        window.changed()
        window.mode, window.source = "challenge_record", row["id"]
    elif action == "leadership_record":
        window.mode, window.source = "challenge_record", arg
    elif action == "leadership_reply":
        if window.mode != "challenge_record" or window.source != arg:
            raise ValueError("Open the motion again before speaking with a Clanmate.")
        window.mode = "challenge_reply"
        window.pages_by_view[window.mode] = 0
    elif action == "leadership_answer":
        if window.mode != "challenge_reply" or window.source != arg[0]:
            raise ValueError("Review this conversation again first.")
        challenge.answer(window.actor, Cat, window.game, *arg)
        window.changed()
    elif action == "leadership_recuse":
        challenge.recuse(window.actor, Cat, window.game, arg)
        window.changed()
    else:
        raise ValueError("This leadership action is unavailable.")
    window.notice = ""
    window.draw()
    return True
