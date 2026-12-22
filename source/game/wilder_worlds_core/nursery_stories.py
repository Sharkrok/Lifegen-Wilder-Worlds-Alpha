"""Short nursery scenes for the parents who are here this week."""

_MEMORIES = {}


def _moment(story, memory):
    _MEMORIES[story] = memory
    return story


# Keep the parent slots in the text. A kit might know just one of two
# parents, and either of them can be the one who stayed in camp.
STORIES = {
    "moon_2_one_parent": [
        _moment(
            "You bury your nose in parent1's fur. The purring gets louder and louder until you drift off.",
            "{kit} fell asleep listening to {parent1} purr.",
        ),
        _moment(
            "Something cold touches your ear. You squeak and parent1 pulls back a very wet nose.",
            "{parent1} startled {kit} with a cold nose against the ear.",
        ),
        _moment(
            "A paw sticks out of your nest. You pounce. It's yours. You look up. parent1 is trying very hard not to laugh.",
            "{kit} pounced on the wrong paw and caught {parent1} trying not to laugh.",
        ),
        _moment(
            'You take three wobbly steps along the edge of the nest. "Four," parent1 insists. Apparently the tumble counts.',
            "{parent1} counted a tumble as the fourth of {kit}’s first steps.",
        ),
        _moment(
            "There's a gap in the nursery wall just big enough for your nose. You poke it through and bump noses with parent1 on the other side.",
            "{kit} and {parent1} touched noses through a gap in the nursery wall.",
        ),
        _moment(
            'You fall asleep halfway up parent1\'s side. When you wake up, you can hear a very quiet plea. "Can I move now?"',
            "{kit} fell asleep halfway up {parent1}’s side.",
        ),
    ],
    "moon_2_two_parents": [
        _moment(
            "You press a paw into the ground beside parent1's print. Then parent2 adds another. Yours could fit inside either one.",
            "{kit} compared pawprints with {parent1} and {parent2}.",
        ),
        _moment(
            'You give your fiercest hiss. parent1 topples over. It takes a second hiss to bring down parent2.',
            "It took {kit} two hisses to knock over both {parent1} and {parent2}.",
        ),
        _moment(
            "You fall asleep tucked under parent1's chin and wake up draped over parent2's tail. How did you get all the way over here?",
            "{kit} fell asleep under {parent1}’s chin and woke up on {parent2}’s tail.",
        ),
        _moment(
            "You squeeze between parent1 and parent2 for a better look outside. Both tails curl around you at once. So much for the view.",
            "{parent1} and {parent2} tucked {kit} in so snugly there was nothing to see but fur.",
        ),
    ],
    "moon_3_one_parent": [
        _moment(
            'You sneak up on parent1, belly low, paws silent. "I can see your tail." Fox dung.',
            "A stray tail gave {kit} away while stalking {parent1}.",
        ),
        _moment(
            "You wake to parent1 humming. You know the last bit, so you join in as loud as you can.",
            "{kit} sang the end of {parent1}’s song at the top of a tiny voice.",
        ),
        _moment(
            'You ask parent1 for a scary story. Two sentences in, you decide you would rather hear about the mouse again.',
            "{kit} asked {parent1} for a scary story, then changed it to one about a mouse.",
        ),
        _moment(
            "The tip of parent1's tail flicks past your nose. This time you catch it.",
            "{kit} finally caught the tip of {parent1}’s tail.",
        ),
        _moment(
            'You ask parent1 how to tell a mouse from a vole. "Have a sniff." You do. Both smell like dinner.',
            "{parent1} showed {kit} how to tell a mouse from a vole by scent.",
        ),
        _moment(
            '"Can you sit next to a cat from another Clan at a Gathering?" you ask parent1. "Of course. How else would you hear all the good gossip?"',
            "{parent1} let {kit} in on the best part of a Gathering. The gossip!",
        ),
    ],
    "moon_3_two_parents": [
        _moment(
            "You ask how parent1 and parent2 met. You get two different stories and a lot of laughter.",
            "{kit} heard two very different stories about how {parent1} and {parent2} met.",
        ),
        _moment(
            'You hear parent1 whisper, "I think the kit\'s asleep." You open one eye just in time to catch parent2 peeking at you.',
            "{kit} caught {parent1} and {parent2} checking for signs of sleep.",
        ),
        _moment(
            "You have to guess which animal parent1 is pretending to be. You guess a frog. So does parent2. Apparently it was a squirrel.",
            "{kit} and {parent2} mistook {parent1}’s squirrel impression for a frog.",
        ),
        _moment(
            'You ask who would win a race across camp. parent1 and parent2 both answer, "Me." Now you have to see it.',
            "{kit} asked who was faster. Both {parent1} and {parent2} claimed to be.",
        ),
    ],
    "moon_4_one_parent": [
        _moment(
            "You ask parent1 if you can pick out a nest in the apprentices' den. Just to look, you promise.",
            "{kit} asked {parent1} for a peek inside the apprentices’ den.",
        ),
        _moment(
            'You creep toward the camp entrance. "Going somewhere?" parent1 asks. You make a great show of inspecting a pebble.',
            "{parent1} caught {kit} sneaking toward the camp entrance.",
        ),
    ],
    "moon_4_two_parents": [
        _moment(
            "You show parent1 the spot you've picked out in the apprentices' den. parent2 points out the apprentice still sleeping there.",
            "{kit} showed {parent1} a favorite nest. {parent2} pointed out the apprentice still in it.",
        ),
        _moment(
            "You slip past parent1 and head straight for the camp entrance. You walk right into parent2.",
            "{kit} slipped past {parent1} and straight into {parent2}.",
        ),
    ],
    "moon_5_one_parent": [
        _moment(
            '"What if I get a thorn in my paw on my first patrol?" you ask parent1. "Then we pick it out and keep going."',
            "{kit} asked {parent1} what to do about thorns on patrol.",
        ),
        _moment(
            "You practice touching noses with parent1. You'd have it down by now if your whiskers would stop tickling.",
            "{kit} practiced touching noses with {parent1}.",
        ),
        _moment(
            "You try out your apprentice name under your breath. From across the nursery, parent1 answers.",
            "{parent1} heard {kit} trying out a new name.",
        ),
    ],
    "moon_5_two_parents": [
        _moment(
            "You ask parent1 and parent2 what to bring on your first day of training. A good nose, sharp ears and, apparently, a very clean face.",
            "{kit} asked {parent1} and {parent2} how to get ready for training.",
        ),
        _moment(
            "You practice your ceremony with parent1 as the leader. Halfway through, parent2 starts cheering and you forget where to stand.",
            "{kit} and {parent1} practiced the ceremony while {parent2} cheered.",
        ),
        _moment(
            "You catch parent1 and parent2 whispering about your ceremony. You get close enough to hear your name before a sneeze gives you away.",
            "A sneeze gave {kit} away while {parent1} and {parent2} were whispering about the ceremony.",
        ),
    ],
}

