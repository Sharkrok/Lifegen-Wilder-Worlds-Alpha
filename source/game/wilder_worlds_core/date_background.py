from copy import deepcopy
import random
from .hearing_jurisdiction import current_group, member
from .services import optional_callback, rank

EVENTS = frozenset(
    (
        "date_star",
        "butterfly_date_J1",
        "shunned_date_J1",
        "shunned_date_J2",
        "shunned_date_J3",
        "shunned_date_J4",
    )
)
PLAYER = {
    "date_star": {
        "labels": {
            "proceed": "Invite them along",
            "not_proceed": "Watch alone"
        },
        "intro_text": "Everyone in the den is talking about tonight’s shooting stars. You know a spot with a clear view and room for two. Maybe r_c would like to come?",
        "decline_text": "What if r_c thinks it’s strange to watch your ancestors fall out of the sky? You decide to go alone.",
        "success_outcomes": [
            "“Bring that with you,” you tell r_c at the fresh-kill pile. “I know where we can see the stars.” By the time the first bright streak crosses the sky, you’re sitting whisker to whisker."
        ],
        "fail_outcomes": [
            "“I’d rather stay and talk to r_c:0,” r_c says. “Oh. Right.” You head off alone. The spot you picked feels a little too big now."
        ]
    },
    "butterfly_date_J1": {
        "labels": {
            "proceed": "Stay a little longer",
            "not_proceed": "Head back to camp"
        },
        "intro_text": "“That one’s a squirrel,” r_c insists. You still think it looks like a rabbit. The clouds are turning pink, and it’s time to head back to camp. Would a few more moments in the grass together hurt?",
        "decline_text": "You stretch and get to your paws. Best to get back on time.",
        "success_outcomes": [
            "“One more cloud,” r_c agrees. As the last light fades, a pale green moth settles on your nose. Another lands between r_c’s ears. You hardly dare breathe."
        ],
        "fail_outcomes": [
            "“There you are!” r_c:0 calls from the camp entrance. With one last look at the sunset, you and r_c get to your paws and head back to the clearing."
        ]
    },
    "shunned_date_J1": {
        "labels": {
            "proceed": "Ask to sit together",
            "not_proceed": "Keep walking"
        },
        "intro_text": "Since the Clan started shunning you, you’ve got used to cats finding somewhere else to sit. There’s a sunny patch beside r_c. Do you dare ask?",
        "decline_text": "You walk past without stopping. Somehow that feels easier than hearing a no.",
        "success_outcomes": [
            "“I saved you the warm spot.” To your surprise, r_c makes room. r_c:0 glances over as your tails twine together, but neither of you moves away."
        ],
        "fail_outcomes": [
            "“Can I sit…” you start. “No!” r_c says it so loudly that r_c:0 turns to stare. You hurry back to your nest, ears hot."
        ]
    },
    "shunned_date_J2": {
        "labels": {
            "proceed": "Pay them a compliment",
            "not_proceed": "Keep quiet"
        },
        "intro_text": "For a little while, rolling around in the sun with r_c, you forget you’re being shunned. The light catches in {PRONOUN/r_c/poss} fur. Would it spoil the moment to say how lovely it looks?",
        "decline_text": "You look away. Maybe another time.",
        "success_outcomes": [
            "“You look beautiful in this light,” you murmur. “So do you.” r_c ducks {PRONOUN/r_c/poss} head with a shy laugh."
        ],
        "fail_outcomes": [
            "“Please don’t flirt with me. Not now.” r_c gets up and moves into the shade.",
            "r_c rolls over to hide a smile. Then r_c:0 looks your way. The smile vanishes, and r_c leaves without a word. You wonder what would have happened if you’d been alone."
        ]
    },
    "shunned_date_J3": {
        "labels": {
            "proceed": "Stay close",
            "not_proceed": "Move a little apart"
        },
        "intro_text": "At the edge of camp, r_c smooths the fur between your ears. You’ve missed this. But the Clan is still shunning you. What if someone gives your mate trouble for being kind to you?",
        "decline_text": "You move a tail-length away to spare your mate the stares. r_c’s ears droop. The breeze feels colder now.",
        "success_outcomes": [
            "Just a little longer, you tell yourself. Hours later, you wake with your nose still buried in r_c’s fur. No one came to separate you."
        ],
        "fail_outcomes": [
            "“r_c? Can I have a word?” r_c:0 calls just as you start to drift off. You understand why your mate gets up. It doesn’t make the empty space any warmer."
        ]
    },
    "shunned_date_J4": {
        "labels": {
            "proceed": "Climb the tree",
            "not_proceed": "Stay on the ground"
        },
        "intro_text": "“I miss seeing the sunset,” you tell r_c. You haven’t been allowed out of camp since the shunning began. “Who says we have to leave?” r_c flicks a tail toward a sturdy tree. “I’ll help you up.”",
        "decline_text": "“They’ll think I’m trying to sneak out.” You stay on the ground.",
        "success_outcomes": [
            "“What are you two doing up there?” r_c:0 calls. “Watching the sunset!” r_c gives your cheek a lick. “Pretty, isn’t it?” you murmur as the sky turns pink. “You’re prettier.”"
        ],
        "fail_outcomes": [
            "“Stay where I can see you,” r_c:0 calls. You follow r_c back to the clearing and settle for a sliver of orange between the branches."
        ]
    }
}


