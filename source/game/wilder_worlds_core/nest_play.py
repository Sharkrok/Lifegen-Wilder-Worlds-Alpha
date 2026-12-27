"""A kit can keep one treasure close, even before it fits."""
from html import escape
from .cosmetic_inventory import nest_items, nursery_age
from .services import history_beginning

KEY = "ww_first_keepsake"
PLAY = "ww_nest_play"


def label(item):
    import i18n

    # Collar names combine an art style and a colour. Only the style is translated.
    if item == "ROAD RUNNER FEATHER":
        return "roadrunner feather"
    key = item
    while key:
        name = str(i18n.t(f"cat.accessories.{key}", count=1))
        if not name.startswith("cat.accessories."):
            colour = item[len(key):].strip("_").replace("_", " ")
            if colour and colour != "colorful":
                return colour.rstrip("0123456789") + " " + name
            return name
        key = key.rpartition("_")[0]
    return item.replace("_", " ").lower()


def kind(item, pelt):
    if item in getattr(pelt, "collar_accessories", ()) or "HARNESS" in item:
        return "bell" if "BELL" in item else "collar"
    if "FEATHER" in item:
        return "feather"
    if "SHELL" in item:
        return "shell"
    if item in getattr(pelt, "smallanimals_accessories", ()) or item in getattr(pelt, "aliveInsect_accessories", ()):
        return "visitor"
    if item in getattr(pelt, "plant_accessories", ()) or item in getattr(pelt, "plant2_accessories", ()):
        return "plant"
    return "treasure"


def arrival(kit, item, family, giver):
    category = kind(item, kit.pelt)
    thing = "the " + label(item)
    if category == "visitor":
        return f"Something stirs in the moss where your family made your nest. It’s {thing}, drawn to the warmth of your bedding."
    found = {
        "bell": "by a Twoleg fence", "collar": "caught on a thorn near a Twoleg path",
        "feather": "under a roost", "shell": "among the pebbles at the water’s edge",
        "plant": "in a patch of sunlight beside the trail", "treasure": "on the way home",
    }[category]
    if giver is not None:
        name = str(giver.name)
        if family["adopters"]:
            return (f"When {name} made a nest for you, there was one last thing to add. "
                    f"“I found this {found} the day you came to us.” A nose nudges {thing} against your paw.")
        if "kittypet" in family["kind"] and category in ("bell", "collar", "treasure"):
            return f"{name} tucks {thing} beside you. “My Twolegs left this by the door. I thought you’d like it.”"
        if "outsider" in family["kind"] or "loner" in family["kind"] or "rogue" in family["kind"]:
            return f"“I carried this all the way here,” {name} murmurs. “Found it {found}.” You curl a paw around {thing}."
        if len(family["public"]) == 1:
            return f"“I found this {found} before you were born,” {name} whispers, tucking {thing} into the moss. “I saved it for you.”"
        return f"{name} lays {thing} beside you. “I found this {found}. Look at those paws! You’re holding on already.”"
    if not family["public"] and not family["adopters"]:
        return f"Someone left {thing} tucked into the bedding where you were found. It still carries a faint, unfamiliar scent."
    return f"Your family saved {thing} for you after finding it {found}. It’s tucked into the softest part of your nest."


def introduce(kit, owner, family, game):
    from scripts.event_class import Single_Event
    from . import kit_care, childhood

    items = nest_items(kit)
    data = history_beginning(kit)
    if not items or KEY in data or not family:
        return
    # A hidden parent must not appear in the event text or the cat cards.
    people = (owner.all_cats.get(key) for key in (family["adopters"] or family["public"]))
    giver = next((c for c in people if kit_care.nearby(c, kit) and childhood.present(c, owner, game)), None)
    text = arrival(kit, items[0], family, giver)
    cards = [kit.ID] + ([giver.ID] if giver is not None and kind(items[0], kit.pelt) != "visitor" else [])
    data[KEY] = dict(item=items[0], text=text, tick=family["birth_tick"], cats=cards,
                     names={i: str(owner.all_cats[i].name) for i in cards})
    note = ("You can keep one toy in your nest. Newborns can’t wear accessories, and most won’t fit until "
            "apprenticeship. Open Wardrobe and choose Nest to swap keepsakes.")
    game.cur_events_list.append(Single_Event(escape(text) + "<br><i>" + note + "</i>", ["misc"], cards))


