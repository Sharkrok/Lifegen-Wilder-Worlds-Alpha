from wilder_worlds_core.clan_relations import groups

PUBLIC = {"evil_clan_raid", "stolen_cat_recovery", "territory_counterraid", "kit_theft_exposed"}


def collect(owner, game, facts, announced):
    registered = groups(game.clan)
    from .envoys import news
    news(owner, game, facts, announced)
    notices = {}
    for cat in owner.all_cats_list:
        for row in (cat.history.beginning or {}).get("brook_life_events", ()):
            data = row.get("details", {})
            if row.get("kind") not in PUBLIC or data.get("public") is not True:
                continue
            if (
                type(row.get("moon")) is not int
                or not 0 <= row["moon"] <= game.clan.age
            ):
                continue
            for group in (data.get("clan_group"), data.get("opponent_group")):
                if group in registered:
                    key = f"clan-intrigue|{group}|{row['key']}"
                    notices[key] = (group, row)
    for key, (group, row) in sorted(notices.items()):
        if key in announced:
            continue
        facts.append(
            dict(
                group=group,
                key=key,
                text=row["text"],
                ids=list(row.get("involved", ())),
                moon=row["moon"],
            )
        )
        announced.append(key)
    return facts