THREE_CAT_DATES = {
    "poly_date_J2": "cfbc4570b24d8ebbf3144f7bf65d2253f9d456455a344018a8f6ba166f450a0d",
    "poly_date_J3": "60a197e7f24e526cd508f5b11171f1959312daa1eb0e5139210a56d035bd70be",
    "shunned_poly_date_J1": "93c408d506b0bea0594830de3fd3cee3fd739da670e9ff104a8c5f329f4e2e56",
    "shunned_poly_date_J2": "3a1ef9b1c6691dec3f7f35cd09e1dff32c1efb10a1d00b092ffede4d80e1ce79",
    "shunned_poly_date_J3": "4a18c02acca6088ca598b1da503db220964f1900589d6a9e3291d2d7b2e43fd1",
    "poly_date_J4": "f03c2d18f2644a2a265e5c9b483934f0d17988bb8f99dac186d57b7621e23424",
    "poly_date_SQ1": "1290686b86c5551745d6a3618db7d232057051d0e1b5dd5e5dc99c7c08702678"
}

OUTINGS = {
    "date_snow": {
        "labels": {
            "proceed": "Start a snow fight",
            "not_proceed": "Keep walking"
        },
        "intro_text": "The first snow of leaf-bare is falling. r_c is trying to catch a flake on the tip of {PRONOUN/r_c/poss} nose. There’s a little drift beside your paw, just begging for a swipe.",
        "decline_text": "Your toes are already freezing. You leave the snow where it is.",
        "success_outcomes": [
            "“Want to play?” r_c falls into step with you, tails twined. For a moment you think the answer’s no. Then a shower of snow hits you square in the face. By the time you call a truce, you’re both laughing too hard to aim."
        ],
        "fail_outcomes": [
            "“What are we, kits?” r_c laughs. You laugh too and let the snow fall off your paw."
        ]
    },
    "date_ask": {
        "labels": {
            "proceed": "Ask if this is a date",
            "not_proceed": "Leave it unspoken"
        },
        "intro_text": "You and r_c finished your patrol a while ago. Neither of you has suggested going home. Does r_c think this is a date too?",
        "decline_text": "You open your mouth, lose your nerve and close it again.",
        "success_outcomes": [
            "“Is this a date?” you blurt out. r_c studies the ground, then nods with a shy smile. “I was hoping it was.”"
        ],
        "fail_outcomes": [
            "“A date?” r_c stops short. “I thought we were on patrol!” For the rest of the walk you stick to talking about scent marks."
        ]
    },
    "date_storm": {
        "labels": {
            "proceed": "Watch the storm together",
            "not_proceed": "Let the storm pass"
        },
        "intro_text": "Lightning turns the sea silver for a heartbeat. Ever since you got caught in that storm, you’ve wanted to see it again from somewhere dry. Maybe r_c would come with you.",
        "decline_text": "The next clap of thunder rattles your teeth. On second thought, you’ll stay put.",
        "success_outcomes": [
            "“I know just the spot!” r_c leads you to a dry overhang above the shore. At the first crack of thunder, {PRONOUN/r_c/subject} {VERB/r_c/edge/edges} closer. You hide a smile in your chest fur."
        ],
        "fail_outcomes": [
            "“Go out in that?” r_c wrinkles {PRONOUN/r_c/poss} nose. You hope it was the storm that earned that look."
        ]
    },
    "date_sunrise": {
        "labels": {
            "proceed": "Lean a little closer",
            "not_proceed": "Stay where you are"
        },
        "intro_text": "You and r_c sit on a hill to watch the sunrise. There’s hardly a whisker’s width between your shoulders. You could close that gap with the smallest lean.",
        "decline_text": "What if it’s too soon? You stay where you are.",
        "success_outcomes": [
            "You rest your head on r_c’s shoulder. You feel the purr before you hear it. Then a chin settles gently between your ears."
        ],
        "fail_outcomes": [
            "You start to lean in, but r_c shifts away before your pelts touch. You give {PRONOUN/r_c/object} room and watch the sunrise in silence."
        ]
    },
    "date_sea": {
        "labels": {
            "proceed": "Play in the waves",
            "not_proceed": "Wait for calmer water"
        },
        "intro_text": "Wind whips the tops off the waves. As an apprentice you’d have been straight into the surf. You glance at r_c. Maybe you still would, with company.",
        "decline_text": "A wave breaks hard against the shore. You’ll try another day.",
        "success_outcomes": [
            "“Want to get your paws wet?” A faceful of seawater is r_c’s answer. By the time you stagger up the beach together, soaked and laughing, neither of you remembers who won."
        ],
        "fail_outcomes": [
            "“What am I supposed to…” A wave drenches r_c from nose to tail. With an indignant hiss, {PRONOUN/r_c/subject} {VERB/r_c/stalk/stalks} back up the beach. You let the next wave roll by."
        ]
    },
    "date_flower": {
        "labels": {
            "proceed": "Pick a few flowers",
            "not_proceed": "Leave them in the snow"
        },
        "intro_text": "A few bright flowers poke through the snow by the cliffs. You can picture them tucked behind r_c’s ear.",
        "decline_text": "The flowers have managed to bloom in all this snow. You leave them to it.",
        "success_outcomes": [
            "“For me?” r_c noses through the little bunch you’ve dug out of the snow. A few moments later, every bloom is tucked into {PRONOUN/r_c/poss} fur. You hardly feel the cold on the walk back."
        ],
        "fail_outcomes": [
            "“Wait a moment.” You paw at the frozen stems. “We haven’t got a moment,” r_c calls back. You hurry after the patrol, stealing one last look at the flowers."
        ]
    },
    "date_evening_patrol": {
        "labels": {
            "proceed": "Ask for an evening walk",
            "not_proceed": "Don’t ask"
        },
        "intro_text": "A warm breeze stirs your whiskers. There’s time for one more patrol before dark. Maybe r_c would come along, just the two of you.",
        "decline_text": "You rehearse the invitation all the way across camp, then walk straight past r_c.",
        "success_outcomes": [
            "“Just us? I’d like that.” Halfway across the territory, you’re still stealing glances at r_c. Every time {PRONOUN/r_c/subject} {VERB/r_c/catch/catches} you looking, you both smile."
        ],
        "fail_outcomes": [
            "“Why just us?” r_c frowns. “What about the rest of the patrol?” Ears burning, you mumble an apology and retreat to your nest. Come morning, neither of you knows quite what to say."
        ]
    },
    "moon_high_patrol": {
        "labels": {
            "proceed": "Offer to share warmth",
            "not_proceed": "Leave a little room"
        },
        "intro_text": "It’s moonhigh, and the wind cuts right through your fur. Walking closer to r_c would make this patrol a good deal warmer.",
        "decline_text": "You tuck your chin against the wind and keep a little space between you.",
        "success_outcomes": [
            "“Cold?” you ask. r_c presses close until your shoulders touch. “Not anymore.”"
        ],
        "fail_outcomes": [
            "“Want to walk a little closer?” you ask. “I’m warm enough, thanks.” r_c takes a step away. You give {PRONOUN/r_c/object} room, and the rest of the walk is quiet."
        ]
    },
    "pond_encounter": {
        "labels": {
            "proceed": "Sit beside them",
            "not_proceed": "Keep walking"
        },
        "intro_text": "You spot r_c by a still pool, gazing up at the sky. There’s room for you on the bank, if {PRONOUN/r_c/subject} {VERB/r_c/want/wants} company.",
        "decline_text": "You leave r_c to the quiet and carry on with your patrol.",
        "success_outcomes": [
            "“Mind if I sit here?” r_c smiles and shifts over. You sit watching the clouds drift across the water. Somehow, by the time you look down, your tails are tangled together."
        ],
        "fail_outcomes": [
            "“I’d rather be alone for a bit,” r_c says, edging away. “Of course.” You back up the bank, suddenly very interested in the path."
        ]
    },
    "hawk_nest": {
        "labels": {
            "proceed": "Wake them for the chicks",
            "not_proceed": "Let them sleep"
        },
        "intro_text": "A thin call carries through the dawn fog. The hawk’s chicks have hatched! r_c would love to see them. If you can get {PRONOUN/r_c/object} out of the nest, that is.",
        "decline_text": "One look at r_c curled up fast asleep and you can’t bring yourself to do it.",
        "success_outcomes": [
            "“Up already?” r_c yawns, but follows you to a lookout well away from the nest. As the fog turns gold, a tiny head bobs over the rim. “There! Did you see?”"
        ],
        "fail_outcomes": [
            "You barely get through the first whisper before a sleepy paw bats you away. r_c curls up even tighter."
        ]
    },
    "fishing_encounter": {
        "labels": {
            "proceed": "Ask what’s wrong",
            "not_proceed": "Give them time"
        },
        "intro_text": "A fish swims right under r_c’s nose. Then another. When you look over, {PRONOUN/r_c/subject} {VERB/r_c/are/is} staring straight through the water.",
        "decline_text": "You keep fishing. If r_c wants to talk, you’re right here.",
        "success_outcomes": [
            "“Lately I feel like I’m no good at anything,” r_c admits. “And this rain…” You listen for a while. “I’m glad you came with me today.” A frustrated slap of {PRONOUN/r_c/poss} paw soaks you both. Your little splash back earns a startled laugh, then a much bigger splash."
        ],
        "fail_outcomes": [
            "“Something wrong?” you ask. “We came to fish, didn’t we?” r_c turns back to the pool. You watch the ripples, wondering if you should’ve kept quiet."
        ]
    },
    "medicine_herb_collection": {
        "labels": {
            "proceed": "Offer a compliment",
            "not_proceed": "Focus on the herbs"
        },
        "intro_text": "You’re grateful for r_c’s help gathering herbs. You’re also getting distracted. Every drop of dew in {PRONOUN/r_c/poss} fur looks like a tiny star.",
        "decline_text": "You lower your nose to the herbs before r_c catches you staring.",
        "success_outcomes": [
            "“You’ve got stars in your fur,” you say. “So do you.” r_c purrs. “They look lovely on you.” You carry your tail a little higher all the way home."
        ],
        "fail_outcomes": [
            "“Could we just find the herbs and go home?” r_c sighs. “I was only teasing,” you say quickly. Your ears burn all the way home."
        ]
    },
    "sunrise_cliff": {
        "labels": {
            "proceed": "Ask how they feel",
            "not_proceed": "Watch the sunrise"
        },
        "intro_text": "On the cliff beside you, r_c shifts a little closer. Your tails brush. For once, you have the whole dawn to ask the question that’s been keeping you awake.",
        "decline_text": "You let the question wait and watch the sky change color.",
        "success_outcomes": [
            "“Do you ever think about us being… more?” r_c looks away, purring. “Look, the sun’s coming up.” Funny how often you catch {PRONOUN/r_c/object} looking at you instead."
        ],
        "fail_outcomes": [
            "“I just wanted to watch the sunrise,” r_c says stiffly. By the time the sun clears the horizon, you’re alone on the cliff."
        ]
    },
    "mountain_twoleg_kit": {
        "labels": {
            "proceed": "Go along with the prank",
            "not_proceed": "Leave the Twoleg kit be"
        },
        "intro_text": "A Twoleg kit plays in the dirt near the border. Beside you, r_c crouches in the grass and wiggles {PRONOUN/r_c/poss} haunches. You know that look.",
        "decline_text": "You shake your head. With a disappointed flick of the tail, r_c rejoins you on the trail.",
        "success_outcomes": [
            "At your nod, r_c springs out of the grass. The Twoleg kit jumps nearly as high! All the way home, one look at each other sets you both off again."
        ],
        "fail_outcomes": [
            "A second Twoleg kit scoops r_c right out of the grass. You leap at the Twolegs with a yowl, and they let go. “Please,” r_c says, pulling away from your touch. “Let’s just finish the patrol.”"
        ]
    },
    "plains_flower_field_date": {
        "labels": {
            "proceed": "Race through the flowers",
            "not_proceed": "Stay on the path"
        },
        "intro_text": "The field ahead is so thick with flowers you can hardly see the grass. You take a few quick steps and look back. Will r_c run with you?",
        "decline_text": "“I thought I saw a… never mind.” You slow to a walk and fall back into step beside r_c.",
        "success_outcomes": [
            "With a joyful yowl, r_c races past you. Petals and grasshoppers fly up around your paws. You reach the far side breathless and laughing, with flowers in your fur and r_c’s bright eyes on yours."
        ],
        "fail_outcomes": [
            "“We’re supposed to be working!” r_c calls. You slow to a walk. The field suddenly feels very wide on the way back."
        ]
    },
    "forest_fireflies": {
        "labels": {
            "proceed": "Run through the grass",
            "not_proceed": "Keep patrolling"
        },
        "intro_text": "Frogs croak in time with your pawsteps. As you and r_c pass a stretch of long grass, you spot a tiny flash of light and remember a trick you learned as a kit.",
        "decline_text": "You lose your nerve and keep walking, stealing one last look at the grass.",
        "success_outcomes": [
            "“Run with me!” r_c follows you into the grass and gasps as hundreds of fireflies rise around you. You almost miss the display. You’re too busy watching {PRONOUN/r_c/poss} face."
        ],
        "fail_outcomes": [
            "“Run through there? Why?” r_c looks from you to the grass. “Come on, we’ve still got half the border to check.”"
        ]
    },
    "beach_coquina": {
        "descriptions": {
            "proceed": "Try to make them smile by giving a little clam a silly voice."
        },
        "labels": {
            "proceed": "Try to make them laugh",
            "not_proceed": "Walk past the clams"
        },
        "intro_text": "Even here by the sea, r_c’s shoulders are tight. A little striped clam burrows into the sand as a wave rolls back. You have a very silly idea.",
        "decline_text": "You let the clam dig in peace and walk on beside r_c.",
        "success_outcomes": [
            "You bound out of the surf with a little coquina clam. As r_c hurries over, you make the shell bob. “Terrible day for a swim,” it squeaks. “I’ve got sand in my ears.” r_c laughs so hard the next wave catches you both."
        ],
        "fail_outcomes": [
            "A wave dumps you on the sand at r_c’s paws. “Do you have any idea how fast that water could take you out to sea?” {PRONOUN/r_c/subject} {VERB/r_c/snap/snaps}. So much for cheering {PRONOUN/r_c/object} up."
        ]
    },
    "edge_leafbrush": {
        "labels": {
            "proceed": "Brush the leaf away",
            "not_proceed": "Point it out"
        },
        "intro_text": "A scrap of leaf clings to r_c’s shoulder as you walk the border. One little sweep of your tail would take care of it.",
        "decline_text": "“There’s a leaf on your shoulder.” r_c shakes it off. You still wonder how a brush of your tail might have gone over.",
        "success_outcomes": [
            "You sweep the leaf away with your tail. The purr you get from r_c seems awfully warm for such a small favor."
        ],
        "fail_outcomes": [
            "“What are you doing?” r_c flinches away from your tail. “Just… there was a leaf.” Neither of you says much for the rest of the walk."
        ]
    },
    "hunting_mapleleaves": {
        "labels": {
            "proceed": "Gather a few leaves",
            "not_proceed": "Get back to hunting"
        },
        "intro_text": "You and r_c stop for a break beneath a maple. A bright leaf spirals down between your paws. Maybe you could find a few more for {PRONOUN/r_c/object}.",
        "decline_text": "You let the breeze carry the leaf away. Time to hunt.",
        "success_outcomes": [
            "“Which one do you like?” You spread the brightest leaves at r_c’s paws. “That one. Will you tuck it behind my ear?” {PRONOUN/r_c/subject/CAP} {VERB/r_c/dip/dips} {PRONOUN/r_c/poss} head, purring."
        ],
        "fail_outcomes": [
            "“Lost something?” r_c asks. “No, just looking.” You let the prettiest leaf flutter away and head back to the hunt."
        ]
    },
    "blue_supermoon": {
        "labels": {
            "proceed": "Invite them to moonrise",
            "not_proceed": "Watch alone"
        },
        "intro_text": "Tonight’s blue moon should look close enough to touch. You’ve picked the perfect branch, but as r_c comes closer, the invitation sticks in your throat.",
        "decline_text": "You turn away before you can trip over the words. You’ll watch on your own.",
        "success_outcomes": [
            "“Want to watch the moon with me?” You get it out in one breath. “I’d love to.” That night, high in the branches, r_c’s soft purr fills the quiet between you."
        ],
        "fail_outcomes": [
            "“I’d like to, but I’m on patrol tonight.” r_c glances up. “I’ll look for it out there.” At least you’ll be watching the same moon."
        ]
    },
    "new_leaf_crush": {
        "labels": {
            "proceed": "Meet their gaze",
            "not_proceed": "Focus on the patrol"
        },
        "intro_text": "The air smells of newleaf. Every time r_c steps over a root, sunlight ripples along {PRONOUN/r_c/poss} fur. You’ve lost count of how often you’ve looked over.",
        "decline_text": "You give yourself a shake and put your nose back to the trail.",
        "success_outcomes": [
            "“Something in my fur?” r_c asks, eyes warm with amusement. Your heart skips a beat. “No. Sorry. I was just looking.”"
        ],
        "fail_outcomes": [
            "“What?” r_c’s fur bristles. One look at that disgusted face and you turn away."
        ]
    },
    "ask_crush_help": {
        "labels": {
            "proceed": "Ask for help",
            "not_proceed": "Work alone"
        },
        "intro_text": "You’ve been given the dullest chore in camp. An extra pair of paws would make it go faster. If those paws belonged to r_c, you might even enjoy it.",
        "decline_text": "No sense making two cats miserable. You get to work alone.",
        "success_outcomes": [
            "“I’ll help,” r_c says. “But only if you tell me how you got stuck with this.” Your story gets taller with every telling. Long after the work is done, you’re still trying to make each other laugh."
        ],
        "fail_outcomes": [
            "“I’d only get under your paws,” r_c says apologetically. “Right. Of course.” You dive back into your chore, ears burning."
        ]
    },
    "morning_stroll": {
        "labels": {
            "proceed": "Suggest a morning walk",
            "not_proceed": "Walk on your own"
        },
        "intro_text": "Camp is only just stirring. You’ve been hoping for a chance to talk to r_c without half the den listening in. A walk at dawn might do it.",
        "decline_text": "You set out alone, rehearsing the invitation all the way down the trail.",
        "success_outcomes": [
            "“Now? Let’s go!” r_c is already at the camp entrance. You hurry to catch up, smiling at the way the sunrise turns the tips of {PRONOUN/r_c/poss} fur to gold."
        ],
        "fail_outcomes": [
            "“I’d rather walk alone this morning.” r_c scuffs a paw in the dust. You nod. The words were gentle, but they still sting."
        ]
    },
    "express_feelings_patrol": {
        "labels": {
            "proceed": "Tell them how you feel",
            "not_proceed": "Keep gathering moss"
        },
        "intro_text": "You and r_c have been sent to gather moss together. You’ve practiced saying the words a hundred times in your nest. Can you say them now?",
        "decline_text": "You pull another tuft of moss free. Today it’s enough just to be here together.",
        "success_outcomes": [
            "“I think I’m in love with you,” you whisper over the pile of moss. “I know,” r_c says, laughing softly. “You’ve given me the same clump three times.” All the way home, you keep catching each other’s eye."
        ],
        "fail_outcomes": [
            "“I think I… I love you.” You wait. r_c picks up a mouthful of moss. Back in camp, {PRONOUN/r_c/subject} {VERB/r_c/hurry/hurries} off to the next chore before you can ask for an answer."
        ]
    },
    "poly_date_J2": {
        "labels": {
            "proceed": "Show them the stone",
            "not_proceed": "Leave it by the water"
        },
        "intro_text": "You’re walking along the water’s edge with r_c and o_c1 when a pebble catches your eye. It’s exactly the color of o_c1’s eyes.",
        "decline_text": "You let the water wash over the stone and catch up with the others.",
        "success_outcomes": [
            "“Hold it up beside o_c1,” r_c says. “It’s a perfect match! Now we need one for your eyes.” Soon all three of you are nose-deep in pebbles. You each take home a stone the color of someone else’s eyes. You sleep a little better with yours tucked beside your nest."
        ],
        "fail_outcomes": [
            "“Wait till you see…” The pebble slips right between your claws and sinks. You laugh along with r_c and o_c1, but you still look for it on the way back."
        ]
    },
    "poly_date_J3": {
        "labels": {
            "proceed": "Ask to join them",
            "not_proceed": "Nap on your own"
        },
        "intro_text": "o_c1 and r_c are settling down for an afternoon nap. There’s a warm little gap between them, just about your size.",
        "decline_text": "You find a sunny patch of your own and leave the two of them to sleep.",
        "success_outcomes": [
            "“Room for one more?” you ask. r_c yawns. “Depends. Do you snore?” o_c1 chuckles and scoots over. A tail curls around your back as you drift off."
        ],
        "fail_outcomes": [
            "r_c and o_c1 exchange a glance. “Three of us? It might get a bit warm.” You nod and find somewhere else to sleep."
        ]
    },
    "shunned_poly_date_J1": {
        "labels": {
            "proceed": "Make flower crowns",
            "not_proceed": "Let them be"
        },
        "intro_text": "You’ve counted every flower along the inside of the camp wall. Twice. r_c and o_c1 look just as bored. Would they still want to spend time with you while you’re shunned?",
        "decline_text": "You start counting petals instead. You’re not ready to hear them say no.",
        "success_outcomes": [
            "“How do you get the stems to stay put?” r_c asks. “Like this.” o_c1 tucks the ends together and lowers a crown between your ears. By the time you’ve used up the flowers along the camp wall, all three of you have one."
        ],
        "fail_outcomes": [
            "“I’d rather be alone today,” r_c says. When o_c1 gives you the same answer, you wish you’d stopped after asking once."
        ]
    },
    "shunned_poly_date_J2": {
        "labels": {
            "proceed": "Ask them to make room",
            "not_proceed": "Go to your nest"
        },
        "intro_text": "o_c1 and r_c have found a warm spot for an afternoon nap. You miss curling up with them. Since the shunning, you’ve had to sleep at the edge of camp.",
        "decline_text": "You turn back to your nest. You don’t want either of them getting into trouble over you.",
        "success_outcomes": [
            "“Just for a little while?” you ask. r_c lifts a tail in welcome, and o_c1 shifts over to make room. For once, you fall asleep warm on both sides."
        ],
        "fail_outcomes": [
            "o_c1 glances across the clearing. “Aren’t you supposed to sleep in your own nest?” r_c looks down at the ground. You make your way back to the edge of camp."
        ]
    },
    "shunned_poly_date_J3": {
        "labels": {
            "proceed": "Ask them to stay",
            "not_proceed": "Let them go"
        },
        "intro_text": "r_c and o_c1 are lingering at the camp entrance. Before the Clan shunned you, you’d have gone right along with them. Maybe they’d stay here with you for a while instead.",
        "decline_text": "You let them go without asking. You’re afraid you already know the answer.",
        "success_outcomes": [
            "“Could we stay in camp a little longer?” you ask, staring at your paws. “Of course,” o_c1 says. “Come on, I know a good spot.” Before long the three of you are stretched out together in the clearing."
        ],
        "fail_outcomes": [
            "The moment you approach, r_c and o_c1 hurry out through the entrance. You stop there. They know you can’t follow."
        ]
    },
    "Life_alreadymates_date_H1": {
        "labels": {
            "proceed": "Watch the sunset",
            "not_proceed": "Find another spot"
        },
        "intro_text": "You and r_c pass the clearing where you used to watch the stars. Wildflowers crowd the grass now. There’s still time to catch the sunset in your old spot.",
        "decline_text": "A bee buzzes past your ear. On second thought, the two of you might be better off somewhere a little less itchy.",
        "success_outcomes": [
            "“Last one there gets the prickly patch!” r_c chases you through the flowers and tackles you just as the sun slips away. Petals rain down on you both. You’re still picking them out of each other’s fur on the way home.",
            "While r_c sends seeds flying with every leap, you weave a few stems into a circle. “Hold still.” The crown fits perfectly. r_c bumps foreheads with you, nearly knocking it off again."
        ],
        "fail_outcomes": [
            "“I’ve still got things to do,” r_c says after a pause. You push into the flowers alone as your mate heads back to camp.",
            "A yelp, a frantic buzz, and r_c tears past you with a swarm of bees in pursuit. You smother a laugh in your paw. When {PRONOUN/r_c/subject} {VERB/r_c/come/comes} back covered in stings, it isn’t nearly as funny.",
            "r_c bolts from the flowers with bees close behind. You follow, and the whole swarm turns on you. By the time you shake them off, you’re covered in stings and r_c is laughing from a safe distance."
        ]
    },
    "halloween_date_J1": {
        "labels": {
            "proceed": "Find a surprise gift",
            "not_proceed": "Let them work"
        },
        "intro_text": "Across camp, r_c is putting the finishing touches on a haunted den for the kits. Maybe you can slip away long enough to find a little surprise.",
        "decline_text": "You leave r_c to the decorating. There’ll be time for gifts later.",
        "success_outcomes": [
            "While r_c:0 has r_c’s attention, you slip out of camp. A few berries, some catmint, a scrap of honeycomb… “All that for me?” r_c purrs as you drag the laden leaf across the clearing.",
            "“I thought you were getting cobwebs!” r_c laughs. “I did.” You set down the decorations, then nudge a few berries forward. “These are for you.”",
            "While r_c:0 keeps r_c busy, you sneak a bright little trinket off a display outside a Twoleg nest. “Where did you find this?” r_c turns it over in delight. “Oh, thank you!”"
        ],
        "fail_outcomes": [
            "“Wait!” r_c:0 races over. “r_c needs another pair of paws in the haunted den.” So much for sneaking away to find a gift.",
            "You arrive with a mouthful of raspberries just in time to learn that r_c has gone looking for cobwebs. You take the berries to the medicine den instead."
        ]
    },
    "halloween_date_J2": {
        "labels": {
            "proceed": "Jump out with a yowl",
            "not_proceed": "Suggest a walk"
        },
        "intro_text": "You’re supposed to meet r_c at the camp entrance. You’re already there, crouched just out of sight. A few more steps and {PRONOUN/r_c/subject} will be close enough for a good scare.",
        "decline_text": "“Ready for a walk?” You step out to greet r_c. Maybe you’ll save the scare for another day.",
        "success_outcomes": [
            "You leap out with a yowl. r_c lands a tail-length away, fur twice its usual size. “You should see your face!” you laugh. “You should see my tail!”",
            "r_c flails at you in alarm, then gives you a playful shove. “Oh, it’s you! Better watch your step on this walk. I owe you one.”"
        ],
        "fail_outcomes": [
            "r_c springs back, claws out. “What were you thinking? I nearly caught your eye!” The claws slide away. The glare stays.",
            "You leap out with a tremendous yowl. Several tail-lengths down the path, r_c blinks. “Good try. Maybe wait till I get there next time.”"
        ]
    },
    "poly_date_J4": {
        "labels": {
            "proceed": "Find them both",
            "not_proceed": "Enjoy the view alone"
        },
        "intro_text": "A bright ring circles the afternoon sun. You think of r_c and o_c1 at once. If you hurry, you might get them both here before it fades.",
        "decline_text": "You stay put and enjoy the view. Maybe they’ve spotted it too.",
        "success_outcomes": [
            "“Hurry, before it goes!” You find r_c and o_c1 just in time. Soon you’re perched side by side on a branch, pelts fluffed against the cold, with a perfect view of the ring.",
            "“Can you see it from there?” It’s r_c and o_c1, just behind you. The three of you lie in the snow talking about what could have put a ring around the sun. One enormous yawn from r_c sends you all back to camp before it fades."
        ],
        "fail_outcomes": [
            "You search all over camp, but you can only find o_c1. By the time you get back, the ring has faded. “Oh, well,” o_c1 says, brushing your shoulder. “I’m glad you came looking for me.”",
            "You can’t find r_c or o_c1 anywhere. You make it back in time to catch the last of the ring alone. You’ll have to tell them about it later.",
            "Even with your eyes narrowed to slits, the glare off the snow makes them water. You decide to spare r_c and o_c1 the trouble and get back to what you were doing."
        ]
    },
    "poly_date_SQ1": {
        "labels": {
            "proceed": "Show them the waterfall",
            "not_proceed": "Wait for another day"
        },
        "intro_text": "After days of rain, streams tumble down every crease in the mountainside. One little waterfall catches the light just so. You’d love to show r_c and o_c1 before it dries up.",
        "decline_text": "By the time you think to ask, the falls are gone. Maybe after the next rain.",
        "success_outcomes": [
            "“Look!” o_c1 gasps. The clouds part and a rainbow appears in the spray. You, r_c and o_c1 press close on a warm rock, purring as the sun goes down.",
            "“Is that a pool down there?” o_c1 asks. You and r_c follow {PRONOUN/o_c1/object} down to the clearest water you’ve ever seen. After a long game of splashing and chasing insects, all three of you head home dripping and happy.",
            "You worry all the way up that r_c and o_c1 have seen a dozen waterfalls like this. Then you hear two little gasps. “That might be the prettiest thing I’ve ever seen.” You settle between them on a rock, warm to the tips of your ears.",
            "After sharing tongues in the sun, the three of you hop across the boulders to the edge of the spray. Among the glittering droplets, r_c finds moss dotted with flowers and gently lifts two patches free, one for you and one for o_c1."
        ],
        "fail_outcomes": [
            "You bring r_c and o_c1 back the very next day. All that’s left is a damp streak on the rocks. You take a long walk together instead, wishing they’d seen it yesterday.",
            "Overnight the little waterfall has turned into a roaring torrent. There’s nowhere to sit without getting soaked. “You thought of us,” r_c says on the way back. “That’s what matters,” o_c1 adds."
        ]
    }
}


