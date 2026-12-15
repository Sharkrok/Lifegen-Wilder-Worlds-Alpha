from .npc_patrol_narration import Scene
from dataclasses import replace

SCENES = {
    "df_training": Scene(
        intro="In the Dark Forest, p_l and r_c find a clearing away from the other trainees. r_c offers to practice a forbidden battle move together.",
        decline="p_l declines the dangerous lesson. The two leave the clearing with the move unpracticed.",
        success=(
            "p_l and r_c work through the move slowly, taking turns and checking each other’s footing. When they stop to rest in the muck, the shared practice has brought them closer.",
        ),
        failure=(
            "The practice grows too rough, and p_l calls a halt. They rest without trying the move again, the disagreement leaving the date strained.",
        ),
        action="Practice the battle move",
        avoid="Decline the risky lesson",
        description="Practice the forbidden move together in the dream clearing.",
        withdrawal="Leave the move unpracticed and end the lesson.",
        approach="task",
        requires_df=True,
    ),
    "protect_trainee": Scene(
        intro="In the Dark Forest, r_c:0 corners r_c, hissing threats. p_l is close enough to hear and considers stepping between them.",
        decline="p_l backs away from r_c:0. Left to answer the threats alone, r_c soon leaves the clearing too.",
        success=(
            "p_l steps between r_c and r_c:0, refusing to give ground until r_c:0 retreats. r_c thanks p_l and stays close; as they rest, their tails gradually twine together.",
        ),
        failure=(
            "p_l confronts r_c:0, and the spirit finally retreats. But r_c pulls away from the argument and disappears into the trees, leaving p_l’s attempt at reassurance unanswered.",
        ),
        action="Stand between them",
        avoid="Back away from the threat",
        description="Stand beside the date partner and confront the spirit threatening them.",
        withdrawal="Avoid confronting the spirit and leave the partner to answer alone.",
        approach="confront",
        requires_df=True,
    ),
    "help_fror_clanmate": Scene(
        intro="In the Dark Forest, r_c:0 hisses threats at p_l. r_c steps in and drives r_c:0 back into the trees. p_l searches for words of thanks.",
        decline="p_l leaves without thanking r_c. The two return to their separate paths through the dream forest.",
        success=(
            "p_l thanks r_c for standing up to r_c:0. They settle together beneath a dead tree and talk until the threat feels farther away, finding comfort in each other’s company.",
        ),
        failure=(
            "p_l stammers out thanks for facing r_c:0, but r_c has little to say and soon walks away. The conversation ends awkwardly.",
        ),
        action="Thank the rescuer",
        avoid="Leave without thanking",
        description="Thank the date partner for intervening against the threatening spirit.",
        withdrawal="Leave the conversation without offering thanks.",
        requires_df=True,
    ),
}

PLAYER_SCENES = {
    "df_training": replace(
        SCENES["df_training"],
        intro="In the Dark Forest, you and r_c find a clearing away from the other trainees. r_c offers to practice a forbidden battle move with you.",
        decline="You decline the dangerous lesson. You and r_c leave the clearing with the move unpracticed.",
        success=(
            "You and r_c work through the move slowly, taking turns and checking each other’s footing. When you stop to rest in the muck, you feel closer to r_c after the shared practice.",
        ),
        failure=(
            "The practice grows too rough, and you call a halt. You and r_c rest without trying the move again, the disagreement leaving the date strained.",
        ),
    ),
    "protect_trainee": replace(
        SCENES["protect_trainee"],
        intro="In the Dark Forest, r_c:0 corners r_c, hissing threats. You are close enough to hear and consider stepping between them.",
        decline="You back away from r_c:0. Left to answer the threats alone, r_c soon leaves the clearing too.",
        success=(
            "You step between r_c and r_c:0, refusing to give ground until r_c:0 retreats. r_c thanks you and stays close; as you rest, your tails gradually twine together.",
        ),
        failure=(
            "You confront r_c:0, and the spirit finally retreats. But r_c pulls away from the argument and disappears into the trees, leaving your attempt at reassurance unanswered.",
        ),
    ),
    "help_fror_clanmate": replace(
        SCENES["help_fror_clanmate"],
        intro="In the Dark Forest, r_c:0 hisses threats at you. r_c steps in and drives r_c:0 back into the trees. You search for words of thanks.",
        decline="You leave without thanking r_c. The two of you return to your separate paths through the dream forest.",
        success=(
            "You thank r_c for standing up to r_c:0. You settle together beneath a dead tree and talk until the threat feels farther away, finding comfort in each other’s company.",
        ),
        failure=(
            "You stammer out thanks for facing r_c:0, but r_c has little to say and soon walks away. The conversation ends awkwardly.",
        ),
    ),
}
