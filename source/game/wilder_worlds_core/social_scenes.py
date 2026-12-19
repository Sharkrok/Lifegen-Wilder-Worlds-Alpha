from functools import lru_cache
import re

from . import weekly_weather
from .hearing_jurisdiction import current_group


KEY = "ww_recent_camp_scenes"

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

COMPANY = (
    "m_c, r_c1, r_c2, r_c3, and r_c4 stretch out together and trade stories until their jaws ache from yawning.",
    "r_c1 starts a story and m_c, r_c2, r_c3, and r_c4 take turns making up the ending.",
    "m_c tries to copy a bird call. By the time r_c1, r_c2, r_c3, and r_c4 join in, the whole clearing sounds like a flock of crows.",
    "A scrap of moss catches on r_c2's ear. Soon m_c, r_c1, r_c3, and r_c4 are all wearing some too.",
    "r_c3 finds a quiet spot for a nap. Somehow there's just enough room for m_c, r_c1, r_c2, and r_c4.",
    "m_c, r_c1, r_c2, and r_c3 try to keep straight faces while r_c4 tells a terrible joke. Nobody manages it.",
    "r_c4 digs a little hollow for a pebble game. m_c, r_c1, r_c2, and r_c3 stay for one more round, then another.",
)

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
        return _camp_line(game, actor, other, line)

    if not getattr(game, "_ww_weekly_turn_processing", False):
        return render(choose(lines))
    group = current_group(actor, game.clan)
    book = getattr(game.clan, "_ww_journal", None)
    if group is None or not isinstance(getattr(book, "extra", None), dict):
        return render(choose(lines))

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

    if best is None:
        return render(lines[first % len(lines)])
    _, key, line = best
    if recent is not None:
        recent[key] = tick
        book.dirty = True
    return render(line)
