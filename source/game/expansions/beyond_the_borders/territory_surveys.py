from copy import deepcopy

from wilder_worlds_core.patrol_authority import command
from wilder_worlds_core.services import optional_callback, rank

PERIODS = ("dawn", "daytime", "dusk", "night")
SURVEY_BONUS = 5
CLUE_WEEKS = 8
CLUES = {
    "water": "the faint sound of running water beyond the familiar path",
    "cave": "a cool draft coming from a gap in the ground",
    "refuge": "a narrow trail leading toward a sheltered stretch of ground",
    "scenic": "a worn animal trail vanishing beyond a bend",
    "landmark": "a rise in the ground partly hidden from the familiar route",
    "training": "a promising series of footholds beyond the familiar trail",
}


def clue_text(state, target):
    return CLUES.get(state["sites"][target]["category"], "a break in the undergrowth leading away from the usual path")


def clue_for(state, tick, actor, site):
    for row in reversed(list(state.get("used_weeks", {}).values())):
        target = row.get("route_clue")
        if not isinstance(target, str) or row.get("actor") != actor or row.get("site") != site:
            continue
        age = tick - (row["moon"] * 4 + row.get("week", 0))
        destination = state["sites"].get(target)
        if (0 <= age <= CLUE_WEEKS and destination and destination["available"]
                and not destination["discovered"] and not destination.get("quest")
                and destination["category"] in CLUES):
            return target
    return None


def new_clue(state, site, unknown, actor):
    from hashlib import sha256

    nearby = [row["id"] for row in unknown if row["biome"] == site["biome"] and row["category"] in CLUES]
    return min(nearby, key=lambda target: sha256(f"{state['clan']}|{site['id']}|{actor}|{target}".encode()).digest(), default=None)


def actor_token(tick, actor, period):
    return str(tick) + "|" + actor.ID + "|" + period


def receipt_actor(token, row):
    parts = token.split("|")
    return parts[1] if len(parts) in (2, 3) else None


def recorded_outing(state, actor, clock, period):
    if str(clock.moon) + "|" + actor.ID in state["used"]:
        return "This cat already used a territory outing under the earlier monthly schedule."
    rows = state.get("used_weeks", {})
    # Older records have no time of day. We can release a later slot only
    # when the record tells us which part of the day the outing used.
    key = str(clock.tick) + "|" + actor.ID
    if key in rows:
        return "This cat already went out this week. Their outing has no recorded time."
    if period is None:
        if any(token.startswith(key + "|") for token in rows):
            return "This cat already went out this week. Choose a free time for the next outing."
    elif period not in PERIODS:
        return "Choose Dawn, Day, Dusk or Night."
    elif actor_token(clock.tick, actor, period) in rows:
        return (
            "This cat has already used this territory time. Choose another free time."
        )
    return ""


def spent(state, actor, clock, period, game):
    if reason := recorded_outing(state, actor, clock, period):
        return reason
    rows = state.get("used_weeks", {})
    if actor.ID not in {str(value) for value in game.patrolled}:
        return ""
    check = optional_callback(game, "weekly.activity.field-spent")
    if check is not None:
        return (
            "This cat has already spent this patrol time."
            if check(actor, period)
            else ""
        )

    known = any(
        row.get("period") in PERIODS
        and receipt_actor(token, row) == actor.ID
        and token.startswith(str(clock.tick) + "|")
        for token, row in rows.items()
    )
    return (
        ""
        if known
        else "This cat has already used an outing whose time was not recorded."
    )


def permission(owner, game, actor, period):
    if period not in PERIODS:
        return "Choose Dawn, Day, Dusk or Night."
    player = game.clan.your_cat
    if player is None or owner.all_cats.get(getattr(player, "ID", None)) is not player:
        return "The current character is unavailable."
    if actor is not player and command(owner, game) is None:
        return "Only the current Clan leader or deputy can send another cat to survey or scout."
    if actor.moons < 6 or rank(actor) in ("newborn", "kitten"):
        return "Kits remain in camp."
    if rank(actor) == "apprentice" or rank(actor).endswith(" apprentice"):
        return "An apprentice must join a mentor-led outing; this action would send them alone."
    check = optional_callback(game, "weekly.territory.error")
    return check(actor, period) if check is not None else ""


def observation(details, site):
    return dict(
        schema=1,
        site=site["id"],
        owner=details["owner"],
        group=details["group"],
        biome=details["biome"],
        season=details["season"],
        weather=details["weather"],
        prey=deepcopy(details["prey"]),
        herbs=deepcopy(details["herbs"]),
        terrain=deepcopy(details["terrain"]),
        reports=deepcopy(details["reports"]),
    )


def summary(value):
    names = lambda rows: ", ".join(name.replace("_", " ") for name in rows)
    weather = value["weather"].strip()
    parts = [weather if weather.endswith((".", "!", "?")) else weather + "."]
    if value["prey"]:
        parts.append("Possible prey in this habitat: " + names(value["prey"]) + ".")
    if value["herbs"]:
        parts.append("Herbs supported here this season: " + names(value["herbs"]) + ".")
    parts.extend(value["terrain"])
    if value["reports"]:
        parts.append(
            "Existing territory warnings: "
            + names([row["animal"] for row in value["reports"]])
            + "; no new predator sighting is confirmed by this survey."
        )
    parts.append(
        "The route notes help later field patrols here this week (up to +5 chance; does not stack)."
    )
    return " ".join(parts)


def latest(state, tick, site_id, period=None):
    return next(
        (
            row
            for row in reversed(list(state.get("used_weeks", {}).values()))
            if row.get("moon") * 4 + row.get("week", 0) == tick
            and row.get("action") in ("observe", "scout")
            and isinstance(row.get("survey"), dict)
            and row["survey"].get("schema") == 1
            and row["survey"].get("site") == site_id
            and (
                period is None
                or row.get("period") in PERIODS
                and PERIODS.index(row["period"]) <= PERIODS.index(period)
            )
        ),
        None,
    )


def bonus(patrol, game, prepare):
    context = getattr(patrol, "_ww_territory_route", None)
    if (
        not context
        or context.get("category") != "clangen"
        or context.get("expedition")
        or context.get("kind") not in ("hunting", "border", "med")
    ):
        return 0
    from integration.quarter_moon.clock import Calendar
    from .patrol_native import read_route

    state = read_route(prepare, context)
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    departure = optional_callback(game, "weekly.activity.departure-period")
    period = (
        departure(patrol)
        if departure is not None
        else getattr(patrol, "_ww_activity_period", None) or "daytime"
    )
    found = latest(state, clock.tick, context["site"]["id"], period)
    return SURVEY_BONUS if found is not None else 0


def resource_adjustment(route, outcome, event, game):
    """Only modify ordinary catches or herb finds. Story encounters keep their own stakes."""
    if (route.get("category") != "clangen" or route.get("expedition")
            or not route.get("site") or getattr(event, "patrol_id", "").startswith("brook_wild_")):
        return 0
    gathering = route.get("kind") == "med" and getattr(outcome, "herbs", None)
    hunting = route.get("kind") == "hunting" and getattr(outcome, "prey", None)
    if not (gathering or hunting):
        return 0
    from scripts.clan_resources.herb.herb import HERBS
    from .territory_details import resources

    stock = resources(game.clan, {"residence_scope": route.get("residence_scope")}, route["site"], HERBS)
    level = stock["levels"][1 if gathering else 0]
    return 0 if level is None else (level - 2) * 4


def chance_adjustment(chance, boost):

    return min(boost, max(0, 119 - chance)) if chance < 120 else 0
