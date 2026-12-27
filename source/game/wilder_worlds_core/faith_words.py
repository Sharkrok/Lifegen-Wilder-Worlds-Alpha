"""What you hear or remember, from either side of a shared moment."""

SCENES = {
    "twocat_sc_J1": (
        "You point out a bright star to {cat}. For a while the two of you watch it drift through the branches.",
        "{cat} tips a whisker skyward. “See that one? Wait till the wind moves the leaves.”",
    ),
    "solo_df_young_J1": (
        "You wake with the stink of wet leaves in your nose. For a moment the brambles above your nest look just like the ones in your dream.",
    ),
    "sc_medcat_J1": (
        "A fat drop of rain lands on your nose. Then another. By the time you reach the herbs you were praying over, the leaves are shining.",
    ),
    "solo_sc_faith_lvl1_J1": (
        "You lick the last scrap of prey off your whiskers. “Thank you, StarClan.” It feels a little odd saying it aloud. Good, though.",
    ),
    "twocat_df_J1": (
        "“And what would you have the stars do?” {cat} snaps. Your voices are starting to carry.",
        "{cat} lashes their tail. “Easy to say the stars are watching. Where were they when we needed them?”",
    ),
    "twocat_df_J2": (
        "Long after you part from {cat}, you dream of a trail that ends in black water. You wake before you can see what's stirring underneath.",
        "{cat} sits listening as you talk about the dark woods. When the shadows lengthen, the two of you part.",
    ),
    "sc_skill_df_J1": (
        "Through the shimmer of your dream you hear {cat} calling. “Keep away from those trees!” You stretch your neck for a better look.",
    ),
    "rare_sc_J1": (
        "A branch cracks overhead. Something tugs you backward, and it crashes down where you stood. When you turn to thank whoever caught your scruff, you're alone.",
    ),
    "neutral_faith_J1": (
        "{cat} murmurs thanks over a meal. You wait, one paw on your own share, wondering whether you ought to say something too.",
        "{cat} waits until you've finished thanking StarClan. “Do you do that every time?”",
    ),
    "df_increase_J1": (
        "Last night, when the voice among the black trees called your name, you turned toward it. Tonight you hope it calls again.",
    ),
    "sc_decrease_J1": (
        "You pick out the star above the den that you always look for. Was it that faint yesterday?",
    ),
    "df_decrease_J1": (
        "You used to wonder what lay past those dark trees. Now, every time you close your eyes, you hear something coming closer.",
    ),
    "kit_to_adult_df_J1": (
        "{cat} presses close. “I saw the Dark Forest last night!” A pause. “Aren't you going to ask what it looked like?”",
        "At the words “Dark Forest,” {cat} puts down the moss and gives you both ears at last.",
    ),
    "kit_to_adult_df_J2": (
        "“Are there nests in the Dark Forest? Who changes the moss? What if a kit gets lost?” {cat} barely pauses for breath.",
        "Your third question about the Dark Forest makes {cat} stop washing. “Hang on. Which one did you want me to answer first?”",
    ),
    "kit_to_adult_sc_J1": (
        "{cat} nudges your paw. “You can have my star tonight. I picked a really bright one.”",
        "When you point out your favorite star, {cat} crouches until your ears touch. “I can see it now.”",
    ),
    "df_dislike_mocking_H1-SQ": (
        "{cat} stares at the ground. You can still hear the sting in your own words about waiting so long for a name.",
        "“Still waiting for a name?” {cat} glances at the sky. “Perhaps the stars forgot you.”",
    ),
    "df_dislike_mocking_H2": (
        "{cat} flinches when you bring up the last lesson. For once your apprentice has no answer.",
        "“Ask StarClan to teach you, then,” {cat} mutters, turning away before you can answer.",
    ),
    "df_dislike_mocking_H3": (
        "{cat} goes quiet when you mention who you think helped you earn your name.",
        "{cat} lifts their chin. “I know who helped me earn my name. You won't find them up there.”",
    ),
    "sc_dislike_mocking_H1": (
        "{cat} flicks an ear as you try out your new name again. “I think even StarClan heard you that time.”",
        "{cat} tries out their new name, drawing out the last sound. “Think StarClan likes it?”",
    ),
    "sc_cluster_H1": (
        "You sit with {cat} until the stars come out. “Think they'll hear us both?”",
        "{cat} settles beside you. “If you'd like, I'll ask StarClan to watch over your assessment too.”",
    ),
    "inconvenience_H1": (
        "A pebble rolls under your paw. You land chin first in the dust, spitting curses fit to wake the Dark Forest.",
    ),
    "inconvenience_H2": (
        "You stumble over a pebble. “StarClan, a little warning?” Your whiskers twitch. As if your paws were all they had to worry about.",
    ),
    "season_spec_H1": (
        "You rub a brittle stalk between your pads. Dust. How much longer does StarClan expect you to make the herbs last?",
    ),
    "season_spec_H2": (
        "Under a crust of snow, your claws catch on a green stem. You nose the snow aside, whispering thanks into the leaves.",
    ),
    "season_spec_H3": (
        "The others can pray for a thaw. You're down to scraps of herbs, and you'd welcome help from a much darker place.",
    ),
    "questioningSC_H1": (
        "“Who tells StarClan when a kit's been good?” asks {cat}. You open your mouth and find you haven't the faintest idea.",
        "You ask who tells the stars when you've been good. {cat} blinks. “You know, nobody's ever asked me that.”",
    ),
    "leader_kittenapp_H1": (
        "{cat} wants to hear the part about your nine lives again. “Did they tickle?”",
        "{cat} lowers their head. “Nine lives, yes. And I still only have the one tail. I checked.”",
    ),
    "app/mentor_influence_H1": (
        "{cat} draws a claw through the dirt. “A good trick's a good trick, wherever you learned it.” You wonder how much your mentor knows about the dark woods.",
        "{cat} watches your paws. “Could a cat learn a move like that in a dream?”",
    ),
    "app/mentor_influence_H2": (
        "{cat} brushes the dirt off your shoulder. “I still ask the stars for help. Even before a lesson.”",
        "{cat} hangs back after your lesson. “When you ask StarClan for help, how do you know they're listening?”",
    ),
    "mentor/app_influence_H1": (
        "{cat} leans closer. “Do you think a cat from the Dark Forest could teach me anything?”",
        "{cat} scuffs a line through the soil. “Do you suppose a bad cat forgets how to hunt just because they're dead?”",
    ),
    "mentor/app_influence_H2": (
        "{cat} tries the feint you learned in the dark woods. This time, you barely dodge in time.",
        "{cat} shows you a strange feint, low and silent. “Try it again. Don't let me see which way you're going.”",
    ),
    "parent/child_H1": (
        "{cat} is asleep long before you reach the end of the story. You finish it anyway, softly, for the stars.",
        "{cat} traces a path between the stars with one ear. “And that little one kept falling behind, so the others waited.” You lose track of the story somewhere after that.",
    ),
    "leafbare_hunting_ant1": (
        "You stagger home with a catch so plump it brushes the snow. Somewhere up there, a hunter must have heard you bellyaching.",
    ),
    "leafbare_hunting_twocats_ant1": (
        "The prey is heavy and your paws are freezing. {cat} catches your eye over the catch. “Someone up there likes us.”",
        "You and {cat} trudge home through the snow. “Thank StarClan,” {cat} mumbles through a mouthful of fur.",
    ),
    "mediatorapp_ant1": (
        "You try to remember where the argument turned sour. You'd been so sure the words would come if you asked StarClan.",
    ),
    "kitten_sc_ant1": (
        "The stars have come down into the grass! You pounce. A little green light blinks between your toes, then flies away.",
    ),
    "kitten_sc_twocat_ant1": (
        "{cat} crouches. “Climb on, then.” It worked! You only asked the stars for a badger ride last night.",
        "{cat} scrambles up your back, squeaking, “I knew StarClan heard me!”",
    ),
    "kitten_df_ant1": (
        "A long black tail slips under the nursery wall. You prod the moss there. Nothing. Tonight you'll sleep in the middle of the nest.",
    ),
    "medapp_sc_ant1": (
        "It's been so long since you dreamed of stars that when you wake, you lie quite still, afraid to blink the last of them away.",
    ),
    "medapp_sc_twocat_ant1": (
        "“I used to wake up cross with myself for sleeping so soundly,” {cat} tells you. “Sometimes a quiet night is just a quiet night.”",
        "{cat} waits until the den is quiet. “Did you ever worry it was your fault when the dreams stopped?”",
    ),
    "elder_sc_ant1": (
        "Halfway through an old story, you remember the voice of the cat who first told it to you. For a few heartbeats you can almost hear it again.",
    ),
    "ur_twocat_ant1": (
        "{cat} looks up at the stars. “Funny. Everyone knows what the Dark Forest is like, but ask who told them and nobody remembers.”",
        "You ask {cat} who first told the Clans about the Dark Forest. {cat} wrinkles their nose. “I don’t know. If no cat ever comes back, how did we find out about it?”",
    ),
    "leader_df_ant1": (
        "On a clear night like this you can see half of StarClan. You'd settle for one ancestor willing to tell you what to do.",
    ),
    "adult_general_df_ant1": (
        "You stay awake until the stars fade. Dawn finds you cold, stiff, and no closer to an answer.",
    ),
    "adult_general_sc_ant1": (
        "You turn your nest a little so you can see the sky as you fall asleep. Maybe tonight someone will come.",
    ),
    "leader_sc_twocat_ant1": (
        "{cat} catches you at the den entrance. “A clear sky in my dream. All the way to the horizon.” You let out a breath.",
        "As you finish describing your dream, {cat} bows their head. You just catch a murmured thanks to StarClan.",
    ),
    "app_df_twocat_ant1": (
        "{cat} scratches a rough map in the dust. “They say there’s a clearing in the Dark Forest where you can train all night. Even in your sleep.”",
        "You sketch the clearing where cats are said to train in the Dark Forest. {cat} studies the marks in the dirt. “If you train in your dreams all night, how do you stay awake the next day?”",
    ),
    "adult_general_ur_ant1": (
        "You catch yourself listening for the names in an elder's story. Which stars did those cats become?",
    ),
    "adult_general_ur_ant2": (
        "If every cat in the Dark Forest is a liar, why do some of their stories make so much sense?",
    ),
    "df_medcat_rad1": (
        "You turn a leaf over. The underside crawls with tiny jaws. So much for asking StarClan to watch over this patch.",
    ),
    "sc_shunned_rad1": (
        "The voices in your dreams promised you'd never be lonely again. Where are they now, when no one will sit beside you?",
    ),
    "df_shunned_gen_rad1": (
        "Even the stars seem to look away when you cross the clearing.",
    ),
    "sc_lovedone_rad1": (
        "For an instant the stars run together into the familiar curve of {cat}'s back. You lean closer before you remember.",
    ),
    "df_lovedone_rad1": (
        "In your dream {cat} turns away among the dark trees. You wake reaching for the warmth of the nest beside you.",
    ),
    "ur_lovedone_rad1": (
        "You dream of following {cat} across a clearing without a single star. When you wake, you search the sky for a familiar face.",
    ),
    "ur_lovedone_rad2": (
        "In your dream {cat} walks alone under an empty sky. You wake angry that the stars could leave anyone so far from home.",
    ),
    "df_upstandingparent_shunnedkit_rad1": (
        "You leave a gap beside you. {cat} walks straight past it. You'd meant to ask StarClan where you went wrong, but the words stick.",
        "You pass {cat} on the way across camp. There's a space beside your parent. Neither of you speaks.",
    ),
    "sc_innovator_rad1": (
        "You try weaving the stems the way they twisted together in your dream. This time, when you let go, they hold.",
    ),
    "ur_war_gen_rad1": (
        "You try to picture the battle ending. For once, the first thing you see is your Clanmates coming home, the weak ones leaning on the strong.",
    ),
    "ur_war_gen_rad2": (
        "You try to pray for peace. All you can think of is how fiercely you'll fight if the enemy comes back.",
    ),
    "neutral_faithquarrel_rad1": (
        "{cat} frowns. “Why would a cat want to listen to anyone in the Dark Forest?”",
        "You ask {cat} why anyone would take advice from the Dark Forest. “Why do you listen to StarClan?” {cat} asks. For a moment you can’t think of an answer.",
    ),
    "sc_medcat_kit_rad1": (
        "“I can't bring a cat back,” {cat} says gently. “But if you're missing someone, you can tell me about them.”",
        "{cat} tugs at your fur. “If you had every herb in the forest, could you make a dead cat wake up?”",
    ),
    "sc_sleeper_rad1": (
        "You wake up halfway through muttering “Oh, for StarClan's sake.” Funny whose name comes to you when you're half asleep.",
    ),
    "df_sleeper_rad1": (
        "A paw jabs your ribs in the middle of a perfectly good dream. You tuck your nose under your tail and try to find those stars again.",
    ),
    "df_queen_sleeper_rad1": (
        "For once the nursery is quiet. Whatever else those dark dreams bring, at least tonight you've had a little peace.",
    ),
    "sc_gen_star_rad1": (
        "Some cats spend a lifetime waiting to hear a single word from StarClan. Why do the voices come so easily to you?",
    ),
    "df_gen_dark_rad1": (
        "In your sleep you can pick out a single whisper among the dripping trees. Do the cats calling you know how clear they sound?",
    ),
    "df_sam1": (
        "A cat caked in black mud crouches at the edge of camp. You blink. Just a stump, with two wet leaves for eyes.",
    ),
    "sc_sam1": (
        "You point out the star that just winked at you. {cat} squints. “Which one? Wait! I saw it too!”",
        "“Look!” {cat} nearly bowls you over. “That star winked at me. Watch, it'll do it again!”",
    ),
    "ur_sam1": (
        "A pale shape slips past you. When you look up, a star winks through a gap in the leaves.",
    ),
    "ur_sam2": (
        "A pale shape slips past you. You follow it with your eyes until the shadows swallow it up.",
    ),
    "df_sam2": (
        "{cat} inches closer as you tell the story. “How did the cat find the way out of the Dark Forest?”",
        "You huddle close as {cat} tells you how a kit wandered into the Dark Forest in a dream. “When she woke up with a thistle in her nest, she was so glad to be home she purred!”",
    ),
    "df_sam3-J1": (
        "You tell {cat} that every cat dreams. {cat} lifts a sleepy head. “Even the ones in the Dark Forest? What do they dream about?”",
        "You ask if the trees in the Dark Forest really have claws. {cat} folds a tail around you. “Only in the version the elders tell kits who won’t go to sleep.”",
    ),
    "sc_sam2": (
        "A silver flash in the shallows catches your eye. You crouch, waiting. If StarClan wants you to try fishing, you'd be glad of a second hint.",
    ),
    "sc_sam3": (
        "You jab a paw through a thin skin of ice. When something wriggles against your pads, you nearly fall in. You were only pretending to fish!",
    ),
    "df_sam4": (
        "You wake gasping. In the dark behind your eyelids you can still see a path between the trees, slick with black mud.",
    ),
    "df_sam5": (
        "A voice calls from the dark trees. You'd know {cat}'s voice anywhere. You wake with your ear pressed to the ground.",
    ),
    "sc_sam5": (
        "{cat} looks up. “I like to think they can see us here.” For once you find yourself looking up too.",
        "{cat} follows your gaze. “Show me which star you were looking at.”",
    ),
    "df_sam6": (
        "“What if some of them miss us?” {cat} asks. “Even the ones in the dark woods?” The question follows you home.",
        "You wonder aloud whether cats in the Dark Forest remember their kin. {cat} shuffles closer. “Do you think they miss us?”",
    ),
    "df_sam7": (
        "{cat} pounces on your tail before you can finish playing the cat from the dark woods. “Caught you!”",
        "{cat} creeps across the nursery, playing a cat from the Dark Forest. You almost forget to pounce.",
    ),
    "sc_sam6": (
        "{cat} insists on playing the brightest star. You let the kit climb up on your shoulders for the part.",
        "“Up you go!” {cat} helps you onto a high perch. For the rest of the game you're the brightest star in the sky.",
    ),
    "gen_neg_sam1": (
        "You've just smoothed the last tuft of fur into place when a bird overhead splatters your back. Very funny, StarClan.",
    ),
    "gen_pos_sam1": (
        "In your dream {cat} knocks you flat. As you struggle up, you remember a move your waking mentor taught you. That one works.",
    ),
    "gen_neg_sam2": (
        "You flatten the tuft with a wet paw. Up it springs again. What did you ever do to StarClan to deserve this?",
    ),
    "sc_sam7": (
        "“Bet StarClan spends all night chasing its own tails,” {cat} says. When you don't laugh, the joke dies away.",
        "You suggest that shooting stars are StarClan warriors chasing their tails. {cat} blinks. “I hope they do have time for a little fun up there.”",
    ),
    "df_sam8": (
        "{cat} does a dreadful imitation of a cat from the Dark Forest. The voice is silly. The echo it leaves in your ears isn't.",
        "You put on your best Dark Forest growl and order {cat} to sharpen their claws. “You’d better hope the real ones didn’t hear you.”",
    ),
    "singlecat_sc_increase_E1": (
        "You wake with the warmth of a starry pelt still pressed along your side. For a little while, you let yourself lie there.",
    ),
    "singlecat_slight_sc_decrease_E1": (
        "You start to thank StarClan, then stop. When did the words get so hard to say?",
    ),
    "singlecat_low_sc_decrease_E1": (
        "The elders say the stars can see every whisker on your muzzle. You can barely see the cat across camp in this rain.",
    ),
    "singlecat_neutral_faith_E1": (
        "By the time you've found a quiet spot to think about the stars, you're asleep.",
    ),
    "singlecat_neutral_dec_E1": (
        "Another long wait for a sign. How much could you have done by now if you'd just got on with it?",
    ),
    "multicat_neutral_dec_E1": (
        "{cat} pauses to pray again. You knead the ground. Surely there's something the Clan could be doing while you wait.",
        "{cat} shifts from paw to paw. “Can we get started while we wait for a sign?”",
    ),
    "multicat_sc_increase_E1": (
        "You watch {cat} head off across camp. Please, StarClan. Keep that one safe.",
        "You glance back. {cat} is still watching you, lips moving in a whisper too soft to catch.",
    ),
    "multicat_sc_decrease_E1": (
        "“How can they see us from all the way up there?” {cat} asks. You peer up through the branches, suddenly unsure.",
        "You ask how StarClan can see you from so far away. {cat} peers up through the branches. “I suppose we must look like ants.”",
    ),
    "multicat_sc_decrease_E2": (
        "You compare dreams with {cat}. The sky that shone so brightly in the other telling was pitch black in yours.",
        "“Stars?” {cat} looks puzzled as you finish describing your dream. “I couldn't see a single one.”",
    ),
    "multicat_sc_decrease_E3": (
        "You ask for one little sign that {cat} made it safely to the stars. The sky stays stubbornly still.",
    ),
    "singlecat_df_increase_E1": (
        "You wake with a scrap of advice from the dark woods still ringing in your ears. In daylight it sounds sensible. That's the strange part.",
    ),
    "singlecat_df_dec_E1": (
        "In the dream, the same voice that once coaxed you closer snaps at you to hurry. You wake glad to hear the ordinary bustle of camp.",
    ),
    "multicat_df_increase_E2": (
        "{cat} draws the same crooked shape in the earth for the third time. “It was clearer in the dream.” Would a cat from the dark woods speak in riddles too?",
        "You trace the crooked mark a StarClan cat showed you in a dream. {cat} peers at it. “Would it hurt them to say what they mean for once?”",
    ),
    "multicat_df_decrease_E3": (
        "“Ever notice how the cats in the Dark Forest go quiet as soon as you start asking questions?” {cat} says. You have.",
        "You tell {cat} what the cats in the Dark Forest whispered in your dream. After a long silence, {cat} murmurs, “I think I’d like to sleep without dreaming tonight.”",
    ),
    "gen_war_J1": (
        "You pick out one bright star. “Please. Let this be the last night we have to stand guard like this.”",
    ),
}
