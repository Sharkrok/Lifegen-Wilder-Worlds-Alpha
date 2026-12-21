from dialogue.voices import temperament


ITEMS = {
    "RED FEATHERS": "cardinal feathers", "BLUE FEATHERS": "crow feathers",
    "JAY FEATHERS": "clusters of jay feathers", "JAYFEATHER": "single jay feathers",
    "GULL FEATHERS": "gull feathers", "SPARROW FEATHERS": "sparrow feathers",
    "SWANFEATHER": "swan feathers", "EAGLEFEATHER": "eagle feathers",
    "DRACULAPARROTFEATHER": "parrot feathers",
    "BLUEBELLS": "bluebells", "POPPY": "poppies", "LAVENDER": "lavender flowers",
    "DAISY": "daisies", "CLOVER": "clover", "LILY": "lilies",
    "LILIESOFTHEVALLEY": "lilies of the valley", "ORCHID": "orchids",
    "FORGET ME NOTS": "forget-me-not flowers", "FLOWERCROWN": "flower crowns",
    "WISTERIA": "wisteria flowers", "CATMINT": "catmint",
    "GOLD FERNS": "golden ferns", "FERN": "fern wraps", "MAPLE LEAF": "maple leaves",
    "IVY": "ivy leaves", "ACORN": "acorns", "BAMBOO": "bamboo",
    "REEDS": "reeds", "MOSS": "bundles of moss", "WHEAT": "wheat stalks",
    "SNAILSHELL": "snail shells", "BIRD SKULL": "bird skulls", "ROESKULL": "roe skulls",
    "EGGSHELLS": "eggshells", "BLUEEGGSHELLS": "blue eggshells", "MUSHROOMS": "mushrooms",
    "MONARCH": "monarch butterfly wings", "LUNAR MOTH": "lunar moth wings",
    "TEETHCOLLAR": "collars made of teeth", "WILLOWBARK BAG": "willowbark bags",
    "REDHARNESS": "red harnesses", "STICK": "sticks", "DOGWOOD": "dogwood flowers",
    "FIRBRANCHES": "fir branches",
    "WESTERN COACHWHIP": "coachwhip snakes", "JAY": "jay companions",
    "WHITEPOINSETTIA": "white poinsettias", "BATHARNESS": "bat harnesses",
    "BLACK CICADA": "black cicada wings", "WHITEWOOL": "white wool",
    "MAPLE SEED": "maple seeds", "GRAY RABBIT": "gray rabbit companions",
    "CRAB": "crabs", "OAK LEAVES": "oak leaves", "LAUREL": "laurel leaves",
    "CHERRYPLUMLEAVES": "cherry plum leaves", "BLEEDINGHEART": "bleeding heart flowers",
    "MINTLEAF": "mint leaves", "CATNIP FLOWER": "catnip flowers",
    "PURPLEFLOWERCROWN": "purple flower crowns", "CLAY BROWNCAP POT": "browncap mushroom pots",
    "RADIO": "radios", "SILVERLUNARCHIMES": "silver moon chimes",
    "MARIGOLD": "marigolds", "BLANKET FLOWER": "blanket flowers", "EGG": "eggs",
    "BROWN MOUSE": "brown mouse companions", "WORM": "worms", "BLACK WHEAT": "black wheat stalks",
    "BEETLEJUICE ISOPOD": "black-and-white woodlice",
    "DRIEDORANGE": "dried orange slices", "CREAMWOOL": "cream wool", "BLACKWOOL": "black wool",
    "CLAY DAISY POT": "potted daisies", "LILYPAD": "lily pads", "GRAYWOOL": "gray wool",
    "LADYBUGS": "ladybugs", "FIDDLEHEADS": "fiddlehead ferns", "LILYPADHAT": "lily pad hats",
    "SPINGFEATHERS": "spring feathers", "FAZBEAR": "brown bear toys",
    "ORANGEBUTTERFLY": "orange butterflies", "HONEYCOMB": "honeycomb",
    "RED SQUIRREL": "red squirrel companions", "BROWN AND WHITE RABBIT": "brown-and-white rabbit companions",
    "CUBAN TROGON": "trogon companions", "BLACKBERRY": "blackberries", "HOLLY": "holly",
    "REDCROWN": "red crowns", "YEW": "yew berries", "RED LADYBUG": "red ladybugs",
    "FLOWER MOSS": "flowering moss", "WHITEBEAR": "white bear toys", "BEE": "bees",
    "ORANGE LADYBUG": "orange ladybugs", "YELLOW LADYBUG": "yellow ladybugs",
    "GOLDEN RASPBERRY": "golden raspberries", "LEATHER_GRADIENT_rainbow": "rainbow leather collars",
    "POPTABS": "pop tab necklaces", "SEAWEED": "seaweed", "MINT MOTH": "mint moth wings",
}

