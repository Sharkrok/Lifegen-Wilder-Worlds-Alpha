"""Earlier generations have their own lives, without replaying deaths in the current Clan."""
import random

from .afterlife_deeds import condemned
from .clan_relations import groups
from .starting_families import family_tree_only, WORLD

MEMORY = "ww_ancestor_memory"

CLAN = (
    "The apprentices knew which pawprints to follow when the snow covered the trail.",
    "On cold nights, there was always room in the warmest nest for one more kit.",
    "Even the elders came out to listen when the evening patrol brought back a story.",
    "Every apprentice learned the same trick for creeping up on a mouse without stirring a leaf.",
    "The elders still told the story of a hunting lesson that ended with two warriors stuck in a bramble bush.",
    "A scrap of white fur on a thorn was all it took to pick up a lost kit’s trail.",
)
OUTSIDE = (
    "A loose stone beside the path marked the way home, even in the dark.",
    "There was a dry hollow under the roots where the whole litter could sleep through a downpour.",
    "The best hunting spot was a secret shared only with family.",
)
HABITS = {
    "shy": (
        "When the whole Clan called out a new warrior’s name, {name} would wait to offer congratulations in the morning.",
        "The kits knew where to find {name} whenever camp got too noisy. There was just room for two under the brambles.",
    ),
    "playful": (
        "{name} could keep a moss ball in the air for seven swipes. The kits counted every one.",
        "The nursery used to erupt in squeals whenever the tip of {name}’s tail crept in through the entrance.",
    ),
    "proud": (
        "{name} once caught more prey than the entire dawn patrol and made sure every kit in camp heard about it.",
        "Every new warrior had a standing invitation to race {name} back to camp. A few even won.",
    ),
    "compassionate": (
        "When a nest fell empty, {name} slept beside the cat who missed its warmth most.",
        "On cold mornings {name} warmed a patch of bedding in the sun and carried it to the elders.",
    ),
    "abrasive": (
        "“My paws still work,” {name} would grumble whenever anyone tried to help with a heavy catch.",
        "Once, after a quarrel over who snored loudest, {name} dragged a whole nest out into the clearing.",
    ),
    "reserved": (
        "The best way to get a story out of {name} was to share the last watch of the night.",
        "{name} liked to eat at the very edge of camp. A tail curled around a second piece of prey meant company was welcome.",
    ),
    "insecure": (
        "{name} used to whisper patrol reports to the brambles for practice. Once a kit hiding inside supplied a forgotten name.",
        "Long after earning a warrior name, {name} still looked around for a nod of approval after a good catch.",
    ),
    "wise": (
        "When an apprentice missed a catch, {name} would ask, “Where do you think the mouse first heard you?”",
        "{name} could tell which way a patrol had gone by looking at the dew on the grass.",
    ),
    "bloodthirsty": (
        "When a fight broke out, it took more than a call to retreat to bring {name} back across the border.",
        "The elders could tell by the set of {name}’s ears when a border argument was about to turn ugly.",
    ),
    "dark_minded": (
        "It was said that {name} could remember an insult down to the last word, moons after the other cat had forgotten it.",
        "{name} always seemed to be asleep when two cats wanted a private word. One ear would give the game away.",
    ),
    "loyal": (
        "{name} stayed at the camp entrance until the last patrol was in, even on nights when it rained.",
        "If the dawn patrol was a cat short, the deputy knew exactly which nest to prod. {name} would already be stretching.",
    ),
    "bold": (
        "“I’ll go first,” {name} said once, just before vanishing up to the whiskers in a patch of mud.",
        "{name} was the first to follow a terrible growl into the bushes. Inside was a very small kit guarding a very large beetle.",
    ),
    "clever": (
        "{name} taught the apprentices to hunt upwind by making them find a hidden scrap of fresh-kill with their eyes shut.",
        "Once {name} found a gap in the camp wall by following a trail of moss balls out of the nursery.",
    ),
    "gentle": (
        "The smallest kits practised their fiercest leaps on {name}, who always fell over at just the right moment.",
        "{name} would sit with a frightened apprentice and pick burrs out of perfectly clean fur until the shaking stopped.",
    ),
    "honest": (
        "When the elders praised a fine catch, {name} admitted that the mouse had run straight into a paw during a nap.",
        "“I lost the trail,” {name} would say. That was how the youngest apprentices learned they could admit it too.",
    ),
    "disciplined": (
        "Even in leaf-bare, {name} made a circuit of the camp wall before settling down to sleep.",
        "The apprentices joked that {name} could hear a claw slip out during battle practice from the other side of camp.",
    ),
    "eccentric": (
        "{name} could pick out the calls of half a dozen birds and once persuaded one to answer.",
        "The elders often caught {name} staring up at the clouds. Eventually they started looking for familiar shapes too.",
    ),
    "sociable": (
        "{name} knew so many cats at Gatherings that the walk across the clearing could take half the night.",
        "“Move up a whisker,” {name} would say, until half the Clan had squeezed into the same patch of sun.",
    ),
    "gloomy": (
        "{name} expected rain whenever a patrol set out. On the days it came, everyone was glad to know where to shelter.",
        "On the longest nights of leaf-bare, {name} and the elders used to count how many sunrises were left until newleaf.",
    ),
}
ENDINGS = (
    "died of a fever after several days of illness",
    "was caught in a sudden flood",
    "died when a branch broke loose in a storm",
    "died of an infected bite after fighting off a fox",
    "died of cold during a bitter leaf-bare",
)


