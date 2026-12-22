from copy import deepcopy

EPOCH = "ww_death_episode"
GRIEF = "ww_grief_episode"
CONFLICT = "ww_conflict_death"


def saved(cat):
    beginning = getattr(getattr(cat, "history", None), "beginning", None)
    if beginning is not None and not isinstance(beginning, dict):
        raise ValueError("The saved death history needs review")
    row = (beginning or {}).get(EPOCH)
    if row is not None and (
        not isinstance(row, dict)
        or type(row.get("schema")) is not int
        or row["schema"] != 1
        or type(row.get("serial")) is not int
        or row["serial"] < 0
        or "tick" in row
        and (type(row["tick"]) is not int or row["tick"] < 0)
    ):
        raise ValueError("The saved death episode needs review")
    if beginning is not None and EPOCH in beginning and row is None:
        raise ValueError("The saved death episode needs review")
    return row


def token(cat):
    row = saved(cat)
    if row is None:
        return (
            str(cat.ID)
            + "@legacy:"
            + str(len(getattr(getattr(cat, "history", None), "died_by", None) or []))
        )
    return str(cat.ID) + "@" + str(row["serial"])


def record_conflict(cat):
    if cat.dead and saved(cat) is not None:
        cat.history.beginning[CONFLICT] = token(cat)


def died_in_conflict(cat):
    return cat.dead and (cat.history.beginning or {}).get(CONFLICT) == token(cat)


def plan(cat, game):
    if cat.dead or getattr(game, "clan", None) is None:
        return None
    previous = saved(cat)
    from integration.quarter_moon.clock import Calendar

    tick = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    if previous is not None and previous.get("tick", 0) > tick:
        raise ValueError("The saved death episode is ahead of the active world")
    row = deepcopy(previous) if previous is not None else {}
    row.update(
        schema=1, serial=1 if previous is None else previous["serial"] + 1, tick=tick
    )
    return row


def confirm(cat, row):
    if row is None or not cat.dead:
        return
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[EPOCH] = row
    cat.history.beginning.pop(CONFLICT, None)


def grief_token(name, cause, owner):
    if (
        name != "grief stricken"
        or cause is None
        or not cause.dead
        or owner.all_cats.get(str(cause.ID)) is not cause
    ):
        return None
    return token(cause)


def matches(mourner, cause):
    row = mourner.illnesses.get("grief stricken")
    if not cause.dead or not isinstance(row, dict) or row.get("grief_cat") != cause.ID:
        return False
    try:
        current = token(cause)
    except ValueError:
        return False
    if GRIEF in row:
        return type(row[GRIEF]) is str and row[GRIEF] == current

    return saved(cause) is None and getattr(cause, "revives", 0) == 0


def issues(cats, *, current_moon, historical_lookup=None):
    cats = tuple(cats)
    registry = {str(cat.ID): cat for cat in cats}
    found = []
    for cat in cats:
        try:
            row = saved(cat)
            if row is not None and "tick" in row:
                if type(current_moon) is not int or row["tick"] // 4 > current_moon:
                    raise ValueError("death_episode.tick")
            lasting = getattr(cat, "permanent_condition", {}).get("lasting grief", {})
            if isinstance(lasting, dict):
                from .grief_transition import review

                review(lasting, current_moon=current_moon)
            for grief in (
                getattr(cat, "illnesses", {}).get("grief stricken", {}),
                lasting,
            ):
                if not isinstance(grief, dict) or GRIEF not in grief:
                    continue
                subject = grief.get("grief_cat")
                tag = grief[GRIEF]
                cause = registry.get(str(subject))
                if cause is None and historical_lookup is not None:
                    cause = historical_lookup(str(subject))
                if cause is None or not isinstance(tag, str):
                    raise ValueError("grief_episode.cause")
                prefix = str(subject) + "@"
                if not tag.startswith(prefix):
                    raise ValueError("grief_episode.subject")
                serial = tag[len(prefix) :]
                legacy = serial.startswith("legacy:")
                digits = serial[7:] if legacy else serial
                if not digits.isascii() or not digits.isdigit():
                    raise ValueError("grief_episode.token")
                record = saved(cause)
                if not legacy and (record is None or int(digits) > record["serial"]):
                    raise ValueError("grief_episode.future")
        except (ValueError, TypeError, KeyError, AttributeError, OSError) as error:
            found.append(
                dict(
                    cat=str(cat.ID),
                    field="death_episode",
                    issue=str(error),
                    core_record=True,
                )
            )
    return found
