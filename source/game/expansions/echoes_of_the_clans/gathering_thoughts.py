"""Thoughts grounded in the cats actually sitting together at Fourtrees."""
from random import Random

from dialogue.voices import disposition, temperament
from .gathering_evening import distance, speakers


def thought(cat, here, other, there, speaker, rng):
    role = here["role"]
    if other is None:
        return "Listens to the wind in the oaks while the moon climbs over Fourtrees."
    name = str(other.name)
    mood = disposition(cat, other)
    voice = temperament(cat)
    foreign = here["group"] != there["group"]
    if mood in ("hostile", "guarded"):
        if voice == "blunt":
            return f"Has a few things to say to {name} once the truce is over."
        return rng.choice((
            f"Is relieved the full moon gives {name} a reason to keep those claws sheathed.",
            f"Would have chosen another spot if they’d seen {name} there sooner.",
            f"Is trying to listen for news without turning their back on {name}.",
        ))
    if speaker is cat:
        return f"Is making sure {name} can hear every word from the rock." if voice == "blunt" else (
            f"Finds it easier to speak to the whole clearing by looking straight at {name}.")
    if speaker is not None and (other is speaker or rng.random() < .34):
        talk = str(speaker.name)
        if disposition(cat, speaker) in ("hostile", "guarded"):
            return f"Is listening for what {talk} leaves out of the report."
        if role == "apprentice":
            return f"Repeats the names in {talk}’s news under their breath to remember them back in camp."
        if role in ("leader", "deputy"):
            return f"Watches the cats below the rock for their reaction to {talk}’s news."
        if other is speaker:
            return f"Is straining to hear {talk} over the whispers at the foot of the rock."
        return rng.choice((
            f"Is saving a question for {name} until {talk} finishes speaking.",
            f"Glances at {name} to see if that part of {talk}’s report came as a surprise.",
            f"Leans around {name} for a better view of {talk} on the rock.",
        ))
    if mood in ("devoted", "close", "friendly"):
        if foreign:
            return rng.choice((
                f"Has been saving a story for {name} since the last full moon.",
                f"Hopes there’ll be time to hear how {name} has been before the Clans part.",
                f"Is glad the truce means they can greet {name} without a border between them.",
            ))
        if voice == "quiet":
            return f"Finds the clearing a little less overwhelming with {name} here."
        return rng.choice((
            f"Knows better than to look at {name} when they’re both trying so hard not to laugh.",
            f"Is keeping a patch of dry leaves beside them clear for {name}.",
            f"Wants to compare what they’ve heard with {name} on the way home.",
        ))
    if role in ("medicine cat", "medicine cat apprentice"):
        return rng.choice((
            f"Wonders whether {name} knows a way to keep mice out of the herb store.",
            f"Is trying to work out which herb they can smell on {name}’s fur.",
            f"Wants to ask {name} how much yarrow to set aside before leaf-bare.",
        ))
    if role == "leader":
        return rng.choice((
            f"Is watching {name} from the rock, wondering which news will travel fastest tonight.",
            f"Is waiting for {name} to settle before asking for silence.",
            f"Would give a mouse to know why {name} keeps glancing at the trees.",
            f"Is hoping {name} will leave the border quarrels for another night.",
            f"Is trying to catch {name}’s eye to see who wants to speak first.",
        ))
    if role == "deputy":
        return rng.choice((
            f"Would like to hear what {name} makes of the latest border patrols.",
            f"Is counting how many warriors came with {name} tonight.",
            f"Is watching for a signal from {name} as the crowd grows louder.",
        ))
    if role == "apprentice":
        return rng.choice((
            f"Wonders how many Gatherings {name} has been to.",
            f"Is trying to pick out {name}’s Clan scent among so many others." if foreign else
            f"Is tempted to ask {name} if the Great Rock looks this high in daylight.",
            f"Wants to see if {name} can name all the leaders without looking up at the rock.",
        ))
    if voice == "quiet":
        return f"Is trying to work up the nerve to greet {name}." if foreign else (
            f"Is grateful that {name} seems just as happy to listen as to talk.")
    if voice == "blunt":
        return f"Would rather ask {name} about the border outright than trade half a dozen rumors."
    if voice == "wry":
        return rng.choice((
            f"Is resisting the urge to flick an oak leaf onto {name}’s head.",
            f"Is wondering how long it will take {name} to notice the moth on their ear.",
        ))
    if foreign:
        return rng.choice((
            f"Wonders if the hunting is as good as {name} makes it sound.",
            f"Is curious about the unfamiliar scent clinging to {name}’s paws.",
            f"Is tempted to ask {name} what the leaders look like from the other side of the clearing.",
        ))
    return rng.choice((
        f"Hopes {name} caught the rest of the story that was going around the clearing.",
        f"Is trying to follow {name}’s gaze through the crowd.",
        f"Edges over so {name} can see past the cats in front.",
        f"Wants to ask {name} who the deputies are watching so closely.",
    ))


def thoughts(report, positions, seat, owner):
    step = seat.get("step", 0)
    line = speakers(report, owner) if step > 0 else []
    speaker = owner.all_cats.get(line[step - 1][1]["id"]) if 0 < step <= len(line) else None
    cats = {i: owner.all_cats[i] for i in positions if i in owner.all_cats}
    result = {}
    for ident, cat in cats.items():
        here = positions[ident]
        nearest = sorted((i for i in cats if i != ident), key=lambda i: distance(here, positions[i]))[:4]
        rng = Random(f"{report['id']}|{step}|{ident}|thought")
        # A familiar face or a grudge can draw attention across a few places.
        target = next((i for i in nearest if disposition(cat, cats[i]) != "neutral"), None)
        if not target and nearest:
            target = rng.choice(nearest[:2])
        result[ident] = thought(cat, here, cats.get(target), positions.get(target), speaker, rng)
    return result