def matches_date(row):
    from .npc_date_narration import DIGESTS
    from .npc_patrol_narration import fingerprint

    key = row.get("patrol_id")
    if key in EVENTS:
        return True
    if key not in OUTINGS:
        return False
    return fingerprint(row) == DIGESTS.get(key, THREE_CAT_DATES.get(key))


def apply_scene(value, scene):
    value["intro_text"] = scene["intro_text"]
    value["decline_text"] = scene["decline_text"]
    for pool in ("success_outcomes", "fail_outcomes"):
        texts = scene[pool]
        if len(value.get(pool, ())) != len(texts):
            raise ValueError("The reviewed date outcome count changed.")
        for outcome, text in zip(value[pool], texts):
            outcome["text"] = text


def revise(row, *, npc=False):
    if row["patrol_id"] not in EVENTS:
        return row
    if not npc:
        from .npc_patrol_narration import date_scene

        date_scene(row)
    value = deepcopy(row)
    value["random_cats"] = dict(value.get("random_cats") or {})
    value["random_cats"].setdefault("y_c", {})
    value["random_cats"]["r_c:0"] = (
        {"rank": ["warrior", "deputy", "leader"]}
        if row["patrol_id"] == "shunned_date_J4"
        else {}
    )
    if row["patrol_id"] == "date_star":
        for relation in value["fail_outcomes"][0].get("relationships", ()):
            if relation.get("log", {}).get("cats_from"):
                relation["log"]["cats_from"] = (
                    "cat_from asked cat_to to watch the stars together, but cat_to wanted to stay and talk."
                )
    if not npc:
        apply_scene(value, PLAYER[row["patrol_id"]])
    return value