# The kit's own game, a second way to play, and a thought to carry back to camp.
GAMES = {
    "feather": (
        "You blow on the tip of your {toy}. It skips over the moss. One more puff and you pounce. This time you catch it before it lands.",
        "You poke one end of your {toy} under the moss. A bird’s tail sticks out the other side. You creep round to surprise it.",
        "Is trying to make a feather fly again",
    ),
    "bell": (
        "You tap the bell on your {toy} with one claw. The sound stops the instant you cover it with your paw. You try it again. And again.",
        "You’re going to sneak past your {toy} without a sound. You nearly make it before the very tip of your tail gives you away.",
        "Wonders where the little noise inside the bell goes",
    ),
    "collar": (
        "Your {toy} marks the edge of a very deep gorge. You bunch your hind legs, leap and land nose first in the moss.",
        "You roll a ball of moss through the loop of your {toy}. It comes out the other side with half your bedding stuck to it.",
        "Is measuring a leap across an imaginary gorge",
    ),
    "shell": (
        "You hide a scrap of moss beneath your {toy} and pretend it’s a mouse. The mouse is very good at keeping still.",
        "You turn your {toy} over with one paw. The inside feels cool against your nose, even after a whole night in the warm nest.",
        "Wonders what used to live inside the shell",
    ),
    "plant": (
        "You make a little roof with your {toy}. A beetle wanders under it, stays just long enough to inspect your work, then walks out.",
        "You breathe in the scent of your {toy}. If you close your eyes, you can almost see the patch of green where it grew.",
        "Is imagining a forest small enough to fit in a nest",
    ),
    "visitor": (
        "You hold very still. The {toy} edges closer, then freezes when your whiskers twitch. You wonder which of you will move first.",
        "You leave a gap in the moss for the {toy}. When you look back, your visitor has made a path of its own.",
        "Is waiting for a tiny visitor to come back",
    ),
    "treasure": (
        "You bury your {toy} in the moss and turn round three times. Now, where did you put it? A lump beneath your belly gives you a clue.",
        "You build a wall of moss around your {toy}. You’re on guard. Nothing gets past you today, except perhaps a yawn.",
        "Is guarding the most precious thing in the whole nest",
    ),
}


def play(kit, owner, game):
    from . import childhood, initial_parentage, kit_care
    from scripts.event_class import Single_Event

    items = nest_items(kit)
    if not items or not childhood.young(kit) or not childhood.present(kit, owner, game):
        return ""
    data = history_beginning(kit)
    now = childhood.tick(game)
    rows = data.setdefault(PLAY, [])
    if rows and rows[-1]["tick"] == now:
        return rows[-1]["text"]
    item = items[0]
    name = label(item)
    category = kind(item, kit.pelt)
    first, second, thought = GAMES[category]
    previous = sum(row["item"] == item and row["newborn"] == (kit.moons == 0) for row in rows)
    cards = [kit.ID]
    if kit.moons == 0:
        text = ("Something brushes the moss beside you. You turn your nose toward the faint rustle."
                if category == "visitor" else
                f"You stretch out a paw. There’s your {name}, just where you left it. You draw it close and drift off again.")
        if previous and category != "visitor":
            text = (
                f"The nest shifts. You squeak until a gentle nose pushes your {name} back within reach.",
                f"You press your nose to your {name}. It smells of milk and the warm fur all around you.",
                f"Every time you let go of your {name}, you wake up. At last you tuck a paw over it.",
            )[(previous - 1) % 3]
        thought = "Feels a familiar shape beneath one paw" if category != "visitor" else "Is listening to a soft rustle"
    else:
        family = initial_parentage.read(kit)
        siblings = family["members"] if family else ()
        company = (owner.all_cats.get(i) for i in (*siblings, *childhood.known_parents(kit)))
        other = next((c for c in company if c is not kit and kit_care.nearby(c, kit)
                      and childhood.present(c, owner, game)), None)
        if other and previous % 3 == 1 and category != "visitor":
            if nursery_age(other):
                text = (f"“Can I have a turn?” {other.name} asks. You push your {name} across the nest. "
                        "“Only if you can get it past me.” A heartbeat later you’re both upside down in the moss.")
            else:
                text = (f"“Did you have one when you were little?” you ask, nudging your {name}. "
                        f"{other.name} purrs. “I had a pinecone. My mother found it every night by lying on it.”")
            cards.append(other.ID)
        elif previous % 4 == 3:
            text = (f"You wake to find an empty patch of moss where you last saw the {name}. "
                    "You search the whole nest before you think to look behind your tail.")
        elif previous % 4 == 1:
            text = (f"Every time you look away, the {name} seems to move. You narrow your eyes. "
                    "This time you’ll catch it in the act.")
        else:
            text = (first if previous % 4 == 0 else second).format(toy=name)
    kit.thought = thought
    rows.append(dict(tick=now, item=item, text=text, newborn=kit.moons == 0, cats=cards,
                     names={i: str(owner.all_cats[i].name) for i in cards}))
    game.cur_events_list.insert(0, Single_Event(escape(text), ["misc"], cards))
    return text
