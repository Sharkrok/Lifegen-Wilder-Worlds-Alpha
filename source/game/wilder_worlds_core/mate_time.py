from .services import history_beginning


DATE_KEY = "ww_camp_date"
MEMORY = "ww_shared_dates"
ANNIVERSARIES = "ww_mate_anniversaries"
ANNIVERSARY_ACTIONS = {
    "anniversary_vows": "Renew your promises",
    "anniversary_memory": "Share your favorite memories",
    "anniversary_quiet": "Make quiet companionship your tradition",
}
SPOTS = {
    "date_clearing": ("Quiet corner of camp", (), False),
    "date_willow": ("Willow grove", ("forest", "wetlands", "wetland"), True),
    "date_woodland": ("Sheltered woodland clearing", ("forest",), True),
    "date_meadow": ("Flower meadow", ("plains",), True),
    "date_grass": ("Tall-grass knoll", ("plains",), True),
    "date_ledge": ("Mountain lookout", ("mountainous",), True),
    "date_hollow": ("Sheltered stone hollow", ("mountainous",), True),
    "date_shore": ("Quiet stretch of shore", ("beach",), True),
    "date_dunes": ("Sheltered dunes", ("beach",), True),
    "date_reeds": ("Dry bank beside the reeds", ("wetlands", "wetland"), True),
}


def mates(first, second):
    return second.ID in first.mate and first.ID in second.mate


def dateable(invitation):
    first, second = invitation.actor, invitation.target
    if second is None or invitation.region or min(first.moons, second.moons) < 12:
        return False
    established = mates(first, second)
    if not all(cat.is_dateable(other, age_restriction=not established, ignore_no_mates=established)
               for cat, other in ((first, second), (second, first))):
        return False
    if established:
        return True
    if second.ID not in first.relationships or first.ID not in second.relationships:
        return False
    from scripts.clan_package.settings import get_clan_setting
    from scripts.events_module.relationship.romantic_events import RomanticEvents

    return (not (first.mate or second.mate) or get_clan_setting("affair")
            or RomanticEvents.current_mates_allow_new_mate(first, second))


def options(game, invitation):
    from integration.core_features.camp_work import biome

    habitat = biome(game, invitation)
    season = str(game.clan.current_season).lower().replace("-", "")
    return {key: label for key, (label, habitats, _) in SPOTS.items()
            if (not habitats or habitat in habitats)
            and (key != "date_meadow" or season in ("newleaf", "greenleaf"))}


def reason(game, invitation, action, saved):
    if not dateable(invitation):
        return "Choose a suitable romantic partner in your Clan."
    if action not in options(game, invitation):
        return "That location is unavailable in your territory this season."
    if SPOTS[action][2] and (invitation.actor.not_working() or invitation.target.not_working()):
        return "Stay in camp while either of you needs to rest."
    data = saved.extra.get(DATE_KEY, {})
    if not isinstance(data, dict):
        raise ValueError("Saved dates need review.")
    last = data.get(str(invitation.actor.ID))
    if last is not None and (not isinstance(last, dict) or type(last.get("tick")) is not int
                             or last["tick"] > invitation.stamp.tick):
        raise ValueError("Saved date timing needs review.")
    if last and last["tick"] == invitation.stamp.tick:
        return "You've already arranged a date this week."
    return ""


def acceptance(first, second, action):
    edge = second.relationships[first.ID]
    base = .78 if mates(first, second) else .36
    trait = str(second.personality.trait)
    if trait in ("adventurous", "bold", "daring") and SPOTS[action][2]:
        base += .10
    elif trait in ("shy", "insecure", "nervous") and action == "date_clearing":
        base += .10
    return max(.12, min(.95, base + (edge.romance + edge.trust + edge.comfort / 2) / 300))


