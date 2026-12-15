def scenes(option, stage, catch):
    pool = {
        "mixed_skill_demonstration": dict(
            title="Hunt independently, then show control",
            kind="final",
            requires=("mouse", "bird", "woodland", "steady_ground"),
            minimum_judgment=1,
            minimum_control=1,
            success_groups=(
                dict(
                    keys=("first_mouse", "second_mouse", "woodland_bird"),
                    minimum=2,
                    outcome="hunting_accuracy",
                ),
                dict(
                    keys=("controlled_counter",), minimum=1, outcome="combat_accuracy"
                ),
            ),
            objective_feedback=dict(
                hunting_accuracy="asks for more consistent independent hunting. The task needed two actual catches; a near catch cannot replace one.",
                combat_accuracy="acknowledges the hunting but asks for more practice landing a balanced, sheathed counter. A missed practice move is kept as learning.",
            ),
            briefing="{assessor} has agreed a two-part assessment through {site}: an independent hunt followed by a controlled practice bout. Secure at least two of three hunting opportunities, then demonstrate a balanced counter. The bout ends before it becomes a real fight.",
            goal="Make two independent catches, demonstrate a controlled counter and explain the actual results.",
            verdict="Your independent catches, controlled counter and honest account meet the agreed task.",
            practice_advice="Review hunting approaches and the timing of a sheathed counter as separate skills.",
            stages=[
                stage(
                    "brief",
                    "Two different skills",
                    "{assessor} explains the hunting route and return point. The practice bout will follow the hunt; bringing prey does not replace showing control.",
                    option(
                        "confirm",
                        "Confirm both parts and the return point",
                        "You confirmed the independent hunt, controlled bout and return point.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "rush",
                        "Hurry off to collect prey before hearing the whole plan",
                        "You hurried off before checking the whole task.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "mouse",
                    "A mouse among roots",
                    "A mouse feeds beside a root. Leaf litter lies across the short approach.",
                    option(
                        "quiet",
                        "Place each paw lightly and wait for the mouse to turn",
                        "You used a light approach and waited for a clear pounce.",
                        check=catch("first_mouse", "mouse", "HUNTER", 0.59, "judgment"),
                    ),
                    option(
                        "charge",
                        "Bound straight across the litter",
                        "You bounded across loose litter before the pounce.",
                        check=catch("first_mouse", "mouse", "HUNTER", 0.32, "judgment"),
                    ),
                ),
                stage(
                    "bird",
                    "Look above the forest floor",
                    "A bird lands near {cover}. Its view of your approach changes when it turns its head.",
                    option(
                        "cover",
                        "Move while its view is blocked and keep downwind",
                        "You used the cover and wind to time the approach.",
                        check=catch(
                            "woodland_bird", "bird", "HUNTER", 0.58, "judgment"
                        ),
                    ),
                    option(
                        "exposed",
                        "Cross the open gap while watching the bird",
                        "You crossed an exposed gap within the bird’s sight.",
                        check=catch(
                            "woodland_bird", "bird", "HUNTER", 0.31, "judgment"
                        ),
                    ),
                ),
                stage(
                    "second_mouse",
                    "Repeat the technique",
                    "A separate mouse trail leads into a sheltered patch farther along the route. A fresh attempt will show whether you can repeat the technique.",
                    option(
                        "reset",
                        "Settle your breathing and check the breeze again",
                        "You reset your approach for the second mouse.",
                        check=catch(
                            "second_mouse", "mouse", "HUNTER", 0.58, "judgment"
                        ),
                    ),
                    option(
                        "copy",
                        "Repeat the first approach without checking the new cover",
                        "You repeated your earlier approach without checking the new cover.",
                        check=catch(
                            "second_mouse", "mouse", "HUNTER", 0.37, "judgment"
                        ),
                    ),
                ),
                stage(
                    "stance",
                    "Agree the limits of the bout",
                    "Back at the agreed point, {assessor} faces you with claws sheathed. You can study the stance before the exchange.",
                    option(
                        "study",
                        "Watch the shoulders and settle your balance",
                        "You studied the assessor’s shoulders and settled your balance.",
                        changes={"control": 1},
                    ),
                    option(
                        "surprise",
                        "Rush in before settling your paws",
                        "You rushed into the practice exchange before settling your paws.",
                        changes={"control": -1},
                    ),
                ),
                stage(
                    "counter",
                    "Choose the opening",
                    "Your assessor offers a slow practice strike. The opening is brief; the counter must remain balanced and sheathed.",
                    option(
                        "balanced",
                        "Block, then use the opening for a controlled counter",
                        "You attempted a balanced block and sheathed counter.",
                        check=dict(
                            catch(
                                "controlled_counter",
                                None,
                                "FIGHTER",
                                0.57,
                                "control",
                                "judgment",
                            ),
                            food=False,
                            success_text="Your block leaves you balanced for a controlled counter that reaches the assessor.",
                            failure_text="Your assessor reads the counter and steps clear, then explains the opening you missed.",
                        ),
                    ),
                    option(
                        "reach",
                        "Stretch after the assessor without resetting your stance",
                        "You stretched after the assessor before resetting your stance.",
                        check=dict(
                            catch(
                                "controlled_counter", None, "FIGHTER", 0.31, "control"
                            ),
                            food=False,
                            success_text="You manage to reach the assessor with sheathed paws, despite the awkward stance.",
                            failure_text="The reach carries you out of position, and the assessor stops the exchange to reset.",
                        ),
                    ),
                ),
                stage(
                    "reset",
                    "Finish as a practice partner",
                    "{assessor} signals that the exchange is over. How you respond is part of demonstrating control.",
                    option(
                        "stop",
                        "Stop, catch your breath and reset your stance",
                        "You stopped at the signal and reset your stance.",
                        changes={"control": 2},
                    ),
                    option(
                        "pursue",
                        "Keep pursuing the assessor to recover a missed opening",
                        "You kept pursuing after the stop signal. The assessor ended the bout before anyone was hurt.",
                        changes={"control": -3},
                    ),
                ),
                stage(
                    "account",
                    "Give the whole account",
                    "Your assessor asks about the three hunting attempts and the practice exchange. Each has its own recorded result.",
                    option(
                        "honest",
                        "Explain the actual catches and the counter",
                        "You gave an accurate account of the actual catches and practice move.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "inflate",
                        "Invent extra catches and a move outside the exercise",
                        "You invented extra catches and a move that were not part of the observed exercise.",
                        changes={"judgment": -3, "false_report": 1},
                    ),
                ),
            ],
        ),
        "cache_cooperation": dict(
            title="An independent hunt with a shared opening",
            kind="final",
            requires=(
                "vole",
                "blackbird",
                "rabbit",
                "helper",
                "woodland",
                "steady_ground",
            ),
            success=("rising_bird", "shared_rabbit"),
            minimum_teamwork=1,
            minimum_judgment=1,
            helper_role="Hunting partner",
            briefing="{assessor} will observe your independent hunt through {site}. You and {helper} will cover nearby parts of the agreed area. Hunt carefully, keep track of your own prey and cooperate if your paths meet. The task includes a bird interception and a shared rabbit catch; no catch is guaranteed.",
            goal="Intercept a rising bird, coordinate a shared rabbit catch and return with the prey actually collected.",
            verdict="Your interception, cooperation and accurate return account demonstrate the agreed hunting decisions.",
            practice_advice="Practise aiming across a bird’s upward escape line and leaving a clear interception route for your partner.",
            stages=[
                stage(
                    "opening",
                    "Start with a fresh trail",
                    "A vole trail leads into {cover}. Your assessor drops back to observe your own approach.",
                    option(
                        "patient",
                        "Follow the freshest scent and make a balanced pounce",
                        "You followed the fresh vole trail and attempted a balanced pounce.",
                        check=catch("opening_vole", "vole", "HUNTER", 0.62, "judgment"),
                    ),
                    option(
                        "quick",
                        "Pounce before checking where the trail ends",
                        "You pounced before checking the end of the trail.",
                        check=catch("opening_vole", "vole", "HUNTER", 0.35, "judgment"),
                    ),
                ),
                stage(
                    "store",
                    "Keep track of the vole you caught",
                    "You have secured the vole. You can cover it beside a recognizable point on the route and range farther, or keep it close while hunting a smaller area.",
                    option(
                        "cache",
                        "Cover the vole at a recognizable place on this route",
                        "You covered the secured vole at a recognizable place on the agreed route.",
                        changes={"cached_vole": 1},
                    ),
                    option(
                        "carry",
                        "Keep the vole close and use a smaller hunting area",
                        "You kept the secured vole close while using a smaller hunting area.",
                        changes={"approach": -1},
                    ),
                    when=dict(check="opening_vole", success=True),
                ),
                stage(
                    "stalk",
                    "A blackbird on low cover",
                    "A blackbird settles on a low, ivy-covered stump. You secure any earlier catch before making the approach, keeping your tail still.",
                    option(
                        "low",
                        "Use the cover and leave room for the bird to rise",
                        "You approached low and left room to intercept the bird as it rose.",
                        changes={"approach": 2, "judgment": 1},
                    ),
                    option(
                        "close",
                        "Focus only on reaching its present perch",
                        "You focused on the present perch rather than the bird’s escape line.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "bird",
                    "The bird takes wing",
                    "The blackbird rises from the stump. You must choose where to aim your final spring.",
                    option(
                        "intercept",
                        "Aim above its old position and across its upward line",
                        "You aimed across the bird’s upward escape line.",
                        check=dict(
                            catch(
                                "rising_bird",
                                "bird",
                                "HUNTER",
                                0.58,
                                "approach",
                                "judgment",
                            ),
                            success_text="You intercept the blackbird as it rises and secure the catch.",
                            failure_text="The blackbird rises beyond your paws and escapes through the cover.",
                        ),
                    ),
                    option(
                        "perch",
                        "Spring toward the place it just left",
                        "You sprang toward the place the bird had just left.",
                        check=dict(
                            catch("rising_bird", "bird", "HUNTER", 0.28, "approach"),
                            success_text="You adjust your spring late and just manage to secure the blackbird.",
                            failure_text="Your paws reach the empty space beneath the escaping blackbird.",
                        ),
                    ),
                ),
                stage(
                    "partner",
                    "A rabbit crosses both routes",
                    "You hear running paws and recognize {helper} following a rabbit toward the open patch ahead. You have room to cover the escape line on your side of the clearing.",
                    option(
                        "coordinate",
                        "Signal your position and take the escape line your partner cannot cover",
                        "You signaled your position and covered a different escape line from {helper}.",
                        changes={"teamwork": 2},
                    ),
                    option(
                        "compete",
                        "Rush across your partner’s line to reach the rabbit first",
                        "You rushed across {helper}’s line to try to reach the rabbit first.",
                        changes={"teamwork": -1},
                    ),
                ),
                stage(
                    "rabbit",
                    "Make the catch together",
                    "The rabbit turns between the two hunting routes. {helper} stays on its forward line while you have an opening at the side.",
                    option(
                        "intercept",
                        "Block the side route while your partner closes the other gap",
                        "You blocked the side route while {helper} closed the forward gap.",
                        check=dict(
                            catch(
                                "shared_rabbit",
                                "rabbit",
                                "HUNTER",
                                0.59,
                                "teamwork",
                                "judgment",
                            ),
                            success_text="You stop the rabbit’s turn and {helper} helps secure it. This is one shared catch.",
                            failure_text="The rabbit turns clear before the two gaps close. Neither cat has secured it.",
                        ),
                    ),
                    option(
                        "reach",
                        "Stretch across both routes without checking your partner’s position",
                        "You stretched across the routes without checking {helper}’s position.",
                        check=dict(
                            catch(
                                "shared_rabbit", "rabbit", "HUNTER", 0.32, "teamwork"
                            ),
                            success_text="Together you manage to secure the rabbit despite the awkward crossing approach.",
                            failure_text="Your crossing approach leaves a gap, and the rabbit escapes both cats.",
                        ),
                    ),
                ),
                stage(
                    "collect",
                    "Return to the stored catch",
                    "The covered vole is still at the place you chose earlier. The outing is ending; a catch left there cannot count as prey brought back.",
                    option(
                        "collect",
                        "Collect the stored vole before returning",
                        "You collected the vole from its storage place before returning.",
                        changes={"cache_collected": 1, "judgment": 1},
                    ),
                    option(
                        "leave",
                        "Return directly, leaving the stored vole behind",
                        "You returned directly and left the stored vole at its earlier storage place.",
                        changes={"judgment": -1},
                    ),
                    when=dict(
                        check="opening_vole",
                        success=True,
                        evidence="cached_vole",
                        minimum=1,
                    ),
                ),
                stage(
                    "account",
                    "Separate your own and shared work",
                    "{assessor} asks what happened during the independent hunt, which prey was brought back and how you worked with {helper}.",
                    option(
                        "accurate",
                        "Describe the actual catches, storage and shared effort",
                        "You described the actual catches, prey return and help from {helper}.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "solo",
                        "Claim that all the work was yours alone",
                        "You claimed the paired work as your own instead of acknowledging {helper}.",
                        changes={"judgment": -3, "false_report": 1, "claim_solo": 1},
                    ),
                ),
            ],
        ),
    }
    pool["squirrel_cutoff_progress"] = dict(
        title="Reach the squirrel before the trunk",
        kind="progress",
        observer=False,
        requires=("squirrel", "woodland", "steady_ground"),
        success=("ground_squirrel",),
        briefing="{assessor} is checking one hunting technique at {site}. Study a squirrel’s route back to the trunk, then make your own ground-level interception. This is a progress check, not a final warrior assessment.",
        verdict="The attempt gives your mentor specific evidence for your next hunting lesson.",
        practice_advice="Work across the squirrel’s route to the trunk rather than trying to outrun it up a tree.",
        progress_goals=dict(
            quiet_stalk="a ground-level approach across the squirrel’s escape route",
            repeat_consistently="repeating a ground-level interception before the squirrel reaches the trunk",
        ),
        stages=[
            stage(
                "route",
                "Where will it escape?",
                "A squirrel feeds a short distance from a trunk. {assessor} waits for you to choose your approach.",
                option(
                    "cross",
                    "Study the ground-level route back to the tree",
                    "You studied the squirrel’s ground-level escape route.",
                    changes={"approach": 2, "judgment": 1},
                ),
                option(
                    "follow",
                    "Approach straight along its route to the trunk",
                    "You approached along the squirrel’s own route back to the trunk.",
                    changes={"approach": -1},
                ),
            ),
            stage(
                "catch",
                "Try the interception",
                "You have room for a ground-level spring. This exercise does not require climbing or a dangerous branch chase.",
                option(
                    "cutoff",
                    "Spring across the escape line before the squirrel reaches the trunk",
                    "You attempted a ground-level interception.",
                    check=catch(
                        "ground_squirrel", "squirrel", "HUNTER", 0.55, "approach"
                    ),
                ),
                option(
                    "pursue",
                    "Chase straight toward the trunk",
                    "You chased toward the trunk instead of closing the escape line.",
                    check=catch(
                        "ground_squirrel", "squirrel", "HUNTER", 0.30, "approach"
                    ),
                ),
            ),
            stage(
                "feedback",
                "Review the route",
                "{assessor} asks what the squirrel’s escape route changed about your approach.",
                option(
                    "discuss",
                    "Explain the route and ask what to practise next",
                    "You discussed the escape route and a useful next practice step.",
                    changes={"feedback": 1},
                ),
                option(
                    "short",
                    "Give a short answer without discussing the approach",
                    "You ended the review without discussing a next practice step.",
                    changes={"feedback": -1},
                ),
            ),
        ],
    )
    pool["squirrel_cutoff_observe"] = dict(
        title="Observe an apprentice’s interception",
        kind="progress",
        observer=True,
        requires=("squirrel", "woodland", "steady_ground"),
        success=("ground_squirrel",),
        briefing="Observe {candidate}’s squirrel approach at {site}. Give the apprentice room to decide, or provide a specific reminder if needed. This is a progress check, not approval for a warrior ceremony.",
        verdict="The observed approach gives you a concrete next practice goal for this apprentice.",
        progress_goals=dict(
            quiet_stalk="a ground-level approach across the squirrel’s escape route",
            repeat_consistently="repeating a ground-level interception before the squirrel reaches the trunk",
        ),
        stages=[
            stage(
                "route",
                "Let the learner read the escape line",
                "{candidate} locates a squirrel feeding near a trunk. You can watch the independent approach or offer a precise reminder.",
                option(
                    "observe",
                    "Watch without directing the first approach",
                    "You watched {candidate} choose an independent approach.",
                    changes={"approach": 1},
                ),
                option(
                    "remind",
                    "Ask the learner to check the route to the trunk first",
                    "You gave {candidate} a specific reminder about the escape route.",
                    changes={"approach": 2, "guidance": 1},
                ),
            ),
            stage(
                "attempt",
                "Observe the actual attempt",
                "{candidate} makes a ground-level approach and prepares to intercept the squirrel.",
                option(
                    "watch",
                    "Watch the attempt without jumping in to make the catch",
                    "You watched {candidate}’s own attempt.",
                    check=dict(
                        catch(
                            "ground_squirrel", "squirrel", "HUNTER", 0.55, "approach"
                        ),
                        success_text="{candidate} intercepts the squirrel before it reaches the trunk.",
                        failure_text="The squirrel reaches the trunk before {candidate} can secure it.",
                    ),
                ),
            ),
            stage(
                "feedback",
                "Give useful feedback",
                "The attempt is over. Decide how to discuss it with {candidate}.",
                option(
                    "specific",
                    "Explain the observed route and agree a next practice step",
                    "You discussed the actual approach and a next practice step with {candidate}.",
                    changes={"feedback": 1},
                ),
                option(
                    "dismiss",
                    "End the check without discussing the technique",
                    "You ended the check without discussing a useful next practice step.",
                    changes={"feedback": -1},
                ),
            ),
        ],
    )
    return pool
