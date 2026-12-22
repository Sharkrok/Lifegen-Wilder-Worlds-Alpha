"""A second try at a particular exercise, agreed on in Talk."""

from html import escape

from wilder_worlds_core import social_news_ui as talk
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import history_beginning, rank
from wilder_worlds_core.social_news import seal
from .activities import tick

KEY = "ww_practice_request"
# The two exercises in each training patrol, in DRILLS order.
DRILLS = {
    "Sparring": (
        ("block a strike", "My block came too late. Could we slow it down and try again?"),
        ("time a counter", "I rushed in. How do I know when it's my turn to strike?"),
    ),
    "Footwork": (
        ("keep your balance", "My paws got tangled up on that turn. Can you show me again?"),
        ("recover your stance", "I keep leaning too far when I sidestep. Can we try that again?"),
    ),
    "Ambush": (
        ("choose your cover", "I gave myself away in the bushes. Can we practise picking a hiding place?"),
        ("watch your shadow", "You could see me moving, couldn't you? Can I try sneaking up again?"),
    ),
    "Brawling": (
        ("break a hold", "I pushed the wrong way. Could you show me how to wriggle free?"),
        ("stay on your paws", "I lost my footing there. Can we try that feint again?"),
    ),
    "Climbing": (
        ("test a paw hold", "I reached too soon. How do I tell if the bark will hold me?"),
        ("choose a short landing", "I moved before I knew where to land. Can we try the low fork again?"),
    ),
}
OTHER = {
    "Footwork": ("Sparring", "Let's try holding your stance while you block a slow strike."),
    "Sparring": ("Footwork", "Let's get your paws steady first. We'll start with a slow turn."),
    "Ambush": ("Footwork", "Let's practise turning quietly before we try sneaking up again."),
    "Brawling": ("Footwork", "Let's start with balance. It's easier to slip free on steady paws."),
    "Climbing": ("Footwork", "Let's work on balance down here before we go back up the tree."),
}


def valid(row):
    return (
        isinstance(row, dict) and type(row.get("version")) is int and row["version"] == 1
        and all(isinstance(row.get(k), str) and row[k]
                for k in ("world", "group", "pupil", "mentor", "source", "focus", "target"))
        and row["focus"] in DRILLS and row["target"] in DRILLS
        and type(row.get("exercise")) is int and row["exercise"] in (0, 1)
        and type(row.get("week")) is int and row["week"] >= 0
        and row.get("answer") in ("again", "later", "instead")
        and row["target"] == (OTHER[row["focus"]][0] if row["answer"] == "instead" else row["focus"])
    )


def request_for(pupil, mentor, game):
    row = (pupil.history.beginning or {}).get(KEY)
    if (valid(row) and row["world"] == str(game.clan.name)
            and row["pupil"] == pupil.ID and row["mentor"] == mentor.ID
            and row["group"] == current_group(pupil, game.clan)
            and pupil.mentor == mentor.ID and rank(pupil) == "apprentice"
            and "completed" not in row and row["answer"] != "later"
            and row["week"] <= tick(game)):
        return row


def preferred(mentor, pupils, game, available):
    candidates = []
    for pupil in pupils:
        row = request_for(pupil, mentor, game)
        if row and row["target"] in available:
            candidates.append((row["week"], pupil.ID, row["target"]))
    return min(candidates)[2] if candidates else None


def exercise(row):
    return 0 if row["answer"] == "instead" else row["exercise"]


def snapshot(speaker, player, owner, game):
    from .mentor_conference import pair

    if getattr(speaker, "mentor", None) != player.ID and getattr(player, "mentor", None) != speaker.ID:
        return
    people = pair(speaker, player, owner, game)
    if not people:
        return
    pupil, mentor, group = people
    now = tick(game)
    data = pupil.history.beginning or {}
    previous = data.get(KEY)
    if KEY in data and (not valid(previous) or previous["week"] > now
            or previous["pupil"] != pupil.ID or previous["world"] != str(game.clan.name)):
        return
    if previous and "completed" not in previous:
        if (previous["mentor"] == mentor.ID and previous["group"] == group
                and (previous["answer"] != "later" or previous["week"] == now)):
            return
        focus, index, source = previous["focus"], previous["exercise"], previous["source"]
        revisit = True
    else:
        lesson = data.get("training_hollow")
        if (not isinstance(lesson, dict) or lesson.get("exercise_success") is not False
                or lesson.get("demonstration") or lesson.get("temporary_herb_helper")
                or type(lesson.get("week_tick")) is not int
                or not 0 <= lesson["week_tick"] <= now <= lesson["week_tick"] + 4
                or not isinstance(lesson.get("activity"), str) or not lesson["activity"]
                or not isinstance(lesson.get("focus"), str) or lesson["focus"] not in DRILLS
                or not lesson.get("mentor")):
            return
        source, focus = lesson["activity"], lesson["focus"]
        if previous and source in (previous["source"], previous["completed"]):
            return
        index = lesson.get("exercise")
        if index is not None and (type(index) is not int or index not in (0, 1)):
            return
        revisit = lesson["mentor"] != mentor.ID or index is None
        index = index or 0
    options = dict(game._wilder_worlds_runtime.get("the-warriors-path.training-drills")())
    if focus not in options:
        return
    request = dict(version=1, pupil=pupil.ID, mentor=mentor.ID, group=group,
                   world=str(game.clan.name), week=now, focus=focus, exercise=index, source=source)
    return request, revisit, OTHER[focus][0] in options, previous


