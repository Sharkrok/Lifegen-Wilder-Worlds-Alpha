"""Little habits that show up when Clanmates choose how to spend a free hour."""
from html import escape

from .voices import disposition, temperament, voice

STORY = "Sharing stories"
SKY = "Watching the sky"
MOSS = "Nest making"
WASH = "Grooming"

# The first choice is a preference, never a guarantee. In each line the
# speaker can be talking to the player or to another cat in the clearing.
HABITS = {
    "troublesome": (STORY, "“You should’ve seen the look I got.” {cat} waits for {other} to ask what happened to the other half of the nest."),
    "lonesome": (SKY, "{cat} shows {other} a patch of sky framed by two branches. “I usually have this spot to myself.”"),
    "fierce": (STORY, "“Of course I was scared!” {cat} digs their claws into the earth. “The fox didn’t need to know that.”"),
    "bloodthirsty": (STORY, "{cat} skips straight to the fight with the fox. “Want to see where I got my teeth into him?”"),
    "cold": (SKY, "“I came here for the quiet.” {cat} shifts just enough for {other} to see the sky too."),
    "childish": (MOSS, "{cat} buries a paw in the moss. “Oh, no! Something’s living in here!” The whole nest heaves."),
    "playful": (WASH, "{cat} smooths down a tuft of fur, then licks it straight back up. “There. Much better.”"),
    "charismatic": (STORY, "By the time {cat} reaches the bit about the owl, even the cats passing by have stopped to listen."),
    "bold": (STORY, "“I stuck my head right into the hollow log.” {cat} grins at {other}. “How else was I going to find out what lived in there?”"),
    "daring": (SKY, "{cat} points out the highest fork in the tree. “Imagine the view from up there. I bet that branch would hold us both.”"),
    "nervous": (SKY, "{cat} ducks as a shadow passes overhead. “Oh. A crow. I thought those wings looked awfully broad.”"),
    "righteous": (STORY, "“Hang on.” {cat} stops halfway through the story. “I ought to say who really caught that fish.”"),
    "insecure": (MOSS, "“Is this side too low?” {cat} has already pulled the rim apart twice. This time it holds."),
    "strict": (MOSS, "“Lie down in it.” {cat} waits a moment. “Feel that? One little stem and you’d be awake all night.”"),
    "compassionate": (MOSS, "{cat} tests the bedding with an elbow. “Think that’s thick enough for old bones? Let’s put in a little more.”"),
    "thoughtful": (SKY, "“Do you think the cats in the other Clans see the same shapes we do?” {cat} traces a curled tail against the sky."),
    "ambitious": (STORY, "{cat} tells {other} about a patrol that lost the trail. “Now, if I’d been leading it…”"),
    "confident": (STORY, "“I can do the mouse perfectly. Listen.” The squeak from {cat} makes a passing warrior drop into a crouch."),
    "adventurous": (SKY, "“How far do you think they go?” {cat} follows a skein of geese with bright eyes. “I’d love to find out.”"),
    "calm": (SKY, "{cat} waits for a gap in the clouds. “Look now.” For a heartbeat, the whole clearing fills with light."),
    "careful": (MOSS, "{cat} feels along the underside of the moss and fishes out a thorn. “That would’ve been a nasty surprise.”"),
    "faithful": (SKY, "“I promised I’d remember where the first star appeared,” {cat} tells {other}. “Right between those branches.”"),
    "loving": (WASH, "“You always miss this bit.” {cat} gently works a knot loose behind one ear."),
    "loyal": (MOSS, "“There’s enough for one more nest,” {cat} murmurs. “Let’s leave it for whoever comes off watch last.”"),
    "responsible": (MOSS, "{cat} sets the dry moss aside. “Keep that out of the damp. We’ll need it if the roof leaks again.”"),
    "shameless": (STORY, "“Yes, I screamed.” {cat} lifts a whisker. “You’d have screamed too if a frog had landed in your mouth.”"),
    "sneaky": (MOSS, "{cat} folds the moss over a hollow. “Look. You could hide a whole thrush in there and no one would know.”"),
    "strange": (SKY, "“I know that cloud.” {cat} narrows both eyes. “I’m sure it followed me home once.”"),
    "vengeful": (STORY, "{cat} tells {other} about the first time a denmate put thistles in the bedding. “There wasn’t a second time.”"),
    "wise": (STORY, "“I didn’t learn much from catching that rabbit,” {cat} admits. “The three I missed taught me plenty.”"),
    "arrogant": (WASH, "“How did you manage before I came along?” {cat} holds up a single speck of dirt on one claw."),
    "competitive": (MOSS, "“One side each,” {cat} suggests. “We’ll see which half’s still standing after a night’s sleep.”"),
    "grumpy": (WASH, "“Next time, go around the brambles.” {cat} grumbles all the way to the last burr and then checks for more."),
    "cunning": (STORY, "“I let the squirrel see me.” {cat} draws two tracks in the dust. “Guess who was waiting up the tree?”"),
    "oblivious": (WASH, "{cat} spends so long washing one paw that the leaf stuck to the other one goes unnoticed."),
    "gloomy": (SKY, "“That one looks full of rain.” {cat} studies the next cloud. “So does that one.”"),
    "sincere": (WASH, "“I like doing this,” {cat} admits between licks. “It’s one of the few times we get to sit together.”"),
    "flamboyant": (STORY, "{cat} flings both forelegs wide to show the size of the owl and topples backward into the moss."),
    "rebellious": (MOSS, "“Who says nests have to be round?” {cat} pats the last corner into place."),
    "stoic": (WASH, "{cat} barely flinches as a burr comes free. Only the very tip of a tail gives a twitch."),
    "aloof": (SKY, "{cat} watches the drifting clouds in silence. A tail taps the ground beside {other}. “Stay a little longer?”"),
    "reserved": (WASH, "{cat} takes a long time smoothing the fur along one shoulder. “It’s nice, having company without having to talk.”"),
    "mellow": (SKY, "{cat} rolls onto a warm patch of earth. “Wake me if that cloud ever gets past the tree.”"),
    "flexible": (MOSS, "The rim caves in. “Well,” {cat} says, nudging the loose moss under one side, “now there’s a place to rest your chin.”"),
    "witty": (STORY, "“I had the mouse cornered,” {cat} insists. “It was terribly inconsiderate of it to have a hole there.”"),
    "methodical": (MOSS, "{cat} lays the longest stems in a circle first. “Now tuck the ends under. See how the whole thing holds together?”"),
    "justified": (STORY, "“Before you say anything,” {cat} tells {other}, “I had a very good reason for putting a beetle in that nest.”"),
    "meek": (WASH, "{cat} noses a tangle of fur. “Let me know if I pull too hard, won’t you?”"),
    "cowardly": (SKY, "A bird of prey circles far overhead. {cat} edges under the brambles. “Just as easy to see from here.”"),
    "emotional": (STORY, "{cat} has to stop to swallow. “I know the kit finds the way home. This part always gets to me.”"),
    "spontaneous": (SKY, "“Quick, lie on your back!” {cat} rolls over. “Look how fast the whole forest seems to move!”"),
    "energetic": (MOSS, "{cat} races off for one last mouthful of bedding and comes back dragging enough for three nests."),
    "bouncy": (MOSS, "“Only one way to test it!” {cat} lands in the middle of the nest and sends half the moss flying."),
    "trusting": (WASH, "{cat} lifts their chin so {other} can reach the scrap of grass caught underneath."),
    "disciplined": (MOSS, "{cat} smooths the rim with a paw. “If I leave a single gap, I make myself start over.”"),
    "patient": (WASH, "Whenever the knot catches, {cat} stops and works it loose a hair at a time."),
    "humble": (STORY, "“I’d love to say I scented it first.” {cat} looks down at the ground. “The vole ran right over my paw.”"),
    "obsessive": (MOSS, "{cat} turns in the nest, climbs out and shifts a single strand of grass. “There. Now try it.”"),
}

