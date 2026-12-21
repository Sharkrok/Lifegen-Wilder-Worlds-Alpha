from functools import wraps
from copy import deepcopy
from html import escape
import random
import re

from .hearing_jurisdiction import current_group
from .clan_relations import groups
from .sneaking import history, present

EVENT = "gen_misc_any_traitmisc1"
RETRAINING = frozenset(
    ("medicine cat apprentice", "mediator apprentice", "queen's apprentice")
)
PROFESSIONS = frozenset(
    ("warrior", "deputy", "leader", "elder", "medicine cat", "mediator", "queen")
)
RESOLVED = frozenset(
    ("complete", "completed", "resolved", "cancelled", "withdrawn", "rejected", "ended")
)


def foreign_partner(actor, partner, owner, game):
    return (
        partner is not None
        and partner is not actor
        and owner.all_cats.get(str(partner.ID)) is partner
        and not partner.dead
        and not partner.faded
        and current_group(partner, game.clan) is not None
        and current_group(partner, game.clan) != current_group(actor, game.clan)
    )


def pair_state(actor, partner, game):

    selected = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    if "interwoven-fates" not in selected:
        return None
    from expansions.interwoven_fates import cross_clan_records as records

    try:
        first = records.mapping(actor).get(records.pair_key(actor, partner))
        second = records.mapping(partner).get(records.pair_key(actor, partner))
        if first is None and second is None:
            return None
        pair = records.find(actor, partner)
        if pair is not None and pair["stage"] == "ended":
            return "ended"
        if first is None or first != second:
            return "unverified"
        if pair is not None and pair["since"] <= game.clan.age:
            return pair["stage"]
    except (ValueError, TypeError, KeyError):
        return "unverified"
    return "unverified"


def retraining(actor):
    current = str(actor.status.rank)
    rows = getattr(actor.status, "group_history", ())
    if current not in RETRAINING or len(rows) < 2:
        return False
    latest, earlier = rows[-1], rows[-2]
    return (
        str(latest.get("rank")) == current
        and str(latest.get("group")) == str(actor.status.group_ID)
        and type(latest.get("moons_as")) is int
        and latest["moons_as"] >= 0
        and str(earlier.get("rank")) in PROFESSIONS
    )


def recent_plan(actor, game):

    for row in reversed(history(actor).get("brook_life_events", ())):
        involved = row.get("involved", ())
        details = row.get("details") or {}
        moon = row.get("moon")
        if (
            not involved
            or str(involved[0]) != str(actor.ID)
            or type(moon) is not int
            or not 0 <= game.clan.age - moon <= 3
            or not isinstance(details, dict)
            or details.get("resolved") is True
            or isinstance(details.get("status"), str)
            and details["status"] in RESOLVED
        ):
            continue
        source = str(row.get("text", ""))

        subject = r"(?:" + re.escape(str(actor.name)) + r"|[Yy]ou)"
        leaving = re.search(
            subject
            + r"\s+(?:considers? leaving|plans? to leave|(?:is |are )?thinking (?:of|about) leaving)\b",
            source,
        )
        role = re.search(
            subject
            + r"\s+(?:(?:is |are )?considering (?:a role change|changing (?:roles?|paths?)|becoming)|wants? to become)\b",
            source,
        )
        if leaving:
            group = current_group(actor, game.clan)
            recorded = details.get("clan_group", details.get("group"))
            if recorded is not None and str(recorded) != group:
                continue
            label = row.get("clan")
            if label:
                clan = groups(game.clan)[group]
                normalize = lambda value: (
                    str(value).casefold().removesuffix("clan").strip()
                )
                if normalize(label) not in {
                    normalize(clan.name),
                    normalize(getattr(clan, "displayname", clan.name)),
                }:
                    continue
            return "recorded_departure_intent"
        if role:
            target = source[role.end() :].casefold()
            desired = re.match(
                r"\s*(?:an?\s+)?(medicine cat|mediator|queen|warrior|deputy|leader|elder)\b",
                target,
            )
            if desired and str(actor.status.rank) == desired[1]:
                continue
            return "recorded_role_intent"
    return None


