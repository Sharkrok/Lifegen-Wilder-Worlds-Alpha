from copy import deepcopy
from math import isfinite
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import rank as pp_rank
from .calling import CallPlan
from .catalog import templates
from .eligibility import SILVERPELT, INTERWOVEN, EMBERS
from . import records


def catalogue(selected):
    return [
        q
        for q in templates()
        if (q["family"] != "diplomacy" or INTERWOVEN in selected)
        and (
            q["family"] not in ("vengeance", "dark_war", "spirit_rescue")
            or EMBERS in selected
        )
    ]


def review_arc(arc, moon, *, tick=None):
    saved = arc.get("interpretations", {})
    records.require(isinstance(saved, dict), "interpretations")
    for key, row in saved.items():
        records.require(
            isinstance(key, str) and "|" in key and isinstance(row, dict),
            "interpretation row",
        )
        ident, stage = key.rsplit("|", 1)
        records.require(
            bool(ident)
            and stage in records.STAGES
            and row.get("cat") == ident
            and row.get("stage") == stage
            and row.get("rank") in ("medicine cat", "medicine cat apprentice")
            and all(isinstance(row.get(k), str) and row[k] for k in ("name", "text"))
            and type(row.get("score")) in (int, float)
            and isfinite(row["score"])
            and 0.05 <= row["score"] <= 0.95
            and row.get("quality") in ("close", "partial", "tangential", "mistaken")
            and type(row.get("moon")) is int
            and arc["started"] <= row["moon"] <= min(moon, arc.get("concluded", moon))
            and not any(k in row for k in ("version", "schema")),
            "interpretation identity/date/format",
        )
        if "ww_tick" in row:
            records.require(
                type(row["ww_tick"]) is int
                and row["ww_tick"] >= 0
                and row["ww_tick"] // 4 == row["moon"]
                and row["ww_tick"] <= (moon * 4 + 3 if tick is None else tick),
                "interpretation week",
            )


def readers(owner, game):
    clan = game.clan
    group = current_group(clan.your_cat, clan)
    return tuple(
        cat
        for cat in owner.all_cats_list
        if member(cat, group)
        and pp_rank(cat) in ("medicine cat", "medicine cat apprentice")
    )


def read(owner, game, state, *, selected):
    if SILVERPELT not in selected:
        return []
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    records.validate(state, str(game.clan.name), clock.moon)
    active = state["active"]
    if not active:
        return []
    review_arc(active, clock.moon, tick=clock.tick)
    saved = active.get("interpretations", {})
    return [
        deepcopy(saved[str(cat.ID) + "|" + active["stage"]])
        for cat in readers(owner, game)
        if str(cat.ID) + "|" + active["stage"] in saved
    ]


def plan(owner, game, state, rng, *, selected):
    selected = frozenset(selected)
    if SILVERPELT not in selected:
        return None
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    records.validate(state, str(clan.name), clock.moon)
    if not state["active"]:
        return None
    review_arc(state["active"], clock.moon, tick=clock.tick)
    updated = deepcopy(state)
    old_keys = set(updated["active"].get("interpretations", {}))
    _, changed = _fill(owner, game, updated, catalogue=catalogue(selected))
    if not changed:
        return None
    for key, row in updated["active"]["interpretations"].items():
        if key not in old_keys:
            row["ww_tick"] = clock.tick
    review_arc(updated["active"], clock.moon, tick=clock.tick)
    before = rng.getstate()
    return CallPlan(
        clan,
        (clock.moon, deepcopy(getattr(clan, "_ww_weekly_clock", None))),
        selected,
        state["revision"],
        updated,
        [],
        before,
        before,
        origin="interpretations",
        player=clan.your_cat,
        leader=getattr(clan, "leader", None),
        runtime=getattr(game, "_wilder_worlds_runtime", None),
    )