OUTSIDE = {
    "moon_2_one_parent": [
        _moment(
            "You crawl out from under parent1’s chin. The grass tickles your nose and you sneeze so hard you sit down.",
            "{kit} crawled out from under {parent1}’s chin and sneezed hard enough to fall over.",
        ),
        _moment(
            "A leaf skitters past your nose. You chase it all the way to the end of parent1’s tail.",
            "{kit} chased a leaf to the very tip of {parent1}’s tail.",
        ),
    ],
    "moon_2_two_parents": [
        _moment(
            "You wriggle into the gap between parent1 and parent2. A tail folds over you, shutting out the wind.",
            "{parent1} and {parent2} sheltered {kit} from the wind.",
        ),
        _moment(
            "You’re sure you heard something. You lift your head. So do parent1 and parent2. It’s your belly.",
            "{kit}’s rumbling belly made both {parent1} and {parent2} prick up their ears.",
        ),
    ],
    "moon_3_one_parent": [
        _moment(
            "You put a forepaw in each of parent1’s tracks. By the fourth step you’re doing little hops.",
            "{kit} hopped from one of {parent1}’s pawprints to the next.",
        ),
        _moment(
            "“What’s that bird saying?” you ask. parent1 tilts an ear. “I think we’re sitting on its breakfast.”",
            "{kit} and {parent1} tried to work out what a bird was saying.",
        ),
    ],
    "moon_3_two_parents": [
        _moment(
            "You watch parent1 tuck dry grass into the nest. You and parent2 have just spent ages dragging it all out.",
            "{parent1} put back all the grass {kit} and {parent2} had pulled out of the nest.",
        ),
        _moment(
            "You ask parent1 who made the little holes in the bank. “Ask parent2. That’s where I found a certain cat with a nose full of sand.”",
            "{kit} asked about the holes in the bank and heard about {parent2}’s sandy nose from {parent1}.",
        ),
    ],
    "moon_4_one_parent": [
        _moment(
            "You flatten yourself in the long grass. “Can you see me?” A whisker brushes your ear. “Only when you talk,” parent1 whispers.",
            "{parent1} found {kit} hiding in the long grass.",
        ),
        _moment(
            "You’ve found a better place to sleep. It’s dry, it’s warm, and when you show parent1, a very cross squirrel comes out.",
            "{kit} showed {parent1} a cozy sleeping spot that already belonged to a squirrel.",
        ),
    ],
    "moon_4_two_parents": [
        _moment(
            "You tell parent1 you know the way back. Halfway there you spot parent2’s ears over the grass. You knew it!",
            "{kit} led {parent1} home with a little help from the tips of {parent2}’s ears.",
        ),
        _moment(
            "You stalk parent1 through the ferns. Just as you bunch your legs to spring, parent2 pounces on you.",
            "{kit} was stalking {parent1} when {parent2} pounced.",
        ),
    ],
    "moon_5_one_parent": [
        _moment(
            "“How do you know which way the mouse went?” parent1 crouches beside you. “Look where the grass is bent. See it now?”",
            "{parent1} showed {kit} how to follow a mouse through bent grass.",
        ),
        _moment(
            "A beetle hums past your ear. You snatch it out of the air and open your paws to show parent1. There it goes again.",
            "{kit} caught a beetle and lost it again trying to show {parent1}.",
        ),
    ],
    "moon_5_two_parents": [
        _moment(
            "You’ve nearly crept up on parent1 when a twig snaps behind you. You turn and give parent2 your sternest look.",
            "{kit} nearly crept up on {parent1} before {parent2} stepped on a twig.",
        ),
        _moment(
            "“Which way’s home?” parent1 asks. You sniff the breeze. There’s the warm, familiar scent of parent2. “That way!”",
            "{parent1} asked {kit} the way home. {kit} followed {parent2}’s scent.",
        ),
    ],
}


