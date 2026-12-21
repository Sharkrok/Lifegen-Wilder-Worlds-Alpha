from .death_episodes import saved
from .event_records import stamp


FIRST_STEPS = {
    "2": (
        "The grass bends under your paws. Each blade springs back tipped with silver. "
        "You lick a fleck of light from your chest and find a hundred more caught in your fur. This is StarClan.",
        "You follow a moth up a slope of soft grass. At the crest it flutters right through a star. "
        "You look down. There are stars in your paws, too. You’ve reached StarClan.",
    ),
    "4": (
        "Something cold seeps between your toes. When you pull your paw free of the muck, "
        "the hole fills with black water. You lift your head. There isn’t a single star above the Dark Forest.",
        "A thorn catches in your fur. Behind you, the brambles have already closed over your trail. "
        "The air smells of rotten leaves and the water at your feet is still. You’re in the Dark Forest.",
    ),
    "3": (
        "You put one paw down, then another. The ground holds. Mist curls around your legs, "
        "too thick to see where the path leads. You turn in a slow circle, searching for a scent you know.",
        "For a few heartbeats you follow a thread of familiar scent. A puff of wind takes it away. "
        "There’s a narrow track through the pale grass, but you can’t tell where it goes.",
    ),
}

LAST_MOMENTS = {
    "apprentice": "You try to remember what you were meant to practice tomorrow. For some reason, you can’t.",
    "medicine cat apprentice": "You start to count the leaves in a bundle of herbs. You lose count at three.",
    "medicine cat": "You know what it means when the pauses between breaths grow this long. This time they’re yours.",
    "leader": "You wait for another life to draw you back. This time the silence stretches on.",
    "deputy": "You’re still trying to put a dawn patrol together when the names slip away.",
    "elder": "For a heartbeat you’re small enough to curl up in the hollow of your first nest.",
    "kittypet": "You think of the warm patch the sun makes on the floor each morning.",
    "warrior": "You try to pick up the scent of the trail home. It slips away with your last breath.",
    "queen": "You find yourself listening for the little squeaks that used to wake you.",
    "mediator": "There was something you meant to say. You can almost remember the words.",
}


def arrival_text(cat, serial):
    place = str(cat.status.group_ID)
    if place not in FIRST_STEPS:
        return None
    if cat.moons < 1:
        return {"2": "Warmth all around you. You wriggle closer. Tiny lights tickle your nose.",
                "4": "It’s cold. You curl up tight. Something damp brushes your nose.",
                "3": "The warmth fades. You stretch out a little paw and feel soft grass."}[place]
    if cat.moons < 6:
        return {"2": "You pounce on a spark in the grass. It gets away, but now there’s a whole pawful of stars in your fur!",
                "4": "Your paws sink into cold mud. You squeeze under a root and tuck your nose under your tail. It’s so dark here.",
                "3": "You call out. Your own little mew comes back through the mist. Where’s your nest?"}[place]
    last = LAST_MOMENTS.get(str(cat.status.rank), "You let out a breath. The next one never comes.")
    return last + "\n\n" + FIRST_STEPS[place][(serial - 1) % len(FIRST_STEPS[place])]


def _publish(game, cat, factory, text):
    event = factory(text, ["alert", "birth_death"], [cat.ID], cat_dict={"y_c": cat})
    event._ww_alert_viewer = cat.ID
    stamp(event, game, [str(cat.status.group_ID)] if cat.status.group_ID is not None else [])
    game.cur_events_list.insert(0, event)
    return event


def arrive(game, factory):
    from integration.quarter_moon.clock import Calendar

    world = game.clan
    cat = world.your_cat
    if not cat or not cat.dead or cat.moons < 0 or getattr(cat, "faded", False):
        return
    episode = saved(cat)
    if not episode or episode.get("personal_arrival") == episode["serial"]:
        return
    clock = Calendar.load(world.age, getattr(world, "_ww_weekly_clock", None))
    if episode.get("tick") != clock.tick:
        return
    text = arrival_text(cat, episode["serial"])
    if text:
        event = _publish(game, cat, factory, text)
        episode["personal_arrival"] = episode["serial"]
        return event


def return_to_life(game, factory):
    cat = game.clan.your_cat
    if cat.dead or cat.moons < 0 or getattr(cat, "faded", False):
        return
    if cat.moons < 6:
        words = "Your nose twitches. You sneeze, then let out the loudest squeak you can manage."
    elif str(cat.status.rank) == "leader":
        words = "Your heart thumps once, then again. You’re back. You can feel the pulse of a life beneath your fur."
    else:
        words = "Air rushes into your chest. For a moment all you can hear is your own ragged breathing. You’re alive."
    return _publish(game, cat, factory, words)
