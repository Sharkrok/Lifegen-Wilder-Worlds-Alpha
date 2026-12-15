from . import leadership_challenge as challenge
from .hearing_jurisdiction import current_group

MODES = ("leadership", "challenge_preview", "challenge_record")


def draw(window):
    from scripts.cat.cats import Cat

    game, actor = window.game, window.actor
    data = challenge.read(game)
    group = current_group(actor, game.clan)
    if window.mode == "leadership":
        window.pages_by_view.setdefault("leadership", 0)
        reason = challenge.unavailable(actor, Cat, game, data)
        window.text(
            (20, 55, 650, 100),
            reason
            or "You may bring a formal motion. Removal needs three quarters of the Clan, the required medicine cats, "
            "and all the other leaders. Opening this page does not start a vote.",
        )
        button = window.button(
            (35, 163, 620, 30), "Review a new motion", "leadership_preview"
        )
        if reason:
            button.disable()
        rows = [row for row in reversed(data["motions"]) if row["group"] == group]
        if not rows:
            window.text(
                (20, 220, 650, 160),
                "There are no recorded leadership challenges in your current Clan.",
            )
        for index, row in enumerate(window.page_rows(rows, 3)):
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
            "A successful Clan vote goes before the actual leaders of the other Clans at a Gathering. "
            f"If they all agree, the medicine cats petition StarClan to strip the remaining lives and give them to {deputy.name}. "
            "A failed motion prevents another challenge for three moons. Your private history is not shared by this action.",
        )
        window.button((25, 415, 315, 30), "Bring the motion", "leadership_start")
        window.button((350, 415, 315, 30), "Back", "leadership")
    else:
        row = next(
            (item for item in data["motions"] if item["id"] == window.source), None
        )
        if row is None or row["group"] != group:
            raise ValueError("This challenge does not belong to your current Clan.")
        lines = [
            f"Leadership challenge: {row['names'][row['leader']]}",
            "Stage: " + row["stage"].replace("_", " "),
            *[item["text"] for item in row["events"]],
            "Recorded Clan vote:",
        ]
        lines += [
            f"{row['names'].get(item['cat'], str(Cat.all_cats[item['cat']].name) if item['cat'] in Cat.all_cats else 'A former member')}: "
            + ("supports removal" if item["supports"] else "does not support removal")
            for item in row["tally"]["ballots"]
        ]
        if row["recusals"]:
            lines += [
                "Medicine cats who declared a kinship conflict: "
                + ", ".join(row["names"].get(key, key) for key in row["recusals"])
            ]
        window.text((20, 55, 650, 340), "\n\n".join(lines))
        window.button((25, 415, 315, 30), "Leadership motions", "leadership")
        if (
            row["stage"] in challenge.ACTIVE
            and str(actor.status.rank) == "medicine cat"
            and str(actor.ID) not in row["recusals"]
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
    elif action == "leadership_recuse":
        challenge.recuse(window.actor, Cat, window.game, arg)
        window.changed()
    else:
        raise ValueError("This leadership action is unavailable.")
    window.notice = ""
    window.draw()
    return True
