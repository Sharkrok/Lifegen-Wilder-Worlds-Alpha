"""Remember an exercise both cats actually did. Never quote a private report."""

from html import escape

from wilder_worlds_core import death_episodes
from wilder_worlds_core.hearing_jurisdiction import current_group, shunned
from wilder_worlds_core.life_events import brook_record_life
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.personal_history import witnesses
from wilder_worlds_core.sneaking import present
from wilder_worlds_core.twoleg_food import tick

KIND = "A lesson passed down"
DRILLS = {
    "Footwork": ("Turn in the dust", "I used to trip over my own paws on that turn. Look at my tracks. See where I put my hind paw?"),
    "Climbing": ("Find a foothold", "Pick your way down before you go up. Show me where you’d put your paws on the way back."),
    "Ambush": ("Watch your shadow", "I could hide every whisker and still give myself away. Look where my shadow falls."),
    "Sparring": ("Read a strike", "Watch my shoulders. By the time you see my paw move, you’ve missed your chance to block."),
    "Brawling": ("Slip free", "Let me take your weight. Now duck out from under my paws. There you go!"),
    "Tracking": ("Find the trail", "When you lose a scent, go back to the last spot you were sure of. Try a wider circle this time."),
}
STORIES = {
    "hunting": "“I keep thinking about the times we went hunting together. I still turn to see if {name} caught that scent too.”",
    "border": "“We walked the border together. I could pick out {name}’s pawsteps with my eyes shut.”",
    "training": "“We trained together. Every time I step into that clearing, I’m going to look for {name}.”",
    "Group battle training": "“Remember practising battle moves together? I’ll miss having {name} on my side.”",
}


def records(cat):
    rows = (cat.history.beginning or {}).get("brook_life_events", [])
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def shared(first, second, until):
    """Require the same completed record and explicit witnesses on both sides."""
    kinds = ("Weekly activity", "Group battle training", KIND)
    other = {r["key"]: r for r in records(second)
             if r.get("kind") in kinds and isinstance(r.get("key"), str)}
    for row in reversed(records(first)):
        key, detail = row.get("key"), row.get("details")
        if (not isinstance(key, str) or not key or not isinstance(detail, dict)
                or detail.get("private") or type(detail.get("ww_tick")) is not int
                or not 0 <= detail["ww_tick"] <= until or row["key"] not in other
                or row != other[key] or "knowledge_witnesses" not in row
                or not {first.ID, second.ID} <= set(witnesses(row))):
            continue
        if row["kind"] == "Weekly activity":
            activity = detail.get("activity")
            if (not isinstance(activity, str) or not activity or key != activity + "|completed"
                    or detail.get("participants") != row["involved"]):
                continue
        yield row


def vigil_story(cause, row, speakers, owner, game):
    for cat in speakers:
        if (cat is game.clan.your_cat or not getattr(cat, "in_camp", False)
                or owner.all_cats.get(cat.ID) is not cat or cat.moons < 6):
            continue
        for memory in shared(cat, cause, row["tick"]):
            kind = memory["kind"]
            if kind == "Weekly activity":
                kind = memory["details"].get("kind")
            if isinstance(kind, str) and kind in STORIES:
                return (" " + escape(str(cat.name)) + " murmurs, "
                        + STORIES[kind].format(name=escape(row["name"])))
    return ""


def drills(teacher, former, until, game):
    for row in shared(teacher, former, until):
        details = row["details"]
        focus = details.get("focus")
        if not isinstance(focus, str) or focus not in DRILLS:
            continue
        if row["kind"] == KIND and row["involved"] == [former.ID, teacher.ID]:
            yield focus, row["key"], False
        elif row["kind"] == "Weekly activity" and details.get("kind") == "training":
            pairs = details.get("lesson_pairs")
            if pairs is None:
                # Older reports give the roster but omit the teacher for each learner.
                lesson = (teacher.history.beginning or {}).get("training_hollow")
                if (not isinstance(lesson, dict) or lesson.get("mentor") != former.ID
                        or lesson.get("activity") != details["activity"]
                        or lesson.get("week_tick") != details["ww_tick"]
                        or lesson.get("focus") != focus):
                    continue
            elif not isinstance(pairs, dict) or pairs.get(teacher.ID) != former.ID:
                continue
            promises = details.get("kept_promises", [])
            yield focus, row["key"], isinstance(promises, list) and teacher.ID in promises

    # Lessons in camp have a separate journal with sealed roles and progress.
    def credits(cat):
        rows = (cat.history.beginning or {}).get("ww_mentor_lessons")
        if isinstance(rows, list):
            for row in rows:
                if (isinstance(row, dict) and row.get("stage") == "earned_practice"
                        and isinstance(row.get("uid"), str)):
                    yield row["uid"]

    both = set(credits(teacher)).intersection(credits(former))
    if not both:
        return
    from integration.core_features import mentor_lessons
    try:
        sessions = mentor_lessons.data(game)["sessions"]
    except ValueError:
        # Unverified journals must not block a ceremony or expose an unproven lesson.
        return
    for session in sessions.values():
        if (session["mentor"] != former.ID or session["pupil"] != teacher.ID
                or session["phase"] not in ("closed", "heard") or not both.intersection(session["rows"])
                or session["clock"][0] != "week" or not 0 <= session["clock"][1] <= until):
            continue
        reward = session.get("ww_reserved_lesson", {}).get("rewards")
        if reward:
            for item in reward["domains"]:
                if item["lesson"] in DRILLS:
                    yield item["lesson"], session["uid"], False


