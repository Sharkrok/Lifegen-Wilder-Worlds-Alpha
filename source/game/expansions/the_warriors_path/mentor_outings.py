from html import escape
from copy import deepcopy
from wilder_worlds_core.ground_conditions import snapshot
from wilder_worlds_core.wildlife_patrols import environment
from . import activities, training


HUNTING = (
    (
        "read the wind",
        "checks the breeze before pointing out the fresh scent of {prey}",
        "keep your scent away from the {prey} and make a clean catch",
        "let your scent drift toward the {prey}; it escapes before you can reach it",
        "shows how to test the breeze while the group watches the {prey} move away",
    ),
    (
        "choose the pounce",
        "spots a {prey} and asks you to judge when it is within reach",
        "wait until the {prey} is close enough, then catch it with a controlled spring",
        "spring too soon; the {prey} is beyond your reach",
        "demonstrates the distance with a low practice spring, leaving the live {prey} alone",
    ),
    (
        "move quietly",
        "finds signs of a {prey} and asks you to approach without disturbing the cover",
        "place each paw carefully and catch the {prey} before it hears your approach",
        "brush against the cover; the {prey} hears you and darts away",
        "guides the group through the approach slowly after the {prey} has gone",
    ),
    (
        "follow the trail",
        "finds a fresh {prey} trail and waits for you to choose its direction",
        "follow the freshest scent and bring back the {prey}",
        "follow an older crossing scent and lose the {prey}",
        "compares the crossing scents with the group, explaining which one is freshest",
    ),
)
BORDER = (
    (
        "read the markers",
        "asks you to find where the Clan’s scent marks need renewing",
        "identify the faded marks and renew them with the group",
        "miss a faded marker; your mentor points it out before the group moves on",
        "walks the boundary with the group, showing how fresh and old markers differ",
    ),
    (
        "recognize the boundary",
        "asks you to trace the boundary without crossing it",
        "keep to your Clan’s side and explain the landmarks correctly",
        "hesitate at a turn; your mentor stops the group and corrects your route",
        "takes the lead and explains the boundary’s turns while the group follows",
    ),
    (
        "report clearly",
        "asks what you would report about the route you have just walked",
        "give a clear account of where the group went and what you actually observed",
        "leave out part of the route; your mentor helps you put the account in order",
        "demonstrates a concise report, separating observations from guesses",
    ),
)
DRILLS = {
    "Sparring": (
        (
            "block a strike",
            "raises a sheathed paw and asks you to practise a block",
            "block the practice strike and regain your stance",
            "mistime the block; your mentor stops the exchange and helps you reset",
            "slows the movement down so the group can practise the block step by step",
        ),
        (
            "time a counter",
            "invites you to find an opening after a practice strike",
            "wait for the opening and land a controlled, sheathed counter",
            "rush the counter and leave your stance open; the exchange stops for advice",
            "demonstrates the opening with sheathed paws before the group repeats it",
        ),
    ),
    "Footwork": (
        (
            "keep your balance",
            "asks you to change direction while keeping a low, balanced stance",
            "turn smoothly without tangling your paws",
            "cross your paws on the turn and need to reset your stance",
            "walks through the turn slowly, showing where each paw belongs",
        ),
        (
            "recover your stance",
            "asks you to sidestep and settle before moving again",
            "sidestep cleanly and return to a balanced stance",
            "lean too far and have to take an extra step to recover",
            "shows the group how to recover balance before trying to move again",
        ),
    ),
    "Ambush": (
        (
            "choose your cover",
            "asks you to choose cover for a practice approach against the group",
            "stay concealed until your controlled practice pounce",
            "disturb the cover before reaching the practice target",
            "shows the group how the cover reveals a careless approach",
        ),
        (
            "watch your shadow",
            "asks you to approach without letting your movement give you away",
            "keep low and reach the practice target unseen",
            "let your movement show too soon; your mentor calls a halt and explains",
            "takes the group through the approach, pointing out exposed positions",
        ),
    ),
    "Brawling": (
        (
            "break a hold",
            "sets up a gentle practice hold and asks you to work free",
            "shift your weight and slip safely out of the hold",
            "push in the wrong direction; your mentor releases you and shows the correction",
            "demonstrates how to change leverage without using unsheathed claws",
        ),
        (
            "stay on your paws",
            "asks you to hold your balance through a controlled shoulder feint",
            "adjust your footing and stay upright through the feint",
            "lose your stance; your mentor stops before the movement becomes a tumble",
            "demonstrates the feint slowly so the group can practise its footing",
        ),
    ),
}
DRILL_CHOICES = {
    "Sparring": (
        (
            "Block the strike",
            "Watch the block first",
            "Offer a sheathed strike",
            "Demonstrate the block",
            "Watch my shoulder, then bring your paw across. Keep your claws in.",
            "{learner} meets your sheathed paw with a clean block. You let the exchange end and ask what gave the movement away.",
            "{learner} blocks too late. You stop the strike short, reset the stance and repeat it slowly together.",
            "You ask {learner} to offer a slow, sheathed strike, then show where a block meets it. The group repeats both roles.",
        ),
        (
            "Wait for the counter",
            "Watch the opening first",
            "Leave a safe opening",
            "Show a controlled counter",
            "Do not chase my first paw. Wait until I have to settle my weight.",
            "{learner} waits for your weight to shift and taps a controlled counter. You discuss the opening before changing roles.",
            "{learner} rushes into the first movement. You pause, point out the exposed stance and let the group try the sequence again.",
            "You move through a strike and counter at walking pace, showing {learner} where the opening appears. Everyone repeats it with sheathed paws.",
        ),
    ),
    "Footwork": (
        (
            "Turn in a low stance",
            "Watch the turn first",
            "Set a turning exercise",
            "Walk through the turn",
            "Stay low through the turn. Put each paw down before you move the next.",
            "{learner} turns without crossing paws. You change direction once more and let the group compare the two stances.",
            "{learner} crosses paws on the turn. You slow the exercise and work through the foot placement together.",
            "You walk the turn for {learner}, pausing at each paw placement. The group follows the same pattern before adding speed.",
        ),
        (
            "Sidestep and settle",
            "Watch the recovery first",
            "Ask for a sidestep",
            "Show how to reset",
            "Take one step aside, then find your balance before moving again.",
            "{learner} settles into a balanced stance after the sidestep. You add a small feint and let the group practise recovering again.",
            "{learner} leans too far and needs another step. You stop the feint and help find a steadier stance.",
            "You exaggerate a small lean, then show {learner} how to settle before the next movement. The group practises the recovery slowly.",
        ),
    ),
    "Ambush": (
        (
            "Approach through cover",
            "Inspect the cover first",
            "Choose a practice target",
            "Show the concealed route",
            "Choose what will hide you before you move. This is practice; stop your pounce short.",
            "{learner} stays hidden until the controlled practice pounce. You retrace the approach together and point out the cover that worked.",
            "The cover moves before {learner} reaches the target. You call a halt and compare a quieter approach together.",
            "You walk the edge of the cover with {learner}, showing where a moving pelt becomes visible. The group repeats a careful approach.",
        ),
        (
            "Keep your movement hidden",
            "Watch the exposed ground",
            "Watch the pupil approach",
            "Show the exposed positions",
            "Keep your movement below the cover. A flick of your tail can reveal you before you pounce.",
            "{learner} reaches the practice target without letting movement show above the cover. You compare the route with the more exposed ground nearby.",
            "{learner} moves above the edge of the cover. You stop the approach and show how a lower stance keeps the movement concealed.",
            "You show {learner} how a raised tail reveals a position, then take the group through a lower, sheltered approach.",
        ),
    ),
    "Brawling": (
        (
            "Shift out of the hold",
            "Watch the leverage first",
            "Offer a gentle hold",
            "Show the safe release",
            "Do not force against the hold. Shift your weight; I will let go as soon as you need me to.",
            "{learner} shifts weight and slips safely out of your gentle hold. You compare the movement from both sides before repeating it.",
            "{learner} pushes into the hold. You release immediately, explain the direction of the weight shift and practise it without pressure.",
            "You show {learner} the weight shift without tightening a hold. The group repeats the release slowly, keeping claws sheathed.",
        ),
        (
            "Balance through the feint",
            "Watch the shoulder feint",
            "Offer a shoulder feint",
            "Show the balancing step",
            "Watch my shoulder, but keep your weight over your own paws. We will keep this slow.",
            "{learner} adjusts the stance and stays upright through your controlled feint. You let the group practise the balancing step in turn.",
            "{learner} loses the stance. You stop before a tumble and work through the balancing step together.",
            "You make a slow shoulder feint, pausing to show {learner} how the supporting paws keep their balance. The group repeats the movement without impact.",
        ),
    ),
}
DRILLS["Climbing"] = (
    (
        "test a paw hold",
        "checks a low tree fork and asks you to test the bark before moving off the ground",
        "find a firm hold and settle your paws securely on the low fork",
        "reach before finding a firm hold; your mentor has you reset at the base of the tree",
        "shows how to test a hold on the low trunk, while you practise paw placement at its base",
    ),
    (
        "choose a short landing",
        "checks a short step between low forks and asks you to choose the landing before moving",
        "choose the broad nearby landing and settle with your paws beneath you",
        "shift your weight before choosing a landing; your mentor stops the attempt and resets the exercise",
        "demonstrates a short step between the low forks while you watch from the ground",
    ),
)
DRILL_CHOICES["Climbing"] = (
    (
        "Test the bark before moving",
        "Watch from the ground",
        "Let your pupil test a hold",
        "Show secure paw placement",
        "Try the bark with your paws before you move. We will stay low, and you can stop whenever you need to.",
        "{learner} checks the hold, then settles securely on the low fork. You let the group take turns while you watch each attempt.",
        "{learner} reaches before settling their paws. You stop the attempt at the base of the tree and practise finding a hold together.",
        "You show the paw placements on the low trunk. {learner} stays at the base and practises the movements without climbing.",
    ),
    (
        "Choose the broad nearby landing",
        "Watch the low step first",
        "Let your pupil choose the landing",
        "Demonstrate the low step",
        "Choose a landing within an easy step, then wait until the other cat is clear. There is no need to go higher today.",
        "{learner} chooses the broad nearby fork and makes a short, balanced step. You keep the other cats on the ground until the landing is clear.",
        "{learner} starts to shift their weight before choosing a landing. You stop the movement and reset without anyone falling.",
        "You demonstrate the short step and show where each paw lands. {learner} watches from the ground and practises the balance at the base.",
    ),
)
HERBS = (
    (
        "observe before picking",
        "asks you to describe the plants along this part of the route",
        "compare the plants carefully and explain which details need checking before anything is picked",
        "confuse two shapes; your mentor stops you and explains the difference before anything is picked",
        "shows the group how to compare leaves and stems without uprooting a plant",
    ),
    (
        "plan a careful harvest",
        "asks how you would gather supplies without stripping a patch bare",
        "explain how to leave roots and young growth undisturbed",
        "overlook the young growth; your mentor explains why the patch needs time to recover",
        "demonstrates how to inspect a patch and decide what must be left growing",
    ),
    (
        "check a supply bundle",
        "asks you to check the group’s carrying leaves before gathering anything",
        "sort the sound leaves from the damaged ones and prepare a secure bundle",
        "choose a torn leaf; your mentor shows where the bundle would come apart",
        "demonstrates how to fold a secure carrying bundle while the group practises",
    ),
)

