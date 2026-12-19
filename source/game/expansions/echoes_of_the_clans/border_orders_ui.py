from html import escape

from wilder_worlds_core import feature_ui as ui
from . import border_orders as orders


def controls(operation, view, action):
    if operation == "handle":
        return handle(view, action)
    try:
        rows = orders.review(view.owner, view.game)
    except ValueError as error:
        rows = []
        if operation == "draw":
            view.notice = str(error)
    if operation == "available":
        return bool(rows)
    draw(view, rows, action)


def draw(view, rows, previous):
    index = next(
        (i for i, r in enumerate(rows) if r["rival"] == getattr(view, "rival_id", None)), 0
    )
    row = rows[index] if rows else None
    view.rival_row = row
    if row:
        view.rival_id = row["rival"]
        if len(rows) > 1:
            for step, x, label in ((-1, 20, "Previous"), (1, 554, "Next")):
                target = rows[(index + step) % len(rows)]["rival"]
                view.button((x, 242, 126, 34), label, ("rival_show", target))
        title = escape(row["name"]) + ("  •  At war" if row["at_war"] else "  •  Tense border")
        view.text(view, (150, 239, 400, 40), f"<b>{title}</b>", centered=True)
        state = row["plan"]
        if state:
            detail = "<b>" + orders.LABELS[state] + "</b> until the next moon."
        else:
            detail = "Choose an order. It lasts until the next moon."
        view.details = view.text(
            view, (15, 278, 674, 59),
            f"{index + 1} of {len(rows)} &nbsp; • &nbsp; Relations {row['score']}/30"
            + f" &nbsp; • &nbsp; Review at moon {row['moon'] + 1}.<br>" + detail,
            centered=True,
        )
        explanations = {
            "guard": (
                "Hold the line. If the war continues, neither side gains ground this moon."
                if row["at_war"] else
                "Keep a border dispute from turning into war at the next moon."
            ),
            "claim": "Patrols here get up to +5 to their chance of success. Relations fall by 2 next moon.",
            "talk": (
                "An envoy improves relations by 2. The other Clan may still refuse a truce."
                if row["at_war"] else
                "Send an envoy to improve relations by 2. A fight could still break out."
            ),
        }
        for n, (key, label) in enumerate(orders.LABELS.items()):
            y = 340 + n * 61
            enabled = key in row["choices"]
            if not state and not enabled:
                explanations[key] = (
                    "The extra guards are already watching another border."
                    if key == "guard" else
                    "Call off the raid or sabotage in Clan focus before sending an envoy."
                    if orders._raiding(view.game, row["home"], row["rival"]) else
                    "Your envoy is already meeting another Clan."
                )
            view.button(
                (28, y, 202, 39), label, ("rival_set", key),
                selected=key == state, enabled=enabled,
            )
            view.text(view, (244, y - 4, 432, 55), explanations[key])
    else:
        view.details = view.text(
            view, (35, 308, 630, 130),
            "There are no disputed borders to review.", centered=True,
        )
    view.text(view, (20, 520, 660, 44), escape(view.notice), small=True, centered=True)
    view.button((20, 567, 200, 36), "Border accounts", ("mode", "border"))
    view.button((230, 567, 220, 36), "Warriors' den", ("warriors",))
    view.button((460, 567, 220, 36), "Close", ("close",))
    ui.focus(view.actions, previous, fallback=("close",))


def handle(view, action):
    view.notice = ""
    if action[0] == "rival_show":
        view.rival_id = action[1]
    elif action[0] == "rival_set":
        from scripts.game_structure.game.switches import Switch, switch_set_value

        row = view.rival_row
        orders.issue(view.owner, view.game, row, action[1])
        switch_set_value(Switch.saved_clan, False)
        saved = getattr(view.screen, "save_button", None)
        if saved is not None:
            saved.reset_save()
        view.notice = f"Your Clan knows what to do at the {row['name']} border."
    view.draw()
