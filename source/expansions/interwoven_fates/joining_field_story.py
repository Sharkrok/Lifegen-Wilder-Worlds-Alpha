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
        ] != task.get("medicine_cat_ids"):
            raise ValueError("The herb trial no longer matches its actual teachers.")
    elif len(others) != CREW[task["id"]]:
        raise ValueError("The trial result no longer matches its actual companions.")
    return str(incoming.name), names(others) if others else "", source["period"]


def story(task, incoming, leader, trial, grade):
    pupil, crew, period = context(task, incoming, leader, trial)
    if task["id"] == "prey":
        opening = (
            f"{leader.name} asks {pupil} to bring fresh prey for the receiving Clan. "
        )
        outcomes = {
            "exceptional": f"{pupil} chooses a sheltered approach, makes a clean catch and brings it home promptly.",
            "steady": f"{pupil} follows a fresh prey scent, stalks carefully and returns with a sound catch.",
            "barely": f"{pupil} misses an early chance, changes approach and finally returns with the required catch.",
            "narrow_failure": f"{pupil} gets close enough to pounce, but the prey slips away. There is no catch to deliver.",
            "failure": f"{pupil} startles the prey while approaching and returns without a catch.",
        }
    elif task["id"] == "boundary":
        opening = f"{crew} takes {pupil} around the receiving Clan’s border, then lets the applicant lead the return and renew its marks. "
        outcomes = {
            "exceptional": f"{pupil} remembers the turns and points out a faint marker to {crew} before renewing it.",
            "steady": f"{pupil} retraces the route and marks the boundary, with {crew} checking the turns.",
            "barely": f"{pupil} hesitates at an old marker, looks back over the route and finds the correct turn before {crew} needs to intervene.",
            "narrow_failure": f"{pupil} follows most of the route but misses its last turn. {crew} guides the applicant back and explains the mistake.",
            "failure": f"{pupil} mistakes an abandoned marker for the current boundary. {crew} stops the detour and leads the way back.",
        }
    elif task["id"] == "patrol":
        opening = (
            f"{pupil} is asked to choose a route over difficult ground with {crew}. "
        )
        outcomes = {
            "exceptional": f"{pupil} notices unstable footing early, warns {crew} and finds a sheltered detour.",
            "steady": f"{pupil} checks the footholds and brings {crew} safely through.",
            "barely": f"{pupil} briefly loses the safest path, then backtracks with {crew} before entering the unstable ground.",
            "narrow_failure": f"{pupil} identifies part of a safe route but cannot find a sound way through. {crew} calls for a return to camp.",
            "failure": f"{pupil} heads toward unsafe footing. {crew} stops the attempt and takes the applicant back along the known path.",
        }
    elif task["id"] == "night_watch":
        opening = f"{pupil} keeps the storm watch beside {crew}. They agree to remain together and report changing conditions. "
        outcomes = {
            "exceptional": f"{pupil} notices where water is beginning to collect, warns {crew} and includes the danger in the report to {leader.name}.",
            "steady": f"{pupil} stays alert with {crew} through the rain and reports the conditions to {leader.name} when the watch ends.",
            "barely": f"{pupil} struggles to concentrate in the cold but completes the watch beside {crew}.",
            "narrow_failure": f"{pupil} misses a change in the conditions until {crew} points it out. They return with an incomplete account.",
            "failure": f"{pupil} leaves the exposed post early. {crew} remains on watch and reports the interrupted attempt to {leader.name}.",
        }
    elif task["id"] == "tracking":
        opening = f"{crew} briefs {pupil} on the reported border trail. The task is to follow its signs and return with an account without starting a confrontation. "
        outcomes = {
            "exceptional": f"{pupil} finds faint tracks beyond a break in the scent and explains the route to {crew}.",
            "steady": f"{pupil} follows the trail quietly and returns with {crew} to describe the route.",
            "barely": f"{pupil} loses the scent at a break in the tracks, searches back over the last clear signs and recovers enough evidence to explain the route to {crew}.",
            "narrow_failure": f"{pupil} follows the first stretch but cannot recover the trail after a gap. {crew} helps mark where the signs were lost for the report.",
            "failure": f"{pupil} loses the trail before establishing its direction. {crew} returns with the applicant to report that uncertainty.",
        }
    elif task["id"] == "fox":
        opening = f"{pupil}, {crew} go out together to turn the reported fox away from the Clan’s borders, keeping cover and an escape route in reach. "
        outcomes = {
            "exceptional": f"{pupil} coordinates the approach with {crew}, drawing the fox away from their escape route and beyond the border.",
            "steady": f"{pupil} uses noise and changes of direction while {crew} holds the supporting positions. Together they turn the fox away.",
            "barely": f"{pupil} is forced back at first, regains cover with {crew} and makes another approach that finally turns the fox away.",
            "narrow_failure": f"{pupil} draws the fox away from one approach, but it doubles back. {crew} calls the withdrawal before the group can be cornered.",
            "failure": f"{pupil} cannot turn the fox. {crew} covers the retreat, and they report that the danger remains.",
        }
    elif task["id"] == "flood":
        opening = f"{pupil} searches for a way onto higher ground with {crew} while the announced flood is active. "
        outcomes = {
            "exceptional": f"{pupil} finds a stable ridge early and shows {crew} a route clear of the rising water.",
            "steady": f"{pupil} checks the higher ground and guides {crew} onto a secure route.",
            "barely": f"{pupil} finds the first path submerged, turns back with {crew} and reaches a usable ridge by another approach.",
            "narrow_failure": f"{pupil} finds safe footing for part of the route but cannot establish a way through. {crew} keeps the group on the known high ground.",
            "failure": f"{pupil} chooses a route cut off by water. {crew} stops the crossing and helps the applicant return to higher ground.",
        }
    else:
        opening = f"{pupil} takes the rear while {crew} withdraws from an exposed approach during the Clan’s ongoing conflict. "
        outcomes = {
            "exceptional": f"{pupil} chooses a sheltered position, signals the next move clearly and times the withdrawal with {crew}.",
            "steady": f"{pupil} holds the narrow approach until {crew} reaches cover, then follows the agreed retreat.",
            "barely": f"{pupil} gives ground earlier than planned but keeps the retreat open until {crew} is clear.",
            "narrow_failure": f"{pupil} holds the first position but leaves before {crew} can finish the withdrawal. They regroup to cover one another.",
            "failure": f"{pupil} abandons the rear too soon. {crew} has to stop and cover the return instead.",
        }
    prefix = period.title() + " joining trial. "
    return prefix + opening + outcomes[grade]