TENTATIVE = {
    "morning_stroll": (
        "r_c is on the way out of camp. After the way things have been between you, it might be easier to talk while you walk.",
        "“Could I come too?” you ask. r_c slows down. “All right. I don’t much feel like talking, though.”",
        "“I’d rather walk alone.” r_c slips out of camp before you can reply.",
    ),
    "edge_leafbrush": (
        "Neither of you has said a word since you left camp. A leaf clings to r_c’s shoulder.",
        "You point with your tail. “There’s a… can I?” r_c nods. You brush the leaf away. “Thanks,” r_c murmurs. It’s a start.",
        "“Don’t.” You draw your tail back. The leaf stays where it is.",
    ),
    "shunned_date_J1": (
        "The Clan is still shunning you. There’s a patch of sunlight beside r_c, but you can’t tell if you’d be welcome.",
        "“Can I sit here?” r_c glances at r_c:0, then moves over a whisker’s breadth. “If you like.” You sit, careful to leave a gap.",
        "“I’d rather you didn’t.” You turn away before r_c:0 can see your face.",
    ),
    "poly_date_J2": (
        "You walk along the water’s edge with r_c and o_c1. Nobody’s said a word in ages. A bright little stone catches your eye.",
        "You nudge the pebble towards r_c. “See that stripe? It goes all the way round.” Even o_c1 stops to look.",
        "“Look at this.” Neither r_c nor o_c1 turns around. You let the stone slip back into the water.",
    ),
    "shunned_poly_date_J2": (
        "r_c and o_c1 are dozing in the sun. You’ve slept alone since the shunning began. You’re almost afraid to ask.",
        "“Would you mind?” For a moment nobody moves. Then o_c1 draws in a tail. You settle on the edge of the warm patch.",
        "“There’s no room,” r_c says. o_c1 won’t meet your eyes. You turn back to your nest.",
    ),
}


