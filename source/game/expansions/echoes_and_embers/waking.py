"""Private choices after training in the Dark Forest."""

from dialogue.voices import disposition, temperament, upbringing
from wilder_worlds_core.clan_cases import trusted
from wilder_worlds_core.services import history_beginning
from wilder_worlds_core.sneaking import in_camp as present
from wilder_worlds_core.twoleg_food import tick
from .mentorship_rules import turned_away

KEY = "ww_waking"
HELP = "ww_private_practice"


def remember(cat, game, source):
    """Keep one unfinished conversation, including a lesson offered last week."""
    if cat.dead or cat.faded or cat.moons < 6:
        return False
    week = tick(game)
    history = history_beginning(cat)
    previous = history.get(KEY, {})
    if not isinstance(previous, dict) or previous.get("schema", 1) != 1:
        return False
    if source != "refusal" and previous and previous.get("world") == str(game.clan.name):
        start = previous.get("week")
        if type(start) is not int or start >= week:
            return False
        if previous.get("answer") == "ask" and week - start <= 4:
            return False
    history[KEY] = dict(schema=1, world=str(game.clan.name), cat=cat.ID,
                        week=week, source=source, answer="", listener=None)
    return True


def after_patrol(patrol, receipt, game):
    actor = game.clan.your_cat
    if (not actor.joined_df or actor.graduated_df
            or not any(c is actor for c, _ in receipt["trainees"])
            or not any(c is actor for c in patrol.patrol_cats)
            or not remember(actor, game, "training")):
        return ""
    return ("You wake with your claws caught in the moss. "
            "On your profile, open History, Cat records, then Clan stories. Choose After the dream within four weeks.")


def teachers(cat, owner, game):
    for key in dict.fromkeys([cat.mentor, *reversed(cat.former_mentor)]):
        other = owner.all_cats.get(key)
        if (not other or other is cat or other.moons < 12 or other.joined_df
                or other.status.group_ID != cat.status.group_ID
                or not present(other, owner, game) or not trusted(cat, other)
                or disposition(cat, other) == "guarded"
                or disposition(other, cat) in ("hostile", "guarded")):
            continue
        if cat.ID in (other.apprentice if key == cat.mentor else other.former_apprentices):
            yield other


def context(cat, owner, game):
    actor = game.clan.your_cat
    if ("echoes-and-embers" not in game._wilder_worlds_runtime.selected
            or getattr(game, "_ww_weekly_turn_processing", False)
            or not present(cat, owner, game) or cat.moons < 6
            or (cat.history.beginning or {}).get("brook_soul_lost")):
        return
    row = (cat.history.beginning or {}).get(KEY)
    if (not isinstance(row, dict) or row.get("schema") != 1
            or row.get("world") != str(game.clan.name) or row.get("cat") != cat.ID
            or type(row.get("week")) is not int or not 0 <= tick(game) - row["week"] <= 4
            or row.get("source") not in ("training", "refusal", "lesson", "thorns")
            or row.get("answer") not in ("", "ask", "deny", "practice", "listen")):
        return
    if actor is cat:
        return row
    if (row["source"] == "refusal" and not row["answer"] and not cat.joined_df
            and any(teacher is actor for teacher in teachers(cat, owner, game))):
        return row


def reassurance(teacher, trainee):
    feeling = disposition(teacher, trainee)
    if feeling == "devoted":
        return f"{teacher.name} curls a tail around your paws. “You could’ve woken me. You can always wake me.”"
    if feeling == "close":
        return f"{teacher.name} makes room beside them. “Tell me the worst bit first. We can sit here as long as you like.”"
    if upbringing(teacher) == "kittypet":
        return f"“I used to wake my housefolk after a bad dream.” {teacher.name} nudges your shoulder. “That trick works on me, too.”"
    if temperament(teacher) == "blunt":
        return f"“Paws on the ground. Tell me what you feel.” {teacher.name} waits. “Good. You’re here in camp.”"
    if temperament(teacher) == "quiet":
        return f"{teacher.name} smooths the moss beside them. “You can sit here. We don’t have to talk.”"
    if temperament(teacher) == "wry":
        return f"“Lucky for you, I’m a terrible sleeper.” {teacher.name} yawns. “Go on. I’m listening.”"
    return f"{teacher.name} shifts over. “Start wherever you like. You can leave the names out.”"


