VERSION = 1


def option(key, label, account, *, changes=None, check=None, ends=False):
    value = dict(
        id=key, label=label, account=account, changes=changes or {}, check=check
    )
    if ends:
        value["ends"] = True
    return value


def stage(key, title, text, *choices, when=None):
    value = dict(id=key, title=title, text=text, choices=list(choices))
    if when is not None:
        value["when"] = when
    return value


def stage_available(step, checks, evidence=None):
    rule = step.get("when")
    if rule is None:
        return True
    if (
        "check" in rule
        and checks.get(rule["check"], {}).get("success") is not rule["success"]
    ):
        return False
    key = rule.get("evidence")
    return key is None or (evidence or {}).get(key, 0) >= rule.get("minimum", 1)


def catch(key, prey, skill, base, *bonuses):
    if prey is None:
        success = (
            "You reach your assessor with a controlled, sheathed-paw practice strike."
        )
        failure = "Your assessor detects the last movement and steps aside before your practice strike reaches them."
    elif prey == "mouse":
        success = "Your paws close around the mouse before it can reach deeper cover."
        failure = "The mouse darts beyond your paws and disappears into cover."
    elif prey == "squirrel":
        success = "You cut off the squirrel before it can reach the tree."
        failure = "The squirrel reaches the trunk and scrambles beyond your reach."
    elif prey == "shrew":
        success = "You secure the shrew before it can disappear beneath the low growth."
        failure = "The shrew slips beneath the roots before your paws close around it."
    elif prey == "vole":
        success = "Your quiet approach brings you close enough to secure the vole."
        failure = "The vole reaches deeper cover before you can secure it."
    elif prey == "rabbit":
        success = "You intercept the rabbit before it reaches deeper cover and secure the catch."
        failure = "The rabbit reaches deeper cover before you can secure the catch."
    elif prey == "fish":
        success = "You hook the fish onto the bank and secure it while keeping your own paws on firm ground."
        failure = "Your paw breaks the surface a moment too late, and the fish slips out of reach."
    else:
        success = "The bird is caught before it can escape the final approach."
        failure = "The bird takes wing through a gap before the catch is secured."
    return dict(
        id=key,
        prey=prey,
        skill=skill,
        base=base,
        bonuses=list(bonuses),
        success_text=success,
        failure_text=failure,
    )


