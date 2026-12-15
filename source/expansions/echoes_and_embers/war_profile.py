from html import escape
from .profile_roles import present, status_line, ROLE_COLORS

COLORS = ROLE_COLORS


def labels(cat, dark_group, progress):
    if not present(cat, dark_group):
        return []
    data = cat.history.beginning or {}
    result = []
    if data.get("brook_dark_commander"):
        result.append("Leader of the Dark Forest")
    elif data.get("brook_dark_deputy"):
        result.append("Deputy of the Dark Forest")
    status = status_line(cat, progress)
    if status:
        result.append(status)
    return result


def positioned(text, current, *, dead, prefix_lines, color):

    owned = set(current)
    owned.update(
        f'<font color="{shade}">{escape(label)}</font>'
        for shade in (*COLORS, color)
        for label in current
    )
    lines = []
    for line in text.split("\n"):
        if line in owned:
            if lines and not lines[-1]:
                lines.pop()
            continue
        lines.append(line)
    index = min(prefix_lines + (0 if dead else 1), len(lines))
    headers = [f'<font color="{color}">{escape(label)}</font>' for label in current]
    return "\n".join([*lines[:index], *headers, *lines[index:]])


def profile(text, cat):
    data = cat.history.beginning or {}
    if data.get("brook_soul_lost"):
        return text + "\nSoul lost (history only; cannot return or train cats)\n"
    from scripts.game_structure import game
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.cat.enums import CatGroup
    from .training import progress

    current = labels(cat, CatGroup.DARK_FOREST, progress)
    if not current:
        return text

    standing = (
        cat.status.is_lost()
        or cat.status.is_exiled(CatGroup.PLAYER_CLAN_ID)
        or cat.status.is_shunned()
    )
    guide = cat in (game.clan.instructor, game.clan.demon)
    return positioned(
        text,
        current,
        dead=cat.dead,
        prefix_lines=int(bool(standing)) + int(guide),
        color=COLORS[bool(game_setting_get("dark mode"))],
    )