def reason(actor, owner, game):
    if not present(actor, owner, game):
        return None
    if retraining(actor):
        return "active_professional_retraining"
    from .wandering import unhappy, read

    if unhappy(actor, owner, game) is not None:
        return "current_discontent"
    inclination = read(actor, game)
    if (
        inclination is not None
        and inclination["group"] == current_group(actor, game.clan)
        and inclination["stage"] == "considering"
        and inclination["score"] > 0
    ):
        return "saved_wandering_inclination"
    for partner in owner.all_cats.values():
        if not foreign_partner(actor, partner, owner, game):
            continue
        state = pair_state(actor, partner, game)
        if state in ("ended", "unverified"):
            continue
        if partner.ID in actor.mate and actor.ID in partner.mate:
            return "current_cross_clan_mates"
        if state in ("secret_meetings", "secret_mates"):
            return "active_cross_clan_bond"
        relation = actor.relationships.get(partner.ID)
        if (
            partner.ID not in actor.previous_mates
            and actor.ID not in partner.previous_mates
            and relation is not None
            and relation.romance >= 30
        ):
            return "current_cross_clan_feelings"
    return recent_plan(actor, game)


def allowed(event, actor, owner, game):
    return event.event_id != EVENT or reason(actor, owner, game) is not None


def install_execute(owner, game, cats):
    if owner.__dict__.get("_ww_contextual_path_reflection", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if not allowed(self, self.main_cat, cats, game):
            return None
        return native(self, *args, **kwargs)

    owner.execute_event = execute
    owner._ww_contextual_path_reflection = True


THOUGHTS = "ww_player_reflections"
THOUGHT_LINES = {
    "lost_kit": (
        "You wonder what your first parents' nest looked like. Was it as warm as this one?",
        "Sometimes you try to remember a scent from before you came here. Nothing comes to mind.",
        "You wish someone could tell you what your first parents look like.",
        "You tuck your tail around your paws and wonder if your first parents ever think about you.",
        "You wonder if your first parents used to purr you to sleep.",
        "You try to imagine the face you might have nuzzled when you were little. Maybe you’ll find out someday.",
    ),
    "lost_family": (
        "Some mornings you catch yourself wondering what your life would have been like if you'd grown up with your birth parents.",
        "You hear cats reminiscing about their kithood and wonder what your birth parents would remember about yours.",
        "You wonder whether you've inherited a habit from either of your birth parents, perhaps the way you move your ears or flick your tail.",
        "You wish you could remember the smell of the nest you were born in. Even the smallest memory would be something to hold onto.",
        "There's a part of you that still hopes to run into the cats you were born to. You wonder what you would say if you did.",
        "You wonder whether you would have become a different cat if your birth parents had been the ones to raise you.",
        "You think of all the things you'd like to ask your first parents. The list seems to grow with every moon.",
    ),
    "lost_one_kit": (
        "You wonder what your other parent looks like. Would they have fur like yours?",
        "You wish your other parent could come and sit beside you, too.",
        "You try to imagine what your other parent would say if you showed them your favorite toy.",
        "You wonder if your other parent knows how big you're getting.",
        "You wish someone could tell you what your other parent's voice sounds like.",
    ),
    "lost_one": (
        "You wonder how different growing up would have felt with both parents around.",
        "You wonder if the parent you never knew would recognize anything of themselves in you.",
        "Sometimes you think about all the things you would ask your other parent if you had the chance.",
        "You try to picture what your kithood would have been like if your family had been together.",
        "You wonder whether your other parent ever thinks about all the things they've missed.",
        "You catch yourself hoping that one day you'll get to ask your other parent about their own life.",
    ),
    "family_one_kit": (
        "{kit} curls up beside their parent, {parent}. You wonder if your other parent could come and cuddle with you someday.",
        "You hear {kit} telling their parent, {parent}, about a game they played. You wish you could tell your other parent about your favorite games.",
        "{parent} helps their kit, {kit}, clean their paws. You wonder if your other parent would do that for you, too.",
        "You watch {kit} run to their parent, {parent}. You wish you knew where your other parent was.",
        "{kit} falls asleep beside their parent, {parent}. You wonder if you'll ever get to sleep near both your parents.",
    ),
    "family_one": (
        "You watch {kit} rush to greet their parent, {parent}. You wish your missing parent had been here for little moments like that.",
        "{parent} settles beside their kit, {kit}. You wonder what it would have felt like to have both your parents around when you were that young.",
        "You hear {kit} telling their parent, {parent}, about their day. It stings to think of all the things you never got to tell your other parent.",
        "{kit} purrs as their parent, {parent}, curls around them. You envy the time they get to spend together. You wish you could have had that closeness with both your parents.",
        "{parent} bats a feather back to their kit, {kit}. You wish your other parent had been there to play with you when you were that small.",
    ),
    "family_kit": (
        "{parent} curls around their kit, {kit}, in the nursery. You wish your birth parents could curl around you like that.",
        "You watch {kit} proudly show their parent, {parent}, a little feather. You wonder what your birth parents would say if you brought them one.",
        "{parent} smooths their kit's fur, and {kit} starts to purr. You wish your birth parents could come and visit you.",
        "You hear {kit} call to their parent, {parent}. You wish you knew what your birth parents' voices sounded like.",
        "{kit} falls asleep beside their parent, {parent}. You wonder whether your birth parents used to do that with you.",
    ),
    "family_longing": (
        "{parent} washes some moss from their kit's fur, and {kit} leans into them. You wish you could remember having moments like that with {missing}.",
        "{kit} races across the clearing to show their parent, {parent}, a feather. You linger near the nursery, wondering what it would have felt like to bring your discoveries to {missing}.",
        "{parent} listens patiently while their kit, {kit}, babbles about the day. You wish you'd had that time to talk to {missing}.",
        "You spot {kit} dozing beside their parent, {parent}. You try to imagine what it would have been like to fall asleep with {missing} close by.",
        "{parent} nudges their kit, {kit}, affectionately toward the nursery. You smile at them, although it hurts to think of how many moons you spent wishing {missing} could have been there.",
    ),
    "family_envy": (
        "{kit} bounds over to their parent, {parent}, and you feel a flicker of envy. You spent so much of your kithood wishing you could run to {missing} like that.",
        "You pass {parent} and their kit, {kit}, sharing a piece of prey. You wish you could have shared a meal like that with {missing} when you were small. The sight leaves you bitter.",
        "{parent} laughs at something their kit, {kit}, says. You wish you knew what would have made {missing} laugh when you were that age. You turn away, envious of the time they get together.",
        "You watch {kit} nuzzle their parent, {parent}, then realize how tightly you've clenched your claws. You wish you'd had the chance to grow up beside {missing}, too.",
        "You know {kit} has done nothing wrong. It still stings to see them run to their parent, {parent}, when they're upset. You remember how often you wished {missing} could have been there for you.",
        "{kit} calls for their parent, {parent}, across the clearing. Hearing the call reminds you of how much you wanted {missing} beside you as a kit. You wish you could go somewhere quiet for a while.",
    ),
    "family_bitter": (
        "You find yourself avoiding the nursery. Watching {parent} fuss over their kit, {kit}, reminded you how much you wanted that kind of time with {missing}. You weren't prepared for the jealousy it stirred up.",
        "{kit} curls against their parent, {parent}. For a heartbeat you resent how easy it is for them to be together. You wish you'd had that chance with {missing}, and immediately feel guilty for blaming {kit}.",
        "You used to enjoy sitting near the nursery. These days, watching {parent} play with their kit, {kit}, reminds you of all the games you wish you'd gotten to play with {missing}. You'd rather be anywhere else.",
        "{parent} is purring as their kit, {kit}, settles beside them. You look away. Thinking about how little time you had with {missing} is becoming painful.",
        "You catch yourself wishing {kit} would stop calling for their parent, {parent}. It reminds you how much you wanted {missing} to be there when you were young. The jealousy feels unfair, and you know {kit} hasn't done anything wrong.",
        "{kit} trots after their parent, {parent}, chattering about their day. You resent how easy it is for {kit} to share those little things with their parent. You wish you'd had the chance to do the same with {missing}.",
    ),
    "family_healing": (
        "You think of the times you watched kits playing with their parents and felt envious. The memory doesn't sting quite so much today.",
        "You think about the time you lost with your first family. You can't get those moons back, but you'd like to make the most of the ones ahead.",
        "The nursery isn't as difficult to pass as it used to be. You still wonder about your kithood, but the memories you're making now matter too.",
        "You once thought you could never understand where you came from. It feels strange to have some of the answers at last.",
        "You realize you've started looking forward to meals and quiet company with the cats you love. For a while, you can stop dwelling on the time you lost with your birth parents.",
    ),
    "adopted_care": (
        "You think of how much care {cat}, your adoptive parent, has given you. You can love the cat who raised you and still miss your birth parents.",
        "You wish you could ask {cat}, your adoptive parent, about where you came from. You're afraid they'll think you wish they had never taken you in.",
        "Sometimes you feel guilty for missing your birth parents when {cat} has always been the parent you could turn to.",
        "You wonder whether your adoptive parent, {cat}, knows how glad you are that they raised you, even on the days you miss your birth parents.",
        "You think of {cat} and the home they gave you. You wish you'd known your birth parents, but you're grateful you had {cat} to raise you.",
    ),
    "kit": (
        "You wonder how big you'll be when you're old enough to leave the nursery.",
        "You try to count the tails you can see from your nest, but keep losing your place.",
        "You decide that when you're older you'll find the biggest feather in the whole forest.",
        "You watch the shadows moving across the nursery and wonder where they go at night.",
        "You try to imagine what it'll feel like to be an apprentice. Will it happen all at once?",
        "You wonder why naps always seem to come just when you're about to do something interesting.",
    ),
    "training_good": (
        "You keep replaying the last lesson in your head. This time you know exactly what you did right.",
        "You think back to the last lesson with your mentor, {cat}. You've come a long way since your first attempt at it.",
        "You wonder whether your mentor, {cat}, noticed how much better you did during your last lesson. You hope they did.",
        "You wish you could go back out with {cat} and try that exercise again. You feel as though you've finally got the hang of it.",
        "You think of how difficult this lesson felt when you started. It's nice to realize how much you've learned.",
    ),
    "training_bad": (
        "You go over your last lesson again and again. Of course the right move seems obvious now that you're back in camp.",
        "You wish you had asked {cat} one more question before you headed home. You know what to ask next time.",
        "You worry that {cat} might think less of you after your last attempt. Maybe next time will go better.",
        "You try going over {cat}'s instructions from your last lesson in your head. It's frustrating that you can remember them so clearly now.",
        "You keep thinking about where you went wrong during your last lesson with {cat}. Next time, you'd like to listen carefully to their instructions before trying again.",
    ),
    "friend": (
        "You catch yourself saving a little space beside you. Sitting with {cat} has become a habit you rather like.",
        "You wonder when {cat} first started to feel like someone you could count on.",
        "You find yourself hoping to sit with {cat} over your next meal. You'd like to hear how their day has been.",
        "You realize how much easier it feels to face a hard day when you know you'll get to see {cat}.",
        "You wonder whether you've ever told {cat} how much their company means to you.",
        "You feel a small pang of gratitude when you think about having {cat} in your life.",
    ),
    "mate": (
        "You think about the nest you'd like to make with your mate, {cat}, and wonder if you'd ever agree on what makes the best bedding.",
        "You find yourself thinking of {cat} in the middle of an otherwise ordinary day. You can't help purring.",
        "You find yourself looking forward to sharing the next quiet stretch of time with your mate, {cat}. Even chatting about your day has become something you cherish.",
        "You hope {cat} knows how much you treasure their company, even on days when you haven't much to say.",
        "You think about the first time you realized your feelings for {cat} had grown into something more.",
        "You wonder what the next few seasons will bring for you and {cat}. Whatever happens, you'd like to face it together.",
    ),
    "own_kit": (
        "You watch {cat} and wonder what kind of cat they'll grow into. For now, you're glad they’re still small enough to cuddle.",
        "You think about all the things you'd like to teach {cat}. You hope they'll want to listen when the time comes.",
        "You wonder whether {cat} will remember these early moons. You hope they'll look back on them fondly.",
        "You watch {cat} settle into their nest. It occurs to you how quickly the moons seem to be passing.",
        "You wonder how you'll feel the day {cat} finally starts spending more time outside the nursery than inside it.",
    ),
    "recovering": (
        "You keep thinking of the things you could be doing if only you'd recovered already.",
        "You remind yourself that resting is part of getting better. It's difficult to believe that when you're itching to move around.",
        "You wish your body would hurry up and heal. Every day spent waiting feels longer than the last.",
        "You wonder how you'll feel the first time you can stretch your legs properly again.",
        "You catch yourself worrying that your recovery will take longer than you'd hoped. One day at a time, you tell yourself.",
    ),
    "role": (
        "You think about how much you've changed since you were given your first duties. You wonder how much you'll change in the moons to come.",
        "You wonder what sort of cat your younger self imagined you'd become, and whether they'd recognize you now.",
        "You think about the parts of your duties you enjoy most. It's funny which little things have come to matter to you.",
        "You wonder whether the cats who knew you as a kit would be proud if they saw you now.",
        "You catch yourself thinking about what you'd like to learn next. There's still so much you haven't tried.",
        "You wonder what you'd do differently if you could start your training again with everything you know now.",
    ),
    "quiet": (
        "You take a moment to listen to the wind outside camp. You've been so busy that you hadn't noticed how lovely it sounds today.",
        "You stretch out in the clearing and realize there isn't anything in particular you want to do for a little while.",
        "You wonder how many different places you'll see before you grow old.",
        "You find yourself thinking about what you want to remember when you're old and your days are slower.",
        "You breathe in the familiar smells of camp. Even its little imperfections have grown comforting.",
        "You think about all the small things that have changed over the last few moons. Sometimes they pass quicker than you'd like.",
        "You wonder whether tomorrow will bring anything unexpected. For now, you enjoy the quiet.",
        "You catch yourself looking forward to something as small as a good meal and a comfortable nest.",
    ),
}


def missing_family(actor, owner, game):
    from . import found_parentage, initial_parentage
    from .parentage_visibility import display_blood

    beginning = history(actor) or {}
    parents = {pid for pid in (getattr(actor, "parent1", None), getattr(actor, "parent2", None)) if pid}
    known = set(display_blood(actor, actor))
    initial = beginning.get(initial_parentage.KEY)
    found = found_parentage.row_for(actor)
    start = (initial_parentage.valid(initial) and initial["world"] == str(game.clan.name)
             and actor.ID in initial["members"] and initial["state"] == "born"
             and set(initial["parents"]) == parents and len(initial["public"]) < 2)
    adopted = bool(getattr(actor, "adoptive_parents", ()))
    abandoned = str(getattr(actor, "backstory", "")).startswith(("abandoned", "outsider_roots"))
    origin = (found is not None and found["world"] == str(game.clan.name) and len(found["public"]) < 2)
    if (adopted or abandoned or start or origin) and (len(known) < 2 or not parents <= known):
        return True
    from .parent_encounters import book, matched

    data = book(actor)
    if data and data.get("world") == str(game.clan.name):
        group = current_group(actor, game.clan)
        for pid, story in data["cats"].items():
            parent = owner.all_cats.get(pid)
            if (pid in parents and pid in known and isinstance(story, dict)
                    and story.get("recognized") and matched(story)
                    and parent is not None and not parent.dead
                    and (not story.get("reconciled") or current_group(parent, game.clan) != group)):
                return True
    return False


def happy_family(actor, owner, game):
    from .affectionate_gifts import public_parents

    group = current_group(actor, game.clan)
    if group is None:
        return []
    own = public_parents(actor)
    families = []
    for kit in owner.all_cats.values():
        if (kit is actor or not 2 <= kit.moons < 6 or current_group(kit, game.clan) != group
                or not present(kit, owner, game, before_departure=True)):
            continue
        parents = public_parents(kit)
        if actor.ID in parents or own.intersection(parents):
            continue
        for pid in sorted(parents):
            parent = owner.all_cats.get(pid)
            if (parent is None or parent is actor or current_group(parent, game.clan) != group
                    or not present(parent, owner, game, before_departure=True)):
                continue
            bond = parent.relationships.get(kit.ID)
            if bond and getattr(bond, "like", 0) >= 20 and getattr(bond, "trust", 0) >= 0:
                families.append((parent, kit))
    return families


def personal_topics(actor, owner, game, now, rng):
    from .affectionate_gifts import public_parents
    from .relationship_options import have_met

    if actor.moons < 6:
        return [("kit", ())]

    options = [("quiet", ())]
    group = current_group(actor, game.clan)
    if group is not None:
        options.append(("role", ()))
    lesson = (history(actor) or {}).get("training_hollow")
    mentor = owner.all_cats.get(getattr(actor, "mentor", None))
    if (isinstance(lesson, dict) and type(lesson.get("week_tick")) is int
            and 0 <= now - lesson["week_tick"] <= 3 and type(lesson.get("exercise_success")) is bool
            and mentor is not None and not mentor.dead and mentor.ID == lesson.get("mentor")):
        options += [("training_good" if lesson["exercise_success"] else "training_bad", (mentor,))] * 3
    if (getattr(actor, "injuries", {}) or getattr(actor, "illnesses", {})) and actor.not_working():
        options += [("recovering", ())] * 2

    mates, friends, kits = [], [], []
    for pid, bond in actor.relationships.items():
        cat = owner.all_cats.get(pid)
        if cat is None or cat is actor or cat.dead or cat.faded:
            continue
        if actor.moons >= 12 and pid in actor.mate and actor.ID in cat.mate and getattr(bond, "romance", 0) >= 25:
            mates.append(cat)
        elif (getattr(bond, "like", 0) >= 40 and getattr(bond, "trust", 0) >= 20
                and current_group(cat, game.clan) == group and have_met(actor, cat)):
            friends.append(cat)
        if 2 <= cat.moons < 6 and actor.ID in public_parents(cat) and present(cat, owner, game, before_departure=True):
            kits.append(cat)
    for topic, candidates in (("mate", mates), ("friend", friends), ("own_kit", kits)):
        if candidates:
            options += [(topic, (rng.choice(candidates),))] * 2
    return options


def player_thought(game, owner, rng=random):
    from dialogue.voices import temperament
    from .event_records import stamp
    from .services import history_beginning, optional_callback
    from .twoleg_food import tick

    actor = getattr(game.clan, "your_cat", None)
    if (actor is None or not hasattr(owner, "all_cats") or actor.dead or actor.faded
            or actor.moons < 3 or history(actor) is None or owner.all_cats.get(actor.ID) is not actor):
        return None
    group = current_group(actor, game.clan)
    away = optional_callback(game, "native.camp.away_on_journey")
    if (group is not None and not present(actor, owner, game, before_departure=True)
            or group is None and away is not None and away(actor)):
        return None
    now = tick(game)
    state = (history(actor) or {}).get(THOUGHTS)
    if state is None:
        state = dict(last=-1, longing=0, envy=0, topics={})
    if (not isinstance(state, dict) or type(state.get("last")) is not int
            or type(state.get("longing")) is not int or not 0 <= state["longing"] <= 8
            or type(state.get("envy")) is not int or not 0 <= state["envy"] <= 8
            or not isinstance(state.get("topics"), dict) or state["last"] >= now):
        return None
    state = deepcopy(state)
    missing = missing_family(actor, owner, game)
    from .parentage_visibility import display_blood

    known_here = [owner.all_cats[pid] for pid in display_blood(actor, actor)
                  if pid in owner.all_cats and not owner.all_cats[pid].dead
                  and current_group(owner.all_cats[pid], game.clan) == group]
    missing_one = (missing and not getattr(actor, "adoptive_parents", ())
                   and len(known_here) == 1 and len(display_blood(actor, actor)) == 1)
    families = happy_family(actor, owner, game) if missing and group is not None else []
    if rng.random() >= (.72 if families else .55):
        return None

    options = personal_topics(actor, owner, game, now, rng)
    if missing:
        lost_topic = ("lost_one_kit" if actor.moons < 6 else "lost_one") if missing_one else (
            "lost_kit" if actor.moons < 6 else "lost_family")
        options += [(lost_topic, ())] * (2 + state["longing"] // 3)
        if actor.moons >= 6:
            guardians = [owner.all_cats[pid] for pid in getattr(actor, "adoptive_parents", ())
                         if pid in owner.all_cats and not owner.all_cats[pid].dead
                         and getattr(actor.relationships.get(pid), "like", 0) >= 30]
            if guardians:
                options += [("adopted_care", (rng.choice(guardians),))] * 2
        if families:
            if missing_one and actor.moons < 6:
                topic = "family_one_kit"
            elif missing_one and state["envy"] < 2:
                topic = "family_one"
            elif actor.moons < 6:
                topic = "family_kit"
            elif state["envy"] >= 4:
                topic = "family_bitter"
            elif state["envy"] >= 2:
                topic = "family_envy"
            else:
                topic = "family_longing"
            options += [(topic, rng.choice(families))] * 4
    elif state["envy"] > 0 or state["longing"] > 0:
        options += [("family_healing", ())] * 2

    def due(topic):
        last = state["topics"].get(topic, {})
        return isinstance(last, dict) and type(last.get("last", -2)) is int and now - last.get("last", -2) >= 2

    options = [(topic, cast) for topic, cast in options if due(topic)]
    if not options:
        return None
    topic, people = rng.choice(options)
    lines = THOUGHT_LINES[topic]
    previous = state["topics"].get(topic, {})
    used = previous.get("used", [])
    if not isinstance(used, list):
        used = []
    used = [i for i in used if type(i) is int and 0 <= i < len(lines)]
    available = [i for i in range(len(lines)) if i not in used]
    if not available:
        used, available = [], list(range(len(lines)))
    index = rng.choice(available)
    values = {}
    if len(people) == 2:
        values = {"parent": str(people[0].name), "kit": str(people[1].name),
                  "missing": "your other parent" if missing_one else "your birth parents"}
    elif people:
        values = {"cat": str(people[0].name)}
    text = lines[index].format(**values)
    if missing and (topic.startswith("family_") or topic.startswith("lost_") or topic == "adopted_care"):
        state["longing"] = min(8, state["longing"] + 1)
        if topic.startswith("family_") and actor.moons >= 6:
            gain = 2 if temperament(actor) == "blunt" else 1
            state["envy"] = min(8, state["envy"] + gain)
    elif not missing and (state["envy"] > 0 or state["longing"] > 0):
        state["envy"] = max(0, state["envy"] - 1)
        state["longing"] = max(0, state["longing"] - 1)
    state["last"] = now
    state["topics"][topic] = dict(last=now, used=[*used, index])
    from scripts.event_class import Single_Event

    roles = {"y_c": actor, **{f"r_c:{i}": cat for i, cat in enumerate(people)}}
    event = Single_Event(escape(text), ["misc"], cat_dict=roles)
    event._ww_event_unknown_fields = {"ww_private_thought": actor.ID}
    stamp(event, game, [group] if group else [])
    history_beginning(actor)[THOUGHTS] = state
    game.cur_events_list.append(event)
    return event
