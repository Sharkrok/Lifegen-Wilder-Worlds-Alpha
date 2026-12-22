from .joining_attendance import CREW, seal


def names(values):
    return (
        values[0] if len(values) == 1 else ", ".join(values[:-1]) + " and " + values[-1]
    )


def context(task, incoming, leader, trial):
    receipt = task.get("attendance")
    source = receipt.get("source") if isinstance(receipt, dict) else None
    if (
        not isinstance(source, dict)
        or receipt.get("id") != "joining_trial|" + seal(source)
        or source.get("applicant") != incoming.ID
        or source.get("judge") != leader.ID
        or source.get("group") != trial["destination"]
        or source.get("task") != task["id"]
        or source.get("names", {}).get(incoming.ID) != str(incoming.name)
    ):
        raise ValueError("The trial result needs its actual departure team.")
    others = [
        source["names"][identifier]
        for identifier in source["participants"]
        if identifier != incoming.ID
    ]
    if task["id"] == "herbs":
        if [
            identifier
            for identifier in source["participants"]
            if identifier != incoming.ID
        ] != task.get("medicine_cat_ids") or not others:
            raise ValueError("The herb trial no longer matches its actual teachers.")
    elif len(others) != CREW[task["id"]]:
        raise ValueError("The trial result no longer matches its actual companions.")
    return str(incoming.name), names(others) if others else "", source["period"]


def story(task, incoming, leader, trial, grade):
    pupil, crew, _ = context(task, incoming, leader, trial)
    if task["id"] == "prey":
        opening = f'“Bring back something for the fresh-kill pile,” {leader.name} tells {pupil}.'
        outcomes = {
            "exceptional": f"The wind turns. {pupil} slips downwind just in time and lands the first pounce.",
            "steady": f"{pupil} follows a warm scent until the prey is a tail-length away. One spring and it’s caught.",
            "barely": f"The first pounce lands on empty ground. {pupil} waits for the next twitch of a whisker. This time, the prey doesn’t get away.",
            "narrow_failure": f"Fur brushes {pupil}’s claws, then vanishes down a hole. There’s nothing to take back.",
            "failure": f"A twig snaps under {pupil}’s paw. By the time the rustling stops, the prey is long gone.",
        }
    elif task["id"] == "boundary":
        opening = f'After a walk along the border, {crew} steps aside. “Your turn, {pupil}. Lead us back and freshen the marks.”'
        outcomes = {
            "exceptional": f"{pupil} renews even the faintest mark. “I nearly walked past that one myself,” {crew} admits.",
            "steady": f"At each turn, {pupil} stops to renew a scent mark. {crew} follows without a word of correction.",
            "barely": f"{pupil} doubles back to check a fading scent and finds the right turn just as {crew} opens their mouth.",
            "narrow_failure": f"Only the last turn trips {pupil} up. “See where the trail bends?” {crew} leads the way back.",
            "failure": f"“Stop! We don’t mark there anymore.” {crew} steers {pupil} back to the border.",
        }
    elif task["id"] == "patrol":
        opening = f'“Where would you take a patrol through here?” {crew} asks {pupil}.'
        outcomes = {
            "exceptional": f"{pupil} spots loose ground before either cat steps on it and leads {crew} around it under cover.",
            "steady": f"{pupil} tests each foothold before waving {crew} through. Both reach the other side safely.",
            "barely": f"The ground shifts. {pupil} backs up a few steps and finds firmer footing for them both.",
            "narrow_failure": f"The path {pupil} picks gives way near the end. “We’ll have to turn back,” {crew} calls.",
            "failure": f"“Back the way we came!” {crew} catches {pupil} just before the ground crumbles.",
        }
    elif task["id"] == "night_watch":
        opening = f"Rain lashes {pupil} and {crew} as they take up their watch."
        outcomes = {
            "exceptional": f"“Look how fast that’s filling up!” {pupil} points out a hollow to {crew} and warns {leader.name} on their return.",
            "steady": f"{pupil} stays alert until the watch ends and tells {leader.name} where the rain fell hardest.",
            "barely": f"{pupil} has to keep moving to stay warm, but lasts until the end of the watch.",
            "narrow_failure": f"“How long has the water been rising?” {crew} asks. {pupil} hadn’t noticed.",
            "failure": f"{pupil} gives up and heads back early, leaving {crew} alone in the storm.",
        }
    elif task["id"] == "tracking":
        opening = f'“Find out which way they went,” {crew} tells {pupil}. “We don’t want a fight.”'
        outcomes = {
            "exceptional": f"Even where the scent fades, {pupil} finds the faint dents left by passing paws and shows {crew} where the trail turns.",
            "steady": f"Back in camp, {pupil} traces the route in the dirt, right down to the last twist in the scent trail.",
            "barely": f"{pupil} loses the scent, circles back and catches just enough of it to work out the route.",
            "narrow_failure": f"The trail goes cold halfway. {pupil} and {crew} mark the last clear print before turning back.",
            "failure": f"{pupil} loses the scent almost at once. Neither cat can say which way the tracks led.",
        }
    elif task["id"] == "fox":
        opening = f"{pupil} joins {crew} to drive a fox away from the border."
        outcomes = {
            "exceptional": f"A flick of {pupil}’s tail brings the others in from the side. The fox bolts across the border, leaving the way home clear.",
            "steady": f"{pupil} keeps pace with {crew} until the fox turns tail and runs.",
            "barely": f"The fox drives them back once. On the second rush, {pupil} and the others send it fleeing.",
            "narrow_failure": f"The patrol comes close, but the fox doubles back. {crew} call for a retreat.",
            "failure": f"The fox stands its ground. {crew} cover {pupil}’s retreat and the fox stays near the border.",
        }
    elif task["id"] == "flood":
        opening = f"With the water rising, {pupil} and {crew} search for a way to higher ground."
        outcomes = {
            "exceptional": f"Before the water reaches their paws, {pupil} finds a dry ridge and shows {crew} how to reach it.",
            "steady": f"{pupil} checks the ground ahead and guides {crew} up a safe slope.",
            "barely": f"The first path disappears underwater. {pupil} leads {crew} back and finds another way up just in time.",
            "narrow_failure": f"{pupil} can see the ridge but can’t find a way across. {crew} calls a halt on a patch of high ground.",
            "failure": f"“It’s too deep!” {crew} pulls {pupil} back from a flooded crossing.",
        }
    else:
        opening = f"{pupil} guards the narrow path while {crew} fall back."
        outcomes = {
            "exceptional": f"At {pupil}’s signal, the others slip behind cover. {pupil} follows before the enemy can cut them off.",
            "steady": f"{pupil} holds the path until the last tail disappears from sight, then follows.",
            "barely": f"Forced back a pawstep at a time, {pupil} buys the others just enough time to get clear.",
            "narrow_failure": f"{pupil} leaves the path a moment too soon. The three cats bunch together to cover one another.",
            "failure": f"{pupil} breaks away too early. {crew} have to turn back and guard the path themselves.",
        }
    return opening + " " + outcomes[grade]
