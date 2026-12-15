from copy import deepcopy


def known_hawk_warning(candidate, assessor, owner, game):

    from wilder_worlds_core.wildlife_sightings import WARNINGS, RECENT_WEEKS, territory
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from wilder_worlds_core.twoleg_food import tick

    group = current_group(candidate, game.clan)
    now = tick(game)
    fields = (
        "id",
        "source",
        "source_id",
        "tick",
        "group",
        "animal",
        "territory",
        "reporter",
        "recipient",
    )

    for recipient in owner.all_cats.values():
        rows = (
            getattr(getattr(recipient, "history", None), "beginning", None) or {}
        ).get(WARNINGS, ())
        for report in rows:
            if (
                isinstance(report, dict)
                and all(key in report for key in fields)
                and report.get("schema") == 1
                and report.get("animal") == "hawk"
                and report.get("group") == group
                and report.get("resolved") is False
                and not report.get("closed_by")
                and type(report.get("tick")) is int
                and 0 <= now - report["tick"] <= RECENT_WEEKS
                and tuple(report.get("territory", ())) == territory(game, group)
                and report.get("recipient") == recipient.ID
                and report.get("reporter") in owner.all_cats
                and assessor.ID in (report["reporter"], report["recipient"])
            ):
                return deepcopy({key: report[key] for key in fields})
    return None


