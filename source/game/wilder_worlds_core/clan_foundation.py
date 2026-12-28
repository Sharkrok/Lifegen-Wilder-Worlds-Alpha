from .hearing_jurisdiction import FOUNDING_GROUP, current_group


KEY = "ww_established_moons"
NEIGHBOR_KEY = "ww_neighbor_established_moons"


def initialize(clan, cats):
    if hasattr(clan, KEY):
        return
    if clan.clan_age == "new":
        setattr(clan, KEY, 0)
        return

    living = []
    ancestors = []
    for identifier in clan.clan_cats:
        cat = cats.get(identifier)
        if cat is None or cat in (clan.instructor, clan.demon) or cat.moons < 0:
            continue
        if cat.status.alive_in_player_clan:
            living.append(cat.moons)
        elif cat.dead:
            previous = cat.status.get_last_living_group()
            if previous == "1" or (
                previous is None and cat.status.group_ID in ("2", "4")
            ):
                if cat.dead_for >= clan.age:
                    ancestors.append(cat.moons + cat.dead_for)

    scale = 36 + 3 * len(living) + 8 * len(ancestors) + clan.reputation // 6
    oldest = max([0, *living, *ancestors]) - clan.age
    setattr(clan, KEY, max(scale, oldest))


def restore(clan, data):
    value = data.get(KEY)
    if type(value) is int and value >= 0:
        setattr(clan, KEY, value)
    neighbors = data.get(NEIGHBOR_KEY, {})
    if isinstance(neighbors, dict):
        setattr(
            clan,
            NEIGHBOR_KEY,
            {
                group: age
                for group, age in neighbors.items()
                if isinstance(group, str) and type(age) is int and age >= 0
            },
        )


def save(clan, data):
    if hasattr(clan, KEY):
        data[KEY] = getattr(clan, KEY)
    if ages := getattr(clan, NEIGHBOR_KEY, {}):
        data[NEIGHBOR_KEY] = dict(ages)


def total_age(clan, cats):
    initialize(clan, cats)
    return clan.age + getattr(clan, KEY)


def neighbor_age(clan, cats, group):

    elapsed = clan.age
    ages = getattr(clan, NEIGHBOR_KEY, {})
    residents, ancestors = [], []
    for cat in cats.values():
        if cat.faded or cat.moons < 0 or cat.status.all_groups[0] != group:
            continue
        if cat.dead:
            if cat.status.get_last_living_group() != group:
                continue
            age_at_start = cat.moons + cat.dead_for - elapsed
            if age_at_start > 0:
                (ancestors if cat.dead_for >= elapsed else residents).append(
                    age_at_start
                )
        elif cat.status.group_ID == group and cat.moons > elapsed:
            residents.append(cat.moons - elapsed)

    population_estimate = 36 + 3 * len(residents) + 8 * len(ancestors)
    offset = max(ages.get(group, 0), population_estimate, *residents, *ancestors)
    ages[group] = offset
    setattr(clan, NEIGHBOR_KEY, ages)
    return elapsed + offset


def initialize_neighbors(clan, cats):
    for neighbor in clan.all_other_clans:
        neighbor_age(clan, cats, str(neighbor.group_ID))


def calendar_moon(clan, moon):
    # Deadlines count from the first playable week. The hub also counts
    # all the moons the Clan lived through before the player joined.
    if not hasattr(clan, KEY) and not hasattr(clan, NEIGHBOR_KEY):
        return moon
    group = current_group(clan.your_cat, clan)
    if group in (None, FOUNDING_GROUP):
        return moon + getattr(clan, KEY, 0)
    return moon + getattr(clan, NEIGHBOR_KEY, {}).get(group, 0)


def report_date(when, precision="week", *, clan):
    moon, week = divmod(when, 4)
    label = f"Moon {calendar_moon(clan, moon)}"
    return label + (f", Week {week + 1}" if precision == "week" else " · week not recorded")


def current_age(clan, cats):
    group = current_group(clan.your_cat, clan)
    if group in (None, FOUNDING_GROUP):
        return total_age(clan, cats)
    return neighbor_age(clan, cats, group)