# Each pair is a choice even when no player is present. A stranger can
# help with a nest, but washing someone is a more intimate invitation.
def habit(cat):
    return HABITS.get(str(getattr(getattr(cat, "personality", None), "trait", "")), (None, ""))


def willing_to_groom(cat, other):
    bond = getattr(cat, "relationships", {}).get(other.ID)
    if not bond or disposition(cat, other) in ("guarded", "hostile"):
        return False
    familiar = (other.ID in getattr(cat, "mate", ()) or getattr(cat, "mentor", None) == other.ID
                or getattr(other, "mentor", None) == cat.ID)
    return familiar or max(getattr(bond, "comfort", 0), getattr(bond, "like", 0)) >= 15


def company_score(cat, other):
    edge = cat.relationships.get(other.ID)
    like, trust, comfort = (getattr(edge, k, 0) for k in ("like", "trust", "comfort"))
    if min(like, trust) < -10 or comfort <= -20:
        return None
    return (like + trust + comfort) / 3 + (8 if other.ID in getattr(cat, "mate", ()) else 0)


def part_ways(cat, other, focus):
    name, friend = escape(str(cat.name)), escape(str(other.name))
    if focus == STORY:
        tone = temperament(cat)
        if tone == "quiet":
            return f"{friend} turns to ask what {name} thinks of the story. There’s only a dent in the moss."
        if tone == "blunt":
            return f"“I know how it ends.” {name} gets up before {friend} can finish the first sentence."
        if tone == "wry":
            return f"“And then the mouse escaped.” {name} walks off. “I hadn’t got to the mouse yet!” {friend} calls."
        return f"{name} stops {friend} with a flick of the tail. “Save it for another day. I’m still upset.”"
    if focus == SKY:
        return f"{friend} makes room beside them. {name} finds a patch of sky at the other end of camp."
    if focus == MOSS:
        return f"{name} splits the moss into two piles and pushes one toward {friend}. “You do yours.”"
    return f"{name} pulls away from {friend} and starts washing the same spot."