PUBLIC_EXERCISES = {
    "keep your balance": "keep a balanced stance",
    "recover your stance": "recover a stable stance",
    "choose your cover": "choose suitable cover",
    "watch your shadow": "keep a shadow from revealing an approach",
    "stay on your paws": "stay upright through a feint",
}


def learners(row, owner):
    return [
        owner.all_cats[i]
        for i in row["participants"]
        if i in row["mentors"]
        and row["mentors"][i] in row["participants"]
        and activities.apprentice(owner.all_cats[i])
    ]


def context(patrol, row, owner, game, biome, camp):
    students = learners(row, owner)
    if not students:
        return None

    player = game.clan.your_cat
    learner = (
        player
        if player in students
        else next(
            (cat for cat in students if row["mentors"][cat.ID] == player.ID),
            students[0],
        )
    )
    mentor = owner.all_cats[row["mentors"][learner.ID]]
    site = row.get("destination", {}).get("name") or (
        "the training hollow" if row["kind"] == "training" else "the Clan’s territory"
    )
    ground = snapshot(game, row["group"], learner)
    weather = (
        "The ground is wet, so the group takes extra care with its footing."
        if ground["wet"]
        else "Snow covers the ground, so the group checks each step."
        if ground["snow"]
        else "The ground is frozen, so the group avoids slippery footing."
        if ground["frozen"]
        else ""
    )
    party = ", ".join(str(owner.all_cats[i].name) for i in row["participants"])
    role = (
        "learner"
        if game.clan.your_cat is learner
        else "mentor"
        if game.clan.your_cat is mentor
        else "observer"
    )
    return dict(
        mentor=mentor,
        learner=learner,
        students=students,
        site=site,
        weather=weather,
        party=party,
        role=role,
        habitat=environment(patrol, game, biome, camp),
    )