def interpretation_score(cat, state):
    reasoning = ancestral = 0
    skills = getattr(cat, "skills", None)
    for skill in (getattr(skills, "primary", None), getattr(skills, "secondary", None)):
        if not skill or getattr(skill, "interest_only", False):
            continue
        strength = min(1, max(0, float(getattr(skill, "points", 0)) / 29))
        path = str(getattr(getattr(skill, "path", None), "name", "")).upper()
        if path in (
            "CLEVER",
            "THINKER",
            "INSIGHTFUL",
            "SENSE",
            "SCHOLAR",
            "LORE",
            "PROPHET",
        ):
            reasoning = max(reasoning, strength)
        if path in ("STAR", "OMEN", "DREAM", "CLAIRVOYANT", "PROPHET", "GHOST"):
            ancestral = max(ancestral, strength)
    trait = str(cat.personality.trait).lower()
    temperament = (
        0.06
        if trait
        in (
            "wise",
            "thoughtful",
            "careful",
            "patient",
            "inquisitive",
            "curious",
            "logical",
        )
        else -0.06
        if trait in ("oblivious", "impulsive", "childish")
        else 0
    )
    received = participated = 0
    for past in state.get("completed", []):
        if str(cat.ID) in past.get(
            "original_receivers", past.get("receivers", [past.get("receiver")])
        ):
            received += 1
        elif str(cat.ID) in list(
            map(str, past.get("participants", past.get("party", [])))
        ):
            participated += 1
    return max(
        0.05,
        min(
            0.95,
            0.12
            + 0.25 * min(1, max(0, float(cat.experience) / 321))
            + 0.35 * reasoning
            + 0.15 * ancestral
            + temperament
            + min(0.06, 0.015 * received)
            + min(0.03, 0.0075 * participated),
        ),
    )