def offer(speaker, player, owner, game):
    state = snapshot(speaker, player, owner, game)
    if state:
        return dict(mode="practice", label="Another try at training?",
                    token=seal([speaker.ID, player.ID, state]))


def conversation(speaker, player, owner, game, ticket):
    state = snapshot(speaker, player, owner, game)
    if not state or not isinstance(ticket, dict) or ticket.get("token") != seal([speaker.ID, player.ID, state]):
        return
    request, revisit, alternate, _ = state
    pupil = player.ID == request["pupil"]
    focus = request["focus"]
    _, words = DRILLS[focus][request["exercise"]]
    other = OTHER[focus][0].lower()
    if pupil:
        words = f"Want to go over {focus.lower()} again? What would help you most?"
        again = "Ask to try " + focus.lower() + " again."
    else:
        if revisit:
            words = f"I still need help with {focus.lower()}. Could we go over it together?"
        again = "Let's try that again."
    buttons = {"again": talk.choice(again, "again")}
    if alternate:
        label = ("Ask for " if pupil else "Start with ") + other + (" first." if pupil else ".")
        buttons["instead"] = talk.choice(label, "instead")
    buttons["later"] = talk.choice("Talk about it next week.", "later")
    return request, words, buttons


def open_topic(speaker, player, owner, game, ticket):
    view = conversation(speaker, player, owner, game, ticket)
    if not view:
        return dict(block={talk.META: {}, "intro": ["Let's talk about this later."]}, actors=[])
    request, words, buttons = view
    block = {
        talk.META: dict(lesson=ticket, conference=True, conference_finished=False),
        "intro": [words], "intro_choices": buttons,
        **{key: ["Let's talk about this later."] for key in buttons},
    }
    return dict(block=block, actors=[request["pupil"], request["mentor"]])


def act(speaker, player, owner, game, choice, block):
    from integration.quarter_moon.acute_boundary import world_lock
    from scripts.game_structure.game.switches import Switch, switch_set_value

    meta = block[talk.META]
    if meta.get("conference_finished"):
        return
    with world_lock(game):
        view = conversation(speaker, player, owner, game, meta["lesson"])
        if not view or choice not in view[2] or getattr(game, "_ww_weekly_turn_processing", False):
            raise ValueError("Our plans have changed. Let's talk again.")
        request = view[0]
        pupil = owner.all_cats[request["pupil"]]
        focus = request["focus"]
        target = OTHER[focus][0] if choice == "instead" else focus
        request.update(answer=choice, target=target)
        if choice == "later":
            reply = "All right. Let's talk after we've had some time to think."
        elif choice == "instead":
            reply = OTHER[focus][1]
            if player is not pupil:
                reply = ("Oh, so if I can keep my paws steady through a turn, I'll have a better chance? Let's try it."
                         if focus != "Footwork" else "Oh! So I have to keep my balance while I block?")
        else:
            skill = DRILLS[focus][exercise(request)][0]
            reply = (f"Of course. Next time we're free, I'll show you how to {skill}."
                     if player is pupil else "Really? I'll be ready. I want to get it right this time.")
        history_beginning(pupil)[KEY] = request
        block[choice] = [reply]
        meta["conference_finished"] = True
        switch_set_value(Switch.saved_clan, False)


def planned(pupil, mentor, row, game):
    if row["kind"] != "training":
        return
    promise = request_for(pupil, mentor, game)
    if (promise and promise["target"] == row["focus"]
            and promise["source"] != row["id"] and promise["group"] == row["group"]):
        return promise


def finish(row, owner, game, text):
    if (row["kind"] != "training" or row.get("response") == "decline"
            or row.get("status") == "completed" or row["focus"] not in DRILLS):
        return text
    from .mentor_outings import PUBLIC_EXERCISES
    for lesson in row.get("lessons", ()):
        pupil = owner.all_cats[lesson["cat"]]
        mentor = owner.all_cats[row["mentors"][pupil.ID]]
        data = pupil.history.beginning or {}
        record = data.get("training_hollow", {})
        index = record.get("exercise")
        if (record.get("activity") != row["id"] or record.get("mentor") != mentor.ID
                or record.get("focus") != row["focus"] or record.get("week_tick") != row["tick"]
                or type(index) is not int or index not in (0, 1) or record.get("demonstration")
                or type(record.get("exercise_success")) is not bool):
            continue
        skill = DRILLS[row["focus"]][index][0]
        skill = PUBLIC_EXERCISES.get(skill, skill)
        promise = planned(pupil, mentor, row, game)
        if promise and index == exercise(promise):
            data[KEY] = dict(promise, completed=row["id"], completed_week=row["tick"])
            text += (f"<br>As promised, {escape(str(mentor.name))} shows "
                     f"{escape(str(pupil.name))} how to {skill}.")
        elif record["exercise_success"]:
            # A pupil who learned it in the meantime doesn't need to ask again.
            prior = data.get(KEY)
            if (valid(prior) and "completed" not in prior and prior["pupil"] == pupil.ID
                    and prior["world"] == str(game.clan.name) and prior["week"] <= row["tick"]
                    and prior["focus"] == row["focus"] and prior["exercise"] == index
                    and prior["answer"] == "later"):
                data[KEY] = dict(prior, completed=row["id"], completed_week=row["tick"])
        elif not row.get("response"):
            text += f"<br>{escape(str(pupil.name))} could use another lesson on how to {skill}."
    return text
