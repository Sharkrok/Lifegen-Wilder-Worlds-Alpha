"""Plan one part of the day using the same reservations as the weekly roster."""
from html import escape

from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.name_cards import set_context
from wilder_worlds_core.services import optional_callback, rank
from . import activities, day_plans, secret_company, secret_outings, time_slots


def outing_groups(free, actor, invited):
    from dialogue.camp_company import willing_to_groom

    return {
        "All available": free,
        "Chosen": [c for c in free if c.ID in invited],
        "Favorites": [c for c in free if getattr(c, "favourite", False)],
        "Mates": [c for c in free if c.ID in actor.mate],
        "Grooming": [c for c in free if willing_to_groom(c, actor)],
        "Warriors": [c for c in free if rank(c) in activities.WARRIORS],
        "Apprentices": [c for c in free if "apprentice" in rank(c)],
        "Medicine cats": [c for c in free if rank(c) in ("medicine cat", "medicine cat apprentice")],
        "Mediators": [c for c in free if rank(c) in ("mediator", "mediator apprentice")],
        "Elders": [c for c in free if rank(c) == "elder"],
    }


def secret_map(view):
    if secret_outings.eligible(view.game.clan.your_cat, view.game):
        return optional_callback(view.game, "native.territory.open_map")


def draw(view):
    from .activity_ui import schedule_rows

    game, owner, period = view.game, view.owner, view.period
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    free, asleep, resting, out = day_plans.roster(owner, game, period, notice=True)
    view.invited = [cat.ID for cat in free if cat.ID in view.invited]
    groups = outing_groups(free, actor, view.invited)
    shown = groups[view.outing_group]
    view.text((20, 6, 260, 40), "<b>Plan an outing</b>", heading=True)
    view.button((272, 9, 234, 32), "Group: " + view.outing_group, ("planner", "groups"),
                selected=view.choosing_group, tooltip="Filter free cats without changing your invitations.")
    view.button((520, 9, 160, 32), "Back", ("planner", "back"))
    for index, key in enumerate(time_slots.PERIODS):
        occupied = time_slots.occupant(actor, key, game)
        label = time_slots.LABELS[key] + (": Busy" if occupied else ": Free")
        view.button((20 + 165 * index, 51, 165, 32), label, ("planner", "time", key),
                    selected=period == key)
    sneaking = secret_map(view)
    view.text((21, 88, 660, 40), "Pick one cat for time in camp. Grooming is for cats who already feel close to you.", small=True)
    heading = "Choose a group" if view.choosing_group else f"{len(shown)} available • {len(view.invited)} chosen"
    view.text((22, 126, 263, 37), f"<b>{heading}</b>")
    view.text((303, 126, 370, 37), "<b>What you know</b>")
    height = 31 * len(groups) if view.choosing_group else 38 * len(shown)
    listing = ui.scroll(view.window, (20, 164, 264, 313), max(313, height + 3))
    view.widgets.append(listing)
    view.list_panel, view.row_buttons = listing, {}
    if view.choosing_group:
        for index, (label, members) in enumerate(groups.items()):
            view.row_buttons[label] = view.button(
                (4, 2 + index * 31, 232, 30), f"{label} ({len(members)})",
                ("planner", "filter", label), container=listing, selected=label == view.outing_group,
            )
    else:
        if not shown:
            hint = "No one is free just now." if not free else "Try another group or time."
            view.text((8, 6, 230, 80), hint, container=listing)
            if free:
                view.button((4, 82, 232, 34), "Show all available", ("planner", "filter", "All available"),
                            container=listing)
        for index, cat in enumerate(shown):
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
        if row["kind"] == "rest" and row["focus"] == "rest and recovery":
            resting.extend(crew)
            continue
        focus = row["focus"]
        lines.append("<b>" + escape(focus[:1].upper() + focus[1:]) + "</b><br>" + names(crew))
    if not lines:
        lines.append("No outings are posted for this time.")
    if asleep:
        lines.append("<b>Sleeping</b><br>" + names(asleep))
    if resting:
        lines.append("<b>Resting &amp; Recovery</b><br>" + names(resting))
    if out:
        lines.append("<b>Out</b><br>" + names(out))
    view.details = view.text((302, 164, 378, 313), "<br><br>".join(lines), small=True)
    set_context(view.details, list(people.values()), whole=False)
    busy = bool(time_slots.occupant(actor, period, game))
    view.button((20, 490, 214, 35), "Share stories", ("planner", "book", "camp"),
                not busy and len(view.invited) == 1)
    for i, (label, focus) in enumerate((("Watch the sky", "Watching the sky"),
                                         ("Make a nest", "Nest making"), ("Groom each other", "Grooming"))):
        view.button((20 + i * 223, 530, 214, 35), label, ("planner", "book", "camp", focus),
                    not busy and len(view.invited) == 1)
    if sneaking:
        reason = secret_outings.reason(owner, game, None, period)
        if not reason and view.invited:
            free_friends = {cat.ID for cat, _ in secret_company.friends(owner, game, period)}
            if len(view.invited) > secret_company.LIMIT or not set(view.invited) <= free_friends:
                reason = "Only one or two close friends or siblings who are kits or apprentices can sneak out with you."
        view.button((243, 490, 437, 35), "Sneak out together" if view.invited else "Sneak out",
                    ("planner", "sneak"), not reason)
        hint = reason or "Choose a trail, then invite up to two close friends or siblings. Someone might tell."
    else:
        view.button((243, 490, 214, 35), "Go hunting", ("planner", "book", "hunting"), not busy)
        view.button((466, 490, 214, 35), "Border patrol", ("planner", "book", "border"), not busy)
        hint = "For a hunt or border patrol, go alone or invite up to five warriors."
    if busy:
        hint = "You’re busy. Choose another time to make plans."
    view.text((22, 570, 656, 54), escape(view.notice or hint), small=True)


def handle(view, action):
    view.notice = ""
    command = action[1]
    if command in ("open", "back", "time"):
        view.planning = command != "back"
        view.invited = []
        view.choosing_group = False
        if command == "time":
            view.period = action[2]
        else:
            view.outing_group = "All available"
        view.meetings = view.past = False
    elif command == "groups":
        view.choosing_group = not view.choosing_group
    elif command == "filter":
        view.outing_group = action[2]
        view.choosing_group = False
    elif command == "invite":
        if action[2] in view.invited:
            view.invited.remove(action[2])
        elif len(view.invited) < 5:
            view.invited.append(action[2])
        else:
            view.notice = "You can invite up to five cats."
    elif command == "sneak":
        open_map = secret_map(view)
        if open_map:
            view.close(focus=False)
            open_map(view.screen, period=view.period, companions=view.invited)
            return
    elif command == "book":
        options = {"focus": action[3]} if len(action) > 3 else {}
        view.selected = day_plans.book(view.owner, view.game, view.period, view.invited, action[2], **options)
        view.planning = False
        if getattr(view.screen, "save_button", None):
            view.screen.save_button.reset_save()
        view.notice = "" if action[2] == "camp" else "Your outing is scheduled. You can begin it here."
    view.draw()
    if command == "invite" and action[2] in view.row_buttons:
        ui.reveal(view.list_panel, view.row_buttons[action[2]])
