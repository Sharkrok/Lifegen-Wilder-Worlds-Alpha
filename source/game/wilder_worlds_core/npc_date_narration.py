from .npc_patrol_narration import Scene


SCENES = {
    "date_snow": Scene(
        intro="The first snow of leaf-bare is falling. r_c is busy trying to catch a flake on the tip of {PRONOUN/r_c/poss} nose. At p_l’s feet, a little drift is just begging for a swipe.",
        decline="p_l decides to keep moving rather than end the walk with freezing paws.",
        success=(
            "r_c agrees to play. Their tails brush as they walk through the snow, until r_c flicks a shower of ice into p_l's face. The startled look turns into a challenge, and soon both cats are laughing through a spirited snow fight.",
        ),
        failure=(
            "“Want to play in the snow?” p_l asks. “What are we, kits?” r_c laughs. p_l manages a laugh too and lets the snow fall off {PRONOUN/p_l/poss} paw.",
        ),
        action="Play in the snow",
        avoid="Keep walking",
        description="Start a snow fight while the drifts are fresh.",
        withdrawal="Leave the snow alone and keep walking.",
        approach="task",
    ),
    "date_ask": Scene(
        intro="p_l and r_c finished their patrol a while ago. Neither has suggested going home. Does r_c think this is a date too?",
        decline="p_l opens {PRONOUN/p_l/poss} mouth, then shuts it. They take the long way back.",
        success=(
            "“Is this a date?” p_l blurts out. r_c studies the ground. “I was hoping it was.” When p_l finally remembers to breathe, it comes out as a purr.",
        ),
        failure=(
            "“A date?” r_c stops short. “I thought we were on patrol!” p_l mutters something about a joke. After that, the only talk is of scent marks.",
        ),
        action="Ask if this is a date",
        avoid="Leave it unspoken",
        description="Find out whether this patrol counts as a date.",
        withdrawal="Enjoy the walk without asking.",
    ),
    "date_star": Scene(
        intro="Someone in the den says there’ll be shooting stars tonight. p_l knows a spot with a clear view of the sky and just enough room for two. Now to ask r_c.",
        decline="p_l worries that r_c might find the invitation strange and lets the evening pass without asking.",
        success=(
            "“Bring that with you,” p_l tells r_c at the fresh-kill pile. “I know where we can see the stars.” By the time the first bright streak cuts across the sky, they’re sitting whisker to whisker.",
        ),
        failure=(
            "“Come watch the stars with me?” p_l asks. “I’d rather stay and talk to r_c:0,” r_c says. “Oh. Right.” p_l heads off to watch alone.",
        ),
        action="Invite them along",
        avoid="Let the evening pass",
        description="Ask for company under the shooting stars.",
        withdrawal="Let the evening pass without asking.",
    ),
    "date_storm": Scene(
        intro="Lightning turns the sea silver for a heartbeat. p_l knows a dry spot above the shore. Maybe r_c would like to watch the storm from there.",
        decline="p_l thinks better of heading toward the storm and moves on.",
        success=(
            "r_c's eyes light up at the invitation. The two cats watch lightning arc across the sky from a dry overhang above the shore. When thunder startles r_c closer, p_l hides a pleased smile behind {PRONOUN/p_l/poss} whiskers.",
        ),
        failure=(
            "“Go out in that?” r_c wrinkles {PRONOUN/r_c/poss} nose. p_l hopes it’s the storm that earned that look.",
        ),
        action="Watch the storm",
        avoid="Stay away from the coast",
        description="Find a dry spot to watch the lightning together.",
        withdrawal="Give the storm a wide berth.",
    ),
    "date_sunrise": Scene(
        intro="At dawn, p_l and r_c pause on a small hill to watch the sun rise. Sitting beside r_c, p_l wonders whether to draw a little closer.",
        decline="p_l stays where {PRONOUN/p_l/subject} {VERB/p_l/are/is}, afraid that moving closer would be unwelcome. The two cats watch the sunrise with a little space between them.",
        success=(
            "p_l gently rests {PRONOUN/p_l/poss} head against r_c's shoulder. A purr answers the gesture, and r_c settles {PRONOUN/r_c/poss} chin on top of p_l's head as the sun climbs.",
        ),
        failure=(
            "p_l starts to inch closer, but r_c shifts away before their pelts touch. p_l settles back and watches the sunrise in silence, giving r_c room.",
        ),
        action="Move a little closer",
        avoid="Stay where they are",
        description="Lean in a little and see if it feels right.",
        withdrawal="Enjoy the sunrise with a little space between them.",
    ),
    "date_sea": Scene(
        intro="Wind whips the tips off the waves. One rolls up the beach and tickles p_l’s paws. A well-aimed splash would reach r_c from here.",
        decline="The waves look too wild. p_l decides that playing in the sea can wait for another day.",
        success=(
            "“Want to get your paws wet?” p_l asks. A faceful of seawater is r_c’s answer. By the time they stagger up the beach, soaked and laughing, neither can remember who won.",
        ),
        failure=(
            "“What am I supposed to…” A wave drenches r_c from nose to tail. Hissing, r_c stalks up the beach. p_l lets the next wave go by.",
        ),
        action="Play in the waves",
        avoid="Wait for calmer seas",
        description="Invite a splash fight in the shallows.",
        withdrawal="Save the game for a calmer day.",
        approach="task",
    ),
    "date_flower": Scene(
        intro="Walking beside the cliffs with r_c, p_l notices bright flowers pushing through a patch of snow. p_l pauses, tempted to pick some to share.",
        decline="p_l leaves the flowers in the snow, reluctant to soak {PRONOUN/p_l/poss} paws or risk an unwanted gift.",
        success=(
            "“For me?” r_c noses through the little bunch of flowers p_l has dug out of the snow. By the time the patrol moves on, every last bloom is tucked into r_c’s fur.",
        ),
        failure=(
            "“Wait a moment.” p_l paws at the frozen stems. “We haven’t got a moment,” r_c calls back. p_l hurries after the patrol, leaving the flowers in the snow.",
        ),
        action="Pick a few flowers",
        avoid="Leave them in the snow",
        description="Stop to pick a few flowers as a gift.",
        withdrawal="Leave the flowers where they’re growing.",
        approach="task",
    ),
    "date_evening_patrol": Scene(
        intro="A warm breeze stirs p_l’s whiskers. There’s still time for a walk through the territory before dark. Maybe r_c would come along, just the two of them.",
        decline="p_l rehearses the invitation all the way across camp, then walks straight past r_c.",
        success=(
            "“Just us? I’d like that.” Halfway across c_n’s territory, p_l is still stealing glances at r_c. Every time r_c catches {PRONOUN/p_l/object} looking, they both smile.",
        ),
        failure=(
            "“Why just us?” r_c frowns. “What about the rest of the patrol?” Ears burning, p_l mumbles an apology and retreats to the den. Come morning, neither knows quite what to say.",
        ),
        action="Ask for a walk together",
        avoid="Don’t ask",
        description="Suggest an evening patrol for just the two of them.",
        withdrawal="Let the evening pass without asking to go out.",
    ),
    "moon_high_patrol": Scene(
        intro="It’s moonhigh and the wind cuts right through p_l’s fur. Walking close enough to touch r_c would make the patrol a good deal warmer.",
        decline="p_l tucks {PRONOUN/p_l/poss} chin against the wind and keeps a little space between them.",
        success=(
            "“Cold?” p_l asks. r_c presses close until their shoulders touch. “Not anymore.”",
        ),
        failure=(
            "“Want to walk a little closer?” p_l asks. “I’m warm enough, thanks.” r_c takes a step away. p_l gives r_c room, and they finish the patrol in silence.",
        ),
        action="Huddle for warmth",
        avoid="Leave a little room",
        description="Ask to walk side by side against the wind.",
        withdrawal="Keep a little space between them on patrol.",
    ),
    "pond_encounter": Scene(
        intro="p_l spots r_c beside a quiet pool, gazing longingly up at the sky. p_l hesitates on the path, wondering whether to go over.",
        decline="p_l leaves r_c undisturbed and continues the patrol.",
        success=(
            "p_l follows the path down to the water. The cats greet one another with quiet smiles, and before long their tails are entwined beside the pool.",
        ),
        failure=(
            "“I’d rather be alone for a bit,” r_c says, edging away. “Of course.” p_l backs up the bank, suddenly very interested in the path.",
        ),
        action="Sit by the pool",
        avoid="Give them some space",
        description="Go down to the water and offer some company.",
        withdrawal="Continue the patrol without interrupting.",
    ),
    "hawk_nest": Scene(
        intro="A thin call carries through the dawn fog and catches p_l's attention. A hawk's nest is stirring, and p_l wonders whether r_c would like to see the chicks.",
        decline="p_l leaves r_c asleep rather than wake {PRONOUN/r_c/object} so early.",
        success=(
            "“The hawk’s chicks are up,” p_l whispers. “So am I, now,” r_c yawns, but follows anyway. From a safe distance they watch tiny heads bob over the rim of the nest.",
        ),
        failure=(
            "r_c barely stirs, swatting p_l away before curling more tightly into {PRONOUN/r_c/poss} nest.",
        ),
        action="Go see the chicks",
        avoid="Let them sleep",
        description="Wake them up to see the hawk chicks from a safe distance.",
        withdrawal="Leave them asleep in the den.",
    ),
    "fishing_encounter": Scene(
        intro="A fish swims right under r_c’s nose. Then another. When p_l looks over, r_c is staring straight through the water.",
        decline="p_l leaves the question unasked, giving r_c room to speak when ready.",
        success=(
            "“Lately I feel like I’m no good at anything,” r_c admits. “And this rain…” p_l listens. “I’m glad you came with me today.” r_c slaps a paw down in frustration, soaking them both. A little splash back earns p_l a startled laugh, then a much bigger splash.",
        ),
        failure=(
            "“Something wrong?” p_l asks. “We came to fish, didn’t we?” r_c turns back to the pool. p_l watches the ripples, wishing the question back.",
        ),
        action="Ask what’s wrong",
        avoid="Give them time",
        description="Ask what’s on their mind.",
        withdrawal="Keep fishing and give them time to talk.",
    ),
    "medicine_herb_collection": Scene(
        intro="Gathering herbs for the medicine den, p_l appreciates r_c's help. Dew catches in r_c's fur like scattered starlight, and p_l considers saying so.",
        decline="p_l keeps the compliment quiet and concentrates on the herbs.",
        success=(
            "“You’ve got stars in your fur,” p_l says. “So do you.” r_c purrs. “They look lovely on you.” p_l carries {PRONOUN/p_l/poss} tail a little higher all the way home.",
        ),
        failure=(
            "“Could we just find the herbs and go home?” r_c sighs. “I was only teasing,” p_l says quickly. It takes a long time to find the next patch.",
        ),
        action="Offer a compliment",
        avoid="Focus on the herbs",
        description="Mention the way the dew sparkles in their fur.",
        withdrawal="Get back to gathering herbs for the den.",
    ),
    "sunrise_cliff": Scene(
        intro="p_l and r_c watch the dawn spread across the sky from the cliffs. Their tails brush, and p_l wonders whether to ask if r_c shares {PRONOUN/p_l/poss} feelings.",
        decline="Unable to find the courage for the question, p_l quietly watches the sky beside r_c.",
        success=(
            "“Do you ever think about us being… more?” p_l asks. “Look, the sun’s coming up,” r_c murmurs, purring. But r_c keeps looking at p_l instead of the sky.",
        ),
        failure=(
            "“I just wanted to watch the sunrise,” r_c says stiffly. By the time the sun clears the horizon, p_l is alone on the cliff.",
        ),
        action="Ask how they feel",
        avoid="Watch the sunrise",
        description="Find out if the feeling is mutual.",
        withdrawal="Enjoy the view without asking.",
    ),
    "mountain_twoleg_kit": Scene(
        intro="On a warm border walk, p_l and r_c spot a Twoleg kit playing in the dirt. r_c gives p_l a curious look and a mischievous purr.",
        decline="p_l shakes {PRONOUN/p_l/poss} head. Though a little disappointed, r_c leaves the Twoleg kit alone and keeps walking.",
        success=(
            "At p_l’s nod, r_c slips through the grass and springs out. The Twoleg kit jumps nearly as high as r_c. All the way home, one look at each other sets them both off again.",
        ),
        failure=(
            "A second Twoleg kit scoops r_c right out of the grass. p_l springs at the Twolegs with a yowl, and they let go. “Please,” r_c says, pulling away from p_l’s touch. “Let’s just finish the patrol.”",
        ),
        action="Startle the Twoleg kit",
        avoid="Leave the Twolegs alone",
        description="Agree to a prank on the Twoleg kit.",
        withdrawal="Shake off the idea and keep walking.",
        approach="task",
    ),
    "plains_flower_field_date": Scene(
        intro="p_l and r_c reach an open field crowded with flowers. Catching r_c's gaze, p_l considers breaking into a run through the blooms.",
        decline="“I thought I saw a… never mind.” p_l slows to a walk and falls back into step beside r_c.",
        success=(
            "r_c races alongside p_l with a joyful yowl. Petals and grasshoppers fly up around their paws, and loose petals cling to p_l's fur. They finally stop at the edge of the field, laughing and looking at one another with bright eyes.",
        ),
        failure=(
            "“We’re supposed to be working!” r_c calls. p_l slows to a walk. The field suddenly feels very wide on the way back.",
        ),
        action="Race through the flowers",
        avoid="Stay on the path",
        description="Invite them to race across the field.",
        withdrawal="Go back to the path without starting a race.",
        approach="task",
    ),
    "forest_fireflies": Scene(
        intro="Frogs call through the forest as p_l and r_c walk beneath the trees. Tiny lights glimmer in a patch of long grass, and p_l considers inviting r_c to run through it.",
        decline="p_l cannot quite bring {PRONOUN/p_l/self} to ask. The patrol continues, though p_l glances longingly back at the grass.",
        success=(
            "At p_l’s signal they race into the grass. “Look!” r_c gasps as hundreds of fireflies rise around them. p_l looks. It’s the delight on r_c’s face that holds {PRONOUN/p_l/poss} gaze.",
        ),
        failure=(
            "“Run through there? Why?” r_c looks from p_l to the grass. “Come on, we’ve still got half the border to check.”",
        ),
        action="Run through the grass",
        avoid="Keep patrolling",
        description="Get the fireflies to take wing around them.",
        withdrawal="Leave the fireflies in peace.",
        approach="task",
    ),
    "beach_coquina": Scene(
        intro="Waves lap at p_l and r_c's paws as they walk the coast. r_c looks tense. Watching tiny coquina clams disappear into the sand between waves, p_l gets an idea for coaxing out a smile.",
        decline="Afraid of making r_c more anxious, p_l says nothing. They continue along the shore in silence.",
        success=(
            "p_l bounds out of the surf with a striped clam. As r_c hurries over, p_l makes the shell bob. “Terrible day for a swim,” it squeaks. “I’ve got sand in my ears.” r_c laughs so hard that the next wave catches them both.",
        ),
        failure=(
            "A wave dumps p_l on the sand at r_c’s paws. “Do you have any idea how fast that water could take you out to sea?” r_c snaps, then stalks up the beach. So much for cheering r_c up.",
        ),
        action="Give the clam a voice",
        avoid="Skip the joke",
        description="Try to coax a laugh out of them with a talking clam.",
        withdrawal="Keep walking along the shore in silence.",
        approach="task",
    ),
    "edge_leafbrush": Scene(
        intro="Walking along the territory edge with r_c, p_l notices a scrap of leaf caught on r_c's shoulder. p_l considers brushing it away with {PRONOUN/p_l/poss} tail.",
        decline="“There’s a leaf on your shoulder,” p_l says. r_c shakes it off. For the next few steps p_l wonders what might have happened with a gentle brush of the tail instead.",
        success=(
            "p_l gently sweeps the leaf from r_c's shoulder with {PRONOUN/p_l/poss} tail. The answering purr is warmer than such a small favor seemed to warrant.",
        ),
        failure=(
            "“What are you doing?” r_c flinches away from p_l’s tail. “Just… there was a leaf.” Neither says much for the rest of the walk.",
        ),
        action="Brush away the leaf",
        avoid="Mention the leaf instead",
        description="Sweep the leaf off their shoulder with a flick of the tail.",
        withdrawal="Tell them where the leaf is.",
        approach="help",
    ),
    "hunting_mapleleaves": Scene(
        intro="During a break in a hunting patrol, p_l notices some especially bright maple leaves. p_l wonders whether r_c would like one as a gift.",
        decline="p_l leaves the maple leaves where they lie and returns to hunting after the break.",
        success=(
            "“Which one do you like?” p_l spreads the brightest leaves at r_c’s paws. “That one. Will you tuck it behind my ear?” r_c dips {PRONOUN/r_c/poss} head, purring.",
        ),
        failure=(
            "“Lost something?” r_c asks. “No, just looking.” p_l lets the prettiest leaf flutter back to the ground and heads off to hunt.",
        ),
        action="Give them a leaf",
        avoid="Go back to hunting",
        description="Pick out the brightest leaves for a gift.",
        withdrawal="Go back to hunting without a gift.",
        approach="task",
    ),
    "blue_supermoon": Scene(
        intro="Tonight the full moon should look close enough to touch. p_l has the perfect branch in mind, but the invitation sticks in {PRONOUN/p_l/poss} throat as r_c comes closer.",
        decline="p_l turns away without asking, leaving the moonlit evening to be spent separately.",
        success=(
            "“Want to watch the moon with me?” p_l gets it out in one breath. “I’d love to.” That night, high in the branches, r_c’s low purr fills the quiet between them.",
        ),
        failure=(
            "“I’d like to, p_l, but I’m on patrol tonight.” r_c glances up. “I’ll look for it out there.”",
        ),
        action="Watch the moon together",
        avoid="Don’t ask",
        description="Ask them to come watch the full moon from the branches.",
        withdrawal="Spend the evening apart.",
    ),
    "df_training": Scene(
        intro="r_c waits until the last Dark Forest trainee slips out of sight. “Want to learn a move they’d never let us try in camp?” p_l hesitates.",
        decline="“I’d rather keep my pelt in one piece.” p_l takes a nervous step back from r_c.",
        success=(
            "“I did it!” p_l cries. “I noticed,” r_c laughs from underneath. They trade places until both are breathless, then sprawl side by side in the mud.",
        ),
        failure=(
            "“Stop!” p_l gasps. r_c lets go, and they lie in the mud catching their breath. Even after waking, p_l can’t shake the thought of how close those claws came.",
        ),
        action="Try the forbidden moves",
        avoid="Say no",
        description="Practice a move the Clan would never allow.",
        withdrawal="Turn down the risky lesson.",
        approach="task",
        requires_df=True,
    ),
    "protect_trainee": Scene(
        intro="“Where’s all that courage now?” A Dark Forest spirit has r_c cornered. p_l is only a few strides away, close enough to draw the spirit’s anger instead.",
        decline="p_l decides against confronting the spirit and leaves r_c to face the taunts alone.",
        success=(
            "p_l drives the spirit off after a fierce scuffle. “I thought I was on my own,” r_c pants. “Thank you.” While they catch their breath, their tails slowly twine together.",
        ),
        failure=(
            "p_l fights until the spirit flees. “Are you hurt?” There’s no reply. r_c is already picking a path through the muck, leaving p_l winded and alone.",
        ),
        action="Step in",
        avoid="Stay out of it",
        description="Face the spirit that’s cornered them.",
        withdrawal="Leave them to face the spirit alone.",
        approach="confront",
        requires_df=True,
    ),
    "help_fror_clanmate": Scene(
        intro="“I’ll find you the next time you close your eyes,” a spirit hisses at p_l. “Then you’ll find me too.” r_c chases the spirit off before p_l can say a word.",
        decline="Flustered, p_l hastily walks away through the muck without finding the words.",
        success=(
            "“I’m glad it was you,” p_l says. “Thanks for stepping in.” Other eyes gleam in the shadows, but the longer r_c and p_l talk, the easier they are to ignore.",
        ),
        failure=(
            "“I… thanks,” p_l stammers. r_c is already halfway across the muddy clearing. Heat creeps up p_l’s ears.",
        ),
        action="Say thank you",
        avoid="Walk away",
        description="Thank the Clanmate who drove the spirit away.",
        withdrawal="Slip away without saying anything.",
        requires_df=True,
    ),
    "new_leaf_crush": Scene(
        intro="The scent of budding plants drifts around p_l and r_c on patrol. p_l keeps noticing r_c's fur and graceful steps, finding it difficult to look away.",
        decline="p_l shakes off the distraction and returns {PRONOUN/p_l/poss} attention to the patrol.",
        success=(
            "“Something in my fur?” r_c asks, eyes warm with amusement. p_l’s heart skips a beat. “No. Sorry. I was just looking.”",
        ),
        failure=(
            "“What?” r_c’s fur bristles. One look at that disgusted face and p_l turns away.",
        ),
        action="Meet their gaze",
        avoid="Look away",
        description="Let them catch the admiring look.",
        withdrawal="Turn back to the trail.",
    ),
    "ask_crush_help": Scene(
        intro="Facing a tedious camp chore, p_l considers asking r_c for help. It would mean extra paws and a chance to spend time together.",
        decline="p_l decides not to bother r_c and starts the chore alone.",
        success=(
            "“I’ll help,” r_c says. “But only if you tell me how you got stuck with this.” p_l makes the story a little taller with every telling. Long after the work is done, they’re still trying to make each other laugh.",
        ),
        failure=(
            "“I’d only get under your paws,” r_c says apologetically. “Right. Of course.” p_l dives back into the chore, ears burning.",
        ),
        action="Ask for help",
        avoid="Work alone",
        description="Ask them to help make a dull chore go faster.",
        withdrawal="Get started without asking for help.",
    ),
    "morning_stroll": Scene(
        intro="p_l looks for a way to get closer to r_c. An early stroll outside camp might offer a quiet chance to talk.",
        decline="p_l is still trying to think of a way to ask when the sun reaches its highest point.",
        success=(
            "“Now? Let’s go!” r_c is already at the camp entrance. p_l hurries to catch up, grinning at the way the sunrise turns the tips of r_c’s fur to gold.",
        ),
        failure=(
            "“I’d rather walk alone this morning.” r_c scuffs a paw in the dust. p_l nods. The words were gentle, but they still sting.",
        ),
        action="Suggest a morning walk",
        avoid="Let the morning pass",
        description="Ask them out for a walk before camp gets busy.",
        withdrawal="Let the chance slip by.",
    ),
    "express_feelings_patrol": Scene(
        intro="Assigned to the same patrol as r_c, p_l wonders whether this is the moment to confess {PRONOUN/p_l/poss} feelings.",
        decline="p_l decides to concentrate on the task instead of making a confession.",
        success=(
            "“I think I’m in love with you,” p_l whispers over a pile of moss. “I know,” r_c says, laughing softly. “You’ve given me the same clump three times.” All the way home, they keep catching each other’s eye.",
        ),
        failure=(
            "“I think I… I love you.” p_l waits. r_c picks up a mouthful of moss. Back in camp, r_c hurries off to the next chore before p_l can ask for an answer.",
        ),
        action="Admit how they feel",
        avoid="Focus on the patrol",
        description="Admit to being in love while gathering moss.",
        withdrawal="Gather moss and keep quiet.",
    ),
    "butterfly_date_J1": Scene(
        intro="After a long walk, p_l and r_c lie in the grass naming shapes in the clouds. Sunset is approaching, but p_l is reluctant to leave r_c's side.",
        decline="p_l gets up and heads back to camp with r_c rather than risk returning late.",
        success=(
            "“One more cloud,” r_c agrees. By the time two pale green moths settle on their fur, the last cloud has turned pink. p_l hardly dares breathe.",
        ),
        failure=(
            "“There you are!” r_c:0 calls from the camp entrance. With one last look at the sunset, p_l and r_c get to their paws and head back to the clearing.",
        ),
        action="Stay a little longer",
        avoid="Head back to camp",
        description="Stay in the grass together as the sun goes down.",
        withdrawal="Get back to camp on time.",
        approach="task",
    ),
    "shunned_date_J1": Scene(
        intro="Since the shunning began, p_l has got used to cats finding somewhere else to sit. There’s a sunny patch beside r_c. Would it hurt to ask?",
        decline="p_l passes r_c without stopping. Somehow that feels easier than hearing a no.",
        success=(
            "“I saved you the warm spot.” To p_l’s surprise, r_c makes room. r_c:0 glances over as their tails twine together, but neither moves away.",
        ),
        failure=(
            "“Can I sit…” p_l starts. “No!” r_c says it so loudly that r_c:0 turns to stare. p_l hurries back to the nest, ears hot.",
        ),
        action="Ask to sit together",
        avoid="Say nothing",
        description="Ask to share the sunny spot despite the shunning.",
        withdrawal="Pass by without risking a refusal.",
    ),
    "shunned_date_J2": Scene(
        intro="For a little while, laughing in the sun with r_c, p_l forgets about being shunned. The light catches in r_c’s fur. Would it spoil the moment to say how lovely it looks?",
        decline="p_l looks away and lets the moment pass.",
        success=(
            "“You look beautiful in this light,” p_l murmurs. “So do you.” r_c ducks {PRONOUN/r_c/poss} head with a shy laugh.",
        ),
        failure=(
            "“Please don’t flirt with me, p_l. Not now.” r_c gets up and moves into the shade.",
            "r_c rolls over to hide a smile from p_l. Then r_c:0 looks their way. The smile vanishes, and r_c leaves without a word. p_l wonders what would have happened if they’d been alone.",
        ),
        action="Pay them a compliment",
        avoid="Keep quiet",
        description="Tell them how lovely their fur looks in the sun.",
        withdrawal="Enjoy a laugh together and leave it at that.",
    ),
    "shunned_date_J3": Scene(
        intro="At the edge of camp, r_c rests {PRONOUN/r_c/poss} chin on p_l’s head. It feels good to be held, but p_l is still shunned. What if the others give r_c trouble for this?",
        decline="p_l reluctantly shifts a tail-length away to spare r_c the stares. r_c’s ears droop. The breeze feels colder now.",
        success=(
            "Just a little longer, p_l thinks. Hours later, p_l wakes with {PRONOUN/p_l/poss} nose still buried in r_c’s fur. No one came to separate them.",
        ),
        failure=(
            "“r_c? Can I have a word?” r_c:0 calls just as p_l starts to drift off. p_l understands why r_c gets up. It doesn’t make the empty space any warmer.",
        ),
        action="Stay close",
        avoid="Move a little apart",
        description="Settle in for a nap together at the edge of camp.",
        withdrawal="Move apart to spare a mate the stares.",
        approach="task",
    ),
    "shunned_date_J4": Scene(
        intro="“I miss seeing the sunset,” p_l tells r_c. The shunning means leaving camp is out of the question. “Who says we have to leave?” r_c flicks a tail toward a sturdy tree. “I’ll help you up.”",
        decline="“They’ll think I’m trying to sneak out.” p_l stays on the ground.",
        success=(
            "“What are you two doing up there?” r_c:0 calls. “Watching the sunset!” r_c gives p_l a lick on the cheek. “Pretty, isn’t it?” p_l murmurs as the sky turns pink. “You’re prettier.”",
        ),
        failure=(
            "“Stay where I can see you, p_l,” r_c:0 calls. Back in the clearing, p_l and r_c settle for a sliver of orange between the branches.",
        ),
        action="Climb the tree",
        avoid="Stay on the ground",
        description="Get a better view from a tree inside camp.",
        withdrawal="Stay down so no one mistakes the climb for an escape.",
        approach="task",
    ),
    "Life_alreadymates_date_H1": Scene(
        intro="p_l and r_c pass the clearing where they used to watch the stars. Wildflowers crowd the grass now. There’s still time to catch the sunset in their old spot.",
        decline="p_l decides against settling among the bees and itchy grass. The mates look for a more comfortable spot instead.",
        success=(
            "r_c accepts, then playfully chases p_l through the flowers. They tumble into the clearing as the sun sets, sending petals drifting around them. Their laughter lingers until it is time to head home to c_n.",
            "While r_c happily bounds through the wildflowers, p_l weaves several stems into a crown. r_c accepts the gift with an affectionate head-bunt and settles the flowers into {PRONOUN/r_c/poss} fur.",
        ),
        failure=(
            "“We’ve got better things to do than lie around,” r_c says, heading back to camp. p_l pushes into the flowers alone.",
            "r_c follows p_l into the clearing, then yelps and bolts with a swarm of bees behind {PRONOUN/r_c/object}. When r_c returns with several angry stings, p_l tries to hide an ill-timed snicker.",
            "r_c races out of the flowers with bees close behind. p_l follows, only for the swarm to turn on {PRONOUN/p_l/object}. From a safe distance, r_c laughs while p_l escapes with stinging wounds.",
        ),
        action="Rest in the flowers",
        avoid="Find another spot",
        description="Ask to watch the sunset together in their old spot.",
        withdrawal="Find a place to rest away from the bees.",
        approach="task",
    ),
    "halloween_date_J1": Scene(
        intro="Across camp, r_c is busy setting up a haunted den for the kits. p_l considers slipping away to find a surprise gift while r_c is distracted.",
        decline="p_l abandons the gift idea rather than interrupt r_c's work on the den.",
        success=(
            "While r_c:0 chats with r_c, p_l slips out to gather berries, catmint and a scrap of honeycomb. “All that for me?” r_c purrs as p_l drags the laden leaf across camp. A few friends crane their necks for a better look.",
            "“I thought you were getting cobwebs!” r_c laughs. “I did.” p_l sets down the decorations, then nudges a few berries forward. “These are for you.” r_c purrs a sticky thank-you.",
            "While r_c:0 keeps r_c busy, p_l finds a bright little trinket on display outside a Twoleg nest. “Where did you find this?” r_c turns it over in delight. “Oh, thank you!”",
        ),
        failure=(
            "“Wait, p_l!” r_c:0 races over. “r_c needs another pair of paws in the haunted den.” So much for sneaking away to find a gift.",
            "p_l returns with a mouthful of raspberries just in time to learn that r_c has gone looking for cobwebs. With a sigh, p_l carries the berries to the medicine den instead.",
        ),
        action="Find a surprise gift",
        avoid="Let them work",
        description="Look for a gift while they decorate the haunted den.",
        withdrawal="Let them finish decorating in peace.",
    ),
    "halloween_date_J2": Scene(
        intro="p_l has arranged to meet r_c at the camp entrance. Just outside, p_l crouches in hiding, tempted to spring out with a frightful yowl.",
        decline="“Ready for a walk?” p_l steps out to greet r_c, saving the scare for another day.",
        success=(
            "p_l leaps out with a yowl. r_c lands a tail-length away, fur twice its usual size. “You should see your face!” p_l laughs. “You should see my tail!”",
            "r_c flails at p_l in alarm, then gives a playful shove. “Oh, it’s you! Better watch your step on this walk. I owe you one.”",
        ),
        failure=(
            "r_c springs back, claws out. “What were you thinking, p_l? I nearly caught your eye!” The claws slide away. The glare stays.",
            "p_l leaps out with a tremendous yowl. Several tail-lengths down the path, r_c blinks. “Good try. Maybe wait till I get there next time.”",
        ),
        action="Jump out and yell",
        avoid="Suggest a walk",
        description="Jump out beside the camp entrance with a yowl.",
        withdrawal="Step out quietly and suggest a walk.",
        approach="task",
    ),
}