ALIASES = {"FERNS": ("FERN",), "LUNA MOTH": ("LUNAR MOTH",), "LILYPADCROWN": ("LILYPADHAT",),
           "SPRING FEATHERS": ("SPINGFEATHERS",), "SPRINGFEATHERS": ("SPINGFEATHERS",),
           "ORANGE BUTTERFLY": ("ORANGEBUTTERFLY",),
           "LADYBUGS": ("RED LADYBUG", "ORANGE LADYBUG", "YELLOW LADYBUG"),
           "RAINBOW COLLAR": ("LEATHER_GRADIENT_rainbow",)}


def resolve_preferences(preferences):
    for group in preferences.values():
        for key, items in group.items():
            if isinstance(items, list):
                group[key] = list(dict.fromkeys(
                    accessory for item in items for accessory in ALIASES.get(item, (item,))
                ))
    return preferences


COMPANIONS = frozenset({"WESTERN COACHWHIP", "JAY", "GRAY RABBIT", "CRAB", "BROWN MOUSE",
                        "WORM", "BEETLEJUICE ISOPOD", "RED SQUIRREL", "BROWN AND WHITE RABBIT",
                        "CUBAN TROGON", "RED LADYBUG", "ORANGE LADYBUG", "YELLOW LADYBUG",
                        "BEE", "ORANGEBUTTERFLY"})

COMPANION_LINES = {
    "like": ("I’ve a soft spot for {item}. I’d be happy to have that kind of company.",
             "I think I’d enjoy keeping {item} around."),
    "favourite": ("Of all the little creatures I could keep close, I like {item} best.",
                  "I love {item}. That’d be my first choice for a little companion."),
    "dislike": ("I’d rather leave {item} alone. I don’t want that kind of company.",
                "Some cats keep {item} around, but I wouldn't want to."),
}


LINES = {
    "like": {
        "quiet": ("I’ve always liked {item}. I’d happily wear some.",
                  "I’d be quite happy with {item} to wear."),
        "blunt": ("I’d pick {item}. Much more my taste.",
                  "If I’m going to decorate my fur, give me {item}."),
        "wry": ("If you ever see me eyeing up {item}, you know why.",
                "I think {item} would make me look rather splendid, don’t you?"),
        "plain": ("I like wearing {item}. Everyone has their own taste, I suppose.",
                  "I’ve got a soft spot for {item}. Such a lovely decoration."),
    },
    "favourite": {
        "quiet": ("Of all the things I could wear, I love {item} the most.",
                  "I’d treasure {item}. That’s my favourite kind of decoration."),
        "blunt": ("Nothing beats {item}. That’s what I’d pick every time.",
                  "My favourite? {item}. Easily."),
        "wry": ("Want to know what would make my day? {item}. I love that look!",
                "Forget the rest! Give me {item} and I’ll be delighted."),
        "plain": ("My favourite decoration? {item}. I never get tired of that look.",
                  "If I could choose one kind of decoration, it would be {item}."),
    },
    "dislike": {
        "quiet": ("I don’t really like wearing {item}. I hope that doesn’t sound ungrateful.",
                  "I’d rather leave {item} for someone else."),
        "blunt": ("Keep {item} away from my fur. Not my sort of thing at all.",
                  "If you’re ever stuck for a gift for me, skip the {item}."),
        "wry": ("If I ever turn up wearing {item}, assume somebody lost a bet.",
                "{item}? On me? I think I’ll pass!"),
        "plain": ("I’m not much of a fan of {item} as accessories.",
                  "Some cats like {item}, but I’d rather wear something else."),
    },
}