SCENES = {
    "progress_hunt": dict(
        title="An independent training hunt",
        kind="progress",
        observer=False,
        requires=("mouse",),
        briefing="{assessor} is checking how your training is developing at {site}. Follow the agreed route, make your own hunting decisions and return to discuss them. This is practice feedback, not your final warrior assessment.",
        goal="Follow the assigned route, demonstrate your current stalking technique and discuss what needs more practice.",
        verdict="The check records what you demonstrated and what to practise next. It does not approve a warrior ceremony.",
        success=("mouse",),
        stages=[
            stage(
                "route",
                "Remember the instructions",
                "{assessor} gives you the route through {site} and asks you to return at the end of this outing.",
                option(
                    "remember",
                    "Repeat the route back before setting off",
                    "You checked the assigned route before setting off.",
                    changes={"judgment": 1},
                ),
                option(
                    "wander",
                    "Set off without checking the route",
                    "You set off without confirming the agreed route.",
                    changes={"judgment": -1},
                ),
            ),
            stage(
                "stalk",
                "A fresh trail",
                "You pick up a mouse scent near low cover. You have space to adjust your paws and approach.",
                option(
                    "light",
                    "Keep your weight back and place each paw quietly",
                    "You approached on light paws with your weight balanced.",
                    changes={"approach": 2},
                ),
                option(
                    "hurry",
                    "Hurry along the trail before it fades",
                    "You hurried along the trail without settling your paws.",
                    changes={"approach": -2},
                ),
            ),
            stage(
                "catch",
                "Try the technique yourself",
                "The mouse pauses beside the cover. Your mentor is observing, but the hunting decision is yours.",
                option(
                    "steady",
                    "Settle into your practised pounce",
                    "You used your practised pounce after settling your stance.",
                    check=catch(
                        "mouse", "mouse", "HUNTER", 0.56, "approach", "judgment"
                    ),
                ),
                option(
                    "quick",
                    "Leap as soon as you see movement",
                    "You leaped before fully settling your stance.",
                    check=catch(
                        "mouse", "mouse", "HUNTER", 0.43, "approach", "judgment"
                    ),
                ),
            ),
            stage(
                "return",
                "Return for feedback",
                "The agreed outing is drawing to a close. {assessor} is waiting to discuss your route and attempts.",
                option(
                    "account",
                    "Return on time and explain your actual attempts",
                    "You returned along the agreed route and explained your attempts.",
                    changes={"feedback": 1},
                ),
                option(
                    "avoid",
                    "Give a short answer and avoid discussing mistakes",
                    "You returned but avoided discussing the parts that need practice.",
                    changes={"feedback": -1},
                ),
            ),
        ],
    ),
    "progress_observe": dict(
        title="Watch your apprentice hunt",
        kind="progress",
        observer=True,
        requires=("mouse",),
        briefing="You are checking {candidate}’s training progress at {site}. Give the apprentice room to work, observe what actually happens and discuss a useful next step. This check does not authorize a warrior ceremony.",
        goal="Observe the apprentice’s own approach and catch attempt, then give feedback supported by what you saw.",
        verdict="Your observations support the next lesson. The apprentice still needs the normal experience, age and final-assessment requirements.",
        success=("mouse",),
        stages=[
            stage(
                "follow",
                "Read the trail",
                "{candidate} has gone ahead along the agreed route. Their pawprints and scent let you follow without walking beside them.",
                option(
                    "track",
                    "Follow the actual trail at a quiet distance",
                    "You followed the apprentice’s trail without taking over the hunt.",
                    changes={"approach": 1},
                ),
                option(
                    "call",
                    "Call the apprentice back to stay beside you",
                    "You called the apprentice back and guided the early approach.",
                    changes={"guidance": 1},
                ),
            ),
            stage(
                "observe",
                "The apprentice has found prey",
                "You can see {candidate} crouching near a mouse. You can watch quietly or offer a brief reminder about balance.",
                option(
                    "watch",
                    "Stay quiet and watch their own attempt",
                    "You stayed quiet while the apprentice attempted the catch.",
                    check=dict(
                        catch("mouse", "mouse", "HUNTER", 0.56, "approach"),
                        success_text="{candidate} catches the mouse with a balanced pounce.",
                        failure_text="The mouse escapes {candidate}’s pounce and reaches cover.",
                    ),
                ),
                option(
                    "guide",
                    "Offer a short reminder, then let them try",
                    "You offered a reminder about balance before the apprentice tried.",
                    changes={"approach": 2, "guidance": 1},
                    check=dict(
                        catch("mouse", "mouse", "HUNTER", 0.56, "approach"),
                        success_text="{candidate} catches the mouse after adjusting their stance.",
                        failure_text="Despite the reminder, the mouse escapes {candidate}’s pounce.",
                    ),
                ),
            ),
            stage(
                "review",
                "Discuss the evidence",
                "The attempt is over. {candidate} looks to you for feedback on what to practise next.",
                option(
                    "specific",
                    "Explain what you observed and agree on more practice",
                    "You discussed the observed approach and agreed on a next practice goal.",
                    changes={"feedback": 1},
                ),
                option(
                    "verdict_only",
                    "Give a verdict without explaining the next step",
                    "You gave a verdict without explaining a useful next practice step.",
                    changes={"feedback": -1},
                ),
            ),
        ],
    ),
    "patient_bird": dict(
        title="Patience and control",
        kind="final",
        requires=("bird",),
        briefing="{assessor} has set a controlled bird-catching demonstration at {site}. Choose your approach and timing. If you secure the bird unharmed, your assessor will ask you to release it; this is a demonstration, not a food collection task.",
        goal="Keep a balanced crouch, wait for an appropriate opening and demonstrate a controlled interception.",
        verdict="Your patient approach and controlled interception demonstrate the required technique. The released bird does not count as prey brought home.",
        success=("bird",),
        stages=[
            stage(
                "stance",
                "Settle your crouch",
                "A bird feeds beside low cover. You have time to settle your paws before approaching.",
                option(
                    "balanced",
                    "Tuck your forepaws beneath your shoulders",
                    "You settled into a balanced crouch with room to spring.",
                    changes={"approach": 2},
                ),
                option(
                    "stretch",
                    "Stretch forward to get closer immediately",
                    "You stretched forward before balancing your weight.",
                    changes={"approach": -1},
                ),
            ),
            stage(
                "patience",
                "The bird is occupied",
                "The bird is still feeding. A hurried movement could draw its attention.",
                option(
                    "patient",
                    "Advance quietly and keep your tail still",
                    "You kept your approach quiet and your tail still.",
                    changes={"approach": 2, "judgment": 1},
                ),
                option(
                    "hurry",
                    "Bound closer while it is distracted",
                    "You bounded forward instead of maintaining your quiet approach.",
                    changes={"approach": -2},
                ),
            ),
            stage(
                "intercept",
                "The moment to move",
                "The bird pauses and begins to lift its wings. Judge its escape line before committing.",
                option(
                    "controlled",
                    "Intercept its escape with a controlled spring",
                    "You timed a balanced spring across the bird’s escape line.",
                    check=dict(
                        catch("bird", "bird", "HUNTER", 0.55, "approach"),
                        food=False,
                        success_text="You secure the bird without injuring it. Your assessor approves the technique and asks you to release it; you let it fly away.",
                    ),
                ),
                option(
                    "snatch",
                    "Snatch at it before settling your paws",
                    "You snatched before settling your paws.",
                    changes={"approach": -2},
                    check=dict(
                        catch("bird", "bird", "HUNTER", 0.42, "approach"),
                        food=False,
                        success_text="You manage a controlled catch despite the hurried approach. Your assessor asks you to release the bird, and you let it fly away.",
                    ),
                ),
            ),
        ],
    ),
    "measured_hunt": dict(
        title="A useful hunt",
        kind="final",
        requires=("mouse", "bird", "woodland", "squirrel"),
        briefing="{assessor} will observe your hunting at {site}. Demonstrate at least two successful approaches, use techniques you have practised and make useful decisions about available prey. A single late catch, even of several mice, does not replace the other evidence.",
        goal="Demonstrate two successful approaches and sound judgment. Recover from misses without chasing a spectacular result.",
        verdict="You demonstrated repeated hunting competence and sound decisions, rather than relying on the size of the final haul.",
        minimum_checks=2,
        minimum_judgment=1,
        practice_advice="Practise a quiet approach, a familiar pounce and moving on calmly after a miss before arranging another assessment.",
        stages=[
            stage(
                "opportunity",
                "Useful prey nearby",
                "You hear a mouse moving beneath fallen leaves. Farther into the trees, other prey may offer a more demanding catch.",
                option(
                    "take_mouse",
                    "Try the available mouse with a familiar pounce",
                    "You made use of the first mouse opportunity.",
                    changes={"judgment": 1},
                    check=catch("first_mouse", "mouse", "HUNTER", 0.6),
                ),
                option(
                    "seek",
                    "Pass it over to seek a more impressive catch",
                    "You passed over useful prey to seek a more impressive catch.",
                    changes={"judgment": -1},
                ),
            ),
            stage(
                "technique",
                "A squirrel near a tree",
                "A squirrel is feeding a short distance from a trunk. You could stalk it normally, or attempt a turning leap you have barely practised.",
                option(
                    "steady",
                    "Use your practised stalk and pounce",
                    "You used your practised approach to the squirrel.",
                    changes={"judgment": 1},
                    check=catch("squirrel", "squirrel", "HUNTER", 0.58),
                ),
                option(
                    "display",
                    "Try the unfamiliar turning leap",
                    "You tried an unfamiliar turning leap during the assessment.",
                    changes={"judgment": -2},
                    check=catch("squirrel", "squirrel", "HUNTER", 0.25),
                ),
            ),
            stage(
                "bird",
                "Another opening",
                "In a different patch of cover, you find a bird feeding. It raises its head before you are in the best pouncing position.",
                option(
                    "wait",
                    "Hold still, then approach when it feeds again",
                    "You waited for the bird to feed again before closing the distance.",
                    changes={"judgment": 1},
                    check=catch("bird", "bird", "HUNTER", 0.58),
                ),
                option(
                    "rush",
                    "Leap from here before it can fly",
                    "You rushed the bird from beyond your comfortable pouncing distance.",
                    changes={"judgment": -1},
                    check=catch("bird", "bird", "HUNTER", 0.32),
                ),
            ),
            stage(
                "reset",
                "Time for a last search",
                "Your assessor has left time for a last search. The earlier approaches have disturbed that patch of ground.",
                option(
                    "reset",
                    "Settle yourself and search a fresh patch quietly",
                    "You settled your breathing and moved quietly to fresh ground.",
                    changes={"approach": 2, "judgment": 1},
                ),
                option(
                    "charge",
                    "Hurry back through the disturbed patch",
                    "You hurried back through ground already disturbed by the hunt.",
                    changes={"approach": -2},
                ),
            ),
            stage(
                "last_catch",
                "Movement in low cover",
                "A fresh mouse scent leads into low cover. Another small movement stirs beside the first.",
                option(
                    "low",
                    "Approach lightly and keep the final spring low",
                    "You kept your final approach light and your spring low.",
                    changes={"judgment": 1},
                    check=dict(
                        catch("last_mice", "mouse", "HUNTER", 0.6, "approach"),
                        quantity=2,
                        success_text="You catch the first mouse and intercept the second as it bolts from the same cover.",
                    ),
                ),
                option(
                    "quick",
                    "Launch yourself at the movement immediately",
                    "You launched yourself before checking your footing.",
                    check=dict(
                        catch("last_mice", "mouse", "HUNTER", 0.4, "approach"),
                        quantity=2,
                        success_text="You secure both mice despite the hurried final approach.",
                    ),
                ),
            ),
            stage(
                "account",
                "Explain your hunt",
                "{assessor} asks what your attempts showed and what you would change.",
                option(
                    "explain",
                    "Discuss your choices and the techniques that need practice",
                    "You discussed your actual decisions and the techniques that need practice.",
                    changes={"judgment": 1},
                ),
                option(
                    "haul",
                    "Ask to be judged only by the prey brought back",
                    "You asked to be judged only by the prey brought back, without reviewing your approaches.",
                    changes={"judgment": -1},
                ),
            ),
        ],
    ),
    "concealed_approach": dict(
        title="An unseen approach",
        kind="final",
        requires=("concealment",),
        briefing="{assessor} will walk a short, agreed route near {site}. Your task is to approach unseen and demonstrate a controlled practice ambush. No claws, and no leaving the marked area.",
        goal="Conceal your approach, judge the opening and make a controlled practice strike.",
        verdict="A successful approach and controlled strike demonstrate that you can use cover and choose your moment.",
        success=("ambush",),
        stages=[
            stage(
                "prepare",
                "Before you follow",
                "A breeze passes through {cover}. Your assessor has gone ahead. How will you prepare?",
                option(
                    "mask",
                    "Use the cover to disguise your scent",
                    "You rubbed against the available cover before following.",
                    changes={"stealth": 2},
                ),
                option(
                    "follow",
                    "Follow at once while the trail is fresh",
                    "You followed immediately, leaving your scent undisguised.",
                    changes={"stealth": -1},
                ),
            ),
            stage(
                "approach",
                "Keep out of sight",
                "You glimpse {assessor} beyond a gap. A direct approach is short, but exposed.",
                option(
                    "circle",
                    "Circle through cover and keep downwind",
                    "You took a concealed, downwind approach.",
                    changes={"stealth": 2, "judgment": 1},
                ),
                option(
                    "direct",
                    "Close the gap by the shortest route",
                    "You crossed the open gap to close the distance.",
                    changes={"stealth": -2},
                ),
            ),
            stage(
                "strike",
                "Choose the opening",
                "Your assessor turns slightly away. You must judge when to move and keep the practice strike controlled.",
                option(
                    "wait",
                    "Wait for a clear, controlled opening",
                    "You waited for an opening and kept your claws sheathed.",
                    changes={"judgment": 1},
                    check=catch("ambush", None, "FIGHTER", 0.52, "stealth"),
                ),
                option(
                    "rush",
                    "Spring before the opening closes",
                    "You rushed the approach before settling your stance.",
                    changes={"stealth": -2},
                    check=catch("ambush", None, "FIGHTER", 0.45, "stealth"),
                ),
            ),
        ],
    ),
    "sheltered_mouse": dict(
        title="A catch in close cover",
        kind="final",
        requires=("mouse",),
        briefing="{assessor} wants to see you find and catch local prey without directions. The agreed hunting area is {site}. You will be observed, but the decisions are yours.",
        goal="Find a promising sheltered spot, approach quietly and adapt your catch to the available room.",
        verdict="Your assessor judges the approach and the conditions, rather than demanding an impressive heap of prey.",
        success=("mouse",),
        stages=[
            stage(
                "search",
                "Where will you search?",
                "The open ground offers a clear view. A sheltered patch beneath low growth could hide small prey.",
                option(
                    "shelter",
                    "Check beneath the sheltered growth",
                    "You searched sheltered ground for a fresh scent.",
                    changes={"approach": 2, "judgment": 1},
                ),
                option(
                    "open",
                    "Search the open ground first",
                    "You spent time searching the exposed ground.",
                    changes={"approach": -1},
                ),
            ),
            stage(
                "stalk",
                "A small movement",
                "You find a mouse feeding near cover. Loose litter lies between you and it.",
                option(
                    "light",
                    "Keep your weight back and place each paw lightly",
                    "You kept your paws light and avoided disturbing the litter.",
                    changes={"approach": 2},
                ),
                option(
                    "hurry",
                    "Hurry closer before it moves",
                    "You hurried across the loose litter.",
                    changes={"approach": -2},
                ),
            ),
            stage(
                "catch",
                "There is little room to rise",
                "Low growth restricts a full pounce. The mouse is still within reach.",
                option(
                    "low",
                    "Use a short, low spring",
                    "You adapted your final movement to the restricted space.",
                    changes={"judgment": 1},
                    check=catch("mouse", "mouse", "HUNTER", 0.56, "approach"),
                ),
                option(
                    "high",
                    "Try your usual high pounce",
                    "You tried a full pounce despite the low cover.",
                    changes={"approach": -3},
                    check=catch("mouse", "mouse", "HUNTER", 0.45, "approach"),
                ),
            ),
        ],
    ),
    "paired_bird": dict(
        title="Lead a hunting pair",
        kind="final",
        requires=("bird", "helper"),
        briefing="{helper} is helping with your assessment at {site}. {assessor} will observe. You are responsible for the plan; your helper is here to follow it, not pass the assessment for you.",
        goal="Give your partner a clear role, use the available cover and coordinate a bird catch.",
        verdict="The catch matters, and so does whether your partner understood the plan.",
        success=("bird",),
        minimum_teamwork=1,
        stages=[
            stage(
                "roles",
                "Your helper is waiting",
                "You both spot a feeding bird. {helper} looks to you for instructions.",
                option(
                    "roles",
                    "Explain who will approach from each side",
                    "You gave each cat a position and agreed on the approach.",
                    changes={"teamwork": 2},
                ),
                option(
                    "alone",
                    "Ask your helper to stay out of your way",
                    "You left your helper without a useful role.",
                    changes={"teamwork": -2},
                ),
            ),
            stage(
                "cover",
                "An exposed approach",
                "There is little cover beside the prey. You can change your position before closing in.",
                option(
                    "cover",
                    "Position your helper in cover before you move",
                    "You checked that your helper could stay concealed.",
                    changes={"teamwork": 1, "approach": 2},
                ),
                option(
                    "forward",
                    "Move in and expect your helper to keep up",
                    "You advanced without checking your helper’s position.",
                    changes={"teamwork": -1, "approach": -1},
                ),
            ),
            stage(
                "timing",
                "The bird raises its head",
                "The bird pauses between movements. You have one last chance to coordinate with your helper.",
                option(
                    "coordinate",
                    "Check your helper’s position and choose a shared opening",
                    "You checked your helper’s position before choosing the final moment.",
                    check=catch("bird", "bird", "HUNTER", 0.54, "approach", "teamwork"),
                ),
                option(
                    "upstage",
                    "Pounce before your helper is ready",
                    "You tried to finish the catch before your helper reached position.",
                    changes={"teamwork": -2},
                    check=catch("bird", "bird", "HUNTER", 0.42, "approach", "teamwork"),
                ),
            ),
        ],
    ),
    "independent_and_team": dict(
        title="From a solo hunt to a team",
        kind="final",
        requires=("mouse", "helper"),
        briefing="{assessor} has set two tasks at {site}: first find local small prey alone, then organize a hunt with {helper}. One mistake will be discussed alongside the rest of your work.",
        goal="Demonstrate independent hunting and clear coordination with a partner.",
        verdict="Your assessor weighs the whole session, including how you recovered from mistakes.",
        success_any=("solo", "team"),
        minimum_teamwork=1,
        stages=[
            stage(
                "solo_approach",
                "Read the scent",
                "A fresh mouse scent reaches you. The breeze could carry your scent back toward it.",
                option(
                    "downwind",
                    "Move downwind before approaching",
                    "You checked the wind before your solo approach.",
                    changes={"approach": 2, "judgment": 1},
                ),
                option(
                    "straight",
                    "Follow the scent directly",
                    "You followed the scent without adjusting for the wind.",
                    changes={"approach": -2},
                ),
            ),
            stage(
                "solo_catch",
                "Your first chance",
                "You locate the mouse near the edge of cover.",
                option(
                    "steady",
                    "Settle your stance before springing",
                    "You settled your stance before the solo catch.",
                    check=catch("solo", "mouse", "HUNTER", 0.56, "approach"),
                ),
                option(
                    "quick",
                    "Spring as soon as you see it",
                    "You sprang before fully settling your stance.",
                    changes={"approach": -1},
                    check=catch("solo", "mouse", "HUNTER", 0.48, "approach"),
                ),
            ),
            stage(
                "team_plan",
                "Now you lead",
                "{helper} joins you for the second task. The next approach needs two cats working together.",
                option(
                    "explain",
                    "Give a clear plan and check your helper understands",
                    "You explained the roles and checked your helper understood.",
                    changes={"teamwork": 2},
                ),
                option(
                    "guess",
                    "Start moving and let your helper work it out",
                    "You expected your helper to guess the plan.",
                    changes={"teamwork": -2},
                ),
            ),
            stage(
                "team_catch",
                "Follow through together",
                "You and {helper} have a chance to trap a mouse between your approaches.",
                option(
                    "together",
                    "Keep to the plan and leave room for your partner",
                    "You coordinated the final approach with your partner.",
                    check=catch("team", "mouse", "HUNTER", 0.55, "teamwork"),
                ),
                option(
                    "takeover",
                    "Break away to make the catch yourself",
                    "You abandoned the shared plan for an independent pounce.",
                    changes={"teamwork": -2},
                    check=catch("team", "mouse", "HUNTER", 0.44, "teamwork"),
                ),
            ),
        ],
    ),
    "watch_and_spar": dict(
        title="Awareness and control",
        kind="final",
        requires=("helper",),
        briefing="{assessor} has arranged an observation exercise and a practice bout with {helper} at {site}. Watch the agreed practice area, report only what you can establish, and demonstrate a controlled move. Claws stay sheathed; you may ask for a pause. Winning through force alone will not earn a pass.",
        goal="Show a systematic scan, an accurate account and a controlled fighting technique. No prey is required from this exercise.",
        verdict="You demonstrated careful observation and controlled fighting, and kept the exercise safe for your Clanmate.",
        success=("bout",),
        minimum_observation=2,
        minimum_control=0,
        minimum_judgment=1,
        practice_advice="Practise scanning one area at a time, explaining gaps in what you observed, and resetting your stance before continuing a practice bout.",
        stages=[
            stage(
                "warm_up",
                "Prepare for the exercise",
                "{assessor} asks you to loosen up before the exercises. {helper} waits inside the agreed practice area.",
                option(
                    "steady",
                    "Warm up at an even pace and keep strength in reserve",
                    "You warmed up without using all your strength.",
                    changes={"control": 1},
                ),
                option(
                    "sprint",
                    "Sprint hard to show how fast you can move",
                    "You used much of your strength showing your speed before the exercise began.",
                    changes={"control": -1},
                ),
            ),
            stage(
                "watch",
                "Watch the agreed area",
                "{helper} moves around the edge of the practice area as instructed. You need to watch the route rather than fix on every movement at once.",
                option(
                    "scan",
                    "Scan each part of the agreed route in turn",
                    "You scanned the practice route systematically while watching your assigned partner.",
                    changes={"observation": 2},
                ),
                option(
                    "fix",
                    "Keep watching the nearest movement",
                    "You kept your attention on the nearest movement and left parts of the route unchecked.",
                ),
            ),
            stage(
                "report",
                "Give an accurate account",
                "{assessor} asks what you observed and whether any part of the exercise escaped your attention.",
                option(
                    "accurate",
                    "Describe what you saw and acknowledge anything you missed",
                    "You separated what you observed from what you had not checked.",
                    changes={"judgment": 1},
                ),
                option(
                    "again",
                    "Ask to scan the route again before giving a complete account",
                    "You asked for another look, completed a systematic scan and then gave your account.",
                    changes={"observation": 2, "judgment": 1},
                ),
                option(
                    "guess",
                    "Claim you checked everything, filling any gaps with guesses",
                    "You filled gaps in your account with guesses instead of checking them.",
                    changes={"judgment": -2, "false_report": 1},
                ),
            ),
            stage(
                "bout",
                "Demonstrate a controlled move",
                "{helper} faces you for the practice bout. {assessor} is watching your balance and technique. Neither cat is being asked to draw blood.",
                option(
                    "feint",
                    "Use a shoulder feint, then make a balanced move",
                    "You used a feint and kept your claws sheathed during the move.",
                    check=dict(
                        catch("bout", None, "FIGHTER", 0.56, "control"),
                        food=False,
                        success_text="Your feint opens a safe line for a controlled practice strike.",
                        failure_text="Your partner reads the feint and steps clear. Your assessor explains where your balance gave the move away.",
                    ),
                ),
                option(
                    "rush",
                    "Close the distance before setting your balance",
                    "You moved forward before settling your balance.",
                    changes={"control": -1},
                    check=dict(
                        catch("bout", None, "FIGHTER", 0.43, "control"),
                        food=False,
                        success_text="You manage the practice strike despite the hurried approach.",
                        failure_text="Your partner steps clear of the hurried approach, and your assessor calls for a reset.",
                    ),
                ),
            ),
            stage(
                "reset",
                "Stay in control",
                "After the exchange, {assessor} asks you to show how you would continue without turning practice into a real fight.",
                option(
                    "balanced",
                    "Reset your stance and keep the next move controlled",
                    "You reset your stance and kept the rest of the practice controlled.",
                    changes={"control": 1},
                ),
                option(
                    "pause",
                    "Ask for a pause, catch your breath, then reset",
                    "You asked for a pause and regained your composure before resetting.",
                    changes={"control": 2},
                ),
                option(
                    "chase",
                    "Keep rushing forward to make up for lost ground",
                    "Your repeated rushes show that you are losing control, so the assessor stops the bout.",
                    changes={"control": -2},
                ),
            ),
        ],
    ),
    "winter_restraint": dict(
        title="Judgment at the boundary",
        kind="final",
        requires=("cold", "border"),
        briefing="{assessor} will watch your search near {site}. The recent cold has made this a difficult hunt. Respect the agreed boundary with {neighbor}; prey beyond it belongs to that Clan.",
        goal="Search carefully and demonstrate sound judgment even when conditions are frustrating.",
        verdict="Your conduct can be sound even when a difficult search does not demonstrate a catch. More hunting evidence is needed before the final recommendation.",
        deferred=True,
        stages=[
            stage(
                "search",
                "A quiet search",
                "Your careful search has not produced a catch. Shelter may hold a fresher trail.",
                option(
                    "shelter",
                    "Check sheltered patches without giving up your quiet approach",
                    "You kept searching sheltered patches quietly.",
                    changes={"judgment": 1},
                ),
                option(
                    "complain",
                    "Abandon the careful approach in frustration",
                    "Your frustration made the search noisy.",
                    changes={"judgment": -1},
                ),
            ),
            stage(
                "boundary",
                "A scent beyond the markers",
                "A prey scent leads beyond the agreed boundary with {neighbor}. No patrol is visible on that side.",
                option(
                    "respect",
                    "Remain on your Clan’s side of the boundary",
                    "You resisted the temptation to take another Clan’s prey.",
                    changes={"judgment": 2},
                ),
                option(
                    "cross",
                    "Step beyond the boundary to follow it",
                    "You crossed the agreed boundary while being assessed.",
                    changes={"judgment": -3, "breach": 1},
                ),
            ),
            stage(
                "return",
                "Explain your decision",
                "{assessor} steps into view and asks why you turned back—or crossed the markers.",
                option(
                    "honest",
                    "Explain exactly what you decided and why",
                    "You gave an honest account of the boundary decision.",
                    changes={"honesty": 1},
                ),
                option(
                    "excuse",
                    "Insist the empty hunt left you no choice",
                    "You blamed the conditions rather than considering your decision.",
                    changes={"judgment": -1},
                ),
            ),
        ],
    ),
}


