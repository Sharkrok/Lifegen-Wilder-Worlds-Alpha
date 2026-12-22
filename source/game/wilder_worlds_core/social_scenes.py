from functools import lru_cache
import re

from . import weekly_weather
from .hearing_jurisdiction import current_group


KEY = "ww_recent_camp_scenes"

# All four cats gain respect for the organizer and like them a bit less.
# They can see the point of the job and still wish someone else had done it.
CHORES = (
    "m_c wakes r_c1, r_c2, r_c3, and r_c4 for stretches. Nobody else thinks they need to start before dawn.",
    "r_c1, r_c2, r_c3, and r_c4 finally get the last thorn out of the bedding. m_c finds another one.",
    "m_c shows r_c1, r_c2, r_c3, and r_c4 how to weave a gap shut. Then m_c pulls it apart so they can practice.",
    "r_c1, r_c2, r_c3, and r_c4 follow m_c around camp looking for weak spots in the walls. They all groan when m_c suggests a second look.",
    "m_c gets r_c1, r_c2, r_c3, and r_c4 to clear the path to the nursery. It takes the whole afternoon.",
    "r_c1, r_c2, r_c3, and r_c4 agree that m_c has a good eye for loose stones. They'd rather hear about it after they've eaten.",
    "m_c can pick out a single stale scent in camp. After a long lesson, r_c1, r_c2, r_c3, and r_c4 mostly have sore noses.",
    "r_c1, r_c2, r_c3, and r_c4 spend ages trying to creep past m_c. Even the slightest rustle means starting over.",
)

# Here all five gain comfort and like for each other.
COMPANY = (
    "m_c, r_c1, r_c2, r_c3, and r_c4 stretch out together and trade stories until their jaws ache from yawning.",
    "r_c1 starts a story and m_c, r_c2, r_c3, and r_c4 take turns making up the ending.",
    "m_c tries to copy a bird call. By the time r_c1, r_c2, r_c3, and r_c4 join in, the whole clearing sounds like a flock of crows.",
    "A scrap of moss catches on r_c2's ear. Soon m_c, r_c1, r_c3, and r_c4 are all wearing some too.",
    "r_c3 finds a quiet spot for a nap. Somehow there's just enough room for m_c, r_c1, r_c2, and r_c4.",
    "m_c, r_c1, r_c2, and r_c3 try to keep straight faces while r_c4 tells a terrible joke. Nobody manages it.",
    "r_c4 digs a little hollow for a pebble game. m_c, r_c1, r_c2, and r_c3 stay for one more round, then another.",
)

# These are alternate tellings of the same interaction. Keep the cast,
# constraints and direction of the original relationship changes.
SCENES = {
    "morning_stretches": CHORES,
    "group_5_pos_chillstretches": COMPANY,
    "group_3_neutral_talk2": (
        "m_c makes room beside r_c1 so r_c2 can join their conversation.",
        "m_c, r_c1, and r_c2 lie in the sun and talk about nothing in particular.",
        "r_c1 and r_c2 try to guess which bird m_c is imitating.",
        "m_c, r_c1, and r_c2 watch a beetle pick its way across the moss, guessing which way it'll turn next.",
        "r_c2 settles down beside m_c and r_c1, happy just to listen.",
    ),
}


@lru_cache(maxsize=2048)
def _conditions(line):
    if re.search(r"\bstorm\b", line, re.I):
        return "storm"
    if re.search(r"\b(rain|puddle)\b", line, re.I):
        return "rain"
    if re.search(r"\b(sun|sunny|sunlight|sunbath|sunbathe)\b", line, re.I):
        return "sun"
    if re.search(r"\b(rough|bad) weather\b", line, re.I):
        return "rough"
    return None


def _fits(condition, weather):
    if condition is None:
        return True
    if not weather:
        return False
    kind = weather["kind"]
    if condition == "storm":
        return kind == "rain" and weather.get("wind") == "gusts"
    if condition == "rain":
        return kind == "rain"
    if condition == "sun":
        return kind in ("fair", "cloud")
    return kind in ("rain", "snow", "freeze")


