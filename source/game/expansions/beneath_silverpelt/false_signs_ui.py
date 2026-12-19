from html import escape
from . import false_signs


def draw(view):
    view.scheme_snapshot, rows = false_signs.pending(view.owner, view.game)
    view.page = max(0, min(view.page, len(rows) - 1))
    if not rows:
        body = "There are no private family invitations waiting for you."
        if view.notice:
            body = escape(view.notice) + "<br><br>" + body
        view.body = view.text((20, 100, 650, 395), body)
        return
    row = rows[view.page]
    actor, relative = (view.owner.all_cats[row[key]] for key in ("actor", "relative"))
    actor_name, relative_name = escape(str(actor.name)), escape(str(relative.name))
    kind = row["pending"]["kind"]
    lines = [f"<b>{actor_name} and {relative_name}</b>"]
    if kind == "cultivate":
        if view.player is actor:
            lines.append(
                f"You have a chance to spend time with your younger relative {relative_name}, hoping to earn their support for your ambitions."
            )
        else:
            lines.append(
                f"Your older relative {actor_name} asks to spend time with you and hear how you are doing."
            )
        yes, no = "Spend time together", "Decline for now"
    elif kind == "propose":
        lines.append(
            f"You could ask {relative_name} to invent signs from StarClan naming you as a future deputy and leader. They may refuse, even with your close bond."
        )
        yes, no = "Propose the pact", "Leave it alone"
    elif kind == "agree":
        lines.append(
            f"{actor_name} asks you to invent signs from StarClan supporting their future as deputy and leader. Agreeing means helping your relative deceive the Clan."
        )
        yes, no = "Agree to help", "Refuse the pact"
    else:
        lines.append(
            f"Your secret pact with {actor_name} has reached the point of a public claim. You could now present a false sign supporting them as a future deputy and leader."
        )
        yes, no = "Present the sign", "Decline for now"
    if kind != "cultivate":
        lines.append(
            "A claim could influence the next deputy choice. It does not promise an office or replace the Clan’s normal requirements."
        )
    if view.notice:
        lines.append(escape(view.notice))
    view.body = view.text((20, 100, 650, 365), "<br><br>".join(lines))
    view.button((20, 480, 285, 35), no, f"scheme:{row['id']}:no")
    view.button((335, 480, 335, 35), yes, f"scheme:{row['id']}:yes")
    if len(rows) > 1:
        view.button((20, 540, 110, 35), "Previous", "previous", enabled=view.page > 0)
        view.text((140, 540, 100, 35), f"{view.page + 1} / {len(rows)}", centered=True)
        view.button(
            (250, 540, 110, 35), "Next", "next", enabled=view.page + 1 < len(rows)
        )


def handle(view, action):
    import random
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    _, uid, answer = action.split(":")
    if answer not in ("yes", "no"):
        raise ValueError("Choose an answer to the invitation.")
    false_signs.respond(
        view.owner,
        view.game,
        view.scheme_snapshot,
        uid,
        answer == "yes",
        random,
        get_saved=lambda: switch_get_value(Switch.saved_clan),
        set_saved=lambda value: switch_set_value(Switch.saved_clan, value),
    )
    view.notice = "Your answer has been recorded."