def passage(cat, owner, game):
    row = context(cat, owner, game)
    if not row:
        return ""
    if cat is not game.clan.your_cat:
        return "“Can we go somewhere quiet? I had a dream and now I’m afraid to go back to sleep.”"
    if row["answer"] == "ask":
        teacher = next((c for c in teachers(cat, owner, game) if c.ID == row["listener"]), None)
        if not teacher:
            return "You’ll have to finish your talk another time."
        return row.get("reply") or f"{teacher.name} is waiting for you."
    if row["answer"]:
        return row.get("reply", "")
    if row["source"] == "thorns":
        return "The thorns are gone. You keep checking the space between your pads anyway."
    return "Your paws are still twitching. For a heartbeat you can smell the wet leaves on the forest floor."


def choices(cat, owner, game):
    row = context(cat, owner, game)
    if not row:
        return

    def key(mode, other=None):
        return (mode, id(game.clan), id(game.clan.your_cat), id(cat), tick(game),
                id(row), row["week"], row["answer"],
                cat.df_mentor, other.ID if other else None, id(other))

    if cat is not game.clan.your_cat:
        yield key("comfort"), "Stay with them", "Sit by their nest until they fall asleep."
        if not cat.not_working() and not game.clan.your_cat.not_working():
            yield key("teach"), "Show them a way out", "Practice slipping out of a hold together."
        return
    if not row["answer"]:
        yield key("deny"), "Just a dream", "Shake it off. No one else will hear about it."
        for other in teachers(cat, owner, game):
            yield key("ask", other), f"Ask {other.name}", "Talk in private about the dream. Leave names out of it."
    elif row["answer"] == "ask":
        for other in teachers(cat, owner, game):
            if other.ID == row.get("listener"):
                if row["source"] != "thorns" and not cat.not_working() and not other.not_working():
                    yield key("practice", other), "Try it together", f"Let {other.name} show you how to slip free."
                yield key("listen", other), "Just talk", "Ask them to stay with you for a while."
                if row["source"] == "thorns":
                    yield key("stay", other), "Sit quietly", "Keep them close without saying anything more."
    if cat.joined_df and not cat.graduated_df and cat.df_mentor and not row.get("left"):
        mentor = owner.all_cats.get(cat.df_mentor)
        if mentor and cat.ID in mentor.df_apprentices and not turned_away(cat, mentor.ID):
            yield key("leave", mentor), "Break contact", f"Leave the Dark Forest. {mentor.name} won’t train you there again."


def act(cat, action, owner, game):
    if not any(key == action for key, _, _ in choices(cat, owner, game)):
        raise ValueError("Things have changed since you woke up. Take another look.")
    row = context(cat, owner, game)
    mode = action[0]
    if mode == "leave":
        cat.leave_df()
        row["left"] = True
        return "You won’t go back to the forest tonight. You let the moss slip from your claws."
    if mode == "deny":
        line = "You pick the moss out of your claws. By the time you’ve washed your paws, the smell is gone."
    else:
        listener = owner.all_cats[action[-2]] if cat is game.clan.your_cat else game.clan.your_cat
        if mode == "ask":
            line = reassurance(listener, cat)
        elif mode == "stay":
            row["sat_quietly"] = True
            line = f"A leaf skitters past your paws. You flinch. {listener.name} stays put, and after a while you stop watching the shadows."
            mode = "listen"
        elif mode in ("practice", "teach"):
            line = ("You tuck one shoulder under the other cat’s paw and twist free. “Again!”"
                    if mode == "practice" else f"{cat.name} ducks under your paw and slips away. “Again!”")
        else:
            line = ("You talk until the first birds begin to sing. It’s easier to breathe now."
                    if mode == "listen" else f"{cat.name} curls up against your flank. The trembling stops.")
        # The listener knows only what the trainee chose to tell them.
        history_beginning(listener)[HELP] = dict(
            cat=cat.ID, week=tick(game), topic="bad dream",
            practiced=mode in ("practice", "teach"))
        row["listener"] = listener.ID
        if mode != "ask":
            cat.relationships[listener.ID].comfort += 2
            mode = {"teach": "practice", "comfort": "listen"}.get(mode, mode)
    row.update(answer=mode, reply=line)
    return line
