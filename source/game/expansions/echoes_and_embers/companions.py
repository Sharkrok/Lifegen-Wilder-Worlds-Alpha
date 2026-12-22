from copy import deepcopy
from html import escape
import random

from wilder_worlds_core import df_flavor_pacing, df_meetings
from wilder_worlds_core.affectionate_gifts import public_parents
from wilder_worlds_core.object_graph import Graph
from . import lifetime_bonds

KEY = "ww_df_companions"


def feeling(cat, other, field):
    relationship = cat.relationships.get(other.ID)
    return getattr(relationship, field, 0) if relationship is not None else 0


def death_bond(first, second, game):
    rows = [
        lifetime_bonds.entry(actor, other)
        for actor, other in ((first, second), (second, first))
    ]
    return all(
        row is not None
        and row.get("end_reason") == "death"
        and type(row.get("ended_tick")) is int
        and 0 <= row["ended_tick"] <= df_meetings.clock(game).tick
        for row in rows
    )


def kind(first, second, game):
    hostile = min(feeling(first, second, "like"), feeling(second, first, "like")) <= -60
    a, b = public_parents(first), public_parents(second)
    if a & b:
        return "estranged_siblings" if hostile else "siblings"
    if first.ID in b or second.ID in a:
        return "family"
    related = getattr(first, "is_related", None)
    if callable(related) and related(second, cousin_allowed=False):
        return None
    current = second.ID in first.mate and first.ID in second.mate
    prior = death_bond(first, second, game)
    if current or prior:
        if hostile:
            return "estranged_mates"
        affection = min(
            max(feeling(first, second, "romance"), feeling(first, second, "like")),
            max(feeling(second, first, "romance"), feeling(second, first, "like")),
        )
        if first.dead != second.dead:
            return "lasting_love" if prior and affection >= 50 else "separated_mates"
        return "dead_mates" if first.dead else "living_mates"
    if (
        first.moons >= 14
        and second.moons >= 14
        and not any(getattr(cat, "no_mates", False) for cat in (first, second))
        and min(feeling(first, second, "romance"), feeling(second, first, "romance"))
        >= 40
    ):
        return "love_interest"
    if min(feeling(first, second, "like"), feeling(second, first, "like")) >= 60:
        return "friends"
    return None


def text(first, second, category, rng, *, rare=False):
    name = escape(str(second.name))
    pools = {
        "living_mates": (
            f"In the Dark Forest, you recognize {name} by familiar pawsteps. Your mate presses close. "
            '"We can still choose who we are when we wake," comes a quiet whisper, before you practice escaping an unseen pursuer together.',
            f"You find {name} waiting beneath a twisted tree in the Dark Forest. For a little while, "
            "you are simply mates sharing tongues, listening for the call that will send you back to your sleeping bodies.",
        ),
        "dead_mates": (
            f"You and {name} walk together through the Dark Forest. Your mate settles beside you, "
            "and for a little while neither of you has to face the darkness alone.",
            f"In the Dark Forest, {name} nudges your shoulder and challenges you to a training game. "
            "For a moment your mate's laughter makes the dead trees feel less empty.",
        ),
        "lasting_love": (
            f"You meet {name} in the Dark Forest. The distance between life and death falls silent as "
            "your former mate rests beside you. Neither of you is ready to say goodbye again.",
            f"Beneath the Dark Forest's branches, you and {name} speak of the bond death interrupted. "
            "You stay close until the living cat must wake.",
        ),
        "separated_mates": (
            f"In the Dark Forest, you and {name} sit a little apart. Death has changed your lives, "
            "and you speak carefully about what being mates means to you now.",
        ),
        "estranged_mates": (
            f"You encounter {name} in the Dark Forest. The bond between you does not erase the tension; "
            "after a guarded exchange, you take different paths.",
        ),
        "siblings": (
            f"In the Dark Forest, your sibling {name} beckons you closer. You trade quiet observations "
            "about the forest, finding something familiar among the hostile shadows.",
            f"You and your sibling {name} practice covering each other's retreat in the Dark Forest. "
            "Knowing someone is watching your back makes the exercise easier.",
        ),
        "estranged_siblings": (
            f"You cross paths with your sibling {name} in the Dark Forest. The tension follows you "
            "even here, and neither of you lowers your guard.",
        ),
        "family": (
            f"The Dark Forest brings you face to face with {name}. You speak quietly of your family, "
            "sharing a familiar connection in an unforgiving place.",
        ),
        "love_interest": (
            f"In the Dark Forest, you and {name} linger together after training. A hesitant brush of fur "
            "says what neither of you is ready to put into words.",
            f"You find {name} in the Dark Forest and offer to walk alongside. The conversation grows "
            "warmer, though neither of you makes a promise.",
        ),
        "friends": (
            f"In the Dark Forest, your friend {name} makes room beside you. You exchange quiet jokes, "
            "keeping watch for each other beneath the black branches.",
        ),
    }
    if category == "lasting_love" and rare:
        if second.dead:
            return (
                f'In the Dark Forest, {name} touches a nose to yours. "Death did not make me stop loving you," '
                'your former mate says. "But do not hurry to join me. Live the days I cannot." '
                "You stay together until waking pulls you away."
            )
        return (
            f'In the Dark Forest, you rest your muzzle against {name}. "I still love you. '
            'Go back when morning comes," you whisper, unwilling to let your loneliness steal '
            "the living days your former mate still has."
        )
    result = rng.choice(pools[category])
    if category not in ("estranged_mates", "estranged_siblings"):
        trait = str(second.personality.trait).lower()
        if trait in ("nervous", "insecure", "careful"):
            result += " Your companion keeps glancing toward the trees, afraid someone is listening."
        elif trait in ("bold", "confident", "adventurous"):
            result += " Your companion suggests taking the less familiar path together."
        elif trait in ("cold", "reserved"):
            result += " Words are few, but your companion remains beside you."
    return result


