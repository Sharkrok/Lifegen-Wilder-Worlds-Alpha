from .hearing_jurisdiction import current_group
from .relationship_accounts import shared_history


DARK_TRAITS = frozenset(("bloodthirsty", "vengeful", "cold", "troublesome"))


def dark_temperament(cat):
    return str(getattr(getattr(cat, "personality", None), "trait", "")).lower() in DARK_TRAITS


def living_clan(cat):
    if cat.dead:
        return False
    if getattr(cat.status, "alive_in_player_clan", False):
        return True
    group = getattr(cat.status, "group", None)
    return bool(group is not None and callable(getattr(group, "is_any_clan_group", None))
                and group.is_any_clan_group())


def shift(cat, amount):
    before = cat.get_effective_faith()
    if cat.no_faith or not amount:
        return before
    low, high = cat.faith_lock_ranges.get(cat.lock_faith, (-9, 9))
    cat.faith = round(max(low, min(high, before + amount)), 2)
    return cat.get_effective_faith()


def initial_faith(cat):
    # Reuse the starting roll so ancestry and residence determine the distribution
    # without changing the other random draws involved in creating a cat.
    roll = cat.faith
    if not living_clan(cat):
        cat.faith = round(roll / 6, 2)
    elif cat.moons < 6:
        cat.faith = max(0, round((roll + 2) / 3, 2))
    elif dark_temperament(cat) and roll <= -1:
        cat.faith = roll
    else:
        cat.faith = max(0, roll + 2)
        if str(cat.status.rank) in ("medicine cat", "medicine cat apprentice"):
            cat.faith += 1


def trusted_influence(cat, owner, world):
    history = getattr(cat.history, "beginning", None) or {}
    contacts = set()
    for field in ("ww_kit_contacts", "ww_social_contacts", "ww_player_contacts", "ww_outsider_contacts"):
        contacts.update(history.get(field, ()) or ())
    strongest = None
    for identifier, edge in cat.relationships.items():
        if edge.trust < 35 or edge.like < 20:
            continue
        other = owner.all_cats.get(identifier)
        if other is None or other is cat or current_group(other, world) is None:
            continue
        faith = other.get_effective_faith()
        if abs(faith) < 3 or other.no_faith:
            continue
        reverse = other.relationships.get(cat.ID)
        if faith < 0 and (reverse is None or reverse.trust < 35):
            continue
        if identifier not in contacts and not shared_history(cat, other, edge, reverse):
            continue
        strength = edge.trust + edge.like / 2
        if strongest is None or strength > strongest[0]:
            strongest = strength, faith
    return strongest[1] if strongest is not None else None


def cultural_target(cat, owner, world):
    from .afterlife_deeds import COUNT, condemned

    faith = cat.get_effective_faith()
    influence = trusted_influence(cat, owner, world)
    if current_group(cat, world) is None:
        # An outsider can keep an existing belief. A close Clan contact can
        # introduce new beliefs even before the outsider joins.
        if influence is None:
            return faith
        return influence * 0.55

    if cat.joined_df:
        return min(faith, -6)
    history = cat.history.beginning or {}
    attacks = history.get(COUNT, 0)
    if condemned(cat) and (dark_temperament(cat) or faith <= 0 or isinstance(attacks, int) and attacks >= 2):
        return min(faith, -4)
    if influence is not None and (
            faith < 3 and influence <= -3 or faith < 0 and influence >= 3
    ):
        return influence * 0.65
    if faith < 0 and cat.moons >= 12 and dark_temperament(cat):
        return min(faith, -3)
    if faith <= -4 or faith >= 3:
        return faith
    return 3


def advance(owner, game):
    world = game.clan
    for cat in owner.all_cats.values():
        if (cat.dead or cat.faded or getattr(cat, "example", False)
                or cat.moons < 1 or cat.no_faith):
            continue
        home = current_group(cat, world)
        rate = 0.24 if home is not None else 0.10
        if cat is getattr(world, "your_cat", None):
            rate *= 0.4
        if cat.moons < 6:
            rate *= 0.65
        target = cultural_target(cat, owner, world)
        difference = target - cat.get_effective_faith()
        shift(cat, max(-rate, min(rate, difference)))