def outcome(invitation, action, rng):
    one, two = invitation.actor, invitation.target
    spot = SPOTS[action][0].lower()
    previous = (one.history.beginning or {}).get(MEMORY, {}).get(two.ID)
    if isinstance(previous, dict) and previous.get("spot") == action:
        opening = f"{two.name} smiles when you reach the {spot}. “I remember coming here with you before.”"
    else:
        openings = {
            "date_clearing": f"You find a quiet spot in camp with {two.name}, a little away from the other cats.",
            "date_willow": f"You and {two.name} settle beneath the willow branches, listening to their soft rustle.",
            "date_woodland": f"You and {two.name} find a secluded patch between the trees.",
            "date_meadow": f"{two.name} picks a path through the flowers beside you.",
            "date_grass": f"You climb a low knoll with {two.name} and watch the long grass bend in the breeze.",
            "date_ledge": f"You and {two.name} find a safe ledge with a view over the territory.",
            "date_hollow": f"{two.name} finds a sheltered place beside a broad stone.",
            "date_shore": f"You follow the edge of the water with {two.name}, listening to the waves.",
            "date_dunes": f"You and {two.name} settle behind the dunes where the wind is gentler.",
            "date_reeds": f"You follow {two.name} to a dry patch beside the reeds and settle shoulder to shoulder.",
        }
        opening = openings[action]
    if mates(one, two):
        ending = rng.choice((
            f"{two.name} rests their chin against your shoulder. Before long, you lose track of how much time has passed.",
            f"You talk about the little things you have missed this week. {two.name} touches noses with you before you turn back.",
            f"{two.name} purrs. “We should do this more often.” The two of you linger for a while longer.",
        ))
        effects = {"romance": 5, "comfort": 4, "trust": 2}
    else:
        ending = rng.choice((
            f"You exchange shy compliments. {two.name} seems reluctant to head back just yet.",
            f"{two.name} admits they were nervous about coming. By the time you leave, conversation feels much easier.",
            f"You laugh at something {two.name} says, and they inch a little closer to you.",
        ))
        effects = {"romance": 5, "like": 3, "comfort": 2}
    return True, 1, effects, opening + " " + ending


def remember(first, second, spot, tick):
    for cat, other in ((first, second), (second, first)):
        rows = history_beginning(cat).setdefault(MEMORY, {})
        prior = rows.get(other.ID, {})
        rows[other.ID] = dict(spot=spot, tick=tick, dates=prior.get("dates", 0) + 1)


def anniversary(first, second, now):
    if not mates(first, second):
        return None
    try:
        from expansions.echoes_and_embers.lifetime_bonds import entry
    except ImportError:
        return None

    dates = [entry(cat, other) for cat, other in ((first, second), (second, first))]
    if any(row is None or type(row.get("active_since_tick")) is not int for row in dates):
        return None
    started = max(row["active_since_tick"] for row in dates)
    if started < 0 or started > now:
        return None
    years, elapsed = divmod(now - started, 48)
    if years < 1 or elapsed >= 4:
        return None
    prior = (first.history.beginning or {}).get(ANNIVERSARIES, {}).get(second.ID, {})
    if prior.get("started") == started and prior.get("year") == years:
        return None
    tradition = prior.get("tradition") if prior.get("started") == started else None
    return dict(year=years, started=started, tradition=tradition)


def anniversary_words(row):
    tradition = row.get("tradition")
    if tradition == "anniversary_vows":
        return "“It's our anniversary. Could we renew the promises we made last year?”"
    if tradition == "anniversary_memory":
        return "“It's our anniversary. I have a memory I'd love to share with you, just like last year.”"
    if tradition == "anniversary_quiet":
        return "“It's our anniversary. Could we spend it quietly together again?”"
    years = "a year" if row["year"] == 1 else f"{row['year']} years"
    return f"“It's been {years} since we became mates. I'd love to celebrate with you.”"


def anniversary_outcome(other, action):
    if action == "anniversary_vows":
        return {"romance": 6, "trust": 4}, f"You and {other.name} renew your promises to one another, agreeing to say them again each year."
    if action == "anniversary_memory":
        return {"romance": 5, "like": 4}, f"You take turns sharing your favorite memories with {other.name}, agreeing to do the same next year."
    return {"romance": 4, "comfort": 5}, f"You spend your anniversary quietly beside {other.name}, agreeing to make this time together a tradition."


def celebrate(first, second, row, action):
    tradition = action if action in ANNIVERSARY_ACTIONS else row.get("tradition")
    for cat, other in ((first, second), (second, first)):
        history_beginning(cat).setdefault(ANNIVERSARIES, {})[other.ID] = dict(
            started=row["started"], year=row["year"], tradition=tradition,
            celebrated=action in ANNIVERSARY_ACTIONS,
        )