def records(patrol, row, owner, game, season, biome, camp):
    from .climbing import problem

    if blocked := problem(row, owner, game):
        raise activities.ActivityError(blocked)
    ctx = context(patrol, row, owner, game, biome, camp)
    if ctx is None:
        return None
    kind = row["kind"]
    scenes = (
        HUNTING
        if kind == "hunting"
        else BORDER
        if kind == "border"
        else HERBS
        if kind == "med"
        else DRILLS.get(row["focus"], ())
    )
    animals = ctx["habitat"]["prey"] if kind == "hunting" and ctx["habitat"] else [None]
    if kind == "hunting":
        animals = [animal for animal in animals if animal != "marmot"]
    if kind == "hunting" and not animals:
        raise activities.ActivityError(
            "There is no documented prey for this assigned hunting ground."
        )
    if not scenes:
        raise activities.ActivityError("This assigned lesson has no matching exercise.")
    result = []
    mentor, learner = ctx["mentor"], ctx["learner"]
    if kind == "med":
        from wilder_worlds_core.services import rank

        if rank(mentor) != "medicine cat":
            raise activities.ActivityError(
                "This herb lesson needs its qualified medicine-cat supervisor."
            )
    edge = learner.relationships.get(mentor.ID)
    feeling = (
        "You are comfortable asking for another explanation."
        if getattr(edge, "trust", 0) >= 25
        else "You keep your questions brief, still unsure how your mentor will respond."
        if getattr(edge, "trust", 0) < 0
        else ""
    )
    path = skill_path(row, game)
    from .lesson_outcomes import prepare

    ground = snapshot(game, row["group"], learner)
    preparation = {
        cat.ID: prepare(cat, owner.all_cats[row["mentors"][cat.ID]], path, ground)
        for cat in ctx["students"]
    }
    from .practice_requests import planned, exercise

    promise = planned(learner, mentor, row, game)
    chance = preparation[learner.ID]["threshold"]
    for animal in animals:
        for n, (label, opening, success, failure, demonstration) in enumerate(scenes):
            if promise and n != exercise(promise):
                continue
            values = dict(prey=animal)
            opening = opening.format(**values)
            success = success.format(**values)
            failure = failure.format(**values)
            demonstration = demonstration.format(**values)
            if ctx["role"] == "learner":
                intro = f"You accompany {mentor.name} to {ctx['site']} for {row['focus'].lower()}. {mentor.name} {opening}. {ctx['weather']} {feeling}"
                good = f"You {success}. {mentor.name} reviews your attempt with you before the group moves on."
                bad = f"You {failure}. You practise the corrected movement before continuing."
                decline = f"You ask {mentor.name} to demonstrate first. {mentor.name} {demonstration}. You repeat the lesson together."
                proceed = "Try the lesson"
                avoid = "Ask for a demonstration"
            elif ctx["role"] == "mentor":
                intro = f"You take {learner.name} to {ctx['site']} for {row['focus'].lower()}. The lesson is to {label}. {ctx['weather']}"
                good = f"You give {learner.name} room to try the lesson. The attempt goes well, and you discuss what worked before moving on."
                bad = f"You watch {learner.name} attempt the lesson, then stop to explain a mistake. {learner.name} practises the correction with you."
                decline = f"You demonstrate the lesson slowly for {learner.name}, then let the group practise each movement."
                proceed = "Let your pupil try"
                avoid = "Demonstrate it first"
            else:
                intro = f"{mentor.name} takes {learner.name} to {ctx['site']} for {row['focus'].lower()}. The lesson is to {label}. {ctx['weather']}"
                good = f"{learner.name} completes the lesson with {mentor.name} watching and giving advice."
                bad = f"{learner.name} needs another attempt. {mentor.name} explains the correction and the group practises it together."
                decline = f"{mentor.name} demonstrates the lesson before {learner.name} tries it."
                proceed = "Practise together"
                avoid = "Watch the demonstration"
            if kind == "training":
                (
                    try_pupil,
                    show_pupil,
                    try_mentor,
                    show_mentor,
                    spoken,
                    done,
                    corrected,
                    shown,
                ) = DRILL_CHOICES[row["focus"]][n]
                if ctx["role"] == "mentor":
                    intro = (
                        f"You take {learner.name} to {ctx['site']} for {row['focus'].lower()}. "
                        f"“{spoken}” you tell {learner.name}. {ctx['weather']}"
                    )
                    good, bad, decline = (
                        text.format(learner=str(learner.name))
                        for text in (done, corrected, shown)
                    )
                    proceed, avoid = try_mentor, show_mentor
                elif ctx["role"] == "learner":
                    proceed, avoid = try_pupil, show_pupil
                    if row["focus"] == "Climbing":
                        decline = f"You stay on the ground and ask {mentor.name} to demonstrate. {mentor.name} {demonstration}. You practise the movement at the base before the group continues."
                else:
                    proceed, avoid = "Practise: " + try_pupil.lower(), show_pupil

            if promise:
                intro = f"As agreed, {mentor.name} and {learner.name} work on how to {label}. " + intro
            if row.get("mentor_cover"):
                from .mentor_cover import describe

                intro = describe(row) + " " + intro
            intro += " The group is " + ctx["party"] + "."
            if kind == "hunting" and ctx["role"] == "learner":
                intro += (
                    " “You take the lead on this one,” "
                    + str(mentor.name)
                    + " tells you. “I’ll stay close.”"
                )
            supplies = {}
            if kind == "med":
                harvest = f" {mentor.name} checks the plants after the exercise, then the group gathers any herbs that can safely be taken."
                good += harvest
                bad += harvest
                supplies = {"herbs": ["random_herbs"]}
                avoid = "Study the plants without harvesting"
                decline += " The group keeps this stop to plant study and does not harvest supplies."

            reported_exercise = PUBLIC_EXERCISES.get(label, label)
            account_intro = (
                f"{learner.name} practised how to {reported_exercise} at {ctx['site']}, "
                f"with {mentor.name} supervising. "
            )
            account_good = (
                f"{learner.name} caught the {animal}; {mentor.name} reviewed the attempt."
                if kind == "hunting"
                else f"{learner.name} completed the exercise, and {mentor.name} reviewed the attempt."
            )
            account_bad = f"{learner.name} needed a correction. {mentor.name} explained it before the group practised again."
            account_decline = f"{mentor.name} demonstrated how to {reported_exercise} for {learner.name}. The group practised together."
            if kind == "hunting":
                account_decline += f" They did not attempt to catch the {animal}."
            if kind == "med":
                account_harvest = f" {mentor.name} checked the plants before the group gathered any herbs that could safely be taken."
                account_good += account_harvest
                account_bad += account_harvest
                account_decline += " The group kept this stop to plant study and did not harvest supplies."
            from wilder_worlds_core.patrol_accounts import define

            accounts = [
                define(
                    raw,
                    account_intro + account,
                    row["participants"],
                    [learner.ID, mentor.ID],
                )
                for raw, account in (
                    (good, account_good),
                    (bad, account_bad),
                    (decline, account_decline),
                )
            ]
            event = dict(
                patrol_id="ww_mentor_"
                + kind
                + "_"
                + str(n)
                + "_"
                + str(animal or row["focus"]).lower().replace(" ", "_"),
                biome=[str(biome).lower()],
                camp=["any"],
                season=[str(season).lower()],
                types=[kind],
                tags=[],
                frequency=4,
                patrol_art="hunt_general_intro",
                min_cats=len(row["participants"]),
                max_cats=len(row["participants"]),
                min_max_status={},
                intro_text=intro.strip(),
                decline_text=decline,
                chance_of_success=chance,
                success_outcomes=[
                    dict(
                        text=good,
                        exp=0,
                        frequency=4,
                        **({"prey": ["small"]} if kind == "hunting" else supplies),
                    )
                ],
                fail_outcomes=[dict(text=bad, exp=0, frequency=4, **supplies)],
            )
            event["lesson_preparations"] = preparation
            event["lesson_learner"] = learner.ID
            event["lesson_exercise"] = n
            event["public_accounts"] = {
                account["source_contract"]: account for account in accounts
            }
            result.append((event, proceed, avoid))
    return result