def destination(cat, home):
    if home is None or cat.no_faith:
        return "3"
    if condemned(cat) or cat.lock_faith == "dark forest" or cat.get_effective_faith() <= -3:
        return "4"
    return "2"


def remember(clan, owner, *, founding=False):
    from dialogue.voices import voice
    from scripts.cat.enums import CatGroup
    from .faith_development import dark_temperament

    households = getattr(clan, WORLD, None)
    if not households:
        return
    homes = groups(clan)
    told = set()
    state = random.getstate()
    try:
        for key in households["ancestors"]:
            cat = owner.all_cats.get(key)
            if (cat is None or cat.faded or not cat.dead
                    or not family_tree_only(cat, clan.your_cat)):
                continue
            history = cat.history
            data = history.beginning
            if (MEMORY in data or data.get("brook_spirit_residence") or data.get("brook_soul_lost")
                    or history.wrong_placement or history.afterlife_acceptance):
                continue
            rows = cat.status.group_history
            home = next((homes[str(row["group"])] for row in reversed(rows[:-1])
                         if str(row["group"]) in homes), None)
            rng = random.Random(f"{clan.name}|ancestor|{key}")
            # These spirits were generated already dead, with an outsider's reduced faith roll.
            if founding and home is not None and cat.lock_faith == "flexible" and not cat.no_faith:
                roll = round(cat.faith * 6)
                if roll == -3 and rng.randrange(4) == 0:
                    cat.no_faith = True
                elif dark_temperament(cat) and roll < 0:
                    cat.faith = roll
                else:
                    cat.faith = max(0, roll + 2)
            target = destination(cat, home)
            # Correct just the generated placeholder. Keep time dead and all living groups.
            if str(cat.status.group_ID) == "3" and target != "3":
                group = CatGroup.STARCLAN_ID if target == "2" else CatGroup.DARK_FOREST_ID
                rows[-1]["group"] = group
                for row in cat.status.standing_history:
                    if str(row["group"]) == "3":
                        row["group"] = group
                cat.pelt.rebuild_sprite = True
                history.add_afterlife_acceptance(cat.status.group)
            ending = rng.choice(ENDINGS)
            if cat.moons >= 120 and rng.randrange(3):
                ending = "died peacefully after a long life"
            pool = OUTSIDE
            if home:
                traits = voice(getattr(getattr(cat, "personality", None), "trait", ""))
                pool = next((lines for tag, lines in HABITS.items() if tag in traits), CLAN)
            place = str(home.name) if home else None
            fresh = [line for line in pool if (place, line) not in told]
            detail = rng.choice(fresh or pool)
            told.add((place, detail))
            data[MEMORY] = dict(home=place,
                                detail=detail,
                                ending=None if history.died_by else ending,
                                unbeliever=cat.no_faith)
    finally:
        random.setstate(state)


def life(cat):
    from html import escape

    data = cat.history.beginning
    record = data.get(MEMORY) if isinstance(data, dict) else None
    if not record:
        return ""
    name = escape(str(cat.name))
    home = record["home"]
    if home:
        clan = escape(home.removesuffix("Clan")) + "Clan"
        origin = f"grew up in {clan}" if cat.backstory == "clanborn" else f"made a home in {clan} after living outside the Clans"
    elif cat.backstory == "current_kittypet1":
        origin = "lived with Twolegs"
    else:
        origin = "lived beyond the Clan borders"
    lines = [f"{name} {origin}.", record["detail"].replace("{name}", name)]
    if record["unbeliever"]:
        lines.append(f"{name} never believed the dead walked among the stars.")
    if record["ending"]:
        lines.append(f"{name} {record['ending']} at {cat.moons} moons old.")
    return " ".join(lines)