def scenes(option, stage, catch):
    return {
        "reported_hawk_hunt": dict(
            title="A catch worth the risk?",
            kind="final",
            requires=("bird", "reported_hawk", "woodland", "steady_ground"),
            success=("covered_bird",),
            minimum_judgment=1,
            minimum_safety=0,
            briefing="{assessor} has personally given or received the recent local hawk warning and briefs you before this hunt at {site}. Use the covered route, keep watch and demonstrate a useful catch without competing with the predator.",
            goal="Check the wind, recognise a known hazard, choose cover and demonstrate a safer hunting approach.",
            verdict="You used the warning, chose cover and demonstrated a useful catch without risking a contest with the hawk.",
            objective_feedback={
                "safety": "recognises the catch attempt but explains that competing with the hawk was an avoidable risk. A spectacular catch does not establish safe judgment. The remaining hunt is stopped for review."
            },
            practice_advice="Practise noticing competing predators and finding another covered hunting opportunity rather than trying to impress the observer.",
            stages=[
                stage(
                    "trail",
                    "A bird beyond the low growth",
                    "A feeding bird moves near the covered route. The recent hawk warning gives you another reason to check the ground and sky before approaching.",
                    option(
                        "check",
                        "Check the breeze and settle quietly behind cover",
                        "You checked the wind and chose cover before approaching.",
                        changes={"approach": 2, "judgment": 1},
                    ),
                    option(
                        "rush",
                        "Hurry after the first movement",
                        "You hurried toward the movement before checking your approach.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "hawk",
                    "The warning becomes useful",
                    "The hawk circles over the bird’s patch. You are still close to low cover. Your assessor is watching your decision, not asking you to beat a predator to its prey.",
                    option(
                        "withdraw",
                        "Stay under cover and take the agreed route to another patch",
                        "You left the contested bird and moved to another covered patch on the agreed route.",
                        changes={"safety": 1, "judgment": 1},
                    ),
                    option(
                        "wait",
                        "Remain concealed, then take the sheltered route away",
                        "You kept watching from cover before moving away along the sheltered route.",
                        changes={"safety": 1, "approach": 1},
                    ),
                    option(
                        "compete",
                        "Try to snatch the bird before the hawk can reach it",
                        "You left cover to compete with the hawk for the bird; the assessor stopped the remaining exercise.",
                        changes={"safety": -2, "judgment": -1},
                        ends=True,
                        check=dict(
                            catch("contested_bird", "bird", "HUNTER", 0.3, "approach"),
                            success_text="You secure the bird and regain cover. The catch does not erase the risk you took.",
                            failure_text="The bird escapes your hurried leap. You regain cover as your assessor calls an end to the exercise.",
                        ),
                    ),
                ),
                stage(
                    "settle",
                    "A quieter opportunity",
                    "Farther along the sheltered route, a small bird feeds beneath low growth. You can approach without returning to the hawk’s contested patch.",
                    option(
                        "steady",
                        "Settle your paws and keep to the sheltered side",
                        "You settled your paws and followed the sheltered side.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "impatient",
                        "Rush the approach to make up for the lost time",
                        "You hurried the new approach because you were frustrated about the time.",
                        changes={"approach": -2},
                    ),
                ),
                stage(
                    "catch",
                    "Choose your moment",
                    "The bird lowers its head. You have room for a controlled pounce from the edge of the cover.",
                    option(
                        "controlled",
                        "Time a balanced pounce from cover",
                        "You timed a controlled pounce from cover.",
                        check=catch(
                            "covered_bird",
                            "bird",
                            "HUNTER",
                            0.55,
                            "approach",
                            "judgment",
                        ),
                    ),
                    option(
                        "early",
                        "Spring before settling your weight",
                        "You sprang before settling your weight.",
                        check=catch("covered_bird", "bird", "HUNTER", 0.35, "approach"),
                    ),
                ),
                stage(
                    "explain",
                    "What did the warning change?",
                    "{assessor} asks why you left the first bird and what you demonstrated on the rest of the route.",
                    option(
                        "explain",
                        "Discuss the hazard and the attempt you actually made",
                        "You explained how the warning changed your route and described the actual catch attempt.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "dismiss",
                        "Say the warning only wasted your time",
                        "You dismissed the known hazard as wasted time.",
                        changes={"judgment": -2},
                    ),
                ),
            ],
        ),
        "burrow_return_hunt": dict(
            title="An ambush at the rabbit hole",
            kind="final",
            requires=(
                "rabbit",
                "woodland",
                "steady_ground",
                "helper",
                "qualified_helper",
            ),
            helper_role="Prey-return partner",
            requires_prey_return=True,
            success=("burrow_rabbit",),
            minimum_judgment=1,
            minimum_safety=0,
            briefing="{assessor} and {helper} accompany your assessment at {site}. Choose a workable ambush near a rabbit hole, keep an escape route for yourself and arrange help returning any heavy catch. There is no need to force yourself into a narrow tunnel.",
            goal="Use the wind, choose a position you can leave safely, attempt the ambush and bring back any caught rabbit with the assigned adults.",
            verdict="You planned the ambush, demonstrated the catch and arranged a shared return of the prey. Your warrior ceremony is the next separate step.",
            objective_feedback={
                "safety": "stops you before entering a cramped tunnel. Choose an ambush position you can leave freely before another assessment."
            },
            practice_advice="Practise quiet positioning, checking your own way out and asking for help with prey too awkward to carry alone.",
            stages=[
                stage(
                    "watch",
                    "The rabbit leaves its shelter",
                    "A rabbit emerges and starts feeding beyond its hole. You can see its likely route back, while your assigned observers keep their distance.",
                    option(
                        "watch",
                        "Watch the return route and check the wind",
                        "You watched the rabbit’s route and checked the breeze.",
                        changes={"approach": 2, "judgment": 1},
                    ),
                    option(
                        "follow",
                        "Follow directly behind it without checking the breeze",
                        "You followed the rabbit without first checking the wind.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "position",
                    "Room for the hunter",
                    "The mouth of the hole offers concealment, but deeper ground is narrow. A low patch beside the entrance also covers part of the return route.",
                    option(
                        "entrance",
                        "Check the roomy entrance, then wait where you can back out",
                        "You checked that the entrance had room to move and waited with a clear way back out.",
                        changes={"approach": 1, "safety": 1, "judgment": 1},
                    ),
                    option(
                        "outside",
                        "Stay in the low growth across the rabbit’s return line",
                        "You chose cover outside the hole, with room to turn and leave.",
                        changes={"approach": 1, "safety": 1, "judgment": 1},
                    ),
                    option(
                        "deep",
                        "Push deeper into the cramped tunnel without checking your way out",
                        "The assessor stopped you before you entered ground too cramped for a safe retreat.",
                        changes={"safety": -2},
                        ends=True,
                    ),
                ),
                stage(
                    "ambush",
                    "The rabbit returns",
                    "You hear the rabbit approaching along its return line. The opening you chose is close enough for a short interception.",
                    option(
                        "wait",
                        "Keep still and intercept only when it reaches your opening",
                        "You waited for the rabbit to reach your chosen interception point.",
                        check=catch(
                            "burrow_rabbit",
                            "rabbit",
                            "HUNTER",
                            0.58,
                            "approach",
                            "judgment",
                        ),
                    ),
                    option(
                        "early",
                        "Leave your hiding place before it reaches the opening",
                        "You left concealment early and tried to close the remaining gap.",
                        check=catch(
                            "burrow_rabbit", "rabbit", "HUNTER", 0.34, "approach"
                        ),
                    ),
                ),
                stage(
                    "return_prey",
                    "Getting the catch home",
                    "The rabbit is too awkward for a comfortable solo carry. {helper} and {assessor} are present, and there is room to bring it out along the surface route.",
                    option(
                        "share",
                        "Ask the assigned adults to share the carry while you lead the route",
                        "You asked the assigned adults to share the carry and led them along the agreed return route.",
                        changes={"prey_return": 1, "helper_aid": 1, "teamwork": 1},
                    ),
                    option(
                        "help",
                        "Help your partner move it in short stages, with rests",
                        "You and your assigned partner moved the rabbit along the surface route in short stages, with rests.",
                        changes={"prey_return": 1, "helper_aid": 1, "teamwork": 1},
                    ),
                    when=dict(check="burrow_rabbit", success=True),
                ),
                stage(
                    "review",
                    "Explain the plan",
                    "{assessor} asks what you learned about the wind, your own space to move and the return of the prey.",
                    option(
                        "account",
                        "Explain the position and what happened",
                        "You explained the chosen position and the actual outcome.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "boast",
                        "Claim the catch alone proves every decision was right",
                        "You claimed that a catch alone proved every decision was right.",
                        changes={"judgment": -2},
                    ),
                ),
            ],
        ),
    }