def allowed(cat, owner, game):
    return present(cat, owner, game) and not cat.not_working()


def choices(subject, owner, game, *, ceremony=False):
    teacher = game.clan.your_cat
    if ("a-thousand-moons" not in game._wilder_worlds_runtime.selected
            or (not ceremony and getattr(game, "_ww_weekly_turn_processing", False))
            or not teacher or not teacher.apprentice or not teacher.former_mentor
            or (subject is not teacher and subject.ID not in teacher.apprentice)
            or teacher.moons < 12 or not allowed(teacher, owner, game)):
        return
    now = tick(game)
    group = current_group(teacher, game.clan)
    if not group or shunned(teacher, group):
        return
    taught = {r.get("key") for r in records(teacher) if isinstance(r.get("key"), str)}
    pupils = []
    for key in dict.fromkeys(teacher.apprentice):
        pupil = owner.all_cats.get(key)
        if (not pupil or pupil is teacher or pupil.mentor != teacher.ID
                or (subject is not teacher and subject is not pupil)
                or pupil.moons < 6 or current_group(pupil, game.clan) != group
                or shunned(pupil, group) or not allowed(pupil, owner, game)):
            continue
        marker = f"passed_down|{teacher.ID}|{key}"
        if marker not in taught and not any(r.get("key") == marker for r in records(pupil)):
            pupils.append((pupil, marker))
    if not pupils:
        return
    for key in dict.fromkeys(teacher.former_mentor):
        former = owner.all_cats.get(key)
        if (not former or not former.dead or former.faded
                or teacher.ID not in former.former_apprentices):
            continue
        episode = death_episodes.saved(former)
        if not episode or not 0 <= episode.get("tick", -1) <= now:
            continue
        tag = death_episodes.token(former)

        def knows(cat):
            if "echoes-of-the-clans" in game._wilder_worlds_runtime.selected:
                from expansions.echoes_of_the_clans.death_news import known_episode
                return known_episode(cat, former, tag, game)
            return str(former.status.get_last_living_group()) == group

        if not knows(teacher):
            continue
        seen = set()
        for focus, source, promised in drills(teacher, former, episode["tick"], game):
            if focus in seen:
                continue
            seen.add(focus)
            for pupil, marker in pupils:
                if not knows(pupil):
                    continue
                action = ("legacy", id(game.clan), id(teacher), id(former), id(pupil),
                          now, group, tag, source, focus, promised, marker, former.ID, pupil.ID)
                title = DRILLS[focus][0]
                note = (f"{former.name} kept a promise. Pass that {focus.lower()} lesson on to {pupil.name}."
                        if promised else f"Show {pupil.name} what {former.name} taught you about {focus.lower()}.")
                yield action, title, note


def teach(subject, action, owner, game):
    if not any(key == action for key, _, _ in choices(subject, owner, game)):
        raise ValueError("That lesson isn’t available anymore. Check who’s in camp.")
    source, focus, promised, marker, old_id, new_id = action[-6:]
    teacher, former, pupil = game.clan.your_cat, owner.all_cats[old_id], owner.all_cats[new_id]
    start = (f"{former.name} promised we’d try again. And we did, over and over."
             if promised else f"{former.name} showed me this when I was an apprentice.")
    text = f"“{start}” {teacher.name} turns to {pupil.name}. “{DRILLS[focus][1]}”"
    reply = {
        "Footwork": "“Oh! I was stepping on my own tail.”",
        "Climbing": "“That branch there. I can reach it from the fork.”",
        "Ambush": "“Mouse dung. My ears gave me away, didn’t they?”",
        "Sparring": "“Go on, try it again. I’ll catch you this time.”",
        "Brawling": "“Did you see how fast I got out?”",
        "Tracking": "“Wait. I can smell it again!”",
    }[focus]
    text += f" {pupil.name} replies, {reply}"
    graph = Graph()
    for cat in (teacher, pupil):
        graph.object(cat.history)
    try:
        brook_record_life(
            [teacher, pupil], game.clan.age, game.clan.name, KIND, text,
            dict(ww_tick=tick(game), teacher_id=teacher.ID, learner_ids=[pupil.ID],
                 focus=focus, remembered_lesson=source,
                 knowledge_learned=["practice:" + focus]),
            key=marker, recipients=[teacher.ID, pupil.ID], observers=[teacher.ID, pupil.ID],
        )
    except BaseException:
        graph.restore()
        raise
    return text


def show(window, add, teacher, pupil, text):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from wilder_worlds_core import feature_ui as ui
    from wilder_worlds_core.name_cards import bind_sprite

    for center, cat in ((200, teacher), (450, pupil)):
        rect = ui_scale(pygame.Rect(center - 68, 74, 136, 136))
        sprite = add(UIImage(rect, pygame.transform.scale(cat.sprite, rect.size),
                             container=window, manager=MANAGER))
        bind_sprite(sprite, cat)
        add(ui.text(window, (center - 122, 213, 244, 47),
                    "<b>" + ui.safe(str(cat.name)) + "</b>", centered=True))
    panel = add(ui.panel(window, (32, 269, 586, 232)))
    add(ui.text(panel, (16, 15, 552, 202), ui.safe(text)))