def tentative_scene(key, scene):
    intro, success, failure = TENTATIVE[key]
    return dict(scene, intro_text=intro, success_outcomes=[success], fail_outcomes=[failure])


def uneasy_party(party):
    from itertools import combinations
    from .clan_stories import willing_pair

    return any(not willing_pair(a, b) for a, b in combinations(party, 2))


def player_events(native, rows, *, party=()):
    """Keep each choice tied to the date it was written for."""
    from integration.core_features.patrol_choices import contract
    from integration.core_features.patrol_choice_content import REVIEWED

    revised = []
    choices = {}
    uneasy = uneasy_party(party)
    for row in rows:
        key = row["patrol_id"]
        if uneasy and key not in TENTATIVE and (key in EVENTS or matches_date(row) or key.startswith("ww_date_")):
            continue
        value = revise(row)
        revised.append(value)
        if key not in EVENTS and not matches_date(row):
            continue
        original = contract(row)
        definition = REVIEWED.get((key, original), REVIEWED.get(key))
        if not definition or definition.get("contract") != original:
            continue
        if key in EVENTS:
            scene = PLAYER[key]
        else:
            scene = OUTINGS[key]
            value = revised[-1] = deepcopy(row)
        if key == "shunned_poly_date_J1":
            value["tags"] = ["shunned"]
        if uneasy:
            scene = tentative_scene(key, scene)
        apply_scene(value, scene)
        labels = scene["labels"]
        options = []
        for choice in definition["choices"]:
            route = choice["route"]
            description = scene.get("descriptions", {}).get(route)
            option = dict(choice, label=labels[route])
            if description:
                option["description"] = description
            options.append(option)
        choices[key, contract(value)] = options

    events = list(native(revised))
    for event in events:
        mark(event)
        if event.patrol_id in EVENTS or event.patrol_id in OUTINGS:
            signature = contract(event)
            options = choices.get((event.patrol_id, signature))
            if options:
                event._ww_date_choices = dict(contract=signature, choices=options)
    return events