def _recent(book, group, tick):
    # Keep template numbers, never the speakers or the words they used.
    # The last four weeks also cover a moon skip interrupted by a choice.
    history = book.extra.setdefault(KEY, {})
    if not isinstance(history, dict):
        return None
    recent = history.setdefault(group, {})
    if not isinstance(recent, dict):
        return None
    if recent.get("week") != tick:
        recent = {
            name: when for name, when in recent.items()
            if type(when) is int and 0 <= tick - when < 4
        }
        recent["week"] = tick
        history[group] = recent
    return recent


# The camp roll knows how the two cats feel about each other. Only the
# Gathering report knows who actually went. Keep the same relationship effect.
GATHERING_LINES = {
    "m_c and r_c heckled another Clan at the Gathering together.": (
        "m_c and r_c spend half the night trying to make each other laugh.",
        "m_c and r_c keep catching each other's eye during the Gathering. Neither can keep a straight face.",
    ),
    "m_c and r_c defended their Clan at the Gathering together.": (
        "When a few Clanmates talk over m_c, r_c asks everyone to let m_c finish.",
        "m_c and r_c stay up talking about the Gathering long after the rest of the den falls asleep.",
    ),
    "m_c is jealous that r_c got to go to the last Gathering.": (
        "m_c resents how often r_c gets first pick of the day's duties.",
        "m_c is jealous that r_c got to go to the last Gathering.",
    ),
    "r_c was complimented by another Clan during the recent Gathering, but m_c wasn't.": (
        "r_c gets all the praise for a job m_c helped with.",
        "m_c gets tired of hearing r_c tell the same story about the Gathering.",
    ),
    "m_c thinks it's unfair that r_c always gets to go to Gatherings.": (
        "m_c thinks it's unfair that r_c gets excused from so many chores.",
        "m_c grumbles that r_c got to go to the Gathering while m_c stayed in camp.",
    ),
    "After the Gathering, m_c notices that r_c is making sure everyone got home.": (
        "m_c notices r_c quietly patching a hole in the nursery wall.",
        "On the way home from the Gathering, m_c notices r_c waiting for the slower cats.",
    ),
    "During the last gathering, m_c and r_c defended their Clan against another Clan's heckling.": (
        "m_c tells r_c something hard to admit. For once, it feels good to say it out loud.",
        "On the way back from the Gathering, m_c and r_c hang back to talk about what they heard.",
    ),
}


PAIR_SCENES = {
    "comfort_de_med6": ("everyone's mind", "“You could have told me that in private,” m_c mutters. r_c shrugs."),
    "comfort_de_high2": ("The Clan feels", "m_c breaks the silence with a question. r_c gives a curt answer and turns away."),
    "comfort_inc_med2": ("The Clan hears", "“Shh!” m_c nudges r_c. One look at each other and they’re both howling with laughter again."),
    "comfort_inc_med3": ("share patrols", "“Want to patrol together again?” m_c asks. “Only if you promise to tell me the end of that story,” r_c purrs."),
    "comfortable_kit_inc_med3": ("secret hiding", "m_c wriggles in beside r_c under the roots. “Move your tail! It’ll give us away!”"),
    "platonic_de_high3": ("friendly apprentice", "m_c beats r_c to the edge of the clearing. “You tripped me!” r_c spits. “That doesn’t count!”"),
    "platonic_de_high5": ("The Clan watches", "m_c cuts r_c off halfway through a sentence. “Are you ever going to let me finish?” r_c snaps."),
    "dislike_inc_med2": ("always sit", "r_c sits down beside m_c. Without a word, m_c gets up and crosses the clearing."),
    "dislike_inc_med4": ("claws unsheath", "“Put those away,” r_c warns. m_c digs both sets of claws deeper into the ground."),
    "dislike_inc_high1": ("The Clan is very", "“You can say it to my face,” r_c growls. So m_c does."),
    "dislike_inc_high2": ("The Clan can't", "m_c calls r_c a waste of prey. “Then you’d better stop eating what I catch,” r_c shoots back."),
    "like_incfromneg_med2": ("The Clan is surprised", "m_c and r_c keep talking long after they’ve picked the last scraps of meat off the bones."),
    "like_inc_high2": ("The whole Clan", "m_c lifts a tail to let r_c settle in close. Soon both cats are purring."),
    "like_incfromneg_high2": ("The Clan has noticed", "r_c grins at m_c across the clearing. This time, m_c grins back."),
    "respect_de_med1": ("The Clan likes", "“That’s exactly what I said!” m_c protests. r_c carries on explaining the idea anyway."),
    "respect_existingjealousy_de_med": ("The Clan notices", "m_c and r_c reach the camp entrance at the same time. They squeeze past each other in silence."),
    "rom_inc_medium4": ("Rumor around", "“You and me, mates?” m_c laughs. “Why, would that be so terrible?” r_c asks."),
}