def state(player):
    value = (player.history.beginning or {}).get(
        KEY, {"version": 1, "checked": {}, "recent": {}}
    )
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
        or not isinstance(value.get("checked"), dict)
        or not isinstance(value.get("recent"), dict)
    ):
        raise ValueError("Saved Dark Forest companion meetings need review.")
    if any(
        not isinstance(moon, str)
        or not moon.isdecimal()
        or str(int(moon)) != moon
        or not isinstance(row, dict)
        or type(row.get("published")) is not bool
        for moon, row in value["checked"].items()
    ) or any(
        not isinstance(cat, str) or not cat or type(moon) is not int or moon < 0
        for cat, moon in value["recent"].items()
    ):
        raise ValueError("Saved Dark Forest companion dates need review.")
    return value


def write(player, value, moon):
    value["checked"] = {
        key: row for key, row in value["checked"].items() if moon - int(key) <= 24
    }
    value["recent"] = {
        key: when for key, when in value["recent"].items() if moon - when <= 24
    }
    if player.history.beginning is None:
        player.history.beginning = {}
    player.history.beginning[KEY] = value


def response(first, second, game, source, rng):
    category = kind(first, second, game)
    if category is None:
        return None
    rare = category == "lasting_love" and rng.randrange(20) == 0
    result = dict(
        text=text(first, second, category, rng, rare=rare),
        kind=category,
        rare=rare,
        effects={"like": -2, "trust": -1, "comfort": -1}
        if category.startswith("estranged_")
        else {"like": 3, "trust": 2, "comfort": 3},
    )
    if category in ("living_mates", "dead_mates", "lasting_love", "love_interest"):
        result["effects"]["romance"] = 2
    value = deepcopy(state(first))
    value["checked"][str(game.clan.age)] = dict(
        published=True, partner=second.ID, kind=category, rare=rare
    )
    value["recent"][second.ID] = game.clan.age
    write(first, value, game.clan.age)
    return result


def after_turn(owner, game, *, rng=random, event_factory=None):
    player = game.clan.your_cat
    if (
        df_meetings.clock(game).week != 0
        or not df_meetings.present(player, owner, game)
        or str(game.clan.age) in state(player)["checked"]
    ):
        return False
    native = df_flavor_pacing.read(player)["checks"].get(str(game.clan.age))
    if native is not None:
        return False
    candidates = [
        (cat, kind(player, cat, game))
        for cat in owner.all_cats.values()
        if cat is not player and df_meetings.present(cat, owner, game)
    ]
    old = state(player)
    candidates = [
        (cat, category)
        for cat, category in candidates
        if category is not None and game.clan.age - old["recent"].get(cat.ID, -3) >= 3
    ]
    graph = Graph()
    graph.visit(game.cur_events_list)
    for cat in (player, *(cat for cat, _ in candidates)):
        graph.object(cat)
        graph.object(cat.history)
        for relation in cat.relationships.values():
            graph.object(relation)
    stream = rng.getstate()
    from wilder_worlds_core.df_flavor_pacing import _saved

    saved = _saved()
    try:
        value = deepcopy(old)
        value["checked"][str(game.clan.age)] = dict(published=False)
        write(player, value, game.clan.age)
        _saved(False)
        if not candidates or rng.randrange(6):
            return False
        second, _ = rng.choice(candidates)
        result = df_meetings.apply(player, second, game, "df-companion", rng)
        df_meetings.record_story(player, second, game, "df-companion", result)
        if event_factory is None:
            from scripts.event_class import Single_Event

            event_factory = Single_Event
        game.cur_events_list.append(
            event_factory(result["text"], ["relation", "misc"], [player.ID, second.ID])
        )
        return True
    except BaseException:
        graph.restore()
        rng.setstate(stream)
        _saved(saved)
        raise