KIT_LINES = {
    "like": ("I like {item}! I want to wear some when I’m bigger!",
             "Do you think {item} would look nice on me? I really like that kind of decoration!"),
    "favourite": ("My very favourite thing to wear is {item}!",
                  "I love {item} best! Can we look for some one day?"),
    "dislike": ("I don’t want {item} in my fur. I don’t like that kind of decoration!",
                "Some cats like {item}, but I don’t!"),
}


def preference(trait, item, preferences, clusters):
    return rating(item, preferences.get("favourites", {}).get(trait, ()),
                  [preferences.get(group, {}) for group in clusters(trait) if group])


def rating(item, favourites, groups):
    if item in favourites:
        return "favourite"
    if any(item in group.get("like", ()) for group in groups):
        return "like"
    if any(item in group.get("dislike", ()) for group in groups):
        return "dislike"
    return "neutral"


def runtime_data():
    from scripts.cat.pelts import Pelt
    from scripts.game_structure.localization import load_lang_resource
    from scripts.lifegen_utility import get_cluster

    preferences = resolve_preferences(load_lang_resource("accessory_preferences.json"))
    return preferences, get_cluster, set(Pelt.all_lifegen_accessories)


def familiar(giver, recipient):
    from .close_gifts import close_ties
    from .relationship_accounts import thought_owner

    if not close_ties(giver, recipient):
        return False
    roles = {"m_c": giver, "r_c": recipient}
    edge = giver.relationships[recipient.ID]
    shared = {line.partition(" - ")[0].partition(" (")[0]
              for line in (getattr(edge, "log", ()) or ())
              if isinstance(line, str) and line.strip() and thought_owner(line, roles) is None}
    return len(shared) >= 3


def gift_pool(giver, recipient, items, player, *, data=None):
    items = list(items)
    if giver is player or giver is None or giver is recipient or not familiar(giver, recipient):
        return items
    preferences, clusters, available = data if data is not None else runtime_data()
    trait = str(recipient.personality.trait)
    favourites = preferences.get("favourites", {}).get(trait, ())
    groups = [preferences.get(group, {}) for group in clusters(trait) if group]
    weights = {"favourite": 12, "like": 8, "neutral": 3, "dislike": 1}
    return [item for item in items for _ in range(weights[rating(item, favourites, groups)] if item in available else 1)]


def gift_reaction(giver, recipient, item, player, *, data=None):
    if giver is None or giver is player or giver is recipient:
        return None
    preferences, clusters, _ = data if data is not None else runtime_data()
    return preference(str(recipient.personality.trait), item, preferences, clusters)


def gift_effect(giver, recipient, reaction):
    amount = {"favourite": 5, "like": 2, "dislike": -4}.get(reaction, 0)
    if not amount:
        return
    edge = recipient.relationships.get(giver.ID)
    if edge is not None:
        edge.like = max(-100, min(100, edge.like + amount))


