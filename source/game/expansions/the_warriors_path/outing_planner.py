"""Plan one part of the day using the same reservations as the weekly roster."""
from html import escape

from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.name_cards import set_context
from . import activities, day_plans, time_slots


def draw(view):
    from .activity_ui import schedule_rows

    game, owner, period = view.game, view.owner, view.period
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    free, asleep, unavailable = day_plans.roster(owner, game, period, notice=True)
    view.invited = [cat.ID for cat in free if cat.ID in view.invited]
    view.text((20, 6, 260, 40), "<b>Plan an outing</b>", heading=True)
    view.button((520, 9, 160, 32), "Back", ("planner", "back"))
    for index, key in enumerate(time_slots.PERIODS):
        occupied = time_slots.occupant(actor, key, game)
        label = time_slots.LABELS[key] + (" • Busy" if occupied else " • Free")
        view.button((20 + 165 * index, 51, 165, 32), label, ("planner", "time", key),
                    selected=period == key)
    view.text((21, 88, 660, 40), "Play one day each week. Events will catch you up on the days in between.", small=True)
    view.text((22, 126, 263, 37), f"<b>Available • {len(view.invited)} chosen</b>")
    view.text((303, 126, 370, 37), "<b>What you know</b>")
    listing = ui.scroll(view.window, (20, 164, 264, 313), max(313, 38 * len(free) + 4))
    view.widgets.append(listing)
    view.list_panel, view.row_buttons = listing, {}
    if not free:
        view.text((8, 6, 230, 80), "No one is free just now.", container=listing)
    for index, cat in enumerate(free):
        view.row_buttons[cat.ID] = view.button(
            (4, 3 + index * 38, 232, 34), str(cat.name), ("planner", "invite", cat.ID),
            container=listing, selected=cat.ID in view.invited,
        )
    people, lines = {}, []

    def names(cats):
        people.update((c.ID, c) for c in cats)
        return ", ".join(escape(str(c.name)) for c in cats)

    if view.invited:
        lines.append("<b>Inviting</b><br>" + names([owner.all_cats[i] for i in view.invited]))
    for row in schedule_rows(activities.current(game), game):
        if (row["period"] != period or not time_slots.reserved(row)
                or not day_plans.visible(row, actor, group)):
            continue
        crew = [owner.all_cats[i] for i in row["participants"] if i in owner.all_cats]
        lines.append("<b>" + escape(row["focus"]) + "</b><br>" + names(crew))
    if not lines:
        lines.append("No outings are posted for this time.")
    if asleep:
        lines.append("<b>Sleeping</b><br>" + names(asleep))
    if unavailable:
        lines.append("<b>Unavailable</b><br>" + names(unavailable))
    view.details = view.text((302, 164, 378, 313), "<br><br>".join(lines), small=True)
    set_context(view.details, list(people.values()), whole=False)
    busy = bool(time_slots.occupant(actor, period, game))
    for i, (label, kind) in enumerate((("Share stories", "camp"), ("Go hunting", "hunting"), ("Border patrol", "border"))):
        view.button((20 + i * 223, 490, 214, 35), label, ("planner", "book", kind),
                    not busy and (kind != "camp" or len(view.invited) == 1))
    hint = ("You’re busy. Choose another time to make plans." if busy else
            "Choose one cat for stories. Patrol alone or invite up to five companions.")
    view.text((22, 535, 656, 76), escape(view.notice or hint), small=True)


def handle(view, action):
    view.notice = ""
    command = action[1]
    if command in ("open", "back", "time"):
        view.planning = command != "back"
        view.invited = []
        if command == "time":
            view.period = action[2]
        view.meetings = view.past = False
    elif command == "invite":
        if action[2] in view.invited:
            view.invited.remove(action[2])
        elif len(view.invited) < 5:
            view.invited.append(action[2])
        else:
            view.notice = "You can invite up to five cats."
    elif command == "book":
        view.selected = day_plans.book(view.owner, view.game, view.period, view.invited, action[2])
        view.planning = False
        if getattr(view.screen, "save_button", None):
            view.screen.save_button.reset_save()
        view.notice = "Your outing is scheduled. You can begin it here."
    view.draw()
    if command == "invite" and action[2] in view.row_buttons:
        ui.reveal(view.list_panel, view.row_buttons[action[2]])