def skill_path(row, game):
    from scripts.cat.skills import SkillPath

    return (
        dict(game._wilder_worlds_runtime.get("the-warriors-path.training-drills")())[
            row["focus"]
        ]
        if row["kind"] == "training"
        else SkillPath.HUNTER
        if row["kind"] == "hunting"
        else SkillPath.HEALER
        if row["kind"] == "med"
        else SkillPath.TRACKER
    )


def events(patrol, row, owner, game, season, biome, camp):
    authored = records(patrol, row, owner, game, season, biome, camp)
    if authored is None:
        return None
    from integration.core_features.patrol_choices import contract

    generated = patrol.generate_patrol_events([record for record, _, _ in authored])
    for event, (record, proceed, avoid) in zip(generated, authored):
        event._ww_mentor_lesson = True
        event._ww_lesson_preparations = record["lesson_preparations"]
        event._ww_lesson_learner = record["lesson_learner"]
        event._ww_lesson_exercise = record["lesson_exercise"]
        event._ww_public_accounts = deepcopy(record["public_accounts"])
        event._ww_approach_definition = dict(
            contract=contract(event),
            choices=[
                dict(
                    key="try",
                    approach="task",
                    label=proceed,
                    description="",
                    route="proceed",
                    risk_label="Practice",
                ),
                dict(
                    key="demonstrate",
                    approach="help",
                    label=avoid,
                    description="",
                    route="not_proceed",
                    risk_label="Demonstration",
                ),
            ],
        )
    return generated, []


