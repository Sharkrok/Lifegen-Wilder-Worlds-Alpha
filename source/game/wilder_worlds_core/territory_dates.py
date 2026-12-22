"""Romantic outings found in Wilder Worlds' existing territory biomes."""

from .npc_patrol_narration import Scene


DATES = {
    "forest": Scene(
        intro="p_l spots a hollow beneath a spreading willow with enough space for two. The branches hide it from the path.",
        decline="p_l keeps walking with r_c, leaving the little hollow undisturbed.",
        success=("r_c follows p_l under the branches. The two curl up together and listen to rain pattering on the leaves.",),
        failure=("r_c looks at the damp ground and suggests somewhere drier. The two continue their walk.",),
        action="Rest beneath the willow", avoid="Keep walking",
        description="Find a sheltered place for a quiet moment together.",
        withdrawal="Leave the willow hollow for another day.",
    ),
    "plains": Scene(
        intro="A patch of bright flowers stretches across a sheltered corner of the grassland. p_l catches r_c looking at the blossoms.",
        decline="The two admire the flowers from the trail and carry on.",
        success=("p_l picks a fallen blossom and tucks it beside r_c’s ear. r_c chooses another for p_l, carefully matching the colours.",),
        failure=("p_l offers r_c a flower, but r_c sneezes and shakes it free. They agree to admire the blooms from a distance.",),
        action="Share a flower", avoid="Walk past the flowers",
        description="Offer a keepsake from the walk.",
        withdrawal="Enjoy the sight without disturbing the flowers.",
    ),
    "beach": Scene(
        intro="Beyond the high tide line, p_l finds a sheltered patch of sand scattered with small shells. r_c pauses beside them.",
        decline="p_l and r_c leave the shells in the sand.",
        success=("p_l chooses a little shell and r_c finds one with a similar spiral. They press them side by side into the sand before settling together.",),
        failure=("r_c is more interested in finding shelter from the wind. p_l lets the shell fall back and follows.",),
        action="Collect two shells", avoid="Find a sheltered path",
        description="Share a small memento of the outing.",
        withdrawal="Leave the shells where they washed up.",
    ),
    "mountainous": Scene(
        intro="An overlook offers a view of the territory far below. Away from the loose stones, p_l notices a warm patch of rock.",
        decline="p_l decides to stay on the familiar trail.",
        success=("r_c joins p_l on the warm rock. As the light shifts across the valley, the two sit in comfortable silence, tails entwined.",),
        failure=("r_c worries about the narrow approach and asks to turn back. p_l follows at an easier pace.",),
        action="Watch the valley", avoid="Stay on the path",
        description="Invite r_c to share the view from a safe ledge.",
        withdrawal="Enjoy the rest of the walk on level ground.",
    ),
    "wetlands": Scene(
        intro="Beyond the flooded trails, a patch of dry grass rises above the reeds. p_l can hear frogs calling from the water.",
        decline="The two keep to the beaten path.",
        success=("r_c settles beside p_l on the dry grass, listening to the calls. When one answers especially loudly, they both break into laughter.",),
        failure=("r_c flicks a wet paw and admits the marsh feels too chilly to sit still. The pair keep moving.",),
        action="Listen to the frogs", avoid="Continue walking",
        description="Pause together on a dry hummock.",
        withdrawal="Follow the trail back to firmer ground.",
    ),
    "desert": Scene(
        intro="The day's heat is fading. p_l spots a sheltered patch beneath a low rock where two cats could watch the sky change colour.",
        decline="p_l and r_c return along the trail while there is still light.",
        success=("r_c rests a shoulder against p_l. The rocks turn rose-coloured as the sun lowers, and neither is in a hurry to leave.",),
        failure=("r_c admits that the chill coming on makes them want to go home. p_l agrees and the two leave together.",),
        action="Watch the sunset", avoid="Head home before dark",
        description="Share the evening light in a sheltered spot.",
        withdrawal="Return before the air grows cold.",
    ),
}


def rows():
    result = []
    for biome, scene in DATES.items():
        result.append(dict(
            patrol_id="ww_date_" + biome,
            biome=[biome], season=["any"], types=["lifegen"], tags=[],
            patrol_art="date_sunrise", min_cats=2, max_cats=2,
            min_max_status={}, frequency=3, chance_of_success=65,
            intro_text=scene.intro, decline_text=scene.decline,
            success_outcomes=[dict(
                text=scene.success[0], exp=0, frequency=1,
                relationships=[dict(cats_from=["p_l"], cats_to=["r_c"], mutual=True,
                                    values=["romance", "comfort"], amount=5, log={})],
            )],
            fail_outcomes=[dict(text=scene.failure[0], exp=0, frequency=1)],
        ))
    return result
