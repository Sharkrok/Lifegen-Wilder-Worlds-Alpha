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
            "You tap your assessor’s shoulder with one paw, claws sheathed."
        )
        failure = "Your assessor spots the twitch of a paw and sidesteps your blow."
    elif prey == "mouse":
        success = "Your paws close around the mouse before it can reach deeper cover."
        failure = "The mouse darts beyond your paws and disappears into cover."
    elif prey == "squirrel":
        success = "You cut off the squirrel before it can reach the tree."
        failure = "The squirrel reaches the trunk and scrambles beyond your reach."
    elif prey == "shrew":
        success = "Your paws close over the shrew just as it dives beneath the leaves."
        failure = "The shrew slips beneath the roots before your paws close around it."
    elif prey == "vole":
        success = "You creep within a tail-length of the vole and catch it in one spring."
        failure = "The vole vanishes under the leaves. Your paws close on empty air."
    elif prey == "rabbit":
        success = "You cut across the rabbit’s path and catch it just short of cover."
        failure = "The rabbit slips past your outstretched paws and bolts into cover."
    elif prey == "fish":
        success = "With a flick of your paw you hook the fish out of the water and pin it to the bank."
        failure = "Your paw breaks the surface a moment too late, and the fish slips out of reach."
    else:
        success = "You spring and catch the bird as it spreads its wings."
        failure = "The bird slips through a gap and flutters out of reach."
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
        briefing="At {site}, {assessor} flicks an ear toward the trail. “You lead this time. I’ll keep back. When we get home, tell me which part you’d like to try again.”",
        goal="Follow the agreed path and stalk a mouse on your own.",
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
                "Time to spring",
                "The mouse pauses beside the cover. Behind you, your mentor goes very still.",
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
                "On the way home",
                "{assessor} falls into step beside you. “How did you get on? Tell me about the path you took.”",
                option(
                    "account",
                    "Get back on time and talk through the hunt",
                    "On the way back, you tell {assessor} how you crept up on the mouse, right down to where you put each paw.",
                    changes={"feedback": 1},
                ),
                option(
                    "avoid",
                    "Give a quick answer and skip what went wrong",
                    "“It went fine,” you mumble, quickening your pace.",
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
        briefing="At {site}, you hang back. Today it’s {candidate}’s turn to pick the path.",
        goal="Watch the stalk and pounce. Pick one thing to practise together next time.",
        verdict="Your observations support the next lesson. The apprentice still needs the normal experience, age and final-assessment requirements.",
        success=("mouse",),
        stages=[
            stage(
                "follow",
                "Read the trail",
                "A scuff in the dirt, a wisp of scent. You can follow {candidate} easily enough without breathing down their neck.",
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
                "Talk it over",
                "“Well?” {candidate} looks up at you. “What should I try next time?”",
                option(
                    "specific",
                    "Talk through the stalk and plan another lesson",
                    "You went over the stalk together and made a plan for the next lesson.",
                    changes={"feedback": 1},
                ),
                option(
                    "verdict_only",
                    "Say how it went and leave it at that",
                    "You said how the hunt went and left it at that.",
                    changes={"feedback": -1},
                ),
            ),
        ],
    ),
    "patient_bird": dict(
        title="Patience and control",
        kind="final",
        requires=("bird",),
        briefing="“Gently,” {assessor} murmurs as you reach {site}. “I want that bird to fly away when you’re done.”",
        goal="Wait for an opening. Catch the bird without hurting it, then let it go.",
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
                "The bird lifts its wings. Which way will it fly?",
                option(
                    "controlled",
                    "Spring into its path with your claws in",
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
        briefing="“Two good pounces,” says {assessor} at {site}. “You could catch a whole nest of mice in one leap and I’d still ask you to do it again.”",
        goal="Make at least two successful catches on separate attempts. Stick to moves you know.",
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
                    "You let the mouse go in hopes of catching something bigger.",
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
                        success_text="Even in your hurry, you manage to catch both mice.",
                    ),
                ),
            ),
            stage(
                "account",
                "Explain your hunt",
                "“If you could try one of those pounces again,” {assessor} asks, “which would you pick? What would you change?”",
                option(
                    "explain",
                    "Pick a pounce you’d like to try again",
                    "You picked out the parts of the hunt you’d like to try again.",
                    changes={"judgment": 1},
                ),
                option(
                    "haul",
                    "“Isn’t what I brought home enough?”",
                    "You asked why the prey you brought home wasn’t enough.",
                    changes={"judgment": -1},
                ),
            ),
        ],
    ),
    "concealed_approach": dict(
        title="An unseen approach",
        kind="final",
        requires=("concealment",),
        briefing="{assessor} sets off along the path near {site}. “Think you can creep up on me? Stay inside the marks. And mind those claws!”",
        goal="Get close without being spotted, then land a light blow with your claws sheathed.",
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
                "Your assessor turns away just a little. How close can you get before they turn back?",
                option(
                    "wait",
                    "Wait until you can land a light blow",
                    "You waited for an opening and kept your claws sheathed.",
                    changes={"judgment": 1},
                    check=catch("ambush", None, "FIGHTER", 0.52, "stealth"),
                ),
                option(
                    "rush",
                    "Spring before the opening closes",
                    "You spring before you’ve got your hind paws firmly under you.",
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
        briefing="At {site}, {assessor} settles down to watch. “Where would a mouse go for shelter around here? Show me.”",
        goal="Find cover and catch a mouse where there’s little room to spring.",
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
        briefing="“What’s the plan?” {helper} whispers. From a little way off, {assessor} watches the two of you size up the cover at {site}.",
        goal="Decide who goes where and catch a bird together.",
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
                    "You left your partner guessing where to go.",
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
                    "Wait until you’re both in position",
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
        briefing="“I want to see how you hunt on your own,” says {assessor} at {site}. “Then you’ll have {helper} with you, and you’ll be in charge.”",
        goal="Make one catch alone and lead your partner through a second catch.",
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
        briefing="“Keep your eyes open,” {assessor} tells you at {site}. “I’ll ask what you saw before you spar with {helper}. Claws in. Either of you can call a halt.”",
        goal="Check the whole area, say what you’re sure of and land a controlled blow.",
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
                "“Stretch your legs first,” {assessor} suggests. Across the clearing, {helper} waits for you.",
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
                "{helper} slips along the edge of the clearing. It’s tempting to follow every twitch of their tail. What else is moving?",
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
                "What did you see?",
                "“Walk me through it,” says {assessor}. “Was there anywhere you couldn’t see?”",
                option(
                    "accurate",
                    "Describe what you saw and acknowledge anything you missed",
                    "You said what you’d seen and pointed out where you hadn’t looked.",
                    changes={"judgment": 1},
                ),
                option(
                    "again",
                    "“Can I have another look first?”",
                    "You asked for another look, completed a systematic scan and then gave your account.",
                    changes={"observation": 2, "judgment": 1},
                ),
                option(
                    "guess",
                    "“I saw everything.” Fill in the gaps with guesses.",
                    "You filled gaps in your account with guesses instead of checking them.",
                    changes={"judgment": -2, "false_report": 1},
                ),
            ),
            stage(
                "bout",
                "Demonstrate a controlled move",
                "{helper} squares up to you. {assessor} glances down at your paws. “Nice and easy. Claws in.”",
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
                "“And if you had to start again from there?” {assessor} asks. “Show me.”",
                option(
                    "balanced",
                    "Steady your paws before the next move",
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
        briefing="The cold has driven most of the prey into hiding. Near {site}, {assessor} pauses. “Even if the only scent you find leads straight into {neighbor} territory, where do you stop?”",
        goal="Search the sheltered spots and stay on your side of the border. You can try again when the hunting improves.",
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
                "{assessor} steps out of cover. “I could smell it too. What went through your head at the border?”",
                option(
                    "honest",
                    "Explain what you did at the border and why",
                    "You gave an honest account of the boundary decision.",
                    changes={"honesty": 1},
                ),
                option(
                    "excuse",
                    "“What else could I do? There’s nothing out here!”",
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
            briefing="“I’ll meet you back here,” says {assessor}, nodding toward the low growth at {site}. “If you bury anything, remember where you put it.”",
            goal="Stay on the path. Watch how the shrew reacts to your pawsteps and tell your mentor how the hunt went.",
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
                    "There’s a gap beneath the roots, barely a whisker from the shrew’s nose.",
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
                    "Back through the undergrowth",
                    "“How was the hunting in there?” asks {assessor} when you meet again. “Did anything stir?”",
                    option(
                        "explain",
                        "Bring back any prey and tell the whole story",
                        "You returned with whatever you caught and explained both the disturbance and your response.",
                        changes={"feedback": 1},
                    ),
                    option(
                        "hide",
                        "Leave out the part about the leaf",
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
            briefing="{candidate} studies the tangle of stems at {site}. Do you offer a hint or keep quiet and see how the stalk unfolds?",
            goal="Let your apprentice try. Talk over what they did on their own and where they needed help.",
            verdict="The attempt and your teaching decisions support the next lesson; the apprentice still needs the normal final assessment.",
            stages=[
                stage(
                    "distance",
                    "Give the apprentice space",
                    "{candidate} is following a shrew through low growth. You can observe from behind without joining the stalk.",
                    option(
                        "watch",
                        "Keep back and watch their own approach",
                        "You hung back and watched {candidate}.",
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
                    "A question for you",
                    "“Was I quiet enough?” {candidate} asks. “I couldn’t tell.”",
                    option(
                        "specific",
                        "Talk about their tail and when to move",
                        "You discussed {candidate}’s tail control, timing and independent decisions.",
                        changes={"feedback": 1},
                    ),
                    option(
                        "dismiss",
                        "Give a quick answer and head back",
                        "You ended the lesson without saying what to try next.",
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
            briefing="“You’ll be sharing the trail with {helper} today,” {assessor} warns. “If the prey bolts, what will you do next?”",
            goal="Find another chance if the stalk goes wrong. Make at least one catch and explain how you did it.",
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
                    "There’s time for one more search. A little farther on, the leaves lie undisturbed.",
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
                    "After the disturbance",
                    "“What did you do once the prey stirred?” {assessor} asks. {helper} pricks up their ears.",
                    option(
                        "honest",
                        "Explain what startled the prey and what you did",
                        "You explained the disturbed stalk and took responsibility for your later decisions.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "excuse",
                        "Put all the blame on your helper",
                        "You said the whole thing was {helper}’s fault.",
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
            briefing="At {site}, {assessor} reminds you when to meet back up. “Even if you catch something on your first leap, there’ll still be time to hunt.”",
            goal="Make a catch, keep hunting until it’s time to return and tell your assessor how it went.",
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
                    "“How did that first stalk go?” {assessor} asks, stepping into view. “We’ve still got time.”",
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
                    "After the first stalk",
                    "“Take me through the rest of the hunt,” says {assessor}. “Where did you look next?”",
                    option(
                        "account",
                        "Talk through both stalks",
                        "You explained both attempts and how you used the assigned time.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "haul",
                        "Only talk about how much you caught",
                        "You’d only talk about how much prey you caught.",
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
            briefing="{assessor} tests the bank at {site} with one paw. “You can fish from here. The moment you leave firm ground, we’re done.”",
            goal="Keep your paws on the bank and hook a fish as it swims within reach.",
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
                    "Silver backs flash beneath the surface. One fish drifts closer to the bank.",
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
                    "A good fishing spot",
                    "{assessor} peers into the water. “Why pick this spot? And how did you know when to strike?”",
                    option(
                        "explain",
                        "Explain where you stood and when you struck",
                        "You explained the bank position, observations and fishing attempt.",
                    ),
                    option(
                        "catch_only",
                        "Just say whether you caught the fish",
                        "You only said whether you caught the fish.",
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
            briefing="{helper} has gone on ahead at {site}. “Let’s see if you can find that trail,” says {assessor}. “Remember the signal we agreed on.”",
            goal="Follow the scent through its turns. Signal before moving closer and be honest about any gaps in the trail.",
            verdict="You followed the assigned trail, used the agreed signal and gave an account supported by the exercise.",
            practice_advice="Practise checking where a trail changes direction, keeping a systematic search and stating uncertainty clearly.",
            stages=[
                stage(
                    "departure",
                    "A known runner",
                    "{helper} sets off at a trot. Soon the last flick of a tail disappears into cover, leaving you a fresh trail to follow.",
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
                    "The trail is leading back toward the start. {assessor} is waiting for your signal.",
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
                    "The trail bends one last time. Show your assessor where it comes out.",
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
                    "Reading the signs",
                    "“Which signs did you follow?” {assessor} asks. “Was there a stretch where you weren’t sure?”",
                    option(
                        "honest",
                        "Point out the signs and say where you weren’t sure",
                        "You described the signs left by {helper} and acknowledged any uncertainty.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "invent",
                        "Guess at the parts you missed",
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
            briefing="You’ve recovered from your recent {recovery_name}. {recovery_advice} At {site}, {assessor} suggests a short hunt. “We can leave it for another day if you need to.”",
            goal="Try an easy stalk on level ground. Skip the long chase and say how you feel. You keep any practice you finish.",
            verdict="You demonstrated the agreed ground-level hunt while keeping the exercise within its limits.",
            stages=[
                stage(
                    "readiness",
                    "Agree on a suitable start",
                    "“Take a few steps for me. Now turn,” says {assessor}. “How does that feel? Still want to go out?”",
                    option(
                        "steady",
                        "Try the easy movement and agree on a short route",
                        "You checked your movement at an easy pace with {assessor} before continuing.",
                        changes={"safety": 1},
                    ),
                    option(
                        "wait",
                        "Ask to postpone and review returning to duty",
                        "You told {assessor} you wanted to be sure you were fit before trying again.",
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
                        "You asked to make sure you’d healed before heading out.",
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
                    "How did it go?",
                    "“That’s plenty for today,” {assessor} says. “How did it feel to hunt again?”",
                    option(
                        "specific",
                        "Say what felt easy and what was hard",
                        "You told {assessor} how it felt to hunt again.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "recheck",
                        "Ask to see a medicine cat before trying again",
                        "You asked to see a medicine cat before trying again.",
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
            briefing="You’ve recovered from your recent {recovery_name}. {recovery_advice} “Easy does it,” says {assessor} at {site}. “We can always try another day.”",
            goal="Agree on a stop signal. Try one gentle move, stay balanced and pause as soon as either of you asks.",
            verdict="You demonstrated the agreed movement with control and respect for its limits.",
            stages=[
                stage(
                    "limits",
                    "Agree on the limits",
                    "“Try shifting your weight slowly,” says {assessor}. “What signal should we use if either of us needs to stop?”",
                    option(
                        "agree",
                        "Try the slow movement and agree on the stop signal",
                        "You and {assessor} checked the slow movement and agreed on a stop signal.",
                        changes={"safety": 1, "control": 1},
                    ),
                    option(
                        "wait",
                        "Ask for more time and a readiness review",
                        "You asked for more time to recover before going back to your duties.",
                        changes={"recovery_review": 1},
                        ends=True,
                    ),
                ),
                stage(
                    "movement",
                    "A controlled practice exchange",
                    "{assessor} leaves a small opening. A tap with a soft paw is all you need.",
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
                    "Time to stop",
                    "There’s the signal. {assessor} has called a halt.",
                    option(
                        "settle",
                        "Stop and talk about how that felt",
                        "You stopped at the signal and talked through the move.",
                        changes={"control": 1},
                    ),
                    option(
                        "again",
                        "Push for one more round",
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
            briefing="“Which tree would you run for if you were a squirrel?” {assessor} asks as you reach {site}.",
            goal="Stay on your route, catch a squirrel before it climbs and tell your assessor what happened.",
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
                    "Back at the meeting place",
                    "“Show me where you were when the squirrel ran,” says {assessor}. “What happened next?”",
                    option(
                        "honest",
                        "Show where you sprang and say how it went",
                        "You showed where you started the chase and where it ended.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "invent",
                        "Make it sound easier than it was",
                        "You made the chase sound easier than it was.",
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
            briefing="At {site}, {assessor} pauses beside you. “Even the best hunter misses sometimes. Take your time.”",
            goal="Use cover to catch a bird. If it flies off, look for a second chance. Tell your assessor how it went.",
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
                    "Back together",
                    "“Tell me about the birds,” says {assessor}. “I want to hear about the ones that got away, too.”",
                    option(
                        "honest",
                        "Tell the whole story, misses and all",
                        "You told the whole story, even the parts you’d rather forget.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "hide",
                        "“It all went perfectly.”",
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
            briefing="“You’ve got the trail at {site} to yourself,” says {assessor}. “I’ll meet you back here. I want to hear how you got on.”",
            goal="Follow your route, use the cover along it and catch a mouse on your own.",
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
                    "The mouse pauses within reach. You’ve practised this pounce dozens of times.",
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
                    "The path home",
                    "The path bends back toward {assessor}. “There you are. How was the hunting along that stretch?”",
                    option(
                        "account",
                        "Describe the path you took and the hunt",
                        "You came back and described your path and the hunt.",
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
    briefing="“If you catch the vole, I’ll carry it home,” {assessor} tells you at {site}. “Keep hunting. {helper} will stay with you until I get back.”",
    goal="Catch a vole and a blackbird. Keep an ear out for prey even while you’re talking, then give an honest account.",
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
            "“How’s the hunt going?” asks {helper}. “Keep your ears open while you chat,” {assessor} adds.",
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
            "Back with your assessor",
            "{helper} finishes telling {assessor} about the last stalk. “And what about that little chat?” your assessor asks. “How did you get back to hunting?”",
            option(
                "honest",
                "Say how you got back to hunting after the chat",
                "You explained how you turned your attention back to the hunt after the chat.",
                changes={"judgment": 1},
            ),
            option(
                "embellish",
                "“Nothing could’ve gone better.”",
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
    briefing="{cohort_briefing} “The trail by {site} is yours,” says {assessor}. {cohort_return_note}",
    goal="Follow your path, try stalking a mouse on your own and tell the group how it went.",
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
            "Your side of the story",
            "It’s time to head back to the meeting place. {cohort_return_note}",
            option(
                "account",
                "Describe where you went and how you hunted",
                "You traced your route and described the hunt.",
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
    briefing="{cohort_briefing} Give each apprentice a path near {site}. Watch {candidate} and talk through the hunt before moving on.",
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