def reward(patrol, row, owner, game, result, response, *, rng):
    if not getattr(patrol.patrol_event, "_ww_mentor_lesson", False):
        return result
    from scripts.cat.skills import Skill
    from .assessments import experience_target
    from wilder_worlds_core.leadership_journey import change

    path = skill_path(row, game)
    lessons = []
    text = []
    for learner in learners(row, owner):
        mentor = owner.all_cats[row["mentors"][learner.ID]]
        from .mentor_cover import medical_helper

        helper = medical_helper(row, learner, owner)
        skill = next(
            (
                item
                for item in (learner.skills.primary, learner.skills.secondary)
                if item is not None and item.path == path
            ),
            None,
        )
        slot = (
            "primary"
            if learner.skills.primary is None
            else "secondary"
            if learner.skills.secondary is None
            else None
        )
        if skill is None and slot is not None and not helper:
            skill = Skill(path, 0, interest_only=True)
            setattr(learner.skills, slot, skill)
        preparation = patrol.patrol_event._ww_lesson_preparations[learner.ID]
        succeeded = False
        if response != "decline":
            succeeded = (
                bool(getattr(patrol, "_ww_lesson_success", False))
                if learner.ID == patrol.patrol_event._ww_lesson_learner
                else rng.random() < preparation["success_chance"]
            )
        progress = training.lesson_reward(
            row["focus"],
            learner,
            mentor,
            skill,
            path=path,
            rng=rng,
            successful=succeeded,
        )
        for one, two in ((learner, mentor), (mentor, learner)):
            change(
                one,
                two,
                (("trust", 2), ("like", 1)),
                f"{mentor.name} and {learner.name} practised {row['focus'].lower()} together.",
            )
        record = dict(
            moon=game.clan.age,
            week_tick=row["tick"],
            mentor=mentor.ID,
            focus=row["focus"],
            activity=row["id"],
            **progress,
            exercise_success=succeeded,
            lesson_preparation=deepcopy(preparation),
            assessment_goal=experience_target(
                learner, owner.all_cats[learner.mentor] if helper else mentor
            )
            if str(learner.status.rank) == "apprentice"
            else None,
        )
        if row["kind"] == "training":
            record.update(
                exercise=getattr(patrol.patrol_event, "_ww_lesson_exercise", None),
                demonstration=response == "decline",
            )
        if helper:
            record.update(temporary_herb_helper=True, assigned_mentor=learner.mentor)
        record["chance"] = preparation["success_chance"]
        if learner.history.beginning is None:
            learner.history.beginning = {}
        learner.history.beginning[
            "training_hollow" if row["kind"] == "training" else "mentor_field_lesson"
        ] = record
        from .training_checks import note_lesson

        if not helper:
            note_lesson(learner, mentor, game)
        lessons.append(dict(cat=learner.ID, **record))
        outcome = (
            "completed the exercise"
            if succeeded
            else "practised with a demonstration"
            if response == "decline"
            else "practised the correction"
        )
        practice = "herb-gathering practice" if helper else "skill practice"
        text.append(
            f"{escape(str(learner.name))} {outcome}: +{progress['experience_gain']} experience; +{progress['gain']} {practice}."
        )
    row["lessons"] = lessons
    return (result[0] + "<br><br>" + "<br>".join(text), *result[1:])