_OMENS = {q["id"]: q["omen"] for q in templates()}
_READINGS = {
    "exploration_1": (
        (
            "Bitter water tastes of salt. I’d search the coast for a trail wide enough to get our kits through.",
            "If we had to lead everyone past those cliffs, I’d want a path the tide couldn’t reach. Maybe that’s what we’re meant to find.",
        ),
        (
            "I keep tasting salt when I think about that dream. What frightens me is how many pawprints there are.",
            "How does one little path shelter so many cats? Unless they’re all going somewhere together…",
        ),
    ),
    "exploration_2": (
        (
            "If we lose our hunting grounds, we’ll need somewhere else to find prey. What about those meadows beyond our border?",
            "Grass springs back after a rabbit runs through it. I think StarClan’s showing us where to hunt if the prey here runs thin.",
        ),
        (
            "Roots coming loose sounds like losing our home. I hope I’m wrong about that part.",
            "Why would the grass hold when the trees can’t? I’d like to know which way the wind was blowing.",
        ),
    ),
    "exploration_3": (
        (
            "If the river rises that far, our scent trails will wash away. We’d best find a dry hollow up on the ridge.",
            "Think of the kits if the water comes at night. We ought to know a way to higher ground before we need it.",
        ),
        (
            "I don’t like how quickly those tracks vanish. Did the water reach the cats who made them?",
            "Those roots must belong to a very old tree. I wonder if anyone knows it.",
        ),
    ),
    "reunion_1": (
        (
            "A branch can break and still put out leaves. What if some of the cats we lost are living beyond the quarry?",
            "I’d look past the old quarry for cats who once shared our dens. They might need more than a familiar scent to trust us again.",
        ),
        (
            "Those buds are alive. Whatever broke that branch didn’t take everything with it.",
            "I’m trying to picture the tree that branch came from. Was it one we’d know?",
        ),
    ),
    "reunion_2": (
        (
            "Thunder that runs along the ground sounds like a Thunderpath to me. Our missing Clanmate might be on the other side.",
            "I’d check the edges of the Twoleg nests. A cat could cross the Thunderpath once and be too frightened to cross back.",
        ),
        (
            "Those pawprints go on. That’s enough to make me want to keep looking.",
            "Was the thunder getting louder or quieter? That might tell us which way to go.",
        ),
    ),
    "reunion_3": (
        (
            "Those sound like kits calling. I’d start in the old pasture and listen for a grown cat answering them.",
            "If there’s a family lost in that tall grass, we’ll need a way back that little paws can manage too.",
        ),
        (
            "How many voices did you hear? I’m worried about the quietest one.",
            "There’s grass taller than a cat in a dozen places. I wish I knew what used to grow there.",
        ),
    ),
    "healing_1": (
        (
            "Green under the snow… Catmint can survive a hard frost in a sheltered patch. I’d try the foothills.",
            "I think there’s catmint growing where the mountain wind can’t get at it. If we find any, leave the roots in the ground.",
        ),
        (
            "A green breath makes me think of the smell of crushed leaves. Which leaves, though?",
            "Even in leaf-bare, a little warmth can keep something alive. Where would we find that warmth?",
        ),
    ),
    "healing_2": (
        (
            "I’ve tasted roots bitter enough to curl my whiskers. Some are just what we need for an infected wound. I’d ask a marsh healer.",
            "If we go digging in the marsh for medicine, let a cat who knows those plants show us which roots are safe.",
        ),
        (
            "I wouldn’t choose a leaf by its scent after hearing that. Do you remember anything about its shape?",
            "Why the root and not the leaf? I’ll have to think about that.",
        ),
    ),
    "healing_3": (
        (
            "How do you carry tomorrow in your mouth? Seeds. I think we’re meant to bring back enough to grow our own herbs.",
            "We could fill the den once and run short again by leaf-bare. I’d ask the valley cats where their herbs survive the cold.",
        ),
        (
            "I can name every leaf we’ve run out of. I don’t know which one the dream means.",
            "There’s a difference between knowing a plant and knowing where to find it. That part I understand.",
        ),
    ),
    "water_1": (
        (
            "Something upstream must be holding the water back. We’ll need to give it somewhere to go before we pull anything loose.",
            "Could those teeth be branches jammed across the stream? I’d look for a way to let a little water through at a time.",
        ),
        (
            "I can almost hear water on the other side of those teeth. I can’t tell what’s holding it there.",
            "If the river still has a voice, why can’t we hear it from here?",
        ),
    ),
    "water_2": (
        (
            "Put an ear to the limestone. I think there’s a spring running under those hills.",
            "Water can run a long way underground. I’d look for an opening higher up the hill before squeezing into any cracks.",
        ),
        (
            "I know that ache in the pads after a long dry spell. The stone puzzles me.",
            "What if we’ve been looking straight at it when we should’ve been listening?",
        ),
    ),
    "water_3": (
        (
            "Sea water can look as clear as rain. Follow the reeds inland, past the reach of the tide.",
            "I’d look for a freshwater channel in the delta. Find out where the reeds grow thickest when the tide is high.",
        ),
        (
            "What worries me is that something can look so clean and still leave us thirsty.",
            "The reeds matter somehow. Did they bend toward the water or away from it?",
        ),
    ),
    "mountain_aid_1": (
        (
            "I think the cats in the high caves are calling for help. Something may have cornered them up there.",
            "If a predator has them pinned on a ledge, they’ll need someone below to keep a way out clear.",
        ),
        (
            "That cry could carry a long way on the wind. I can’t tell how far away it started.",
            "Do you think they know anyone heard them?",
        ),
    ),
    "mountain_aid_2": (
        (
            "If the pass is blocked, the cats on the far side may be cut off. I’d look for a way over the ridge.",
            "Where the wind sweeps the snow off the stone, we might find a trail back to the mountain camp.",
        ),
        (
            "When I hear about a door closing, I worry about who’s still on the other side.",
            "It’s the sky I keep coming back to. How can it remember a path?",
        ),
    ),
    "mountain_aid_3": (
        (
            "The highland cats can’t guard every approach alone. Maybe we could take a turn on watch with them.",
            "I doubt sharpening our claws will settle this. We should find out where the high valley cats think the border runs.",
        ),
        (
            "A nest that high sounds safe enough to me. What could reach it?",
            "I wonder if they’ve been trying to guard the wrong thing.",
        ),
    ),
    "diplomacy_1": (
        (
            "Who fed us when we had nothing? If it was the cats by the river, it’s time we took prey to them.",
            "I’d go to the river settlements with food and a pair of willing paws. We can ask for favors once we’ve paid our debt.",
        ),
        (
            "I can’t stop wondering whose kindness we forgot.",
            "I hear hunger in that dream, but I don’t know whose belly is empty.",
        ),
    ),
    "diplomacy_2": (
        (
            "If two patrols fight over the ford, both Clans will suffer. I’d have them walk the scent line together.",
            "Let both sides show us where the trail breaks. Until then, I’d put a cat from each bank on watch at the crossing.",
        ),
        (
            "Every cat downstream drinks that water. Whatever goes wrong won’t stay on one bank.",
            "I wonder if the cats on the far shore heard the same warning.",
        ),
    ),
    "diplomacy_3": (
        (
            "I’d go back to the old gathering hollow and ask the other cats how they tell that story. We may owe them a promise.",
            "An alliance can die just because no one speaks of it. Maybe it’s time both sides said the old words again.",
        ),
        (
            "Who used to be in that story? I’d hate to think we’ve forgotten a name that mattered.",
            "I can hear the reeds in that dream more clearly than the voice.",
        ),
    ),
    "contact_1": (
        (
            "What holds the moon when the sky goes dark? Still water. There might be a spring in the mountains where we can reach StarClan.",
            "I’d clear the silt from the mountain spring and wait for moonlight on the water. Maybe the ancestors could meet us there.",
        ),
        (
            "A reflection can look like a whole sky. I don’t know which one we’re meant to follow.",
            "I keep picturing the moon at my paws. I wish I knew where I was standing.",
        ),
    ),
    "contact_2": (
        (
            "If we can hear the stars beneath the roots, the old way to StarClan may still be open somewhere in that cavern.",
            "I’d ask the cat who had the dream to describe the cave again. A turn they remember might lead us around the blockage.",
        ),
        (
            "At least the stars are still singing. I wish I knew how to answer.",
            "I can picture the roots, but I can’t tell which side of them we’re on.",
        ),
    ),
    "contact_3": (
        (
            "Someone living needs to keep vigil on the ridge. I think that’s where StarClan will answer us.",
            "What if we’ve been waiting in the wrong place? I’d try a night among the stones at the top of the ridge.",
        ),
        (
            "That hollow sounds terribly quiet. I wonder how long it’s been that way.",
            "A living light… Do they mean one of us?",
        ),
    ),
    "dark_war_1": (
        (
            "I’m afraid the Dark Forest is coming for us in our sleep. I’d set a watch tonight and tell the neighboring Clans why.",
            "Those roots sound like claws reaching into our nests. We need cats on guard against the Dark Forest until dawn.",
        ),
        (
            "The part that scares me is how close those roots get to the nest.",
            "If it happens before dawn, how much time do we have?",
        ),
    ),
    "dark_war_2": (
        (
            "Someone living may be helping the Dark Forest. I’d ask who’s seen cats slipping off toward the abandoned hollow.",
            "I think the Dark Forest has friends on this side of the border. Before we name anyone, we need a cat who saw it happen.",
        ),
        (
            "Is the danger in the dream itself, or beside the cat who’s dreaming?",
            "A thorn can work its way in long before you feel it. I wonder what we’ve missed.",
        ),
    ),
    "dark_war_3": (
        (
            "What if StarClan means to fight beside us? We should find a crossing we can hold together against the Dark Forest.",
            "I’d warn the cats on guard. If our ancestors come to help, they’ll need a way across too.",
        ),
        (
            "Those fallen stars sound almost like cats I used to know.",
            "Are the roots reaching for us or for the stars?",
        ),
    ),
    "vengeance_1": (
        (
            "A cat we drove out might have found allies across the border. I’d ask a leader with no quarrel in this to hear what’s been seen.",
            "Exile doesn’t leave a cat friendless forever. Find someone who saw who crossed that border before we go making accusations.",
        ),
        (
            "I wonder who remembers that claw best.",
            "A gate can open either way. I can’t tell whether someone’s coming or going.",
        ),
    ),
    "vengeance_2": (
        (
            "All that praise makes me nervous. I’d compare what the witnesses heard before warning the leader about a plot.",
            "Someone may be smiling at a leader they mean to hurt. We need to know who heard the threat firsthand.",
        ),
        (
            "When every word sounds kind, how do we tell which one to fear?",
            "I keep wondering who was close enough to hear that praise.",
        ),
    ),
    "vengeance_3": (
        (
            "I’m afraid someone close to a leader wants their place. Look at what that cat’s done before trusting a familiar face.",
            "If there’s a plot to take over, we need to keep the leader safe while we check the story with someone else.",
        ),
        (
            "A face I know with a look I don’t… That part makes my fur stand up.",
            "What deed would you want your Clanmates to remember you by?",
        ),
    ),
    "spirit_rescue_1": (
        (
            "I think one of our ancestors is trapped in the Dark Forest. We need a quiet way across to lead that spirit home.",
            "If a lost star is calling from beyond the thorns, we ought to find a stretch of the spirit border no one guards.",
        ),
        (
            "What if that cry is a name? I’d give a lot to hear it just once more.",
            "I can’t tell if the thorns are keeping us out or someone else in.",
        ),
    ),
    "spirit_rescue_2": (
        (
            "Something may be borrowing an ancestor’s voice. I’d ask about a memory a living Clanmate can check.",
            "Before we follow that voice, let it tell us something only the real spirit and an old friend would know.",
        ),
        (
            "That voice sounds familiar. I’m beginning to think that’s what worries me.",
            "Who would know the difference if the wrong cat answered?",
        ),
    ),
    "spirit_rescue_3": (
        (
            "Maybe our guide has forgotten the way home. A Clanmate who remembers the farewell could help us piece the trail together.",
            "I’d find someone who was there when the promise was made. Their memory might reach the lost spirit where our voices can’t.",
        ),
        (
            "Was the farewell ever finished? I keep waiting for one more word.",
            "Something about that promise still matters to a living cat. I wish I knew which one.",
        ),
    ),
}