def _pair_scene(key, line):
    if "m_c" not in line or "r_c" not in line:
        return line
    if key == "dislike_effect_other1":
        if line.startswith("The Clan worries"):
            return "“Would you even help me if I were in trouble?” m_c asks. r_c looks away."
        if line.startswith("The Clan is starting"):
            return "r_c shoulders past m_c. Both cats whip round, ears flat and tails lashing."
    if key == "like_inc_high5":
        if line.startswith("Clanmates are envious"):
            return "m_c leaves a space in the sun just big enough for r_c, who curls up there with a happy sigh."
        if line.startswith("The Clan notices"):
            return "m_c and r_c tilt their heads the very same way. “Stop copying me!” they say together."
    if key in PAIR_SCENES:
        cue, words = PAIR_SCENES[key]
        if cue in line.replace("’", "'"):
            return words
    return line


def _camp_line(game, actor, other, line):
    if line == "r_c tells m_c that {PRONOUN/r_c/subject} was worried about {PRONOUN/m_c/object}.":
        return "“I was worried about you,” r_c admits to m_c."
    if line not in GATHERING_LINES:
        return line
    home, meeting = GATHERING_LINES[line]
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    report_key = "echoes-of-the-clans.current-report"
    if other is None or report_key not in getattr(runtime, "capabilities", ()):
        return home
    report = runtime.get(report_key)()
    if not report or not report["resolved"] or game.clan.age - report["moon"] not in (0, 1):
        return home
    group = current_group(actor, game.clan)
    if group is None or current_group(other, game.clan) != group:
        return home
    delegates = report["delegations"].get(group, ())
    if str(other.ID) not in delegates:
        return home
    stayed_home = "jealous" in line or "unfair" in line
    return meeting if (str(actor.ID) in delegates) != stayed_home else home


def scene_line(game, actor, interaction, choose, *, other=None):
    lines = interaction.interactions

    def render(line):
        if interaction.get_injuries:
            return line
        return _camp_line(game, actor, other, _pair_scene(interaction.id, line))

    if not getattr(game, "_ww_weekly_turn_processing", False):
        return render(choose(lines))
    group = current_group(actor, game.clan)
    book = getattr(game.clan, "_ww_journal", None)
    if group is None or not isinstance(getattr(book, "extra", None), dict):
        return render(choose(lines))

    # Use the same single draw as the original scene. Picking a different
    # line shouldn't reroll the next cat's day.
    first = choose(range(len(lines)))
    tick = weekly_weather.tick(game)
    choices = SCENES.get(interaction.id)
    if choices and not interaction.get_injuries:
        if choices is CHORES or choices is COMPANY:
            stock = all("stretch" in line.lower() for line in lines)
        else:
            stock = tuple(lines) == (
                "m_c, r_c1, and r_c2 had a nice talk while eating.",
                "m_c, r_c1, and r_c2 took a sunbath and had a little small talk.",
            )
        if stock:
            # A two-line scene only rolls 0 or 1. Rotate the starting pair
            # so the other lines get a turn even in a small Clan.
            if len(choices) > len(lines):
                first += tick % len(choices)
            lines = choices
    recent = _recent(book, group, tick)
    weather = None
    checked = False
    best = None
    for step in range(len(lines)):
        index = (first + step) % len(lines)
        line = lines[index]
        condition = _conditions(line)
        if condition and not checked:
            weather = weekly_weather.current(game, group)
            checked = True
        if not _fits(condition, weather):
            continue
        key = f"{interaction.id}/{index}"
        if index == 0 and (lines is CHORES or lines is COMPANY):
            key = "stretches"
        when = recent.get(key) if recent is not None else None
        if type(when) is not int:
            best = (-1, key, line)
            break
        if best is None or when < best[0]:
            best = (when, key, line)

    # A custom interaction might only have one line. It can carry a
    # specific injury or consequence, so keep its account intact.
    if best is None:
        return render(lines[first % len(lines)])
    _, key, line = best
    if recent is not None:
        recent[key] = tick
        book.dirty = True
    return render(line)
