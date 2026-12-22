FOX_REPORT = "gathering_fox_tracks"
FOX_CONFIRMATION = "gathering_foxes_confirmed"
FOX_SEARCH = "ww_expedition_confirm_border_foxes"
FOX_RESPONSE = "ww_expedition_drive_border_foxes"
BADGER_REPORT = "gathering_badger_diggings"
BADGER_CONFIRMATION = "gathering_badgers_confirmed"
BADGER_SEARCH = "ww_expedition_confirm_border_badgers"
BADGER_RESPONSE = "ww_expedition_drive_border_badgers"
MARKER_REPORT = "gathering_disputed_markers"
MARKER_WITNESSES = "gathering_marker_witnesses"
MARKER_TALKS = "ww_expedition_hear_border_dispute"
MARKER_REVIEW = "ww_expedition_review_border_markers"


def _wildlife_event(
    identifier,
    art,
    minimum,
    chance,
    *,
    intro,
    decline,
    success,
    failure,
    failure_effects=None,
):
    return {
        "patrol_id": identifier,
        "types": ["border"],
        "patrol_art": art,
        "min_cats": minimum,
        "chance_of_success": chance,
        "intro_text": intro,
        "decline_text": decline,
        "success_outcomes": [{"text": success, "frequency": 4, "exp": 12}],
        "fail_outcomes": [
            {"text": failure, "frequency": 4, "exp": 4, **(failure_effects or {})}
        ],
    }


FOX_INVESTIGATION = _wildlife_event(
    FOX_SEARCH,
    "bord_general_intro",
    2,
    65,
    intro=(
        "The tracks described at the Gathering lead from the shared path into the bracken. "
        "p_l looks for a place where the patrol can see what is using the trail."
    ),
    decline=(
        "p_l leaves the tracks alone. The patrol returns with the location of the prints "
        "and no sighting to report."
    ),
    success=(
        "Two foxes come down to the shared path and turn into the bracken. p_l waits until "
        "they are gone, then brings home word of where the patrol saw them."
    ),
    failure=(
        "The prints vanish where the ground turns stony. p_l brings the patrol home "
        "before dark. No one saw a fox."
    ),
)

FOX_SKIRMISH = _wildlife_event(
    FOX_RESPONSE,
    "bord_general_intro",
    4,
    55,
    intro=(
        "The patrol returns to the stretch the scouts marked. Both foxes are on the shared "
        "path again. p_l weighs whether the patrol can clear the path and still get home safely."
    ),
    decline=(
        "p_l backs the patrol away and takes the long route home. The foxes still have "
        "the path to themselves."
    ),
    success=(
        "The foxes give up the path and slip into the brush beyond the patrol's territory. "
        "p_l watches until they disappear, then takes the patrol back to report the sighting."
    ),
    failure=(
        "The foxes hold their ground. p_l calls everyone back, and the patrol returns "
        "to camp by the long route."
    ),
)

BADGER_INVESTIGATION = _wildlife_event(
    BADGER_SEARCH,
    "bord_general_intro",
    2,
    55,
    intro=(
        "The fresh diggings described at the Gathering lead to a burrow above the shared path. "
        "p_l pauses to decide whether the patrol can watch the entrance from cover."
    ),
    decline=(
        "p_l marks the bend that leads away from the burrow. The patrol uses the detour "
        "without learning what lives there."
    ),
    success=(
        "A badger pushes through the loose earth and steps onto the shared path. "
        "p_l waits for it to pass and returns with a confirmed sighting."
    ),
    failure=(
        "Nothing comes out of the burrow before the light fades. p_l brings the patrol home "
        "with the location of the diggings, and the occupant remains unknown."
    ),
)

