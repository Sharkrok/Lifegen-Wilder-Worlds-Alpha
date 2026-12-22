from .residence import REALM_PATROL_TAGS


SCENES = {
    "starclan": {
        "starlit_pool": (
            "A star slips across the surface of a quiet pool. r_c settles beside you, close enough that your reflections almost touch.",
            "You move a little closer. r_c leans against you, and you stay until the last ripple fades.",
            "You move closer, but r_c shifts away. You leave a little space between you and watch the pool together.",
            "You keep the space between you. When the pool goes still, you say goodnight to r_c.",
        ),
        "familiar_path": (
            "r_c recognizes the bend in a path neither of you has walked for years. You want to ask if you can keep walking together.",
            "r_c agrees and slows down to match your pace. Neither of you is in any hurry to see where the path ends.",
            "r_c would rather walk alone for a while. You part at the bend and let the path grow quiet.",
            "You say goodbye to r_c at the bend and take the way you came.",
        ),
    },
    "dark_forest": {
        "quiet_roots": (
            "The trees crowd close here, but a tangle of roots makes a sheltered place to sit. You wonder if r_c would like to stay a little longer.",
            "r_c settles beside you and rests a tail over your paws. For a while, all you hear is each other breathing.",
            "r_c glances back at the trees and asks to leave. You get up together and give the moment room to pass.",
            "You get up from the roots and say goodbye to r_c where the trail forks.",
        ),
        "fallen_tree": (
            "You and r_c stop at a fallen tree that gives you a clear view between the trunks. You want to say why you asked r_c to come.",
            "r_c listens without interrupting. When you finish, r_c asks if the two of you can come back here again.",
            "r_c says this feels like too much right now. You thank r_c for telling you and leave the question there.",
            "You keep your reasons to yourself. After a while, you thank r_c for coming and say goodbye.",
        ),
    },
    "unknown_residence": {
        "familiar_voice": (
            "You hear r_c calling softly and follow the sound. When you find each other, it is the first familiar voice you've heard all day.",
            "r_c sits beside you and starts a story from before either of you arrived here. You find yourself hoping it will be a long one.",
            "r_c says company would be nice some other time. You say goodbye and listen until the footsteps fade.",
            "You're glad to have found r_c. You say goodbye while you can still make out each other's faces.",
        ),
        "a_place_to_pause": (
            "Neither of you can agree which way you came from. The mist has thinned here, and the ground is dry enough to sit on.",
            "r_c laughs and settles down next to you. For once, having nowhere in particular to go feels like a good thing.",
            "r_c still wants to keep moving. You let r_c choose the direction and follow for a short while before going your own way.",
            "You and r_c say goodbye and keep walking, each in the direction that feels most familiar.",
        ),
    },
}


def records(realm, *, shunned):
    tags = [REALM_PATROL_TAGS[realm]]
    if shunned:
        tags.append("shunned")
    return [
        dict(
            patrol_id="ww_realm_date_" + realm + "_" + name,
            types=["lifegen"],
            tags=list(tags),
            min_cats=2,
            max_cats=2,
            intro_text=intro,
            chance_of_success=50,
            decline_text=decline,
            success_outcomes=[dict(text=success, frequency=4, exp=0)],
            fail_outcomes=[dict(text=failure, frequency=4, exp=0)],
        )
        for name, (intro, success, failure, decline) in SCENES[realm].items()
    ]