def mark(event):
    if event.patrol_id in EVENTS:
        from integration.core_features.patrol_choices import contract

        event._ww_date_background_contract = contract(event)
    return event


def authored(event):
    if getattr(event, "patrol_id", None) not in EVENTS:
        return False
    from integration.core_features.patrol_choices import contract, _authored_event

    return getattr(event, "_ww_date_background_contract", None) == contract(
        _authored_event(event)
    )


def present(cat, party, group, game, owner, physical=None):
    if (
        cat in party
        or owner.all_cats.get(getattr(cat, "ID", None)) is not cat
        or cat.dead
        or cat.faded
        or not cat.in_camp
        or cat.not_working()
        or cat.moons < 12
        or current_group(cat, game.clan) != group
        or not member(cat, group)
        or cat.status.is_lost(group)
        or cat.status.is_exiled(group)
        or cat.status.is_shunned(group)
    ):
        return False
    if physical is not None:
        return bool(physical(cat))
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(cat)


def choose(patrol, event, game, owner):
    if not authored(event):
        return None
    from . import patrol_dispatch as dispatch

    party = tuple(patrol.patrol_cats)
    focal = dispatch.actor(patrol, game)
    if len(party) != 2 or focal not in party:
        return None
    group = current_group(focal, game.clan)
    if group is None or any(current_group(cat, game.clan) != group for cat in party):
        return None
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    from .clan_stories import willing_pair

    partner = next(cat for cat in party if cat is not focal)
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if present(cat, party, group, game, owner, physical)
        and (event.patrol_id != "date_star" or willing_pair(partner, cat))
        and (
            event.patrol_id != "shunned_date_J4"
            or rank(cat) in ("warrior", "deputy", "leader")
        )
    ]
    if not candidates:
        return None
    witness = random.choice(candidates)
    event._ww_date_background = dict(
        world=game.clan,
        player=game.clan.your_cat,
        tick=dispatch.clock(game.clan).tick,
        party=party,
        group=group,
        witness=witness,
    )
    return {"p_l": focal, "y_c": focal, "r_c": partner, "r_c:0": witness}