_TANGENTS = (
    "I saw a sign in the herb store once. Turned out to be a very fat mouse.",
    "All I can see in that dream is a plump vole. Ask me again after I’ve eaten.",
    "I tried reading the shapes in my bedding. So far they say I should go back to sleep.",
)


def reading(quest, quality, rng, saved, stage):
    """Keep the meaning of the omen separate from the instructions for the journey."""
    if quality == "mistaken":
        # The caller picks a quest from another enabled family.
        return "Could it have something to do with " + quest["destination"] + "? I keep coming back to that place, though I can’t quite say why."
    if quality == "tangential":
        options = _TANGENTS
    elif quest["id"] in _READINGS and quest["omen"] == _OMENS[quest["id"]]:
        options = _READINGS[quest["id"]][0 if quality == "close" else 1]
    elif quality == "close":
        options = ("I’d look near " + quest["destination"] + ". Does that sound like the place in the dream?",)
    else:
        options = ("Can we go over the dream once more? I feel like I’ve missed something.",)
    spoken = {row["text"] for row in saved.values() if row["stage"] == stage}
    fresh = [line for line in options if line not in spoken]
    return rng.choice(fresh or options)


def _fill(owner, game, state, *, catalogue):
    import hashlib, random

    active = state.get("active")
    if not active:
        return [], False
    rows = []
    changed = False
    for cat in readers(owner, game):
        key = str(cat.ID) + "|" + active["stage"]
        saved = active.setdefault("interpretations", {})
        if key not in saved:
            rng = random.Random(
                int.from_bytes(
                    hashlib.sha256((active["id"] + "|" + key).encode()).digest()[:8],
                    "big",
                )
            )
            score = interpretation_score(cat, state)
            roll = rng.random()
            q = active["quest"]
            if roll < score:
                quality = "close"
            elif score < 0.3 and rng.random() < 0.4:
                quality = "tangential"
            elif roll < min(0.95, score + 0.35):
                quality = "partial"
            else:
                quality = "mistaken"
                q = rng.choice([other for other in catalogue if other["family"] != q["family"]])
            text = reading(q, quality, rng, saved, active["stage"])
            saved[key] = {
                "cat": str(cat.ID),
                "name": str(cat.name),
                "rank": pp_rank(cat),
                "moon": int(game.clan.age),
                "stage": active["stage"],
                "text": text,
                "score": score,
                "quality": quality,
            }
            changed = True
        rows.append(saved[key])
    return rows, changed
