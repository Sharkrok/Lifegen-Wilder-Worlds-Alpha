from html import escape, unescape
import re

from .hearing_jurisdiction import current_group
from .services import optional_callback, rank

KNOWN_LOSSES = "native.leader.known-losses"
PRIVATE_THOUGHT = "Seems unusually thoughtful today."
LIFE_LOSS = re.compile(
    r"\b(?:lost|loses|losing)\s+(?:(?:a|one|two|three|four|five|six|seven|eight|nine|another|"
    r"their|his|her|my|your|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|\d+)\s+){0,2}li(?:fe|ves)\b"
    r"|\b(?:last|final|only one) life\b"
    r"|\b(?:one|two|three|four|five|six|seven|eight|nine|\d+) li(?:fe|ves) (?:left|remaining)\b",
    re.I,
)


def foreign(cat, game):
    viewer, world = game.clan.your_cat, game.clan
    if cat is viewer or cat.dead or getattr(cat, "faded", False):
        return False
    ranks = getattr(cat.status, "all_ranks", {})
    if rank(cat) != "leader" and not any(
        str(getattr(value, "value", value)) == "leader" for value in ranks
    ):
        return False
    group = current_group(cat, world)
    return group is not None and group != current_group(viewer, world)


def thought(cat, game):
    original = cat.thought
    if isinstance(original, str) and original.startswith("Feels disgruntled about tick duty"):
        return "Feels disgruntled about tick duty."
    plain = (
        unescape(re.sub(r"<[^>]*>", "", original)) if isinstance(original, str) else ""
    )
    return (
        PRIVATE_THOUGHT if foreign(cat, game) and LIFE_LOSS.search(plain) else original
    )


def show_lives(cat, game):
    return not foreign(cat, game)


def known_history(cat, game, *, show_moons=False):

    provider = optional_callback(game, KNOWN_LOSSES)
    rows = provider(cat, game.clan.your_cat) if provider is not None else ()
    if not isinstance(rows, (list, tuple)):
        return ""
    lines = []
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("text"), str)
            or type(row.get("moon")) is not int
            or not 0 <= row["moon"] <= game.clan.age
        ):
            continue
        text = escape(unescape(row["text"].strip()))
        if show_moons:
            import i18n

            text += " (" + escape(i18n.t("general.moon_date", moon=row["moon"])) + ")"
        lines.append(text)
    return "<br>".join(lines)