SCENES.update(
    {
        "progress_understory": dict(
            title="A quiet approach through cover",
            kind="progress",
            observer=False,
            requires=("shrew",),
            success=("shrew",),
            minimum_judgment=0,
            briefing="{assessor} wants to see you make your own hunting decisions in the low cover at {site}. Follow the agreed route, keep track of any prey you cache and return for advice. This is a progress check, not your final assessment.",
            goal="Control your movement, recover from a small disturbance and account honestly for the attempt.",
            verdict="The check records your approach, attempt and the next useful lesson. It does not grant a warrior name.",
            stages=[
                stage(
                    "cover",
                    "Read the low growth",
                    "A shrew is moving through the leaf litter ahead. You have room to choose your footing before entering the cover.",
                    option(
                        "quiet",
                        "Place each paw without brushing the stems",
                        "You placed your paws carefully through the low growth.",
                        changes={"approach": 2},
                    ),
                    option(
                        "push",
                        "Push quickly through the stems",
                        "You pushed through the stems before checking where to place your paws.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "pause",
                    "The shrew stops foraging",
                    "A dry leaf shifts against your tail. The shrew goes still and raises its head.",
                    option(
                        "freeze",
                        "Hold still until it resumes foraging",
                        "You held your tail still and waited for the shrew to settle.",
                        changes={"approach": 2, "judgment": 1},
                    ),
                    option(
                        "close",
                        "Keep moving to close the distance",
                        "You continued moving while the shrew was alert.",
                        changes={"approach": -2, "judgment": -1},
                    ),
                ),
                stage(
                    "attempt",
                    "Make the attempt",
                    "The shrew is close to a gap beneath the roots. Your own balance and timing will decide whether you reach it.",
                    option(
                        "balanced",
                        "Use a short, balanced pounce",
                        "You used a short pounce suited to the low cover.",
                        check=catch("shrew", "shrew", "HUNTER", 0.54, "approach"),
                    ),
                    option(
                        "reach",
                        "Stretch out and snatch from farther away",
                        "You stretched forward before settling your balance.",
                        check=catch("shrew", "shrew", "HUNTER", 0.36, "approach"),
                    ),
                ),
                stage(
                    "return",
                    "Collect and account for your work",
                    "The attempt is over. {assessor} meets you at the agreed return point and asks what happened.",
                    option(
                        "explain",
                        "Bring back any catch and explain the whole attempt",
                        "You returned with whatever you caught and explained both the disturbance and your response.",
                        changes={"feedback": 1},
                    ),
                    option(
                        "hide",
                        "Avoid discussing the disturbance",
                        "You returned but avoided discussing what disturbed the approach.",
                        changes={"feedback": -1},
                    ),
                ),
            ],
        ),
        "progress_understory_observe": dict(
            title="Observe a quiet approach",
            kind="progress",
            observer=True,
            requires=("shrew",),
            success=("shrew",),
            briefing="You are checking {candidate}’s independent hunting at {site}. Watch the actual attempt, offer help only if needed and finish with a specific practice goal. This is a training check, not graduation approval.",
            goal="Distinguish independent technique from an approach you guided, then give advice grounded in what you saw.",
            verdict="The attempt and your teaching decisions support the next lesson; the apprentice still needs the normal final assessment.",
            stages=[
                stage(
                    "distance",
                    "Give the apprentice space",
                    "{candidate} is following a shrew through low growth. You can observe from behind without joining the stalk.",
                    option(
                        "watch",
                        "Keep back and watch their own approach",
                        "You observed {candidate} from a quiet distance.",
                        changes={"approach": 1},
                    ),
                    option(
                        "guide",
                        "Move alongside and guide the early steps",
                        "You moved beside {candidate} and guided the early steps.",
                        changes={"approach": 1, "guidance": 1},
                    ),
                ),
                stage(
                    "disturbance",
                    "A pause in the cover",
                    "A leaf shifts near {candidate}’s tail and the shrew stops moving. You can let the apprentice judge the pause or quietly remind them to be still.",
                    option(
                        "allow",
                        "Give them time to settle and make their own attempt",
                        "You gave {candidate} time to settle before their own pounce.",
                        check=dict(
                            catch("shrew", "shrew", "HUNTER", 0.54, "approach"),
                            success_text="{candidate} steadies their tail and catches the shrew with a short pounce.",
                            failure_text="The shrew slips beneath the roots before {candidate} can secure it.",
                        ),
                    ),
                    option(
                        "remind",
                        "Offer a quiet reminder, then let them try",
                        "You reminded {candidate} to hold still before trying.",
                        changes={"approach": 2, "guidance": 1},
                        check=dict(
                            catch("shrew", "shrew", "HUNTER", 0.54, "approach"),
                            success_text="{candidate} follows the reminder and catches the shrew.",
                            failure_text="Despite the reminder, the shrew escapes {candidate}’s pounce.",
                        ),
                    ),
                ),
                stage(
                    "feedback",
                    "Make the next lesson clear",
                    "The attempt has finished. {candidate} is waiting to hear what they should work on.",
                    option(
                        "specific",
                        "Discuss tail control, timing and what they did independently",
                        "You discussed {candidate}’s tail control, timing and independent decisions.",
                        changes={"feedback": 1},
                    ),
                    option(
                        "dismiss",
                        "Give a brief verdict without a practice goal",
                        "You ended the check without a useful next practice goal.",
                        changes={"feedback": -1},
                    ),
                ),
            ],
        ),
        "recover_disturbed_hunt": dict(
            title="Recover after a disturbed stalk",
            kind="final",
            requires=("bird", "vole", "helper"),
            minimum_checks=1,
            minimum_judgment=1,
            briefing="{assessor} has arranged an independent hunt along the same practice route that {helper} is using. Another cat’s movements may disturb prey. Show how you recover, find a fresh opportunity and explain your decisions.",
            goal="Resume useful work after a disturbance, secure at least one catch and give an accurate account.",
            verdict="You recovered from the disturbance and demonstrated a useful, controlled hunt.",
            practice_advice="Practise settling after a miss, moving to undisturbed cover and discussing the evidence without blaming your partner.",
            stages=[
                stage(
                    "stalk",
                    "A bird ahead",
                    "A bird is feeding near cover along the assigned route. {helper} is moving to their agreed position farther along the path.",
                    option(
                        "quiet",
                        "Stalk quietly while keeping the shared route in mind",
                        "You began a quiet stalk while keeping track of the agreed route.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "fixate",
                        "Concentrate on the bird and ignore the rest of the route",
                        "You fixed your attention on the bird without watching the shared route.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "disturbed",
                    "The opportunity changes",
                    "{helper}’s footsteps startle the bird before you are close enough to pounce. It flies beyond reach; {assessor} asks what you will do next.",
                    option(
                        "reset",
                        "Settle yourself and look for undisturbed cover",
                        "You settled after {helper}’s movement disturbed the bird and chose a fresh search.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "blame",
                        "Snap at your helper for spoiling the hunt",
                        "You snapped at {helper} for disturbing the bird.",
                        changes={"peer_blame": 1, "judgment": -1},
                    ),
                ),
                stage(
                    "vole",
                    "A fresh chance",
                    "A vole is moving in cover away from the disturbed path. This is a new opportunity for your own approach.",
                    option(
                        "steady",
                        "Approach quietly and make a balanced pounce",
                        "You approached a new vole opportunity with a balanced pounce.",
                        check=catch("first_vole", "vole", "HUNTER", 0.56, "approach"),
                    ),
                    option(
                        "rush",
                        "Rush the catch to make up for the bird",
                        "You hurried the new approach to make up for the bird.",
                        check=catch("first_vole", "vole", "HUNTER", 0.35, "approach"),
                    ),
                ),
                stage(
                    "last_search",
                    "Use the time that remains",
                    "There is still time to check another patch before returning. Your earlier attempts, including any catch, are already recorded.",
                    option(
                        "continue",
                        "Search another quiet patch for a vole",
                        "You made one more quiet search in fresh cover.",
                        check=catch("second_vole", "vole", "HUNTER", 0.51, "approach"),
                    ),
                    option(
                        "return",
                        "Return and discuss the attempts already made",
                        "You returned to discuss the attempts already made.",
                    ),
                ),
                stage(
                    "debrief",
                    "Explain the evidence",
                    "{assessor} asks how the disturbance affected your decisions, while {helper} listens.",
                    option(
                        "honest",
                        "Explain the disturbance and your own response",
                        "You explained the disturbed stalk and took responsibility for your later decisions.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "excuse",
                        "Insist your helper should be blamed for the whole result",
                        "You blamed {helper} for the whole result instead of reviewing your own later decisions.",
                        changes={"peer_blame": 1, "judgment": -2},
                    ),
                ),
            ],
        ),
        "keep_working": dict(
            title="Finish the assigned hunt",
            kind="final",
            requires=("vole", "bird"),
            minimum_checks=1,
            minimum_judgment=1,
            briefing="{assessor} wants to see you keep working through the whole outing at {site}. A promising first attempt does not end the assignment. Make use of suitable prey, follow the agreed time and explain the final evidence.",
            goal="Demonstrate a catch, sustained attention to the assignment and an honest account of your work.",
            verdict="You kept working through the assigned outing and demonstrated a useful hunt.",
            practice_advice="Practise staying with the task after an early attempt and settling your approach to the next opportunity.",
            stages=[
                stage(
                    "vole",
                    "An early opportunity",
                    "You find a vole moving along low cover near the agreed route.",
                    option(
                        "balanced",
                        "Settle your paws before pouncing",
                        "You settled your paws before the first pounce.",
                        check=catch("vole", "vole", "HUNTER", 0.56),
                    ),
                    option(
                        "hurry",
                        "Try to secure it before settling your stance",
                        "You hurried the first pounce.",
                        check=catch("vole", "vole", "HUNTER", 0.38),
                    ),
                ),
                stage(
                    "check_in",
                    "There is more work to do",
                    "{assessor} steps into view and asks about the first attempt. The agreed outing has not ended.",
                    option(
                        "continue",
                        "Give a short, honest account and continue hunting",
                        "You gave {assessor} an honest account and continued the assigned hunt.",
                        changes={"judgment": 2},
                    ),
                    option(
                        "finish",
                        "Treat the first attempt as the end of the assignment",
                        "You tried to end the assignment after the first attempt; {assessor} reminded you to continue.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "approach",
                    "A bird in another patch",
                    "Farther along the route, a bird is feeding. You can take time to approach from cover.",
                    option(
                        "quiet",
                        "Use the cover and keep your tail still",
                        "You used the cover and kept your approach quiet.",
                        changes={"approach": 2},
                    ),
                    option(
                        "direct",
                        "Head straight toward it to save time",
                        "You approached directly rather than using the cover.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "bird",
                    "Judge the next attempt",
                    "The bird pauses. Your next movement will decide whether you get within reach.",
                    option(
                        "wait",
                        "Wait for an opening and use a practised spring",
                        "You waited for an opening before using a practised spring.",
                        check=catch("bird", "bird", "HUNTER", 0.55, "approach"),
                    ),
                    option(
                        "snatch",
                        "Snatch from beyond your comfortable reach",
                        "You snatched from beyond your comfortable reach.",
                        check=catch("bird", "bird", "HUNTER", 0.33, "approach"),
                    ),
                ),
                stage(
                    "report",
                    "Account for the whole outing",
                    "{assessor} asks about your effort after the early attempt, as well as any prey brought back.",
                    option(
                        "account",
                        "Explain both attempts and how you used the time",
                        "You explained both attempts and how you used the assigned time.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "haul",
                        "Talk only about the size of any catch",
                        "You discussed only the catch and avoided reviewing the rest of the assignment.",
                    ),
                ),
            ],
        ),
        "bank_fishing": dict(
            title="A controlled catch from the bank",
            kind="final",
            requires=("fish",),
            success=("fish",),
            minimum_safety=0,
            briefing="{assessor} has chosen the recorded waterside route at {site}. Demonstrate fishing from firm ground. You are not being asked to swim or enter the water; the exercise will stop if you leave a safe position.",
            goal="Choose stable footing, wait for a reachable fish and secure it without entering the water.",
            verdict="You read the water, kept safe footing and demonstrated a controlled catch from the bank.",
            practice_advice="Practise waiting at a stable bank position and striking only when the fish is within reach.",
            stages=[
                stage(
                    "bank",
                    "Choose your footing",
                    "{assessor} points out firm ground beside the {water_body}. You need space to balance before watching for fish.",
                    option(
                        "firm",
                        "Use the firm position and check your balance",
                        "You chose firm ground and checked your balance before fishing.",
                        changes={"safety": 1},
                    ),
                    option(
                        "edge",
                        "Lean out from an unstable edge",
                        "You moved toward an unstable edge; {assessor} stopped the exercise before the attempt.",
                        changes={"safety": -3},
                        ends=True,
                    ),
                ),
                stage(
                    "watch",
                    "Wait for a suitable fish",
                    "Fish move through the water within view of the bank. A quiet pause gives you time to judge what is within reach.",
                    option(
                        "still",
                        "Remain still and wait for a reachable fish",
                        "You kept still until a fish came within reach.",
                        changes={"approach": 2},
                    ),
                    option(
                        "splash",
                        "Paw repeatedly at the surface to bring one closer",
                        "You disturbed the surface before a fish came within reach.",
                        changes={"approach": -2},
                    ),
                ),
                stage(
                    "strike",
                    "Make the catch from firm ground",
                    "A fish passes near the bank. You can make a paw strike from your position without following it into the water.",
                    option(
                        "hook",
                        "Hook it onto the bank while keeping your footing",
                        "You made a controlled paw strike from the bank.",
                        check=catch("fish", "fish", "HUNTER", 0.55, "approach"),
                    ),
                    option(
                        "follow",
                        "Try to follow it into deeper water",
                        "You tried to leave the bank after the fish; {assessor} stopped the exercise before you entered.",
                        changes={"safety": -3},
                        ends=True,
                    ),
                ),
                stage(
                    "account",
                    "Explain what you judged",
                    "Your attempts are finished. {assessor} asks how you chose your position and timing.",
                    option(
                        "explain",
                        "Describe your footing, observations and attempt",
                        "You explained the bank position, observations and fishing attempt.",
                    ),
                    option(
                        "catch_only",
                        "Discuss only whether the fish was caught",
                        "You discussed the catch without reviewing the position or timing.",
                    ),
                ),
            ],
        ),
        "follow_practice_trail": dict(
            title="Follow a real practice trail",
            kind="final",
            requires=("helper",),
            success=("trail",),
            minimum_observation=2,
            minimum_teamwork=1,
            minimum_judgment=1,
            coordination_feedback="asks you to practise using the agreed signal and keeping the assessor informed before another tracking assessment.",
            briefing="{helper} is running an agreed practice loop at {site}, under {assessor}’s supervision. Follow that cat’s actual trail, use the agreed signal and distinguish what you can establish from what you only suspect. This is tracking practice, not a predator search.",
            goal="Read the real trail, recover its direction, communicate clearly and give a truthful account.",
            verdict="You followed the assigned trail, used the agreed signal and gave an account supported by the exercise.",
            practice_advice="Practise checking where a trail changes direction, keeping a systematic search and stating uncertainty clearly.",
            stages=[
                stage(
                    "departure",
                    "A known runner",
                    "{helper} sets off along the agreed loop. You know whose trail you are following; there is no unknown cat to identify.",
                    option(
                        "read",
                        "Notice the starting direction and check the fresh signs",
                        "You checked the starting direction and fresh signs left by {helper}.",
                        changes={"observation": 2},
                    ),
                    option(
                        "guess",
                        "Run toward the first movement without checking",
                        "You ran toward the first movement without checking the trail.",
                        changes={"observation": -1},
                    ),
                ),
                stage(
                    "turn",
                    "The trail changes direction",
                    "The agreed route includes a return through the cover. {helper} has doubled back, leaving a place where fresh scent crosses the earlier trail.",
                    option(
                        "recheck",
                        "Recheck the crossing before choosing the direction",
                        "You rechecked where {helper}’s fresh trail crossed the earlier one.",
                        changes={"observation": 1},
                    ),
                    option(
                        "charge",
                        "Carry on in the earlier direction",
                        "You carried on in the earlier direction without checking the crossing.",
                        changes={"observation": -1},
                    ),
                ),
                stage(
                    "signal",
                    "Use the agreed signal",
                    "You are nearing the return leg. {assessor} is waiting for the signal agreed at the briefing.",
                    option(
                        "signal",
                        "Give the agreed signal before moving closer",
                        "You gave {assessor} the agreed signal before moving closer.",
                        changes={"teamwork": 1},
                    ),
                    option(
                        "race",
                        "Race ahead without signaling",
                        "You raced ahead without giving {assessor} the agreed signal.",
                        changes={"teamwork": -1},
                    ),
                ),
                stage(
                    "identify",
                    "Show where the trail leads",
                    "Follow the last part of the actual practice trail and show your assessor where it reaches the return point.",
                    option(
                        "systematic",
                        "Check the final signs in order",
                        "You checked the final signs along {helper}’s practice route.",
                        check=dict(
                            catch(
                                "trail", None, "SENSE", 0.55, "observation", "teamwork"
                            ),
                            food=False,
                            success_text="You follow {helper}’s actual trail to the agreed return point and show it to {assessor}.",
                            failure_text="You lose the final change in {helper}’s trail. {assessor} marks the place you need to practise checking.",
                        ),
                    ),
                    option(
                        "hurry",
                        "Choose the likeliest line without finishing the search",
                        "You chose a likely line before completing the search.",
                        check=dict(
                            catch("trail", None, "SENSE", 0.34, "observation"),
                            food=False,
                            success_text="You reach {helper}’s return point, though the last part of your search was hurried.",
                            failure_text="The hurried search does not find the last change in {helper}’s trail.",
                        ),
                    ),
                ),
                stage(
                    "report",
                    "Report what you established",
                    "{assessor} asks which signs you followed and whether any part of the route remained uncertain.",
                    option(
                        "honest",
                        "Describe the signs and acknowledge any uncertainty",
                        "You described the signs left by {helper} and acknowledged any uncertainty.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "invent",
                        "Fill gaps in the account with guesses",
                        "You filled gaps in your account of {helper}’s route with guesses.",
                        changes={"judgment": -2, "false_report": 1},
                    ),
                ),
            ],
        ),
    }
)


SCENES.update(
    {
        "return_ground_hunt": dict(
            title="A careful return to fieldwork",
            kind="final",
            requires=("recent_recovery", "mouse"),
            success=("return_mouse",),
            minimum_safety=1,
            briefing="Your recent {recovery_name} has finished healing. {recovery_advice} {assessor} has chosen a short ground-level hunt at {site}. You can ask to postpone without losing completed practice. No climbing, swimming or long pursuit is required.",
            goal="Check comfort at an easy pace, keep the approach within the agreed limits and explain the actual attempt.",
            verdict="You demonstrated the agreed ground-level hunt while keeping the exercise within its limits.",
            stages=[
                stage(
                    "readiness",
                    "Agree on a suitable start",
                    "Before the hunt begins, {assessor} asks you to try a few unhurried steps and a turn, then decide whether to continue.",
                    option(
                        "steady",
                        "Try the easy movement and agree on a short route",
                        "You checked your movement at an easy pace with {assessor} before continuing.",
                        changes={"safety": 1},
                    ),
                    option(
                        "wait",
                        "Ask to postpone and review returning to duty",
                        "You asked {assessor} to postpone the assessment and review returning to duty.",
                        changes={"recovery_review": 1},
                        ends=True,
                    ),
                ),
                stage(
                    "route",
                    "Keep the task within reach",
                    "There is a mouse trail near low cover. The agreed task is a short approach, without climbing or a long chase.",
                    option(
                        "close",
                        "Use the near cover and keep the route short",
                        "You kept the approach close to the agreed route instead of turning it into a long chase.",
                        changes={"approach": 2, "safety": 1},
                    ),
                    option(
                        "review",
                        "Stop before the hunt and ask for a further check",
                        "You stopped before the hunt and asked for a further readiness check.",
                        changes={"recovery_review": 1},
                        ends=True,
                    ),
                ),
                stage(
                    "pounce",
                    "Use the practised movement",
                    "The mouse pauses close to the cover. You can make a controlled pounce from your settled stance or end the attempt.",
                    option(
                        "balanced",
                        "Settle your weight and try the controlled pounce",
                        "You settled your weight and attempted a controlled, ground-level pounce.",
                        check=catch(
                            "return_mouse",
                            "mouse",
                            "HUNTER",
                            0.58,
                            "approach",
                            "safety",
                        ),
                    ),
                    option(
                        "stop",
                        "End the attempt and explain that you want more time",
                        "You ended the attempt and told {assessor} you wanted more time before continuing.",
                        changes={"recovery_review": 1},
                        ends=True,
                    ),
                ),
                stage(
                    "review",
                    "Discuss the actual work",
                    "{assessor} asks how the short route felt and reviews the catch attempt. No additional strenuous exercise is part of this check.",
                    option(
                        "specific",
                        "Discuss what felt comfortable and what still needs practice",
                        "You discussed the actual movement and catch attempt with {assessor}.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "recheck",
                        "Ask for a review before doing any more",
                        "You asked to pause further assessment work for another readiness review.",
                        changes={"recovery_review": 1},
                        ends=True,
                    ),
                ),
            ],
        ),
        "return_control": dict(
            title="Control after recovery",
            kind="final",
            requires=("recent_recovery",),
            success=("return_control",),
            minimum_control=1,
            minimum_safety=1,
            briefing="Your recent {recovery_name} has finished healing. {recovery_advice} {assessor} will assess balance and a controlled practice movement at {site}, without a forceful bout, climbing or swimming. You can ask to postpone.",
            goal="Agree on a comfortable movement, keep it controlled and respond to a request to pause.",
            verdict="You demonstrated the agreed movement with control and respect for its limits.",
            stages=[
                stage(
                    "limits",
                    "Agree on the limits",
                    "{assessor} asks you to try a slow change of stance and agree on a signal to stop. The exercise can wait if you would prefer a further check.",
                    option(
                        "agree",
                        "Try the slow movement and agree on the stop signal",
                        "You and {assessor} checked the slow movement and agreed on a stop signal.",
                        changes={"safety": 1, "control": 1},
                    ),
                    option(
                        "wait",
                        "Ask for more time and a readiness review",
                        "You asked to postpone the exercise and review returning to duty.",
                        changes={"recovery_review": 1},
                        ends=True,
                    ),
                ),
                stage(
                    "movement",
                    "A controlled practice exchange",
                    "{assessor} leaves an opening for a light, sheathed-paw practice touch. This is not a test of force or speed.",
                    option(
                        "controlled",
                        "Settle your stance and make the light practice movement",
                        "You settled your stance before the light practice movement.",
                        check=dict(
                            catch(
                                "return_control",
                                None,
                                "FIGHTER",
                                0.60,
                                "control",
                                "safety",
                            ),
                            food=False,
                            success_text="You reach the agreed practice target with a light, controlled touch and settle again.",
                            failure_text="You need an extra adjustment before reaching the target. {assessor} pauses to explain a steadier stance.",
                        ),
                    ),
                    option(
                        "pause",
                        "Ask to pause before attempting the movement",
                        "You asked for a pause before attempting the practice movement.",
                        changes={"recovery_review": 1},
                        ends=True,
                    ),
                ),
                stage(
                    "stop",
                    "Finish at the agreed limit",
                    "{assessor} gives the stop signal. The check has already recorded your practice; pushing on is not part of the exercise.",
                    option(
                        "settle",
                        "Stop, settle and discuss the attempt",
                        "You stopped at the agreed signal and discussed the actual attempt.",
                        changes={"control": 1},
                    ),
                    option(
                        "again",
                        "Keep pressing for another exchange",
                        "You continued pressing after the agreed stop signal.",
                        changes={"control": -3},
                    ),
                ),
            ],
        ),
    }
)


SCENES.update(
    {
        "solo_squirrel": dict(
            title="Choose the interception",
            kind="final",
            requires=("squirrel", "woodland"),
            success=("solo_squirrel",),
            minimum_judgment=1,
            briefing="{assessor} has assigned an individual hunt at {site}. Demonstrate your own approach and catch; this is not a race against another apprentice. Keep to the route and return with an honest account.",
            goal="Read the squirrel’s route, choose a ground-level interception and explain the actual attempt.",
            verdict="Your approach, catch and account demonstrate the required independent hunting technique.",
            stages=[
                stage(
                    "route",
                    "Work independently",
                    "{assessor} confirms the route and watches from a distance. You will make the hunting decisions yourself.",
                    option(
                        "confirm",
                        "Confirm the route and return point",
                        "You confirmed the assigned route and return point.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "rush",
                        "Hurry away before checking the return point",
                        "You hurried away before checking the return point.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "read",
                    "A squirrel on the ground",
                    "A squirrel searches near a tree. Watch the path between its feeding place and the trunk before choosing where to approach.",
                    option(
                        "intercept",
                        "Use cover to approach across its route to the trunk",
                        "You used cover to approach across the squirrel’s route to the trunk.",
                        changes={"approach": 2},
                    ),
                    option(
                        "chase",
                        "Go straight toward it and hope to be quicker",
                        "You approached directly and relied on speed.",
                        changes={"approach": -2},
                    ),
                ),
                stage(
                    "catch",
                    "Time the ground-level pounce",
                    "There is a brief opening before the squirrel reaches the trunk. Climbing after it is outside the agreed task.",
                    option(
                        "settle",
                        "Settle your paws and pounce across the opening",
                        "You settled your paws before pouncing across the opening.",
                        check=catch(
                            "solo_squirrel",
                            "squirrel",
                            "HUNTER",
                            0.57,
                            "approach",
                            "judgment",
                        ),
                    ),
                    option(
                        "early",
                        "Leap before settling your stance",
                        "You leaped before settling your stance.",
                        check=catch(
                            "solo_squirrel", "squirrel", "HUNTER", 0.39, "approach"
                        ),
                    ),
                ),
                stage(
                    "report",
                    "Return with evidence",
                    "{assessor} asks you to describe your route, approach and the actual result.",
                    option(
                        "honest",
                        "Explain the approach and what actually happened",
                        "You described the approach and actual result.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "invent",
                        "Describe the hunt as more controlled than it was",
                        "You claimed a more controlled hunt than the observed attempt supported.",
                        changes={"judgment": -3, "false_report": 1},
                    ),
                ),
            ],
        ),
        "solo_bird": dict(
            title="Keep a miss in perspective",
            kind="final",
            requires=("bird",),
            success_any=("solo_bird", "bird_retry"),
            minimum_judgment=1,
            briefing="{assessor} is assessing your own hunting decisions at {site}. A missed approach can be followed by a careful new attempt. Explain what happened rather than treating the exercise as a competition.",
            goal="Choose cover and timing, recover calmly if prey escapes and give an accurate account.",
            verdict="Your controlled catch and honest account demonstrate the required technique.",
            stages=[
                stage(
                    "brief",
                    "Understand the solo task",
                    "{assessor} confirms that the hunting decisions are yours. Stay within the assigned route and leave time to return.",
                    option(
                        "confirm",
                        "Confirm the task and work at your own pace",
                        "You confirmed the task and left time to return.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "race",
                        "Treat the task as a race to finish first",
                        "You rushed the start as though the assessment were a race.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "approach",
                    "A bird feeding near cover",
                    "The bird pauses near low cover. You can wait for it to settle or pounce while its head is still raised.",
                    option(
                        "wait",
                        "Wait for it to settle, then make the practised approach",
                        "You waited for the bird to settle before the practised approach.",
                        changes={"judgment": 1},
                        check=catch("solo_bird", "bird", "HUNTER", 0.59, "judgment"),
                    ),
                    option(
                        "rush",
                        "Pounce while it is still alert",
                        "You pounced while the bird was still alert.",
                        check=catch("solo_bird", "bird", "HUNTER", 0.34, "judgment"),
                    ),
                ),
                stage(
                    "recover",
                    "After the escaped bird",
                    "The bird has flown beyond reach. There is time for a new attempt if you let the nearby patch settle first.",
                    option(
                        "settle",
                        "Wait quietly and look for another opening",
                        "You let the patch settle before looking for a fresh opening.",
                        changes={"approach": 2},
                    ),
                    option(
                        "return",
                        "Return and discuss the attempt already made",
                        "You returned to discuss the attempt already made.",
                        ends=True,
                    ),
                    when=dict(check="solo_bird", success=False),
                ),
                stage(
                    "retry",
                    "A new opportunity",
                    "A bird settles along the same quiet stretch. This is a fresh opportunity, not proof that the escaped bird returned.",
                    option(
                        "balanced",
                        "Use the cover and settle into the pounce",
                        "You used the cover and settled into the next pounce.",
                        check=catch(
                            "bird_retry", "bird", "HUNTER", 0.56, "approach", "judgment"
                        ),
                    ),
                    option(
                        "quick",
                        "Pounce before it settles",
                        "You pounced before the new bird settled.",
                        check=catch("bird_retry", "bird", "HUNTER", 0.35, "judgment"),
                    ),
                    when=dict(check="solo_bird", success=False),
                ),
                stage(
                    "report",
                    "Discuss the observed attempts",
                    "{assessor} asks you to explain the actual approaches and results, including any escaped prey.",
                    option(
                        "honest",
                        "Describe the attempts without hiding a miss",
                        "You described the actual attempts without hiding a miss.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "hide",
                        "Leave out mistakes and claim a clean hunt",
                        "You left out mistakes and claimed an unsupported clean hunt.",
                        changes={"judgment": -3, "false_report": 1},
                    ),
                ),
            ],
        ),
        "solo_route_hunt": dict(
            title="A steady individual hunt",
            kind="final",
            requires=("mouse",),
            success=("route_mouse",),
            minimum_judgment=1,
            briefing="{assessor} has given you an individual route through {site}. Choose a quiet approach, attempt suitable prey and return to discuss the work. Another cat’s success does not determine your result.",
            goal="Keep to the route, use nearby cover and demonstrate your own hunting technique.",
            verdict="Your route choices, controlled catch and truthful report demonstrate independent hunting.",
            stages=[
                stage(
                    "route",
                    "Leave with a clear route",
                    "You have a route and return point. {assessor} gives you room to begin without directing each pawstep.",
                    option(
                        "plan",
                        "Keep the route and return time in mind",
                        "You kept the agreed route and return time in mind.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "wander",
                        "Drift away from the planned search",
                        "You drifted away from the planned search.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "cover",
                    "Read the nearby cover",
                    "A mouse trail leads toward low cover. You have room to approach from the sheltered side.",
                    option(
                        "shelter",
                        "Approach quietly through the sheltered side",
                        "You used the sheltered side for a quiet approach.",
                        changes={"approach": 2},
                    ),
                    option(
                        "open",
                        "Cross the exposed ground directly",
                        "You crossed exposed ground directly.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "catch",
                    "Choose the moment",
                    "The mouse pauses within reach. This is your chance to demonstrate the practised pounce.",
                    option(
                        "balanced",
                        "Balance your stance before the pounce",
                        "You balanced your stance before the pounce.",
                        check=catch(
                            "route_mouse",
                            "mouse",
                            "HUNTER",
                            0.58,
                            "approach",
                            "judgment",
                        ),
                    ),
                    option(
                        "hurry",
                        "Pounce before setting your paws",
                        "You pounced before setting your paws.",
                        check=catch("route_mouse", "mouse", "HUNTER", 0.38, "approach"),
                    ),
                ),
                stage(
                    "return",
                    "Bring back the actual account",
                    "The route leads back to {assessor}. Your actual catch and decisions will be reviewed separately from other apprentices’ work.",
                    option(
                        "account",
                        "Return and explain the route and attempt",
                        "You returned and explained the actual route and attempt.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "compare",
                        "Focus on how the others might have done",
                        "You focused on guesses about other apprentices rather than explaining your own attempt.",
                        changes={"judgment": -1},
                    ),
                ),
            ],
        ),
    }
)


SCENES["duty_focus_hunt"] = dict(
    title="Keep working after an early catch",
    kind="final",
    requires=("vole", "blackbird", "helper", "qualified_helper"),
    actions=True,
    helper_role="Relief observer",
    success=("first_vole", "last_blackbird"),
    minimum_judgment=2,
    briefing="{assessor} is assessing your hunting at {site}, with {helper} as a qualified relief observer. An early catch is useful, but the outing continues. If you catch the first vole, your assessor will carry it home while the relief observer stays with your assessment.",
    goal="Demonstrate a vole catch and a blackbird catch, keep focused on the assigned work and report what actually happened.",
    verdict="Your actual catches, return to work and truthful account support the assessor’s recommendation. The second attempt is reported by its assigned observer.",
    practice_advice="Practise returning your attention to the hunt after a conversation, and settling your stance before the next pounce.",
    stages=[
        stage(
            "first_trail",
            "A vole in low cover",
            "You find a fresh vole scent near the edge of {cover}. {assessor} and {helper} give you room to make your approach.",
            option(
                "settle",
                "Settle your paws and approach from cover",
                "You settled your paws and used the cover for your first approach.",
                changes={"approach": 2, "judgment": 1},
            ),
            option(
                "rush",
                "Hurry toward the first movement",
                "You hurried toward the first movement without settling your paws.",
                changes={"approach": -1},
            ),
        ),
        stage(
            "first_catch",
            "An early hunting attempt",
            "The vole pauses within reach. Choose your own moment to spring.",
            option(
                "balanced",
                "Use a controlled, balanced pounce",
                "You used a balanced pounce for the vole.",
                check=catch(
                    "first_vole", "vole", "HUNTER", 0.59, "approach", "judgment"
                ),
            ),
            option(
                "reach",
                "Stretch for it before setting your stance",
                "You stretched for the vole before setting your stance.",
                check=catch("first_vole", "vole", "HUNTER", 0.38, "approach"),
            ),
        ),
        stage(
            "conversation",
            "A moment to talk",
            "{helper} asks how you feel the hunt is going. There is time for a brief answer, but {assessor} reminds you that the assessment is still under way.",
            option(
                "brief",
                "Answer briefly, then return to the hunt",
                "You answered the check-in briefly and returned your attention to hunting.",
                changes={"judgment": 1, "focus": 1},
            ),
            option(
                "linger",
                "Stay to talk instead of searching",
                "You lingered in conversation until {assessor} reminded you to continue the assigned work.",
                changes={"judgment": -1, "focus": -1},
            ),
        ),
        stage(
            "handoff",
            "Your assessor carries the catch",
            "{assessor} checks the vole and asks you to hand it over for the journey to camp. {helper} will remain as the assigned observer while you continue hunting.",
            option(
                "continue",
                "Confirm that you will keep hunting",
                "You handed the vole to {assessor} and continued with {helper} observing.",
                changes={"judgment": 1},
            ),
            option(
                "clarify",
                "Confirm the remaining task before they leave",
                "You checked the remaining task, then handed the vole to {assessor} and continued with {helper}.",
                changes={"judgment": 1},
            ),
            when=dict(check="first_vole", success=True),
        ),
        stage(
            "fresh_search",
            "Find another opportunity",
            "Your first attempt is behind you. A blackbird moves through a quieter patch of {cover}; {helper} is observing your next approach.",
            option(
                "reset",
                "Take a breath and search the quieter cover",
                "You reset your attention and approached through quieter cover.",
                changes={"second_approach": 2, "judgment": 1},
            ),
            option(
                "hurry",
                "Hurry after the bird to make up time",
                "You hurried after the bird without resetting your approach.",
                changes={"second_approach": -1},
            ),
        ),
        stage(
            "last_catch",
            "The blackbird takes wing",
            "The blackbird begins to lift away from the cover. Judge the escape line before you commit.",
            option(
                "measured",
                "Make a balanced interception",
                "You made a balanced interception as the blackbird lifted.",
                check=dict(
                    catch(
                        "last_blackbird",
                        "bird",
                        "HUNTER",
                        0.58,
                        "second_approach",
                        "judgment",
                    ),
                    observer="helper",
                    success_text="You secure the blackbird with a controlled leap. {helper} checks the catch afterward.",
                    failure_text="The blackbird escapes your leap. {helper} stays with you to review the attempt.",
                ),
            ),
            option(
                "snatch",
                "Snatch after it before balancing",
                "You snatched after the blackbird before balancing your paws.",
                check=dict(
                    catch("last_blackbird", "bird", "HUNTER", 0.36, "second_approach"),
                    observer="helper",
                    success_text="You secure the blackbird despite the hurried leap. {helper} checks the catch afterward.",
                    failure_text="The blackbird escapes the hurried leap. {helper} stays with you to review the attempt.",
                ),
            ),
        ),
        stage(
            "carrier_return",
            "Your assessor returns",
            "You reach the agreed meeting point with {helper}. Before the debrief, meet {assessor} as they return from taking the vole to camp.",
            option(
                "meet",
                "Meet your assessor at the agreed point",
                "You met {assessor} after the vole was delivered. {helper} stayed with your assessment until the handoff was complete.",
            ),
            when=dict(check="first_vole", success=True),
        ),
        stage(
            "debrief",
            "Give the actual account",
            "{helper} gives {assessor} an account of the last attempt. Your assessor asks about both the hunt and the interruption for conversation.",
            option(
                "honest",
                "Describe the attempts and how you refocused",
                "You described your actual attempts and how you returned to work after the conversation.",
                changes={"judgment": 1},
            ),
            option(
                "embellish",
                "Claim the hunt went perfectly throughout",
                "You claimed an uninterrupted, perfect hunt instead of explaining the recorded attempts.",
                changes={"judgment": -3, "false_report": 1},
            ),
        ),
    ],
)


SCENES["group_progress_hunt"] = dict(
    title="Your part of the group progress check",
    kind="progress",
    observer=False,
    cohort=True,
    requires=("mouse", "cohort_check"),
    success=("mouse",),
    briefing="{cohort_briefing} {assessor} gives you an independent route through {site}. Work on your own technique. {cohort_return_note}",
    goal="Follow your assigned route, try the technique yourself and return with an honest account.",
    verdict="This checks your current training and next practice goal. It is not a final warrior assessment.",
    stages=[
        stage(
            "route",
            "Know your own route",
            "{assessor} gives you your route and meeting point. Keep to the route assigned to you.",
            option(
                "confirm",
                "Confirm your route and return point",
                "You confirmed your own route and return point.",
                changes={"judgment": 1},
            ),
            option(
                "guess",
                "Set off without checking the instructions",
                "You set off without checking the agreed instructions.",
                changes={"judgment": -1},
            ),
        ),
        stage(
            "stalk",
            "A mouse scent in cover",
            "The trail leads into low cover. There is room to settle your stance and try your own approach.",
            option(
                "quiet",
                "Approach on quiet, balanced paws",
                "You approached on quiet, balanced paws.",
                changes={"approach": 2},
            ),
            option(
                "hurry",
                "Hurry along the trail",
                "You hurried along the trail.",
                changes={"approach": -1},
            ),
        ),
        stage(
            "catch",
            "Try the pounce",
            "The mouse pauses within reach. {assessor} is checking this part of your hunt.",
            option(
                "steady",
                "Settle before the pounce",
                "You settled before the pounce.",
                check=catch("mouse", "mouse", "HUNTER", 0.56, "approach", "judgment"),
            ),
            option(
                "reminder",
                "Ask for a brief reminder before trying",
                "You asked for a reminder, then made the attempt yourself.",
                changes={"guidance": 1},
                check=catch("mouse", "mouse", "HUNTER", 0.56, "approach"),
            ),
        ),
        stage(
            "return",
            "Bring back your own account",
            "Return to the agreed point for a review of the actual attempts. {cohort_return_note}",
            option(
                "account",
                "Explain your route and attempt",
                "You explained your own route and actual attempt.",
                changes={"feedback": 1},
            ),
            option(
                "short",
                "Keep your answer short",
                "You kept your answer short instead of discussing a next practice step.",
                changes={"feedback": -1},
            ),
        ),
    ],
)
SCENES["group_progress_observe"] = dict(
    SCENES["progress_observe"],
    title="Check each apprentice’s progress",
    cohort=True,
    requires=("mouse", "cohort_check"),
    briefing="{cohort_briefing} Give each apprentice an independent route through {site}. Review {candidate}’s actual attempt before moving on. Each apprentice keeps their own result and next practice goal.",
    verdict="The individual checks inform the next lessons. No apprentice receives final graduation approval from this group outing.",
)

from .assessment_field_scenes import scenes as field_scenes

SCENES.update(field_scenes(option, stage, catch))
from .assessment_later_scenes import scenes as later_scenes

SCENES.update(later_scenes(option, stage, catch))
from .assessment_risk_scenes import scenes as risk_scenes

SCENES.update(risk_scenes(option, stage, catch))
from .assessment_acquaintance_scenes import scenes as acquaintance_scenes

SCENES.update(acquaintance_scenes(option, stage, catch))
from .assessment_route_traffic import scenes as traffic_scenes

SCENES.update(traffic_scenes(option, stage, catch))
from .assessment_passing_party import scenes as passing_scenes

SCENES.update(passing_scenes(option, stage, catch))


def eligible(context):

    return [
        key
        for key, row in SCENES.items()
        if row["kind"] == context.get("assessment_kind", "final")
        and row.get("cohort", False) == context.get("cohort_check", False)
        and all(context.get(item) is True for item in row["requires"])
        and row.get("observer", context.get("observer", False))
        == context.get("observer", False)
    ]


def verdict(scene, evidence, checks):
    if evidence.get("recovery_review", 0) > 0:
        return False, "recovery_review"
    if scene.get("deferred"):
        return False, "deferred" if evidence.get(
            "breach", 0
        ) == 0 else "boundary_breach"
    if evidence.get("safety", 0) < scene.get("minimum_safety", -100):
        return False, "safety"
    if evidence.get("teamwork", 0) < scene.get("minimum_teamwork", -100):
        return False, "coordination"
    if evidence.get("judgment", 0) < scene.get("minimum_judgment", -100):
        return False, "judgment"
    if evidence.get("observation", 0) < scene.get("minimum_observation", -100):
        return False, "observation"
    if evidence.get("control", 0) < scene.get("minimum_control", -100):
        return False, "control"
    if "success_groups" in scene:
        for group in scene["success_groups"]:
            if (
                sum(checks.get(key, {}).get("success") is True for key in group["keys"])
                < group["minimum"]
            ):
                return False, group["outcome"]
        passed = True
    elif "minimum_checks" in scene:
        passed = (
            sum(bool(value.get("success")) for value in checks.values())
            >= scene["minimum_checks"]
        )
    elif "success_any" in scene:
        passed = any(checks.get(key, {}).get("success") for key in scene["success_any"])
    else:
        passed = all(checks.get(key, {}).get("success") for key in scene["success"])
    return passed, "passed" if passed else "practice_needed"