def quiet_company(pool, previous, rng, *, small=False, free=None, week=0):
    """Offer one quiet cat a chance to get to know a receptive Clanmate."""
    seen = {identifier for pair in previous for identifier in pair}
    hosts = [cat for cat in pool if cat.ID not in seen and temperament(cat) == "quiet"]
    if small:
        # With only a handful of cats, nearly everyone saw someone last week.
        # A familiar face can be a bridge to a different friendship.
        hosts.extend(cat for cat in pool if cat.ID in seen and temperament(cat) == "quiet")
        if free and hosts:
            # On introduction weeks, give the late sleepers a turn at asking, too.
            hosts.sort(key=lambda cat: cat.ID)
            start = (week // 3) % len(hosts)
            hosts = hosts[start:] + hosts[:start]
    for host in (hosts if small else hosts[:3]):
        options = []
        for other in pool:
            if other is host or other.ID in getattr(host, "mate", ()):
                continue
            if free is not None and not free[host.ID].intersection(free[other.ID]):
                continue
            if small and frozenset((host.ID, other.ID)) in previous:
                continue
            if (disposition(host, other) in ("guarded", "hostile", "close", "devoted")
                    or disposition(other, host) in ("guarded", "hostile")):
                continue
            tags = voice(getattr(getattr(other, "personality", None), "trait", ""))
            if tags & {"abrasive", "dark_minded", "bloodthirsty"}:
                continue
            weight = 2 if other.ID not in seen else 1
            if tags & {"gentle", "wise", "compassionate", "reserved", "shy", "sociable"}:
                weight += 3
            shared = {habit(host)[0], habit(other)[0]} & {MOSS, SKY}
            if shared:
                weight += 2
            options.append((other, weight))
        if options:
            other = rng.choices([c for c, _ in options], [w for _, w in options])[0]
            interests = (habit(host)[0], habit(other)[0])
            activity = rng.choices((MOSS, SKY), [1 + interests.count(k) * 2 for k in (MOSS, SKY)])[0]
            return host, other, activity


def meet_again(pool, plans, rng):
    for row in plans:
        if (not row.get("quiet_company") or row["status"] != "completed"
                or row.get("private") or row.get("quiet_return") or len(row["participants"]) != 2):
            continue
        available = {cat.ID: cat for cat in pool}
        first, second = (available.get(key) for key in row["participants"])
        if not first or not second or not receptive(first, second):
            continue
        if rng.random() < .45:
            return first, second, SKY if row["focus"] == MOSS else MOSS


def receptive(first, second):
    return all(disposition(c, partner) not in ("hostile", "guarded")
               for c, partner in ((first, second), (second, first)))


def quiet_reunion(first, second, focus, turn, *, delayed=False, memory=None):
    name, other = escape(str(first.name)), escape(str(second.name))
    # The second cat brings up something the first might have thought went unnoticed.
    replies = SKY_MEMORIES if focus == MOSS else NEST_MEMORIES
    if isinstance(memory, str) and memory in replies:
        prompt, answers = replies[memory]
        reply = answers[temperament(second)]
        lead = "It’s the first chance they’ve had to sit together in weeks. " if delayed else ""
        return (lead + prompt + " " + reply).format(name=name, other=other)
    if delayed and focus == MOSS:
        lines = (
            "“I kept meaning to come and find you.” {name} pushes a pawful of moss toward {other}. “Can you still see our patch of sky from here?”",
            "{other} joins {name} at the pile of bedding. “At last! I’ve been wanting to show you the shape I saw in the clouds. Here, help me spread this out.”",
        )
    elif delayed:
        lines = (
            "“I thought we’d never get a moment together again,” {name} tells {other}. “And this time we haven’t got a nest to finish.”",
            "{other} finds {name} looking up through the branches. “I nearly brought some moss along, for old times’ sake.”",
        )
    elif focus == MOSS:
        lines = (
            "“Want to help?” {name} has already left room by the moss for {other}. This time they start chatting long before they get around to watching the sky.",
            "{other} stops to help {name} with a nest. “Have you looked up lately?” {name} purrs. “I thought we’d end up watching the sky again.”",
        )
    else:
        lines = (
            "“No moss this time?” {other} asks. {name} shakes their head and pats the grass beside them. It seems the nest was only an excuse for company.",
            "{name} spots {other} and lifts a tail in greeting. This time they settle down together to watch the sky instead of making another nest.",
        )
    return lines[turn % len(lines)].format(name=name, other=other)


SKY_MEMORIES = {
    "corner": (
        "{other} finds {name} sorting bedding alone. One flick of an ear, just like the day they watched the clouds, and there’s room for two.",
        {
            "quiet": "They work with their heads bent close over the moss, comfortable in the silence.",
            "blunt": "“You know, you only have to ask,” {other} says, then tries the ear flick too.",
            "wry": "“At last,” {other} sighs. “Someone around here who speaks ear.”",
            "plain": "“I was hoping you’d do that,” {other} says, settling down.",
        },
    ),
    "tail": (
        "{other} trails a pale strand of grass past {name}’s nose. “Like that streak of light we saw?” {name} asks.",
        {
            "quiet": "“I’m glad you saw it too,” {other} says, tucking the grass into the nest.",
            "blunt": "“Too slow,” {name} says. {other} whips the grass past again. “Better?”",
            "wry": "“Caught it just before it hit the ground,” {other} says solemnly.",
            "plain": "“I tried to show the others,” {other} says. “It’s hard to point at something that’s gone.”",
        },
    ),
    "owl": (
        "A tuft of down sticks up from the moss. {name} turns to {other}. “Remember the owl we heard while we were watching the stars?”",
        {
            "quiet": "{other} tries a tiny hoot. {name} answers it just as softly.",
            "blunt": "“It called twice,” {other} insists. “The second time was me,” {name} admits.",
            "wry": "“I’ve been practising.” {other} hoots so convincingly that {name} ducks.",
            "plain": "“I heard it again last night,” {other} says. “I almost woke you.”",
        },
    ),
    "count": (
        "{other} lines up little tufts of moss beside {name}. “How many stars did we count that night?” {name} asks.",
        {
            "quiet": "“I started over when you went home,” {other} confesses. “It wasn’t as much fun.”",
            "blunt": "“This time we’ll mark each patch of sky with a tuft.” {other} sets one aside for the first star.",
            "wry": "“We’re going to need a bigger nest,” {other} decides. {name} collapses giggling into the moss.",
            "plain": "“I lost count when you started purring.” {other} pats the tufts into place. “Want to try again tonight?”",
        },
    ),
    "bird": (
        "A feather sticks out of the bedding. {name} and {other} both reach for it. “The bird we saw?” asks {name}.",
        {
            "quiet": "{other} studies the tip. “Same colour.” They tuck it into the nest together.",
            "blunt": "“Too small. I got a good look when you pointed it out,” {other} says.",
            "wry": "“Maybe it saw us too and thought our nests looked a bit bare,” {other} suggests.",
            "plain": "“I wondered that too.” {other} turns the feather over to show {name} the markings.",
        },
    ),
    "rain": (
        "{other} drops a mouthful of dry grass beside {name}’s nest. “Expecting rain?” {name} asks.",
        {
            "quiet": "“I’ve been watching those clouds ever since,” {other} says, almost too softly for {name} to hear.",
            "blunt": "“Come on, let’s get the rest under cover while it’s dry.” {other} takes one end of the bedding.",
            "wry": "“If we stare at the sky long enough, one of us is bound to be right,” {other} purrs.",
            "plain": "“I saved the driest bit for you,” {other} says, nudging it closer.",
        },
    ),
    "mouse": (
        "{other} sets two little leaves upright in the moss. {name} tilts their head. “The ears of our star mouse?”",
        {
            "quiet": "{other} nods, pleased that {name} remembers.",
            "blunt": "“They were farther apart.” {other} shifts a leaf a whisker to the left.",
            "wry": "“Keep your voice down,” {other} whispers. “I’m stalking it.”",
            "plain": "“I found a tail for it too.” {other} uncoils a long blade of grass.",
        },
    ),
    "badger": (
        "{other} nudges a stripe of pale grass into the bedding beside {name}. “Is that our badger from the clouds?” {name} asks.",
        {
            "quiet": "{name} adds a dark leaf on either side. {other} leans in until their whiskers touch.",
            "blunt": "“That’s where its nose was,” {other} insists as {name} tries to move the stripe.",
            "wry": "“It’s got into my nest.” {other} backs away in mock horror. {name} leaps to the rescue.",
            "plain": "“I look for it every morning now,” {other} admits. “Me too,” says {name}.",
        },
    ),
}

NEST_MEMORIES = {
    "moss": (
        "{other} arrives with a clump of moss just like the first time. “I thought we were watching the sky,” {name} says.",
        {
            "quiet": "“You made room for me last time.” {other} spreads it out between them.",
            "blunt": "“We are. The ground’s hard.” {other} pats the moss flat for two.",
            "wry": "“It worked the first time I wanted to sit with you, didn’t it?”",
            "plain": "“I brought us something soft to put our chins on.”",
        },
    ),
    "stem": (
        "As {name} settles down to watch the sky, {other} pulls a springy stem from the grass. “Remember the one we wove into that nest?” {name} asks.",
        {
            "quiet": "{other} waits for {name} to pin the end down before starting a little braid.",
            "blunt": "“Bent it double and it still sprang back.” {other} demonstrates, narrowly missing a nose.",
            "wry": "“That nest is going to spring right up there one day.” {other} points the stem skyward.",
            "plain": "“I found a snail in my bedding since we talked,” {other} says. “It took all morning to leave.”",
        },
    ),
    "thorns": (
        "{name} pats a patch of grass where they can watch the sky. {other} checks it for thorns.",
        {
            "quiet": "“I checked your side too,” {other} murmurs.",
            "blunt": "“After that nest, I’m checking twice.” {other} does.",
            "wry": "“Shall we fetch a couple from the nest? For comfort?” {name} snorts.",
            "plain": "“I still check every bit of moss I bring back,” {other} says.",
        },
    ),
    "hold": (
        "“Could you hold this?” {other} asks. {name} looks around for more bedding. A paw settles over theirs.",
        {
            "quiet": "Neither says anything else for a while. They watch the sky, paws just touching.",
            "blunt": "“You got me to stay for a whole nest last time. You can stay and watch the sky with me.”",
            "wry": "“Much easier than holding down moss, isn’t it?” {other} grins and tips their head back to watch the sky.",
            "plain": "“I liked talking to you last time,” {other} says. “I thought we could watch the sky together.”",
        },
    ),
}


def quiet_intro(first, second, focus, period, turn, *, recent=None):
    name, other = escape(str(first.name)), escape(str(second.name))
    if focus == MOSS:
        lines = (
            ("moss", "{name} starts a nest alone. {other} brings over a clump of moss and waits until {name} makes room."),
            ("stem", "{name} holds down a springy stem while {other} weaves it in. By the time they finish, they’re swapping stories about the strangest things they’ve found in their bedding."),
            ("hold", "“Could you hold this?” {name} asks {other}. A little later the nest is finished, but the two are still talking."),
            ("thorns", "{other} finds a thorn in the bedding. {name} fishes out another. Soon they’re comparing the most uncomfortable places they’ve ever slept."),
        )
    elif period == "night":
        lines = (
            ("count", "{name} finds a gap in the branches and nudges {other}. For a long while the two sit together counting stars."),
            ("mouse", "“I can see a curled-up mouse.” {name} points out a cluster of stars to {other}. “See those two little ears?”"),
            ("tail", "A streak of light slips between the stars. {name} turns to see if anyone else noticed. {other} is already looking back."),
            ("owl", "An owl calls while {name} and {other} watch the stars. Both cats turn the same ear toward the sound, then glance at each other."),
        )
    else:
        lines = (
            ("badger", "{name} keeps glancing up at the sky. {other} follows the same patch of cloud. “I thought I was the only one who saw a badger up there.”"),
            ("corner", "{name} finds a quiet corner and flicks an ear in invitation. {other} settles down nearby to watch the clouds go by."),
            ("rain", "“Do you think it’ll rain?” {name} asks {other}. They’re still watching the sky together long after the clouds have thinned."),
            ("bird", "{other} leaves a space beside them. After a little hesitation, {name} settles into it and points out the first bird overhead."),
        )
    start = turn % len(lines)
    memory, words = lines[start]
    if recent and memory in recent:
        memory, words = min(lines[start:] + lines[:start], key=lambda line: recent.get(line[0], -1))
    return memory, words.format(name=name, other=other)


def quiet_return(cat, last_focus):
    name = escape(str(cat.name))
    memory = {
        SKY: "“I kept looking up at the sky after you left last time,” {name} admits. “It wasn’t quite the same.”",
        MOSS: "“I liked making that nest with you,” {name} says. “I was hoping you’d come back.”",
        STORY: "“I thought of a better ending to that story,” {name} murmurs as you settle down together.",
        WASH: "{name} bumps your shoulder. “I’m glad you came. Last time I hardly knew how to ask you to stay.”",
    }
    return memory[last_focus].format(name=name)


def choose(pool, previous, rng):
    # Try several hosts. A single cat with no willing partners shouldn't
    # prevent other cats from making plans in the same free time.
    for first in pool[:4]:
        candidates = []
        for other in pool:
            if other is first:
                continue
            a, b = company_score(first, other), company_score(other, first)
            if a is None or b is None:
                continue
            last = previous.get(frozenset((first.ID, other.ID)))
            score = min(a, b) + (a + b) / 4 + rng.randrange(24) - (18 if last else 0)
            candidates.append((score, other, last))
        if not candidates:
            continue
        _, second, last = max(candidates, key=lambda item: item[0])
        options = [STORY, SKY, MOSS]
        if willing_to_groom(first, second) and willing_to_groom(second, first):
            options.append(WASH)
        favourites = (habit(first)[0], habit(second)[0])
        weights = [1 if key == last else 2 + 5 * favourites.count(key) for key in options]
        return first, second, rng.choices(options, weights=weights)[0]


# The listener is part of the scene too. Give them an action of their own
# when the speaker's line doesn't already address them.
LISTENERS = {
    STORY: {
        "quiet": ("{other} moves out of the bustle to listen.", "{other} leans in so as not to miss a word."),
        "blunt": ("“Get to the good bit,” {other} urges.", "“And then?” {other} is on the tips of all four paws."),
        "wry": ("{other} tries to guess the ending.", "{other} pricks up both ears. “Is this a true story?”"),
        "plain": ("{other} settles down to hear the rest of the story.", "{other} forgets all about the half-eaten mouse at their paws."),
    },
    SKY: {
        "quiet": ("{other} finds a spot with a clear view through the branches.", "{other} lies on the grass, chin tilted skyward."),
        "blunt": ("{other} squints up through a gap in the leaves.", "“I can see better from here.” {other} hops onto a root."),
        "wry": ("{other} rolls over to look at the sky upside down.", "{other} tries to follow a drifting feather until it disappears."),
        "plain": ("{other} settles down for a better view of the sky.", "{other} stretches out to watch the clouds drift past."),
    },
    MOSS: {
        "quiet": ("{other} picks the last few twigs out of the moss.", "{other} quietly pads the hollow with dry grass."),
        "blunt": ("{other} stamps the bedding flat.", "“We’ll need more than that.” {other} drags over a clump of moss."),
        "wry": ("{other} drops a mouthful of moss with a sneeze.", "{other} shakes a stray leaf off one ear."),
        "plain": ("{other} brings over another mouthful of bedding.", "{other} lays out a bed of soft grass."),
    },
    WASH: {
        "quiet": ("{other} closes both eyes and leans into a warm flank.", "{other} lets out a long, contented breath."),
        "blunt": ("{other} wriggles closer to get at a tangle.", "{other} gives a shoulder a few brisk licks."),
        "wry": ("{other} pauses between licks to spit out a tuft of fur.", "{other} tries to groom and purr at the same time."),
        "plain": ("{other} smooths down a ruffled patch of fur.", "{other} settles in for a good wash."),
    },
}


def repeated_habit(speaker, previous):
    # Two cats with the same trait can tell the same story under different names.
    _, line = habit(speaker)
    fragments = line.replace("{cat}", "{other}").split("{other}")
    phrase = max(fragments, key=len).strip()
    return bool(phrase) and any(phrase in summary for summary in previous)


# These lines finish an exchange the pair actually had. Match the speaker's
# full line, since a listener's reaction can vary with the time of day.
FOLLOW_UP = {
    "gloomy": "“Go on, ask me about that cloud,” {cat} tells {other}. “You’ll never guess what I think it’s full of.”",
    "lonesome": "“I saved our spot.” {cat} looks up at the gap between the branches, then back at {other}. “I suppose it is ours now.”",
    "nervous": "“Another crow.” {cat} points out the tips of the wings to {other}. “I knew that one straight away.”",
    "adventurous": "“If we followed those geese,” {cat} asks {other}, “how would we find our way home before the next patrol?”",
    "strange": "“There’s my cloud again.” {cat} beckons to {other}. “Quick, let’s see if it follows us when we move.”",
    "flexible": "“Careful of that side.” {cat} catches the sagging rim and glances at {other}. “Unless you want another chin rest?”",
    "childish": "{cat} makes the moss twitch again. “Shh. It’s back.” A paw darts out from beneath the bedding to tickle {other}.",
    "insecure": "“I left the rim alone this time,” {cat} tells {other}. “I did have to sit on my paws for a bit.”",
    "rebellious": "{cat} nudges a clump of moss toward {other}. “I’ve been thinking. That last nest would’ve been better with one more corner.”",
    "witty": "“I’ve worked out how to catch that mouse,” {cat} tells {other}. “First we catch the hole.”",
    "wise": "“Remember those three rabbits I missed?” {cat} scratches a trail in the dirt for {other}. “Here’s where I let the wind get behind me.”",
    "shameless": "“I can do the scream if you like,” {cat} offers. “Mind you, I think the frog was louder.” A startling croak makes {other} jump.",
    "humble": "“You haven’t told anyone how I caught that vole, have you?” {cat} shows {other} the very paw it ran over.",
    "reserved": "{cat} settles beside {other}. “I had a whole story to tell you today.” A long, comfortable silence follows. “It can wait.”",
    "oblivious": "“I checked both paws for leaves this time,” {cat} tells {other}, a leaf dangling from one ear.",
    "grumpy": "“Brambles again?” {cat} finds a single burr and pushes it toward {other}. “That one’s mine. I took a shortcut.”",
}


# These are endings of the pair's actual public camp entries. A familiar
# opening belongs to those two cats, even if they trade places next time.
SHARED_RETURNS = {
    STORY: (
        ("taking turns playing the mouse.", (
            "“Whose turn is it to be the mouse?” {cat} asks.",
            "“Right. Whose turn to squeak?” {cat} twitches a whisker.",
        ), {
            "quiet": "{other} gives a tiny squeak from behind a leaf.",
            "blunt": "“Yours.” {other} is already crouching for the pounce.",
            "wry": "“Neither.” {other} bares two impressive fangs. “The mouse has sent a fox in its place.”",
            "plain": "{other} nudges a pinecone between them. “I brought a mouse. This time we hunt together.”",
        }),
        ("until a rustle makes them both jump.", (
            "“That rustle we heard last time,” {cat} begins.",
            "“That ghost in the bushes,” {cat} says. “What do you suppose it was?”",
        ), {
            "quiet": "{other} edges closer. “I checked the bush the next morning. There was a nest in it.”",
            "blunt": "“It was your tail,” {other} insists, keeping a sharp eye on the bushes.",
            "wry": "{other} rustles a dry leaf with one paw. “Sound anything like that?”",
            "plain": "“I heard it again last night.” {other} glances about. “And this time it sneezed.”",
        }),
    ),
    MOSS: (
        ("weave a rim of long grass around a nest.", (
            "“I tried that twist we did last time.” {cat} lifts the edge of a nest.",
            "“Bet you can’t pull this one apart.” {cat} shows off a new rim of woven grass.",
        ), {
            "quiet": "{other} runs a paw along the neat rim, then slips a loose stem back into place.",
            "blunt": "{other} tugs hard. The grass holds. “Good. Now do mine.”",
            "wry": "“Beautiful,” {other} purrs. “How do I get my tail out of it?”",
            "plain": "{other} settles inside and rolls over twice. “Look! It still holds its shape.”",
        }),
    ),
    SKY: (
        ("until their necks ache.", (
            "“I found a better way to watch the clouds.” {cat} rolls onto one side.",
            "“I’m sparing my neck this time.” {cat} flops down sideways to watch the clouds.",
        ), {
            "quiet": "{other} lies down alongside. Their whiskers brush as they follow the same cloud.",
            "blunt": "“Better still.” {other} flips onto their back, all four paws in the air.",
            "wry": "{other} tilts their head. “Oh. That rabbit’s a duck from down here.”",
            "plain": "{other} stretches out too. “I could do this till my whiskers go gray.”",
        }),
    ),
}


def shared_return(first, second, focus, period, familiar):
    if not familiar or (focus == SKY and period == "night") or not receptive(first, second):
        return ""
    for ending, prompts, replies in SHARED_RETURNS.get(focus, ()):
        openings = tuple(prompt.split("{cat}")[0] for prompt in prompts)
        for entry in reversed(familiar):
            if entry.startswith(openings):
                break
            if entry.endswith(ending):
                prompt = prompts[1] if temperament(first) in ("wry", "blunt") else prompts[0]
                return (prompt + " " + replies[temperament(second)]).format(
                    cat=escape(str(first.name)), other=escape(str(second.name))
                )
    return ""


def recent_words(first, second):
    bond = getattr(first, "relationships", {}).get(second.ID)
    return [line for line in getattr(bond, "log", ())[-12:] if isinstance(line, str)]


def signature(speaker, listener, focus, period, player, turn=0):
    preferred, line = habit(speaker)
    if preferred != focus or speaker is player:
        return ""
    if focus == SKY and period == "night":
        return ""
    name = escape(str(speaker.name))
    other = "you" if listener is player else escape(str(listener.name))
    scene = line.format(cat=name, other=other)
    recent = recent_words(speaker, listener)
    if any(scene in entry for entry in recent):
        sequel = FOLLOW_UP.get(str(speaker.personality.trait))
        if sequel and receptive(speaker, listener):
            reply = sequel.format(cat=name, other=other)
            if not any(reply in entry for entry in recent):
                return reply
        return ""
    if listener is not player and "{other}" not in line:
        options = LISTENERS[focus][temperament(listener)]
        scene = options[turn % len(options)].format(other=other) + " " + scene
    return scene


# Each activity also has moments for cats who aren't doing their favourite thing.
MOMENTS = {
    MOSS: {
        "quiet": ("You tuck moss into the gap {cat} points out. “I kept waking up there with one paw on the ground.”",
                  "{cat} hands you the softest clump without a word. You split it in two."),
        "blunt": ("“You try lying on that.” {cat} is right. A prickly stem jabs you in the shoulder.",
                  "You tug one way and {cat} pulls the other. The moss parts, and you both land on your tails."),
        "wry": ("“I think it’s big enough.” {cat} disappears into the moss. “Can you still see my ears?”",
                "You find a beetle under the moss. “Well,” {cat} says, “we’ll have to make a smaller nest for that one.”"),
        "plain": ("You hold the grass steady while {cat} weaves it through the rim. This time it stays put.",
                  "{cat} presses a paw to the moss. “Feel that?” There’s still a little warmth from the sun trapped inside."),
    },
    WASH: {
        "quiet": ("{cat} leans a little closer. “There’s a knot I can’t reach. Could you?”",
                  "You feel {cat} relax under your tongue. For once, neither of you has to find something to say."),
        "blunt": ("“Hold still.” You try, but every lick from {cat} tickles the tips of your whiskers.",
                  "{cat} spits out a blade of grass. “Did you roll all the way back to camp?”"),
        "wry": ("“There’s a perfectly good cat under all that dust!” {cat} ducks as you aim a paw at one ear.",
                "You lick one tuft flat. It springs up again. “Oh, leave it,” {cat} purrs. “I’m growing feathers.”"),
        "plain": ("You wash behind one of {cat}’s ears. “A little lower. There!” A hind paw starts to twitch.",
                  "You and {cat} take turns grooming until a breeze scatters loose fur all over you again."),
    },
    SKY: {
        "quiet": ("“There.” You follow the tip of {cat}’s tail to a sliver of sky between the branches.",
                  "{cat} settles a tail-length away. After a while you realise you’ve both been following the same cloud."),
        "blunt": ("“That’s a rabbit.” You tell {cat} the ears are too short. “Fine. It’s a wet rabbit.”",
                  "You point out a cloud shaped like a mouse. “You’re hungry,” {cat} says. Your belly answers first."),
        "wry": ("“That one looks just like you.” {cat} points at a cloud with two enormous ears.",
                "You and {cat} put names to the clouds. By the time you’ve named a whole Clan, the wind has carried it off."),
        "plain": ("{cat} points out a gap in the clouds. You watch it widen until the last wisps fade from sight.",
                  "A gust rattles the branches above you. “Smell that?” {cat} asks. You lift your nose to the wind."),
    },
    "stars": {
        "quiet": ("A star streaks across the sky. “You saw it too?” {cat} sounds relieved when you nod.",
                  "You stop counting stars when {cat} begins to purr. You can feel it through the ground."),
        "blunt": ("“That star moved.” You tell {cat} it’s a firefly just as it settles on a blade of grass.",
                  "“I can see more stars than you can.” You ask {cat} how many. “I was hoping you’d counted.”"),
        "wry": ("{cat} traces a shape in the stars. “See the tail?” You do, once you’ve stopped looking at the wrong end.",
                "You try to follow {cat}’s directions across Silverpelt. “Left. No, my left.” You roll over to face the same way."),
        "plain": ("“There’s the first one I learned to find.” {cat} shows you a star low over the trees.",
                  "{cat} waits with you for the clouds to part. When they do, Silverpelt stretches from one end of the sky to the other."),
    },
}


def moment(cat, player, focus, period, turn, stories):
    style = temperament(cat)
    name = escape(str(cat.name))
    distant = disposition(cat, player) in ("guarded", "hostile")
    if distant and focus == STORY:
        options = (
            "“Just one story.” {cat} sits a tail-length away, but stays to hear the ending.",
            "You tell {cat} a story about a fox. “I heard it was a badger.” Neither of you can agree on the rest.",
            "“You go first.” {cat} listens, then tells you a much shorter story in return.",
        )
    elif distant and focus == SKY:
        options = ("You and {cat} watch the sky from opposite ends of a fallen branch. At least it’s peaceful.",
                   "You find a clear view through the branches. {cat} follows your gaze and gives you a small nod.")
    elif distant and focus == MOSS:
        options = ("“I’ll do this side.” {cat} takes half the moss. When the two halves fit neatly, you exchange a surprised glance.",
                   "You work in silence until {cat} nudges a pawful of soft grass your way. “For the rim.”")
    elif focus == WASH and not willing_to_groom(cat, player):
        return f"{name} draws back when you offer to groom them. You give them room and wash your own paws instead."
    else:
        if turn % 5 == 0 and (detail := signature(cat, player, focus, period, player)):
            return detail
        key = "stars" if focus == SKY and period == "night" else focus
        options = stories[style] if focus == STORY else MOMENTS[key][style]
    return options[turn % len(options)].format(cat=name)

# Willingness is for the shared time slot. Changing the patrol roster or
# picking a different camp pastime must never reroll a cat's answer.
def invite(cat, actor, kind, period, chance, roll, week):
    mood = str(getattr(cat, "mood", "")).lower()
    style = temperament(cat)
    tags = voice(getattr(getattr(cat, 'personality', None), 'trait', ''))
    feeling = disposition(cat, actor)
    close = feeling in ("close", "devoted")
    if tags & {"reserved", "insecure", "shy", "gloomy"}:
        chance += .09 if close else -.14
    elif tags & {"sociable", "playful", "bold"}:
        chance += .10
    elif tags & {"compassionate", "gentle", "loyal"}:
        chance += .08 if feeling in ("friendly", "close", "devoted") else .03
    elif tags & {"abrasive", "bloodthirsty", "dark_minded"}:
        chance += .06 if kind == "border" else -.12
    elif tags & {"wise", "disciplined"} and period == "night":
        chance -= .10
    if feeling == "hostile":
        chance -= .45
    elif feeling == "guarded":
        chance -= .14
    if mood in ("tired", "angry", "upset", "grumpy"):
        chance -= .20
    approved = roll < max(.05, min(.95, chance))
    name = str(cat.name)
    if not approved and mood == "tired":
        return False, f"{name} stifles a yawn. “Ask me after I’ve slept.”"
    if feeling == "hostile":
        options = (("“Once,” {cat} says. “Let’s see if we can manage that without a fight.”",
                    "{cat} eyes you warily. “If we start arguing, I’m leaving.”") if approved else
                   ("“With you?” {cat} turns away. “Find someone else.”",
                    "{cat}’s tail lashes. “I think we’ve seen enough of each other.”"))
    elif not approved:
        options = {
            "quiet": ("{cat} folds their tail over their paws. “I’d rather be on my own for a while.”",
                      "“Another time?” {cat} looks away. “I need a little quiet.”"),
            "blunt": ("“No, thanks.” {cat} shakes their head. “I’ve got plans of my own.”",
                      "{cat} gives a short flick of the tail. “Count me out this time.”"),
            "wry": ("“Tempting.” {cat} yawns. “But I’ve been looking forward to doing absolutely nothing.”",
                    "{cat} twitches a whisker. “You’ll have to manage without me. Try to be brave.”"),
            "plain": ("“I can’t this time,” {cat} says. “I’m glad you asked, though.”",
                      "{cat} dips their head. “I’ve got something else to see to first.”"),
        }[style]
    elif close:
        options = ("{cat}’s eyes brighten. “I was hoping you’d ask.”",
                   "“Of course.” {cat} brushes your shoulder. “I’ve hardly had you to myself.”",
                   "“I’ll make time for you,” {cat} promises.")
    else:
        options = {
            "quiet": ("{cat} gives you a small nod. “I’d like that.”", "“You mean me?” {cat} pricks up both ears. “All right.”"),
            "blunt": ("“Count me in,” {cat} says. “Just don’t keep me waiting.”", "{cat} flicks an ear. “All right. I’ll be there.”"),
            "wry": ("“Now there’s a good idea.” {cat} gives your shoulder a playful nudge.", "“I suppose I could be persuaded.” {cat} is already purring."),
            "plain": ("“That sounds good.” {cat} nods. “I’ll see you then.”", "{cat} purrs. “I was looking for some company.”"),
        }[style]
    turn = week + sum(map(ord, cat.ID)) + ("dawn", "daytime", "dusk", "night").index(period)
    return approved, options[turn % len(options)].format(cat=name)