DIGESTS = {
    "Life_alreadymates_date_H1": "389042b233968f82c05ccf4492f3f14dbff4e921c15b77dc0d9551d65dd91e6f",
    "ask_crush_help": "9301dc938a6e0861a9cad8d22586f8c68cc5f5305b785699af73e99d1a2e6608",
    "beach_coquina": "e0b0f3e7fa3f39c88b865f3e47fc33ff85a1bc1d88d4531148f9bae2c6686e07",
    "blue_supermoon": "fc0dec7c93e1d0251a9cb94106e1a26f27180e5167a0497c111a92e9729f4625",
    "butterfly_date_J1": "5048433a2954bcd6b582a3980d3a65b6cf0d93d2b905348f1f18ab69243bd99e",
    "date_ask": "d366fa3ddd46cd0c919795632f08a46e42a9e6806579f9c8f56fb2f71f618af3",
    "date_evening_patrol": "bcda04faaa2e4e1fa397a10d32a935edeb54e8c887fcbe7670690e64c3bff6e7",
    "date_flower": "d76b8784a49986c09f73d484c1a29693662bf6c05d468b8038159aefe41bff9b",
    "date_sea": "70f8c09f6947fb63e52dce2e1c2b9fc549372b5ced66badad9d9ef8edfc86be6",
    "date_snow": "0d274a6e8be79af2d4582562bdb94866c4a9636936632888db20a99339afd91b",
    "date_star": "5efcb02b8c82b4db126fcf225a204f552ffe9fec0b00e1142cfe647354e4bb88",
    "date_storm": "432724a21f6e23ad70f685248077d44b0117e4b830c077116fe57210c770eee3",
    "date_sunrise": "5c6b47c6177516ef9067ce645e4c3b86ea806103a1dce005ec6c35fbdbfbc1bc",
    "df_training": "381fdcc339543076171bb0479d6b9946f48589128fb6d9a77cb37e928eb02247",
    "edge_leafbrush": "096fb995786ae8090af2bb6f58de0e02a9155c10df8848f86e3bcd69dbfe8bf3",
    "express_feelings_patrol": "352b025b8669471e1442fd62e88c368d8ac801d6b731e23395eb2ff51011906d",
    "fishing_encounter": "d1b755304692158e98c9a9f4e2598c0f7d706dd800110685b206bc5fe327d746",
    "forest_fireflies": "cbf9a37d39da25b844404a7a56479b5735dc849f8df989a64857ea3697574ff8",
    "halloween_date_J1": "ce967a28a2a5f4b5d40c0c74e4b4c58ef92ea278c66aef8b62924d11ee770f3c",
    "halloween_date_J2": "795fc8c976df12e2b703d2fd286a73a49137fa065fbff122ca45d26e8566de01",
    "hawk_nest": "223a0d920d90c69f1b5a154fec47441b1ebee70493dd847aab0b13abb6d26762",
    "help_fror_clanmate": "1639f1cac32fca5ec35e7b985298490246b5dc033eec3778f902a016b4afa00f",
    "hunting_mapleleaves": "d72e61958f4abe6705b392eeecbfcb8f035198e0ff0300532a94a4b4b8814e04",
    "medicine_herb_collection": "2de192e0688ee25bb5fa6865870f15985734ffe2ad0a4559272037b22fee6991",
    "moon_high_patrol": "3e1191ae45f85e73537512338cebc9453d7bb644a4078a06f6059bf379b8e609",
    "morning_stroll": "eca38e7778bc81fdce145c90ef9fe9ee6158878555d9c6a940e2ba590cae8787",
    "mountain_twoleg_kit": "261ab4502cf2ef19a1ab832ca8803c773a78f47aa5c2e21da536b76b39356bee",
    "new_leaf_crush": "a07bed3620c661944e34e57605e208a04da61b736bb7242768b66af791b14712",
    "plains_flower_field_date": "d673278eb8a009720ac906d6dae958dbf77d106276f53b6916032f826fffb4e5",
    "pond_encounter": "26cb06a38f6f44c071b7278e71576239416e1618c5cb746f89254a227c575d6a",
    "protect_trainee": "eba5a17f5349d36d5b93b3c17d1155e19d06a3b770951627b664f880ab59122e",
    "shunned_date_J1": "7815d3ff22cc7ec65ffe0d5eed77cee2e176b9960d7241d06cf0b56db34463c7",
    "shunned_date_J2": "ad121ecd9548900ad6fc2b1375ce3bc80e16f41e062bed8dfb3516aebf7092f3",
    "shunned_date_J3": "2bbd19f3174e421e92f1b3cc3a06c0773f3b1df58c2923c8be7ae2ac27d90729",
    "shunned_date_J4": "e85ab7868cc69b4807e3687437b7f2ad9fe770e65ebe1efbd7efb4d51ca8d847",
    "sunrise_cliff": "bfef8a155ff186d0b3f0b0022711872cb8a662189ba00d40f16bb7735d39774a",
}
