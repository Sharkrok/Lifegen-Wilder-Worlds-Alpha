"""Plan a mentor's week without reserving time while browsing."""
from html import escape

from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.name_cards import set_context
from . import activities, activity_native, mentor_activities as lessons, time_slots


def draw(view, focus):
    view.text((22, 5, 495, 40), "<b>Mentor Activities</b>", heading=True)
    view.text((22, 48, 650, 36), "When do you want to teach your apprentice?")
    for index, period in enumerate(lessons.PERIODS):
        view.button((20 + index * 223, 88, 214, 34), time_slots.LABELS[period],
                    ("mentor", "time", period), selected=period == view.mentor_period)

    try:
        stamp, draft, choices, pairs = lessons.options(view.owner, view.game, view.mentor_period)
    except activities.ActivityError as error:
        stamp, draft, choices, pairs = None, None, {}, {}
        view.notice = str(error)
    if stamp != view.mentor_stamp or view.lesson not in choices:
        view.lesson = view.guests = None
    view.mentor_stamp = stamp
    joint = bool(view.lesson and lessons.joint(choices[view.lesson]))
    if not joint or view.guests not in pairs:
        view.guests = None

    students = [view.owner.all_cats[i] for i in draft["mentors"]] if draft else []
    names = ", ".join(escape(str(cat.name)) for cat in students)
    line = view.text((22, 128, 655, 50), "<b>Training with</b>  " + names if names else escape(view.notice))
    if students:
        set_context(line, students, whole=False)
    view.text((22, 182, 313, 32), "<b>Choose an activity</b>")
    view.text((355, 182, 325, 32), "<b>Invite another pair</b>")
    view.row_buttons = {}
    view.mentor_lists = {}
    for x, items, key in ((20, choices, "lesson"), (353, pairs, "pair")):
        panel = ui.inset(view.window, (x, 218, 327, 263))
        listing = ui.scroll(panel, (5, 6, 316, 250), max(250, 42 * (len(items) + (key == "pair"))))
        view.widgets.extend((panel, listing))
        if key == "lesson":
            view.list_panel = listing
            for index, label in enumerate(choices):
                text = label.removeprefix("Training: ")
                button = view.button((3, 3 + index * 42, 288, 35), ui.fitted(text, 268),
                                     ("mentor", key, label), selected=label == view.lesson,
                                     container=listing, tooltip=label)
                view.mentor_lists[button] = listing
            if not choices:
                view.text((12, 8, 275, 85), "Choose another time to check for lessons.", container=listing)
        else:
            if not pairs:
                view.text((12, 8, 275, 110), "No other pair is available to join you at this time.", container=listing)
                continue
            view.button((3, 3, 288, 35), "Just us", ("mentor", key, None), joint,
                        selected=joint and not view.guests, container=listing)
            for index, (ids, (teacher, pupil)) in enumerate(pairs.items(), 1):
                label = f"{teacher.name} & {pupil.name}"
                button = view.button((3, 3 + index * 42, 288, 35), ui.fitted(label, 268),
                                     ("mentor", key, ids), joint, selected=ids == view.guests,
                                     container=listing, tooltip=label)
                view.mentor_lists[button] = listing
    hint = "Choose training, hunting or a border patrol to invite a second pair." if pairs else "Choose an activity to schedule your lesson."
    if view.lesson:
        who = " with " + " and ".join(str(cat.name) for cat in pairs[view.guests]) if view.guests else ""
        hint = f"{time_slots.LABELS[view.mentor_period]} — {view.lesson}{who}."
    if stamp and stamp[2]:
        hint += " Scheduling replaces your earlier lesson."
    view.details = view.text((22, 495, 650, 95), escape((view.notice if draft else "") or hint))
    view.button((20, 603, 200, 34), "Back to plans", ("mentor", "back"))
    view.button((417, 603, 263, 34), "Ask & schedule" if view.guests else "Schedule lesson",
                ("mentor", "book"), bool(view.lesson))
    if focus and focus[0] == "mentor":
        ui.focus(view.actions, focus, reveal=lambda button: ui.reveal(view.mentor_lists[button], button)
                 if button in view.mentor_lists else None)
        # Focus follows the keyboard or last click. The other choices stay marked.
        for widget, action in view.actions.items():
            if action in (("mentor", "time", view.mentor_period), ("mentor", "lesson", view.lesson),
                          ("mentor", "pair", view.guests)) and widget.is_enabled:
                widget.select()


def handle(view, action):
    op = action[1]
    view.notice = ""
    if op == "open":
        view.mentoring = True
        previous = lessons.assignment(activities.current(view.game), view.game.clan.your_cat)
        period = previous["period"] if previous else view.period
        view.mentor_period = period if period in lessons.PERIODS else "daytime"
        view.mentor_stamp = view.lesson = view.guests = None
    elif op == "time":
        view.mentor_period = action[2]
    elif op == "lesson":
        view.lesson = action[2]
    elif op == "pair":
        view.guests = action[2]
    elif op == "back":
        view.mentoring = False
        action = ("mentor", "open")
    elif op == "book":
        row = lessons.schedule(view.owner, view.game, view.mentor_stamp, view.lesson, view.guests)
        view.mentoring = view.past = view.meetings = False
        view.period, view.selected = row["period"], row["id"]
        action = ("select", view.selected)
        activity_native.dirty()
        if getattr(view.screen, "save_button", None):
            view.screen.save_button.reset_save()
    view.draw(focus=action)
