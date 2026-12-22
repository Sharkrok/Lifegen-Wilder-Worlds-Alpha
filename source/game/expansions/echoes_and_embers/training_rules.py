from wilder_worlds_core.df_meetings import clock
from . import forest_news


def brook_df_progress(cat):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    return cat.history.beginning.setdefault("brook_df_training", {})


def brook_df_ceremony(cat, owner, game, record):
    if cat is None or cat.dead or not cat.joined_df:
        return ""
    data = brook_df_progress(cat)
    progress = max(
        int(getattr(cat, "df_patrols", 0)), int(data.get("completed_patrols", 0))
    )
    if not cat.graduated_df and progress < 3:
        return ""
    if data.get("ceremony_moon") is not None:
        return ""
    cat.graduated_df = True
    data["ceremony_moon"] = game.clan.age
    data["completed_patrols"] = progress
    mentor = owner.fetch_cat(cat.df_mentor) if cat.df_mentor else None
    text = (
        f"Beneath the shadowed trees, {mentor.name} calls the gathered Dark Forest warriors to witness {cat.name}"
        if mentor
        else f"Beneath the shadowed trees, the gathered Dark Forest warriors call {cat.name} forward"
    )
    text += f". They recognize {cat.name} as a full Dark Forest warrior, ready to train apprentices of their own."
    record(
        [c for c in (cat, mentor) if c],
        game.clan.age,
        game.clan.name,
        "dark_forest_graduation",
        text,
        {
            "forest_tick": clock(game).tick,
            "completed_patrols": progress,
            "saved_successful_patrols": getattr(cat, "df_patrols", 0),
            "threshold": 3,
            "mentor_id": mentor.ID if mentor else None,
        },
    )
    from scripts.event_class import Single_Event

    forest_news.publish(
        game, Single_Event(text, ["ceremony", "misc"], [c.ID for c in (cat, mentor) if c])
    )
    return text


def brook_df_patrol_complete(
    patrol, cat, owner, game, before, record, change, dark_group
):
    if cat is None or cat.dead or not cat.joined_df:
        return ""
    data = brook_df_progress(cat)

    data["completed_patrols"] = (
        max(int(data.get("completed_patrols", 0)), int(before["successes"])) + 1
    )
    text = brook_df_ceremony(cat, owner, game, record)
    for recruit in before["invitees"]:
        if recruit.dead or not recruit.joined_df:
            continue
        joined = f"{recruit.name} accepted the invitation to join the Dark Forest during a patrol with {cat.name}."
        adopted = False
        if cat.graduated_df:
            adopted = change(
                recruit, cat, owner.all_cats_list, dark_group, game.clan, record
            )
            if adopted:
                joined += (
                    f" {cat.name} takes {recruit.name} as their Dark Forest apprentice."
                )
        record(
            [cat, recruit],
            game.clan.age,
            game.clan.name,
            "dark_forest_recruitment",
            joined,
            {
                "accepted_joining": True,
                "mentor_id": cat.ID if adopted else None,
                "patrol_id": str(patrol.patrol_event.patrol_id),
            },
        )
        from scripts.event_class import Single_Event

        forest_news.publish(
            game, Single_Event(joined, ["relation", "misc"], [cat.ID, recruit.ID])
        )
        text += " " + joined
    return text.strip()
