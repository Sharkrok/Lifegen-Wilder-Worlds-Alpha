from .npc_patrol_narration import Scene
from dataclasses import replace

SCENES = {
    "df_training": Scene(
        intro="The other trainees are out of earshot when r_c nudges p_l into a clearing in the Dark Forest. “Remember that move we’re never supposed to use? Want to try it? Slowly, I mean.”",
        decline="“I like my ears where they are,” p_l says. r_c laughs, and the two slip back out of the clearing.",
        success=(
            "“A little more to the left.” r_c nudges p_l’s paw into place. By the time they switch sides, neither can keep a straight face. They end up in a heap in the mud, laughing too hard to get up.",
        ),
        failure=(
            "“Enough!” p_l pulls free and rubs a sore shoulder. “I thought we said slowly.” r_c sits down a few tail-lengths away. Neither suggests another try.",
        ),
        action="Practice the battle move",
        avoid="Decline the risky lesson",
        description="Practice the forbidden move together in the dream clearing.",
        withdrawal="End the lesson without trying the move.",
        approach="task",
        requires_df=True,
    ),
    "protect_trainee": Scene(
        intro="“Go on. Try to get past me.” In a clearing in the Dark Forest, r_c:0 has backed r_c against a tree. From the bracken, p_l can see the spirit’s claws digging into the bark.",
        decline="p_l backs away as r_c:0 leans closer. By the time p_l dares another look, r_c is slipping out of the clearing alone.",
        success=(
            "“Try me first.” p_l squeezes between r_c and r_c:0. The spirit holds that stare a long while before slinking off. “Thanks,” r_c whispers. Sitting under the tree, the two curl their tails together.",
        ),
        failure=(
            "p_l gets between r_c and r_c:0. By the time the spirit backs down, r_c is already at the tree line. “Wait, it’s all right now!” p_l calls. The branches close behind r_c without an answer.",
        ),
        action="Stand between them",
        avoid="Back away from the threat",
        description="Step in and make the spirit back off.",
        withdrawal="Stay out of it and leave the two alone.",
        approach="confront",
        requires_df=True,
    ),
    "help_fror_clanmate": Scene(
        intro="“No one will hear you out here,” r_c:0 hisses at p_l. “I heard.” r_c steps out of the bracken and drives the spirit back into the trees of the Dark Forest. p_l tries to speak, but the words won’t come.",
        decline="p_l brushes past r_c without a word. At the fork in the trail, they go their separate ways.",
        success=(
            "“Thanks. I thought r_c:0 had me.” p_l settles beside r_c under a dead tree. “I was shaking too. Look.” r_c holds out a trembling paw, and p_l lays a paw over it. They stay there talking until the shaking stops.",
        ),
        failure=(
            "“About r_c:0… I, um. Thanks,” p_l manages at last. “Sure.” r_c glances down the trail. By the time p_l thinks of something else to say, r_c is gone.",
        ),
        action="Say thank you",
        avoid="Say nothing",
        description="Thank the cat who drove the spirit away.",
        withdrawal="Walk away without a word.",
        requires_df=True,
    ),
}

PLAYER_SCENES = {
    "df_training": replace(
        SCENES["df_training"],
        intro="Once you’re out of earshot of the other Dark Forest trainees, r_c nudges you into a clearing. “Remember that move we’re never supposed to use? Want to try it? Slowly, I mean.”",
        decline="“I like my ears where they are.” You flick one at r_c and head back out of the clearing together.",
        success=(
            "“A little more to the left.” r_c nudges your paw into place. When it’s your turn to teach, you do a perfect imitation of r_c. You both end up in the mud, laughing too hard to get up.",
        ),
        failure=(
            "“Enough!” You wrench your shoulder free. “We said slowly.” r_c sits down a few tail-lengths away, and you spend the rest of the break licking mud out of your fur in silence.",
        ),
    ),
    "protect_trainee": replace(
        SCENES["protect_trainee"],
        intro="“Go on. Try to get past me.” Across a clearing in the Dark Forest, r_c:0 has backed r_c against a tree. You’re close enough to hear the spirit’s claws scrape the bark.",
        decline="You back away as r_c:0 leans closer. When you look again, r_c is slipping out of the clearing alone.",
        success=(
            "“Try me first.” You squeeze between r_c and r_c:0. For a long moment the spirit stares you down, then stalks away. “Thanks,” r_c whispers, settling beside you. A tail curls around yours.",
        ),
        failure=(
            "You get between r_c and r_c:0. By the time the spirit backs down, r_c is already at the tree line. “Wait, it’s all right now!” you call. The branches close behind r_c without an answer.",
        ),
    ),
    "help_fror_clanmate": replace(
        SCENES["help_fror_clanmate"],
        intro="“No one will hear you out here,” r_c:0 hisses in your ear. “I heard.” r_c steps out of the bracken and drives the spirit back into the trees of the Dark Forest. You’re still trying to find your voice.",
        decline="You pass r_c without a word. At the fork in the trail, you go your separate ways.",
        success=(
            "“Thanks. I thought r_c:0 had me.” You settle beside r_c under a dead tree. “I was shaking too. Look.” r_c holds out a trembling paw. You rest yours over it. You stay there talking until the shaking stops.",
        ),
        failure=(
            "“About r_c:0… I, um. Thanks,” you manage at last. “Sure.” r_c glances down the trail. By the time you think of something else to say, you’re alone.",
        ),
    ),
}
