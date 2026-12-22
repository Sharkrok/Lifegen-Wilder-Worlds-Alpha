from .cross_clan_records import mapping, find


def error(actor, destination, owner):
    for value in mapping(actor).values():
        if not isinstance(value, dict) or not isinstance(value.get("cats"), list):
            raise ValueError("The saved cross-Clan relationship needs review.")
        other_ids = [key for key in value["cats"] if key != actor.ID]
        if len(other_ids) != 1:
            raise ValueError("The saved cross-Clan participants need review.")
        other = owner.all_cats.get(other_ids[0])
        if other is None or other.dead or other.faded:
            continue
        pair = find(actor, other)
        trial = pair.get("trials")
        if pair["stage"] == "ended":
            continue
        if trial is not None and not trial.get("complete"):
            return "Finish your existing mate-joining application before requesting another allegiance."
        if (
            pair["stage"] == "secret_mates"
            and str(other.status.group_ID) == destination
        ):
            return "Joining your cross-Clan mate uses the three joining trials. Open your mate choices to continue."
    return ""