def options(cat, recent, preferences, clusters, available):
    trait = str(cat.personality.trait)
    favourites = preferences.get("favourites", {}).get(trait, ())
    groups = [preferences.get(group, {}) for group in clusters(trait) if group]
    style = temperament(cat)
    owned = set(cat.pelt.inventory)
    result = []
    for reaction, styles in LINES.items():
        candidates = [item for item in ITEMS if item in available and item not in owned
                      and rating(item, favourites, groups) == reaction]
        if not candidates:
            continue
        templates = KIT_LINES[reaction] if cat.moons < 6 else styles[style]
        for index, template in enumerate(templates):
            def priority(item):
                identifier = f"accessory.{reaction}.{item}.{index}"
                return (identifier in recent,
                        recent.index(identifier) if identifier in recent else -1)

            item = min(candidates, key=priority)
            identifier = f"accessory.{reaction}.{item}.{index}"
            if item in COMPANIONS:
                template = COMPANION_LINES[reaction][index]
            line = template.format(item=ITEMS[item])
            result.append((identifier, line[0].upper() + line[1:], ()))
    return result


def hints(cat, recent):
    if not hasattr(getattr(cat, "pelt", None), "inventory"):
        return []
    return options(cat, recent, *runtime_data())


LEGACY_LINES = {
    "silly_mate_leafgift": {"intro": {3: "Aw, I’m no good at words! I found this leaf and thought of you. Here, it’s yours!"}},
    "unabashed_general2": {"intro": {1: "I was thinking about finding something to decorate my fur with.",
                                      2: "We could look for accessories together sometime. What would you pick?"}},
    "upstanding_they_grief4": {"intro": {1: "I found this in r_c:0’s nest... StarClan, it’s already wilting."}},
    "Grief_kitten_H1": {"intro": {3: "These remind me of r_c:0. Everything seems to remind me of {PRONOUN/r_c:0/object} lately."}},
    "sweet_kit_12": {"intro": {1: "I hope you like it! I picked the flowers myself!"}},
    "livingskill_treasure_SQ1~1": {"intro": {2: "I don’t mean to reminisce too much, though! I’m building up a new collection here."}},
    "neurotic_skillartistan_SQ2": {"intro": {3: "I asked for advice. r_c:1 suggested putting bluebells near the back, and r_c:2 suggested yellow and orange flowers for the entrance."}},
    "sweet_warrior_24": {"intro": {1: "I found some super soft moss and thought it’d be perfect for you. I put a few flowers beside it too, in case you want them."}},
    "assertivekit_9": {"intro": {1: "I like fresh-kill and puddles and rain and rainclouds and normal clouds and my friends and c_n and fighting and playing and sleeping and ..."},
                       "stay_and_listen": {1: "Plus, I like fishes, even though r_c:0 thinks fishes are yucky, and I like snowflakes, and clouds, and -- OOH, you wanna know what I REALLY like?"}},
}

FEATHER_SCENES = {
    "introspective_like_2": (1, "I found something lovely today. I’ve always liked {item}.", "I found a feather today. I wonder what bird it came from."),
    "assertivekit_2": (1, "I like collecting {item} too!", "Look how it floats when I drop it!"),
    "stable_kit_04": (2, "I’d love to find {item} to wear when I’m bigger!", "Did you see how high that bird flew? I want to learn to climb that high!"),
}


def revise(key, block, cat):
    if key not in LEGACY_LINES and key not in FEATHER_SCENES:
        return None
    from copy import deepcopy

    revised = deepcopy(block)
    for scene, changes in LEGACY_LINES.get(key, {}).items():
        for index, line in changes.items():
            if index < len(revised.get(scene, ())):
                revised[scene][index] = line
    if key in FEATHER_SCENES:
        index, positive, neutral = FEATHER_SCENES[key]
        if len(revised.get("intro", ())) <= max(index, 2):
            return None
        preferences, clusters, available = runtime_data()
        trait = str(cat.personality.trait)
        liked = [item for item in ITEMS if "FEATHER" in item and item in available
                 and preference(trait, item, preferences, clusters) in ("like", "favourite")]
        revised["intro"][index] = positive.format(item=ITEMS[liked[0]]) if liked else neutral
        if key == "introspective_like_2":
            revised["intro"][2] = "I saw it lying there when I got back to camp."
        elif key == "assertivekit_2":
            revised["intro"][2] = "I can’t wait until I’m old enough to explore the territory myself!"
    return revised
