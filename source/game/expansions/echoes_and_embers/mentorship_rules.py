CLOSED = "ww_ended_df_bonds"


def turned_away(cat, identifier):
    ended = (cat.history.beginning or {}).get(CLOSED, [])
    return not isinstance(ended, list) or identifier in ended


def end_bond(cat):
    if not cat.joined_df or not cat.df_mentor:
        return
    if cat.history.beginning is None:
        cat.history.beginning = {}
    if not turned_away(cat, cat.df_mentor):
        cat.history.beginning.setdefault(CLOSED, []).append(cat.df_mentor)


def brook_dark_candidates(cat, roster, dark_group):
    if cat.dead or not cat.joined_df or cat.graduated_df:
        return []
    candidates = []
    for mentor in roster:
        if mentor.ID == cat.ID or mentor.moons < 6 or turned_away(cat, mentor.ID):
            continue
        if not (
            (mentor.dead or mentor.graduated_df)
            and (
                mentor.status.group == dark_group
                or (not mentor.dead and mentor.joined_df)
            )
        ):
            continue

        seen = {cat.ID}
        current = mentor
        lookup = {c.ID: c for c in roster}
        while current is not None:
            if current.ID in seen:
                break
            seen.add(current.ID)
            current = lookup.get(getattr(current, "df_mentor", None))
        else:
            candidates.append(mentor)
    return candidates


def brook_dark_change(cat, mentor, roster, dark_group, clan, record):
    if cat.dead or not cat.joined_df:
        return False
    if mentor is None or mentor not in brook_dark_candidates(cat, roster, dark_group):
        return False
    old = next((c for c in roster if c.ID == cat.df_mentor), None)
    if old is mentor:
        return False
    if old:
        old.df_apprentices[:] = [i for i in old.df_apprentices if i != cat.ID]
    cat.df_mentor = mentor.ID
    mentor.df_apprentices[:] = [i for i in mentor.df_apprentices if i != cat.ID]
    mentor.df_apprentices.append(cat.ID)
    text = f"{cat.name} changed Dark Forest mentors from {old.name if old else 'no mentor'} to {mentor.name}."
    record(
        [c for c in (cat, old, mentor) if c],
        clan.age,
        clan.name,
        "dark_forest_mentor_change",
        text,
        {
            "previous_mentor_id": old.ID if old else None,
            "new_mentor_id": mentor.ID,
            "source": "manual in-game choice",
        },
    )
    return True
