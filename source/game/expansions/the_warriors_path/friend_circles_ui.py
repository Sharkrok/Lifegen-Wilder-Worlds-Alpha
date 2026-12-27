"""Choose a recurring group without committing anyone until the final choice."""
from html import escape

from wilder_worlds_core import clan_relations, feature_ui as ui
from wilder_worlds_core.hearing_jurisdiction import current_group
from . import activities, friend_circles as circles, time_slots


def open_menu(view):
    row = circles.saved(view.game.clan.your_cat)
    offer = None if row else circles.invitation(view.owner, view.game)
    guests = row["cast"][:1] + row["cast"][2:] if row else offer[0] if offer else []
    period = view.period if view.period in circles.PERIODS else "dusk"
    return dict(guests=guests, game=row["game"] if row else circles.GAMES[0],
                period=row["period"] if row else offer[1] if offer else period,
                message=offer[2] if offer else "", phase="plan")


def handle(view, action):
    cmd, *args = action
    actor = view.game.clan.your_cat
    if cmd == "open":
        view.circle_menu = open_menu(view)
    elif cmd == "back":
        view.circle_menu = None
        view.draw(focus=("circle", "open"))
        return
    else:
        menu = view.circle_menu
        menu["message"] = ""
        guests = menu["guests"]
        ids = guests[:1] + [actor.ID] + guests[1:]
        params = view.owner, view.game, ids, menu["game"], menu["period"]
        try:
            if cmd == "guest":
                if args[0] in guests:
                    guests.remove(args[0])
                elif len(guests) < 4:
                    guests.append(args[0])
            elif cmd in ("period", "game"):
                menu[cmd] = args[0]
            elif cmd == "ask":
                cats, row, answer, _ = circles.preview(*params, args[0])
                prompt, choices = circles.scene(row, cats)
                menu.update(phase="confirm", private=args[0], answer=answer, prompt=prompt, choices=choices)
            elif cmd == "go":
                circles.meet(*params, menu["private"], args[0])
                view.period = menu["period"]
                view.selected = f"circle:{actor.ID}:{activities.tick(view.game)}"
                menu["phase"] = "plan"
            elif cmd == "end":
                actor.history.beginning.pop(circles.KEY, None)
                circles.event_records.finish_prompt(view.game, actor.ID, activities.tick(view.game), "circle")
                view.circle_menu = open_menu(view)
            else:
                menu["phase"] = cmd
        except activities.ActivityError as exc:
            menu.update(phase="plan", message=str(exc))
    view.draw()


def draw(view, focus):
    owner, game, menu = view.owner, view.game, view.circle_menu
    actor = game.clan.your_cat
    row = circles.saved(actor)
    guests, period, kind = menu["guests"], menu["period"], menu["game"]
    view.row_buttons, view.details = {}, None
    view.text((22, 7, 622, 40), "<b>Group visits at Fourtrees</b>", heading=True)
    view.button((22, 584, 176, 32), "Back to visits", ("circle", "back"))
    names = [str(owner.all_cats[i].name) if owner.all_cats.get(i) else "Missing friend" for i in guests]
    company = " and ".join([", ".join(names[:-1]), names[-1]]) if len(names) > 1 else "".join(names)
    if menu["phase"] != "plan":
        view.text((28, 54, 639, 73), f"<b>{kind} at {period}</b><br>You, {escape(company)}")
        view.button((223, 584, 160, 32), "Go back", ("circle", "plan"))
        if menu["phase"] == "confirm":
            party = [owner.all_cats[i] for i in guests]
            party.insert(len(party) // 2, actor)
            left = 350 - 51 * len(party)
            for index, cat in enumerate(party):
                view.widgets.append(ui.portrait(view.window, cat, left + 102 * index, 130))
            view.text((28, 238, 637, 70), escape(menu["answer"]))
            view.details = view.text((28, 314, 637, 126), escape(menu["prompt"]))
            view.text((28, 443, 637, 40), f"Choose below to spend {period} together.", small=True)
            for i, move in enumerate(menu["choices"]):
                view.button((27 + i * 325, 485, 310, 34), move, ("circle", "go", i))
        else:
            view.text((28, 155, 637, 100), "End these meetings? You’ll keep the memories, but the group won’t pick up where it left off.")
            view.button((440, 584, 220, 32), "End group", ("circle", "end"))
        ui.focus(view.actions, None, fallback=("circle", "plan"))
        return

    view.text((22, 54, 650, 53), "Meet two to four friends, including at least one from another Clan. Everyone needs the same free time.", small=True)
    view.text((22, 106, 248, 32), f"<b>Friends invited ({len(guests)}/4)</b>")
    groups = clan_relations.groups(game.clan)
    home = current_group(actor, game.clan)
    options = guests if row else [c.ID for c in sorted(circles.contacts(owner, game),
        key=lambda c: (current_group(c, game.clan) == home, str(c.name)))]
    panel = ui.scroll(view.window, (22, 146, 250, 408), 66 * len(options))
    view.widgets.append(panel)
    view.list_panel = panel
    if not options:
        view.text((4, 4, 213, 190), "Get to know cats at Gatherings first. Friends need to like and trust you in return.", container=panel)
    for index, i in enumerate(options):
        cat = owner.all_cats.get(i)
        group = groups.get(current_group(cat, game.clan)) if cat else None
        name = str(cat.name) if cat else "Missing friend"
        label = ("+ " if i in guests and not row else "") + name
        view.row_buttons[i] = view.button((4, 3 + index * 66, 214, 31), ui.fitted(label, 200),
            ("circle", "guest", i), not row and (i in guests or len(guests) < 4), container=panel, tooltip=name)
        status = "Busy" if not cat or time_slots.error(cat, period, game) else period.title() + " free"
        view.text((8, 34 + index * 66, 210, 28), escape((str(group.name) + "Clan" if group else "Away") + " · " + status),
                  small=True, container=panel)
    for idx, slot in enumerate(circles.PERIODS):
        view.button((285 + idx * 192, 106, 185, 31), slot.title(), ("circle", "period", slot), period != slot)
    for idx, activity in enumerate(circles.GAMES):
        view.button((285 + idx * 128, 151, 124, 32), activity, ("circle", "game", activity), not row and kind != activity)
    cats = [owner.all_cats.get(i) for i in guests[:1] + [actor.ID] + guests[1:]]
    why = circles.problem(owner, game, cats, period, row)
    if row:
        title = row["title"] + f' · {len(row["moves"])}/4' if kind == circles.GAMES[0] else kind
        detail = f"<b>{title}</b><br>" + escape(row["summary"])
        view.button((480, 584, 182, 32), "End group", ("circle", "leave"))
    else:
        help_text = ("Play through four chapters. Pick your next move and flip a shell for luck.",
                     "Follow a false trail. Can you catch your friends hiding among the roots?",
                     "Take turns telling the stories your Clanmates would rather forget.")
        detail = "<b>" + kind + "</b><br>" + help_text[circles.GAMES.index(kind)]
        if names:
            detail += "<br><br><b>Coming with you</b><br>" + escape(company)
    view.details = view.text((285, 193, 385, 208), detail, small=True)
    notice = menu["message"] or why or "Ask every Clan’s leader, or risk being caught. You can check before committing."
    view.text((285, 408, 385, 95), escape(notice), small=True)
    for idx, label in enumerate(("Ask leaders", "Meet privately")):
        view.button((285 + idx * 192, 515, 185, 33), label, ("circle", "ask", bool(idx)), not why)
    ui.focus(view.actions, focus, fallback=("circle", "back"),
             reveal=lambda w: ui.reveal(panel, w) if w in view.row_buttons.values() else None)