BADGER_RESPONSE_PATROL = _wildlife_event(
    BADGER_RESPONSE,
    "gen_scarybadger",
    4,
    48,
    intro=(
        "The patrol finds the badger at the bend where the scouts saw it. It blocks the shared "
        "path again. p_l considers whether to move it on or warn both Clans away."
    ),
    decline=(
        "p_l signals the patrol to take the detour. They leave the badger at the bend "
        "and bring a warning back for both Clans."
    ),
    success=(
        "The badger gives up the bend and lumbers away from the shared path. p_l stops "
        "the patrol at the boundary and watches until it is out of sight."
    ),
    failure=(
        "The badger holds the bend and catches p_l with a swipe. The patrol uses the detour "
        "to get the wound treated. The shared path is still unsafe."
    ),
    failure_effects={
        "injury": [{"cats": ["p_l"], "injuries": ["claw-wound", "non_lethal"]}],
        "history_text": {"scar": "m_c was wounded at the shared border by a badger."},
    },
)


def _marker_event(identifier, minimum, chance, *, intro, decline, success, failure):
    return {
        "patrol_id": identifier,
        "types": ["border"],
        "patrol_art": "life_lead_og3",
        "min_cats": minimum,
        "chance_of_success": chance,
        "intro_text": intro,
        "decline_text": decline,
        "success_outcomes": [
            {
                "text": success,
                "frequency": 4,
                "exp": 12,
                "relationships": [
                    {
                        "cats_from": ["p_l"],
                        "cats_to": ["r_c:0"],
                        "mutual": True,
                        "values": ["trust", "respect"],
                        "amount": 4,
                        "log": {
                            "cats_from": "cat_from and cat_to reached an agreement about the shared border."
                        },
                    }
                ],
            }
        ],
        "fail_outcomes": [
            {
                "text": failure,
                "frequency": 4,
                "exp": 4,
                "relationships": [
                    {
                        "cats_from": ["p_l"],
                        "cats_to": ["r_c:0"],
                        "mutual": True,
                        "values": ["trust"],
                        "amount": -2,
                        "log": {
                            "cats_from": "cat_from and cat_to could not agree which border marks to use."
                        },
                    }
                ],
            }
        ],
    }


MARKER_MEETING = _marker_event(
    MARKER_TALKS,
    2,
    55,
    intro=(
        "r_c:0 of o_c_n is waiting at the bend. “We’ve always marked the border here. "
        "Where do you remember it?” p_l can make out old scratches from this side of the path."
    ),
    decline=(
        "p_l leads the patrol home before the talks begin. Both Clans leave their "
        "markers where they are."
    ),
    success=(
        "“There, by the split stone!” p_l points out a weathered mark. r_c:0 leans in. "
        "“I know that one.” Both cats head home with the same border in mind."
    ),
    failure=(
        "“That stone? I thought you meant the one farther up.” r_c:0 turns back to p_l. "
        "“Could you bring a few more cats next time? Someone must remember.”"
    ),
)

MARKER_DELEGATION = _marker_event(
    MARKER_REVIEW,
    3,
    65,
    intro=(
        "“You brought them!” r_c:0 of o_c_n trots up to the bend. p_l gathers the larger "
        "patrol where everyone can see the split stone. “Who used to mark this stretch?”"
    ),
    decline=(
        "p_l takes the patrol home before the two Clans compare their accounts. "
        "The location of the old markers remains disputed."
    ),
    success=(
        "“I remember snagging a claw in those roots.” The cats peer under the split stone. "
        "There are the old scratches, just where the patrol remembers. p_l and r_c:0 agree to use them again."
    ),
    failure=(
        "The more cats speak up, the less certain anyone sounds. “Leave the marks alone for now,” "
        "p_l suggests. For once, r_c:0 agrees. The old boundary is still in dispute."
    ),
)


COMMISSION_REQUESTS = {
    FOX_REPORT: (
        "We found fresh fox tracks along our border. No one saw a fox. Can your scouts follow the prints?",
        "check the tracks",
    ),
    BADGER_REPORT: (
        "Something’s been digging by the path. Our patrol thinks it might be a badger. Can you check the burrow?",
        "investigate the diggings",
    ),
    MARKER_REPORT: (
        "Our patrols turn back at different places. Will you meet us at the bend and compare the old marks?",
        "send a delegation",
    ),
}
