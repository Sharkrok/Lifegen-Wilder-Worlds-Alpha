from .npc_patrol_narration import Scene


SCENES = {
    "date_snow": Scene(
        intro="The first snowflakes of leaf-bare drift down around p_l and r_c. Watching r_c stare up at the sky, p_l considers inviting {PRONOUN/r_c/object} to play.",
        decline="p_l decides to keep moving rather than end the walk with freezing paws.",
        success=(
            "r_c agrees to play. Their tails brush as they walk through the snow, until r_c flicks a shower of ice into p_l's face. The startled look turns into a challenge, and soon both cats are laughing through a spirited snow fight.",
        ),
        failure=(
            "p_l invites r_c to play, but r_c laughs as though it was a joke. p_l laughs along, trying to hide the disappointment.",
        ),
        action="Play in the snow",
        avoid="Keep their paws dry",
        description="Invite the other cat to play in the fresh snow.",
        withdrawal="Continue the walk without starting a snow fight.",
        approach="task",
    ),
    "date_ask": Scene(
        intro="The patrol has gone well for p_l and r_c, with no one else along. p_l wants to ask whether r_c considers this a date.",
        decline="The question catches in p_l's throat. For now, the two cats keep walking without giving the outing a name.",
        success=(
            "r_c looks away from p_l's searching gaze, then nods slowly with a shy smile. p_l relaxes as the answer sinks in.",
        ),
        failure=(
            "r_c hastily denies that this is a date, sounding a little offended by the question. Conversation becomes strained for the rest of the walk.",
        ),
        action="Ask if this is a date",
        avoid="Leave the date unnamed",
        description="Ask directly whether the private patrol is a date.",
        withdrawal="Keep the question quiet and continue the patrol.",
    ),
    "date_star": Scene(
        intro="Word of a shooting-star display reaches p_l. With evening approaching, p_l considers asking r_c to watch the sky together.",
        decline="p_l worries that r_c might find the invitation strange and lets the evening pass without asking.",
        success=(
            "p_l finds r_c choosing fresh-kill and offers an invitation. r_c brightens, and the two cats spend the evening watching bright trails race across the sky.",
        ),
        failure=(
            "When p_l invites r_c to watch the stars, r_c says they would rather stay and talk with r_c:0. p_l leaves the invitation there and withdraws, disappointed.",
        ),
        action="Watch the shooting stars",
        avoid="Let the invitation wait",
        description="Invite the other cat to watch the evening shooting stars together.",
        withdrawal="Let the display pass without offering an invitation.",
    ),
    "date_storm": Scene(
        intro="A storm gathers along the coast, lighting the clouds with sudden flashes. Fascinated, p_l considers inviting r_c to watch from shelter.",
        decline="p_l thinks better of heading toward the storm and moves on.",
        success=(
            "r_c's eyes light up at the invitation. The two cats watch lightning arc across the sky from a dry overhang above the shore. When thunder startles r_c closer, p_l hides a pleased smile behind {PRONOUN/p_l/poss} whiskers.",
        ),
        failure=(
            "r_c rejects the invitation with a look of disgust. p_l hopes the objection was to the storm rather than the company.",
        ),
        action="Watch the coastal storm",
        avoid="Pass up storm-watching",
        description="Invite the other cat to watch the lightning from a sheltered spot.",
        withdrawal="Abandon the storm-watching plan and carry on.",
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
        action="Move closer at sunrise",
        avoid="Watch a little apart",
        description="Offer closer company during the sunrise while leaving room for the other cat to decline.",
        withdrawal="Keep some space between the cats and leave the gesture unmade.",
    ),
    "date_sea": Scene(
        intro="Wind whips over a restless sea as p_l and r_c reach the shore. p_l considers inviting r_c to splash in the waves.",
        decline="The waves look too wild. p_l decides that playing in the sea can wait for another day.",
        success=(
            "r_c accepts. The two cats leap through the shallows and splash one another, turning the gusty day into a gleeful water fight. By the time they leave, they feel closer.",
        ),
        failure=(
            "r_c follows p_l into the shallows but seems baffled by the game. A sharp wave soaks r_c from nose to tail. With an indignant hiss, r_c heads back up the beach while p_l abandons the ill-chosen invitation.",
        ),
        action="Play in the sea",
        avoid="Wait for calmer waves",
        description="Invite the other cat to play in the waves at the shore.",
        withdrawal="Stay out of the rough water and save the game for another day.",
        approach="task",
    ),
    "date_flower": Scene(
        intro="Walking beside the cliffs with r_c, p_l notices bright flowers pushing through a patch of snow. p_l pauses, tempted to pick some to share.",
        decline="p_l leaves the flowers in the snow, reluctant to soak {PRONOUN/p_l/poss} paws or risk an unwanted gift.",
        success=(
            "p_l carefully lifts a few flowers from the snow and lays them before r_c. Delighted, r_c chooses to wear the flowers in {PRONOUN/r_c/poss} fur. They continue the patrol with warm smiles despite the cold.",
        ),
        failure=(
            "p_l asks r_c to wait, then struggles to free the flowers from the snow. r_c points out that they do not have time to linger. p_l leaves the flowers behind, looking back at them as the patrol moves on.",
        ),
        action="Pick the snowy flowers",
        avoid="Leave the blooms alone",
        description="Pause to pick flowers from the snow and share them with the other cat.",
        withdrawal="Leave the flowers growing rather than stop for a gift.",
        approach="task",
    ),
    "date_evening_patrol": Scene(
        intro="A warm evening breeze stirs p_l's fur. p_l thinks about inviting r_c on a patrol with just the two of them.",
        decline="The possibility of rejection is too much for p_l, who lets the invitation go unspoken.",
        success=(
            "r_c happily agrees to the private patrol. As they wander through c_n's territory, p_l keeps stealing glances at r_c and noticing details that suddenly seem beautiful.",
        ),
        failure=(
            "r_c frowns and asks why no other cats would be joining the patrol. With burning ears, p_l mumbles an apology and retreats to {PRONOUN/p_l/poss} nest. An awkward tension lingers into the next morning.",
        ),
        action="Suggest an evening walk",
        avoid="Keep the invitation quiet",
        description="Invite the other cat on an evening patrol with no one else along.",
        withdrawal="Leave the invitation unspoken instead of risking rejection.",
    ),
    "moon_high_patrol": Scene(
        intro="The air has turned cold on p_l and r_c's moonhigh patrol. p_l considers asking whether r_c wants to share some warmth.",
        decline="p_l keeps a respectful distance, deciding not to assume that r_c wants to cuddle.",
        success=(
            "p_l asks whether r_c wants to share some warmth. r_c nods and presses close, purring that the air does not feel quite so bitter now.",
        ),
        failure=(
            "p_l asks whether r_c wants to share some warmth. r_c shakes {PRONOUN/r_c/poss} head and steps a little farther away. p_l leaves the space between them, and the rest of the walk is quiet.",
        ),
        action="Share warmth at moonhigh",
        avoid="Keep a respectful distance",
        description="Ask whether the other cat wants to share some warmth during the cold patrol.",
        withdrawal="Respect the other cat’s space and continue walking apart.",
    ),
    "pond_encounter": Scene(
        intro="p_l spots r_c beside a quiet pool, gazing longingly up at the sky. p_l hesitates on the path, wondering whether to go over.",
        decline="p_l leaves r_c undisturbed and continues the patrol.",
        success=(
            "p_l follows the path down to the water. The cats greet one another with quiet smiles, and before long their tails are entwined beside the pool.",
        ),
        failure=(
            "p_l sits beside r_c, but r_c shuffles away and politely declines the company. Embarrassed, p_l returns to the patrol path.",
        ),
        action="Sit beside the quiet pool",
        avoid="Leave the pool quiet",
        description="Approach the other cat and offer some company beside the quiet pool.",
        withdrawal="Leave the other cat undisturbed and continue the patrol.",
    ),
    "hawk_nest": Scene(
        intro="A thin call carries through the dawn fog and catches p_l's attention. A hawk's nest is stirring, and p_l wonders whether r_c would like to see the chicks.",
        decline="p_l leaves r_c asleep rather than wake {PRONOUN/r_c/object} so early.",
        success=(
            "r_c blinks in surprise at the invitation, then gets up to follow p_l. As the sunrise turns orange, they watch quietly from a distance, catching glimpses of the chicks inside the hawk's nest.",
        ),
        failure=(
            "r_c barely stirs, swatting p_l away before curling more tightly into {PRONOUN/r_c/poss} nest.",
        ),
        action="Watch the hawk chicks",
        avoid="Let the sleeper rest",
        description="Invite the other cat to watch the newly hatched hawk chicks from a distance.",
        withdrawal="Leave the other cat asleep and pass up the early visit.",
    ),
    "fishing_encounter": Scene(
        intro="While fishing with p_l, r_c stares into the dark water with a troubled expression. p_l considers asking what is wrong.",
        decline="p_l leaves the question unasked, giving r_c room to speak when ready.",
        success=(
            "r_c admits to feeling worthless lately, with the gloomy weather making everything seem worse. p_l listens and offers reassurance. A frustrated splash from r_c draws a playful splash in return, and the heavy moment gradually becomes a water fight.",
        ),
        failure=(
            "When p_l asks, r_c brushes the concern aside and insists that they should concentrate on fishing. They return to their task, with p_l uncertain whether the question was unwelcome.",
        ),
        action="Ask about the sadness",
        avoid="Give the fisher space",
        description="Gently ask what is troubling the other cat beside the fishing spot.",
        withdrawal="Respect the other cat’s silence and keep fishing.",
    ),
    "medicine_herb_collection": Scene(
        intro="Gathering herbs for the medicine den, p_l appreciates r_c's help. Dew catches in r_c's fur like scattered starlight, and p_l considers saying so.",
        decline="p_l keeps the compliment quiet and concentrates on the herbs.",
        success=(
            "r_c purrs at the compliment and replies that p_l looks lovely too. p_l carries {PRONOUN/p_l/poss} tail a little higher for the rest of the outing.",
        ),
        failure=(
            "r_c sighs and asks p_l to concentrate on finding herbs so they can return to camp. Stung, p_l insists it was only a joke, but the dismissal is difficult to shrug off.",
        ),
        action="Compliment the dewy fur",
        avoid="Stick to gathering herbs",
        description="Offer a compliment about the dew sparkling in the other cat’s fur.",
        withdrawal="Keep the outing focused on the medicine den’s herbs.",
    ),
    "sunrise_cliff": Scene(
        intro="p_l and r_c watch the dawn spread across the sky from the cliffs. Their tails brush, and p_l wonders whether to ask if r_c shares {PRONOUN/p_l/poss} feelings.",
        decline="Unable to find the courage for the question, p_l quietly watches the sky beside r_c.",
        success=(
            "p_l nervously asks about r_c's feelings. Looking shyly away, r_c purrs and suggests that they watch the sunrise. The affectionate glances that follow make p_l smile.",
        ),
        failure=(
            "r_c stares at p_l with an awkward expression, then explains that the sunrise was all {PRONOUN/r_c/subject} wanted to enjoy. r_c leaves in a huff, and p_l is left alone on the cliff.",
        ),
        action="Ask about shared feelings",
        avoid="Keep watching the dawn",
        description="Ask whether the other cat shares the feelings behind the private sunrise visit.",
        withdrawal="Enjoy the view together without asking about romance.",
    ),
    "mountain_twoleg_kit": Scene(
        intro="On a warm border walk, p_l and r_c spot a Twoleg kit playing in the dirt. r_c gives p_l a curious look and a mischievous purr.",
        decline="p_l shakes {PRONOUN/p_l/poss} head. Though a little disappointed, r_c leaves the Twoleg kit alone and keeps walking.",
        success=(
            "p_l agrees to the mischief. r_c creeps through the grass, then springs out and startles the Twoleg kit. On the way back to camp, p_l and r_c keep breaking into laughter over their shared joke.",
        ),
        failure=(
            "A second Twoleg kit spots r_c creeping through the grass and scoops {PRONOUN/r_c/object} up. p_l leaps in and frightens the Twolegs into letting go. Shaken, r_c pulls away from p_l's attempts at comfort and asks to finish the patrol.",
        ),
        action="Startle the Twoleg kit",
        avoid="Leave the Twolegs alone",
        description="Join the other cat’s plan to spring out of the grass and startle a Twoleg kit.",
        withdrawal="Refuse the prank and continue along the border.",
        approach="task",
    ),
    "plains_flower_field_date": Scene(
        intro="p_l and r_c reach an open field crowded with flowers. Catching r_c's gaze, p_l considers breaking into a run through the blooms.",
        decline="p_l slows to a stop and returns to r_c, stumbling through an embarrassed excuse instead of starting the game.",
        success=(
            "r_c races alongside p_l with a joyful yowl. Petals and grasshoppers fly up around their paws, and loose petals cling to p_l's fur. They finally stop at the edge of the field, laughing and looking at one another with bright eyes.",
        ),
        failure=(
            "r_c stays still as p_l starts to run, then calls sharply for a return to work. p_l slows and rejoins the patrol path, feeling foolish.",
        ),
        action="Race through the flowers",
        avoid="Stay on the field’s edge",
        description="Encourage the other cat to race through the flowering field.",
        withdrawal="Abandon the playful dash and return to the patrol path.",
        approach="task",
    ),
    "forest_fireflies": Scene(
        intro="Frogs call through the forest as p_l and r_c walk beneath the trees. Tiny lights glimmer in a patch of long grass, and p_l considers inviting r_c to run through it.",
        decline="p_l cannot quite bring {PRONOUN/p_l/self} to ask. The patrol continues, though p_l glances longingly back at the grass.",
        success=(
            "r_c agrees to run through the long grass with p_l, then gasps as fireflies rise all around them. The little lights swirl through the darkness, but p_l keeps looking at the delight in r_c's face.",
        ),
        failure=(
            "Confused by the suggestion, r_c refuses to run through the grass and asks p_l to get back to patrolling.",
        ),
        action="Run among the fireflies",
        avoid="Pass the glowing grass",
        description="Invite the other cat to run through the grass and stir the fireflies into flight.",
        withdrawal="Leave the fireflies undisturbed and continue the patrol.",
        approach="task",
    ),
    "beach_coquina": Scene(
        intro="Waves lap at p_l and r_c's paws as they walk the coast. r_c looks tense. Watching tiny coquina clams disappear into the sand between waves, p_l gets an idea for coaxing out a smile.",
        decline="Afraid of making r_c more anxious, p_l says nothing. They continue along the shore in silence.",
        success=(
            "p_l dashes into a small wave and emerges with a colorful coquina clam. As r_c wades over in alarm, p_l makes the little shell bob in time with a ridiculous voice. The surprise turns into helpless laughter, and r_c's face finally relaxes.",
        ),
        failure=(
            "p_l leaps into a stronger wave than expected and is thrown onto the shore. Far from amused, r_c anxiously scolds p_l about the sea's dangers, then stalks ahead. The attempt to lighten the mood has only added to the tension.",
        ),
        action="Put on a clam comedy",
        avoid="Keep the beach walk quiet",
        description="Try to cheer the other cat with a coquina clam and a silly voice.",
        withdrawal="Continue the shore walk without attempting the joke.",
        approach="task",
    ),
    "edge_leafbrush": Scene(
        intro="Walking along the territory edge with r_c, p_l notices a scrap of leaf caught on r_c's shoulder. p_l considers brushing it away with {PRONOUN/p_l/poss} tail.",
        decline="p_l simply points out the leaf instead. The walk goes smoothly, though p_l keeps wondering how the gentler gesture might have been received.",
        success=(
            "p_l gently sweeps the leaf from r_c's shoulder with {PRONOUN/p_l/poss} tail. The answering purr is warmer than such a small favor seemed to warrant.",
        ),
        failure=(
            "As p_l moves to brush off the leaf, r_c flinches away and demands an explanation. They take the rest of the walk in awkward silence.",
        ),
        action="Brush away the leaf",
        avoid="Mention the leaf instead",
        description="Gently brush the leaf from the other cat’s shoulder with a tail.",
        withdrawal="Point out the leaf without touching the other cat.",
        approach="help",
    ),
    "hunting_mapleleaves": Scene(
        intro="During a break in a hunting patrol, p_l notices some especially bright maple leaves. p_l wonders whether r_c would like one as a gift.",
        decline="p_l leaves the maple leaves where they lie and returns to hunting after the break.",
        success=(
            "p_l gathers the prettiest maple leaves and offers them to r_c. Looking delighted, r_c accepts and places a leaf beside {PRONOUN/r_c/poss} ear.",
        ),
        failure=(
            "r_c notices p_l searching among the leaves and asks what is happening. p_l loses the nerve to explain, claims to be wandering, and gives up the gift before the patrol resumes.",
        ),
        action="Offer a bright maple leaf",
        avoid="Resume hunting gift-free",
        description="Gather a bright maple leaf and offer it as a gift.",
        withdrawal="Leave the leaves behind and return to the hunt.",
        approach="task",
    ),
    "blue_supermoon": Scene(
        intro="With an unusually bright full moon expected tonight, p_l approaches r_c to suggest watching it together. The invitation falters before p_l speaks.",
        decline="p_l turns away without asking, leaving the moonlit evening to be spent separately.",
        success=(
            "p_l manages the invitation without stumbling over the words. r_c happily accepts, and that night they settle high in a tree to watch the great bright moon and the stars. Beside p_l, r_c purrs softly in the silver light.",
        ),
        failure=(
            "r_c politely explains that {PRONOUN/r_c/subject} {VERB/r_c/have/has} a night patrol to attend. The two cats will be watching the moon from different parts of the territory.",
        ),
        action="Share the bright moonrise",
        avoid="Leave moonrise unplanned",
        description="Invite the other cat to watch the unusually bright full moon together.",
        withdrawal="Let the evening pass without asking for company.",
    ),
    "df_training": Scene(
        intro="Away from the other Dark Forest spirits and trainees, r_c offers to teach p_l some forbidden battle moves. p_l hesitates before accepting such dangerous practice.",
        decline="p_l nervously declines r_c's offer, deciding that the forbidden moves are too risky.",
        success=(
            "p_l and r_c practice the forbidden moves together. When they finally stop to catch their breath in the muck, their cooperation has left p_l feeling stronger and closer to r_c.",
        ),
        failure=(
            "The practice grows too dangerous for p_l, who asks r_c to stop. They lie down in the muck to rest, and p_l wakes with the session's risks still troubling {PRONOUN/p_l/object}.",
        ),
        action="Practice forbidden moves",
        avoid="Refuse the risky practice",
        description="Accept the other cat’s offer of forbidden battle training in the Dark Forest.",
        withdrawal="Decline the dangerous lesson and leave the forbidden moves alone.",
        approach="task",
        requires_df=True,
    ),
    "protect_trainee": Scene(
        intro="A Dark Forest spirit corners r_c with taunts and threats. Nearby, p_l considers stepping between them, despite the danger of provoking the spirit.",
        decline="p_l decides against confronting the spirit and leaves r_c to face the taunts alone.",
        success=(
            "p_l confronts the spirit and fights until it retreats. r_c thanks p_l and stays close as they recover their breath, their tails gradually twining together.",
        ),
        failure=(
            "p_l fights off the hostile spirit, but r_c wanders away through the muck without offering thanks or checking how p_l is feeling. Exhausted, p_l watches {PRONOUN/r_c/object} go.",
        ),
        action="Stand up to the spirit",
        avoid="Stay out of the taunting",
        description="Confront the Dark Forest spirit that is mistreating the other cat.",
        withdrawal="Avoid the confrontation and leave the other cat to handle the spirit.",
        approach="confront",
        requires_df=True,
    ),
    "help_fror_clanmate": Scene(
        intro="A Dark Forest spirit hisses threats at p_l. r_c steps in and chases it away, leaving p_l wanting to say something in thanks.",
        decline="Flustered, p_l hastily walks away through the muck without finding the words.",
        success=(
            "p_l thanks r_c for intervening. They talk for a while, taking comfort in a familiar Clanmate's company even as the Dark Forest's other residents watch from the shadows.",
        ),
        failure=(
            "p_l stammers out thanks, but r_c quickly disappears through the muck. Left behind, p_l feels hot with embarrassment.",
        ),
        action="Thank the rescuer",
        avoid="Retreat without thanking",
        description="Thank the Clanmate who drove away the threatening Dark Forest spirit.",
        withdrawal="Walk away before finding the words to thank the rescuer.",
        requires_df=True,
    ),
    "new_leaf_crush": Scene(
        intro="The scent of budding plants drifts around p_l and r_c on patrol. p_l keeps noticing r_c's fur and graceful steps, finding it difficult to look away.",
        decline="p_l shakes off the distraction and returns {PRONOUN/p_l/poss} attention to the patrol.",
        success=(
            "r_c turns and catches p_l staring. With a light chuckle and a warm look, r_c leaves p_l's heart fluttering.",
        ),
        failure=(
            "Noticing the stare, r_c turns with prickling fur and gives p_l a confused, disgusted glare. p_l quickly looks away.",
        ),
        action="Meet the springtime gaze",
        avoid="Put the spring crush aside",
        description="Let the other cat catch the admiring look during the newleaf patrol.",
        withdrawal="Set the distraction aside and focus on the patrol.",
    ),
    "ask_crush_help": Scene(
        intro="Facing a tedious camp chore, p_l considers asking r_c for help. It would mean extra paws and a chance to spend time together.",
        decline="p_l decides not to bother r_c and starts the chore alone.",
        success=(
            "r_c happily agrees to help. Jokes make the dull chore pass quickly, and the cats keep playing around even after the work is finished. p_l feels a happy flutter at the easy companionship.",
        ),
        failure=(
            "With an apologetic look, r_c suggests that one cat could handle the chore more easily without anyone getting in the way. p_l mutters an agreement and hurries back to work, embarrassed.",
        ),
        action="Ask for help with chores",
        avoid="Tackle the chore alone",
        description="Ask the other cat to help with a dull camp chore and spend some time together.",
        withdrawal="Start the work alone without asking for company.",
    ),
    "morning_stroll": Scene(
        intro="p_l looks for a way to get closer to r_c. An early stroll outside camp might offer a quiet chance to talk.",
        decline="p_l never quite finds the right moment to ask. By the time the hesitation passes, the early morning is gone.",
        success=(
            "r_c agrees to the walk, leaving p_l struggling to contain {PRONOUN/p_l/poss} delight. In the soft sunrise, p_l quietly admires the golden light along r_c's fur.",
        ),
        failure=(
            "As soon as p_l asks, r_c looks away and shuffles awkwardly. The refusal is gentle, but watching r_c leave still stings.",
        ),
        action="Invite an early stroll",
        avoid="Let the morning pass",
        description="Invite the other cat for a quiet stroll out of camp in the early morning.",
        withdrawal="Leave the invitation unspoken until the early morning opportunity passes.",
    ),
    "express_feelings_patrol": Scene(
        intro="Assigned to the same patrol as r_c, p_l wonders whether this is the moment to confess {PRONOUN/p_l/poss} feelings.",
        decline="p_l decides to concentrate on the task instead of making a confession.",
        success=(
            "While they gather moss, p_l shyly admits to loving r_c. With a delighted giggle, r_c says the feelings were already rather obvious. The rest of their work passes in conversation and shared jokes, and they return to camp looking at one another differently.",
        ),
        failure=(
            "p_l stumbles through the confession. r_c turns with an uncomfortable expression, then picks up a mouthful of moss rather than replying. Afterward, r_c quickly returns to other duties without seeking p_l out.",
        ),
        action="Confess while on patrol",
        avoid="Keep to the patrol’s work",
        description="Tell the other cat about the romantic feelings while gathering moss.",
        withdrawal="Leave the confession unspoken and concentrate on the patrol’s task.",
    ),
    "butterfly_date_J1": Scene(
        intro="After a long walk, p_l and r_c lie in the grass naming shapes in the clouds. Sunset is approaching, but p_l is reluctant to leave r_c's side.",
        decline="p_l gets up and heads back to camp with r_c rather than risk returning late.",
        success=(
            "r_c agrees to linger. As the sun slips below the horizon, two lunar moths settle on the cats, turning their quiet evening into a moment p_l is glad they stayed to share.",
        ),
        failure=(
            "At the camp entrance, r_c:0 calls the pair over as the light fades. Reluctantly, p_l and r_c leave the sunset behind and return to the clearing.",
        ),
        action="Linger past sunset",
        avoid="Return before they’re late",
        description="Stay beside the other cat a little longer as the sun sets over the grass.",
        withdrawal="End the cloud-watching and return to camp on time.",
        approach="task",
    ),
    "shunned_date_J1": Scene(
        intro="Shunned by the Clan, p_l wants to spend some time with r_c but fears how an invitation will be received.",
        decline="Expecting rejection, p_l decides not to ask r_c for company.",
        success=(
            "To p_l’s surprise, r_c agrees to spend time together. Staying inside camp, they lie in the sun with their tails entwined. r_c:0 glances over, but the pair keep their attention on one another.",
        ),
        failure=(
            "Before p_l finishes the invitation, r_c refuses so loudly that r_c:0 turns to look. Humiliated, p_l quickly retreats to {PRONOUN/p_l/poss} nest.",
        ),
        action="Ask for company in camp",
        avoid="Leave the request unspoken",
        description="Ask the other cat to spend some quiet time together inside camp despite the shunning.",
        withdrawal="Avoid the expected rejection by leaving the request unspoken.",
    ),
    "shunned_date_J2": Scene(
        intro="For a rare happy moment during p_l's shunning, p_l and r_c laugh together in the camp clearing. Sunlight catches beautifully in r_c's fur, and p_l considers offering a compliment.",
        decline="p_l looks away, deciding that this is not the moment for a romantic compliment.",
        success=(
            "r_c laughs shyly at the compliment and tells p_l that the sunlight looks just as beautiful on {PRONOUN/p_l/object}.",
        ),
        failure=(
            "r_c stands and moves into the shade, telling p_l that romantic advances are unwelcome while things stand as they do.",
            "r_c rolls away, hiding a smile from p_l. But after noticing r_c:0 watching, r_c gets up and leaves without a word. p_l is left wondering whether being watched made the moment too difficult.",
        ),
        action="Offer a sunny compliment",
        avoid="Let the compliment rest",
        description="Tell the other cat how beautiful the sunlight looks on their fur.",
        withdrawal="Keep the moment friendly without making the romantic compliment.",
    ),
    "shunned_date_J3": Scene(
        intro="Despite p_l's shunning, r_c still offers comfort. Curled together at the edge of camp, p_l worries that their mate may be criticized for such kindness.",
        decline="p_l reluctantly moves a tail-length away to spare r_c unwanted attention. The space between them feels cold, and r_c looks saddened.",
        success=(
            "p_l cannot bring {PRONOUN/p_l/self} to pull away. Hours later, p_l wakes still cradled against r_c. No one has come to separate them.",
        ),
        failure=(
            "As p_l begins to doze against r_c, r_c:0 calls out, asking to speak with r_c. Understanding does little to soften p_l’s disappointment as their mate gets up to join r_c:0.",
        ),
        action="Stay curled with the mate",
        avoid="Move a tail-length apart",
        description="Accept the mate’s comfort and stay curled together at the camp’s edge.",
        withdrawal="Move apart to keep the mate from attracting criticism.",
        approach="task",
    ),
    "shunned_date_J4": Scene(
        intro="Unable to leave camp while shunned, p_l tells r_c how much {PRONOUN/p_l/subject} {VERB/p_l/want/wants} to see the sunset. r_c offers to help p_l climb a tree inside camp for a better view.",
        decline="Worried that climbing near the camp edge could look like an escape attempt, p_l declines and stays on the ground.",
        success=(
            "r_c leads p_l up a thick tree in the corner of camp. When r_c:0 asks what they are doing, r_c stays beside p_l and licks {PRONOUN/p_l/poss} cheek as the sunset fills the sky. When p_l praises the colors, r_c replies that p_l is prettier.",
        ),
        failure=(
            "As the pair approach the tree, r_c:0 asks p_l to remain where {PRONOUN/r_c:0/subject} can keep watch. Sighing, p_l follows r_c back to the clearing and tries to glimpse the sunset through the branches.",
        ),
        action="Climb for the sunset",
        avoid="Keep the sunset earthbound",
        description="Accept help climbing a tree inside camp to see the sunset.",
        withdrawal="Stay on the ground rather than risk the climb looking like an escape.",
        approach="task",
    ),
    "Life_alreadymates_date_H1": Scene(
        intro="Walking with their mate r_c, p_l notices a clearing full of warm grass and wildflowers. It looks like a lovely place to watch the sunset together.",
        decline="p_l decides against settling among the bees and itchy grass. The mates look for a more comfortable spot instead.",
        success=(
            "r_c accepts, then playfully chases p_l through the flowers. They tumble into the clearing as the sun sets, sending petals drifting around them. Their laughter lingers until it is time to head home to c_n.",
            "While r_c happily bounds through the wildflowers, p_l weaves several stems into a crown. r_c accepts the gift with an affectionate head-bunt and settles the flowers into {PRONOUN/r_c/poss} fur.",
        ),
        failure=(
            "r_c hesitates, then says there are more important things to do than lie in the clearing. Disappointed, p_l enters the flowers alone as r_c heads back to camp.",
            "r_c follows p_l into the clearing, then yelps and bolts with a swarm of bees behind {PRONOUN/r_c/object}. When r_c returns with several angry stings, p_l tries to hide an ill-timed snicker.",
            "r_c races out of the flowers with bees close behind. p_l follows, only for the swarm to turn on {PRONOUN/p_l/object}. From a safe distance, r_c laughs while p_l escapes with stinging wounds.",
        ),
        action="Rest among wildflowers",
        avoid="Find less itchy ground",
        description="Invite the mate to relax together in the flower-filled clearing.",
        withdrawal="Look for a resting place away from the bees and itchy flowers.",
        approach="task",
    ),
    "halloween_date_J1": Scene(
        intro="Across camp, r_c is busy setting up a haunted den for the kits. p_l considers slipping away to find a surprise gift while r_c is distracted.",
        decline="p_l abandons the gift idea rather than interrupt r_c's work on the den.",
        success=(
            "When r_c:0 runs up to r_c, p_l slips out of camp. p_l gathers berries, catmint and a little honeycomb onto a large leaf, then drags the treats back. r_c is delighted by the surprise, while nearby friends admire the thoughtful gift.",
            "p_l offers to collect cobwebs for the haunted den and takes the chance to gather a few berries too. Back in camp, r_c gratefully accepts the treat and the useful decorating supplies.",
            "While r_c:0 distracts r_c, p_l slips outside and finds a pretty trinket on a display beside a Twoleg nest. Back at camp, r_c accepts the surprise gift with enthusiastic thanks.",
        ),
        failure=(
            "As p_l starts to leave, r_c:0 runs over to say that r_c needs help with the haunted den. The surprise gift will have to wait.",
            "p_l slips out to collect raspberries, only to return and learn that r_c has left to gather cobwebs. With the surprise mistimed, p_l takes the raspberries to the medicine den instead.",
        ),
        action="Find a haunted-den gift",
        avoid="Let the decorator work",
        description="Find a surprise gift while the other cat is busy preparing the kits’ haunted den.",
        withdrawal="Abandon the surprise and leave the other cat to the decorating.",
    ),
    "halloween_date_J2": Scene(
        intro="p_l has arranged to meet r_c at the camp entrance. Just outside, p_l crouches in hiding, tempted to spring out with a frightful yowl.",
        decline="p_l gives up the scare, greets r_c with a polite nod, and suggests an ordinary walk instead.",
        success=(
            "p_l springs out with a yowl as r_c approaches. r_c leaps into the air with puffed fur, then lands laughing at the well-timed scare.",
            "p_l tackles r_c with a shout. r_c swats frantically before recognizing the culprit, then playfully shoves p_l away and promises revenge during their walk.",
        ),
        failure=(
            "p_l leaps out with a terrifying expression. r_c jumps with claws out and fur on end, then angrily scolds p_l for an unwelcome scare.",
            "p_l jumps from hiding too soon. Still several tail-lengths away, r_c watches calmly and politely calls it a good attempt.",
        ),
        action="Spring a playful scare",
        avoid="Choose a scare-free walk",
        description="Leap from hiding beside the camp entrance to startle the other cat.",
        withdrawal="Give up the jump scare and invite the other cat on a normal walk.",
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
