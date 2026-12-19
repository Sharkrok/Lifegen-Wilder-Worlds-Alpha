COLORS = ("yellow", "blue", "purple", "pink", "red")
LEVELS = range(1, len(COLORS) + 1)


def normalize(value):
    if type(value) in (int, bool) and 0 <= value <= len(COLORS) + 1:
        return min(int(value), len(COLORS))
    return 0


def change(cat):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    cat.favourite = (normalize(cat.favourite) + 1) % (len(COLORS) + 1)
    switch_set_value(Switch.saved_clan, False)


def star(level):
    return (
        "#not_fav_star",
        "#fav_star",
        "#fav_star_2",
        "#fav_star_3",
        "#fav_star_4",
        "#fav_star_5",
    )[normalize(level)]


def tooltip(level):
    level = normalize(level)
    return (
        f"Move to {COLORS[level]}" if level < len(COLORS) else "general.remove_favorite"
    )
