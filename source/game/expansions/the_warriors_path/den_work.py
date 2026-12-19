from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.patrol_authority import command
from . import activities, activity_native


def identity(owner, game):
    player = game.clan.your_cat
    return (
        game.clan,
        player,
        game._wilder_worlds_runtime,
        activities.tick(game),
        current_group(player, game.clan),
    )


def handoff(screen, mode, *, owner=None, game=None, plan=None):
    if owner is None or game is None:
        owner, game = activity_native.environment()
    if current_group(game.clan.your_cat, game.clan) is None:
        raise activities.ActivityError("Your current residence has no Clan duty board.")
    if mode == "planning" and command(owner, game) is None:
        raise activities.ActivityError(
            "Only the current Clan leader or deputy can plan its patrols."
        )
    from scripts.screens.enums import GameScreen

    if plan is not None:
        row = activities.plan(game, *plan)
        if row["group"] != current_group(game.clan.your_cat, game.clan):
            raise activities.ActivityError("This activity belongs to another Clan.")
    game._ww_territory_work_request = (identity(owner, game), mode, plan)
    screen.change_screen(GameScreen.CAMP)


def read(*, owner=None, game=None):
    if owner is None or game is None:
        owner, game = activity_native.environment()
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    if group is None:
        return dict(text="Your current residence has no Clan duty board.", actions=())
    value = activities.current(game)
    row = activities.assigned(player, game)
    lines = []
    too_young = activities.outing_age_error(player)
    if row is not None:
        names = [str(owner.all_cats[i].name) for i in row["participants"]]
        lines.append(
            row["period"].title()
            + " • "
            + row["focus"]
            + " • "
            + row["status"].title()
            + "\n"
            + ", ".join(names)
        )
        if command(owner, game) is None:
            lines.append(
                "An assigned outing keeps its crew and destination. Review it before accepting; acceptance does not give you command of the patrol."
            )
        else:
            lines.append(
                "Use Plan Clan patrols to review coverage and unstarted crews. The leader can revise unstarted deputy orders; accepting your own outing keeps its current crew and destination."
            )
    elif too_young:
        lines.append("You can join outings once you’re old enough to train.")
    elif value is None:
        lines.append(
            "This week’s duties have not yet been posted. Open the activity board to prepare them."
        )
    else:
        lines.append(
            "You have no outstanding assigned group. Open the activity board to see available plans and free time slots."
        )
    actions = []
    if not too_young:
        actions.append(
            dict(
                label="Review my activities",
                open=lambda screen: handoff(
                    screen, "activities", owner=owner, game=game
                ),
            )
        )
    if command(owner, game) is not None:
        if value is not None:
            from .patrol_planning import coverage

            jobs = coverage(value, owner, game)
            lines.append(
                "Patrol coverage: "
                + str(sum(job["ready"] for job in jobs))
                + " / "
                + str(len(jobs))
                + " required groups have ready or completed crews."
            )
            if any(job["row"] is not None and not job["ready"] for job in jobs):
                lines.append(
                    "An assigned crew needs repair. Open Plan Clan patrols to review the unavailable cats and any leader orders."
                )
        actions.append(
            dict(
                label="Plan Clan patrols",
                open=lambda screen: handoff(screen, "planning", owner=owner, game=game),
            )
        )
    people = (
        tuple(owner.all_cats[i] for i in row["participants"])
        if row is not None
        else (player,)
    )
    return dict(text="\n\n".join(lines), actions=tuple(actions), people=people)


def consume(screen, owner, game):
    request = game.__dict__.pop("_ww_territory_work_request", None)
    if request is None or request[0] != identity(owner, game):
        return False
    previous = getattr(screen, "_ww_activity_window", None)
    if previous is not None and previous.window.alive():
        previous.close(focus=False)
    if request[1] == "planning":
        if command(owner, game) is None:
            return False
        from .patrol_planning_ui import open_window

        open_window(screen, owner, game)
    else:
        from .activity_ui import WeeklyActivities

        saved = None
        if len(request) > 2 and request[2] is not None:
            row = activities.plan(game, *request[2])
            saved = (False, row["id"], "", False, row["period"], False)
        screen._ww_activity_window = WeeklyActivities(screen, owner, game, saved=saved)
    return True