def _uneasy(parent, role, feelings, response):
    from dialogue.voices import temperament, upbringing

    if feelings == "hostile":
        return (
            f"“Come sit by me,” {role} calls. You turn your back and sit down right where you are.",
            "{kit} turned down an invitation to sit with {parent}.",
        )
    if response == "hostile":
        if temperament(parent) == "quiet":
            return (
                f"You bring {role} a feather. A paw pushes it back. You wait a little longer, then take it away.",
                "{kit} offered {parent} a feather and got it back.",
            )
        return (
            f"“Watch me!” You crouch, ready to spring. “Go and bother someone else,” {role} mutters. You let the leaf blow away.",
            "{parent} brushed {kit} off in the middle of a game.",
        )
    if feelings == "guarded":
        return (
            f"{role} pats a spot beside a warm flank. You sit just close enough for the tips of your tails to touch.",
            "{kit} sat a tail’s length away from {parent}.",
        )
    if upbringing(parent) == "kittypet":
        return (
            f"“Tell me about your house.” You nudge {role}. “Did you have a bed?” “Yes.” You wait for the rest. It never comes.",
            "{kit} tried to get {parent} to talk about life as a kittypet.",
        )
    return (
        f"You roll a moss ball over to {role}. “Just once,” comes the answer. You make that one chase last as long as you can.",
        "{parent} agreed to one game of moss ball with {kit}.",
    )


def encounter(kit, parents, story):
    import re
    from html import escape
    from dialogue.voices import disposition

    roles = {key: cat for key, cat in parents.items() if re.search(r"\b" + key + r"\b", story)}
    memory = _MEMORIES.get(story)
    warm = memory is not None
    for role, parent in roles.items():
        feelings, response = disposition(kit, parent), disposition(parent, kit)
        if {feelings, response} & {"guarded", "hostile"}:
            warm = False
            if memory:
                story, memory = _uneasy(parent, role, feelings, response)
                roles = {role: parent}
                memory = memory.replace("{parent}", "{" + role + "}")
            break
    names = {role: escape(str(cat.name)) for role, cat in roles.items()}
    if not memory:
        memory = "{kit} spent time with " + " and ".join("{" + role + "}" for role in roles) + "."
    return story, roles, memory.format(kit=escape(str(kit.name)), **names), warm