def execute(patrol, game, owner, native, path):
    event = patrol.patrol_event
    saved = getattr(patrol, "_ww_date_background_result", None)
    if saved is not None:
        if (
            saved["event"] is not event
            or saved["path"] != path
            or saved["state"] != "done"
        ):
            raise ValueError(
                "This date was interrupted or its choice changed. Reload the last save."
            )
        return saved["result"]
    from .patrol_dispatch import clock

    lease = getattr(event, "_ww_date_background", None)
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    if (
        not authored(event)
        or lease is None
        or lease["world"] is not game.clan
        or lease["player"] is not game.clan.your_cat
        or lease["tick"] != clock(game.clan).tick
        or tuple(patrol.patrol_cats) != lease["party"]
        or any(
            current_group(cat, game.clan) != lease["group"] for cat in lease["party"]
        )
        or tuple(event.chosen_lifegen_cats) != (lease["witness"],)
        or not present(
            lease["witness"], lease["party"], lease["group"], game, owner, physical
        )
    ):
        raise ValueError(
            "The Clanmate in this date scene is no longer available. Choose a new outing."
        )
    receipt = dict(event=event, path=path, state="executing")
    patrol._ww_date_background_result = receipt
    try:
        result = native(path)
        receipt.update(state="done", result=result)
        return result
    except BaseException:
        receipt["state"] = "failed"
        raise
