import re


LEADER_LIFE = "brook_leader_life"
AFTERLIFE = frozenset(("2", "3", "4"))


def history_tokens(text):

    return re.sub(r"\{(PRONOUN|VERB)/y_c/", r"{\1/m_c/", text)


def current_dead_for(cat):

    if not cat.dead:
        return 0
    total = 0
    for row in reversed(cat.status.group_history):
        if str(row.get("group")) not in AFTERLIFE:
            break
        total += row.get("moons_as", 0)
    return total


def leader_death(cat, row, game):

    if LEADER_LIFE in row:
        return row[LEADER_LIFE] if type(row[LEADER_LIFE]) is bool else None
    moon = row.get("moon")
    if type(moon) is not int or type(game.clan.age) is not int:
        return None
    end = game.clan.age
    matches = set()
    for span in reversed(cat.status.group_history):
        duration = span.get("moons_as")
        if type(duration) is not int or duration < 0:
            return None
        start = end - duration
        if start <= moon <= end:
            matches.add(str(span.get("rank")) == "leader")
        end = start

    return matches.pop() if len(matches) == 1 else None


def earlier_death(text, cat, row, game):
    if not any(str(rank) == "leader" for rank in cat.status.all_ranks):
        return text
    if leader_death(cat, row, game) is None:
        return "Earlier death (revived): " + text
    end = game.clan.age
    starts = []
    for span in reversed(cat.status.group_history):
        duration = span.get("moons_as")
        if type(duration) is not int or duration < 0:
            break
        end -= duration
        if str(span.get("rank")) == "leader":
            starts.append(end)
    prefix = (
        "Before becoming leader (revived): "
        if starts and row.get("moon", game.clan.age) < min(starts)
        else "Death outside leadership (revived): "
    )
    return prefix + text
