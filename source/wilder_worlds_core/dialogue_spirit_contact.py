from contextvars import ContextVar
from functools import wraps

from .hearing_jurisdiction import registered

FIELD = "living_speaker_spirit_contact"
_LOCAL = ContextVar("ww_spirit_dialogue_local_clan", default=None)


def local_group(player, game):
    if player is None or game.clan is None:
        return None
    group = (
        player.status.get_last_living_group() if player.dead else player.status.group_ID
    )
    group = str(group) if group is not None else None
    return group if group is not None and registered(game.clan, group) else None


def permitted(player, speaker, game, registry):
    try:
        if (
            player is None
            or speaker is None
            or player is speaker
            or player is not game.clan.your_cat
            or registry.get(str(player.ID)) is not player
            or registry.get(str(speaker.ID)) is not speaker
            or not player.dead
            or speaker.dead
            or player.faded
            or speaker.faded
        ):
            return False
        for cat in (player, speaker):
            beginning = cat.history.beginning
            if beginning is not None and not isinstance(beginning, dict):
                return False
            if (beginning or {}).get("brook_soul_lost"):
                return False
        from scripts.screens.ProfileScreen import ProfileScreen

        return bool(
            ProfileScreen.validate_talk(None, player, speaker)
            and ProfileScreen.validate_talk(None, speaker, player)
        )
    except (AttributeError, KeyError, TypeError, ValueError, OSError, ImportError):
        return False


def install(module):
    if getattr(module, "_ww_living_spirit_contact", False):
        return
    native = module._validate_cat
    native_group = module.__filter_group
    native_standing = module.__filter_standing

    @wraps(native_group)
    def group(spec, cat, your_cat):
        local = _LOCAL.get()
        if local is not None and spec.get("group") == ["player_clan"]:
            return (
                not cat.dead
                and not cat.faded
                and not cat.status.is_outsider
                and str(cat.status.group_ID) == local
            )
        return native_group(spec, cat, your_cat)

    @wraps(native_standing)
    def standing(spec, cat, your_cat):
        if _LOCAL.get() is not None and spec.get("group") == ["player_clan"]:
            return native_standing(spec, cat, cat)
        return native_standing(spec, cat, your_cat)

    @wraps(native)
    def validate(role, blocks, possible, your_cat, the_cat):
        from scripts.game_structure import game

        declared = blocks.get("t_c", {}).get(FIELD) is True
        local = local_group(your_cat, game) if declared else None
        marker = _LOCAL.set(local)
        try:
            result = native(role, blocks, possible, your_cat, the_cat)
        finally:
            _LOCAL.reset(marker)
        spec = blocks.get(role, {})
        if FIELD not in spec:
            return result
        if role != "t_c" or spec[FIELD] is not True or local is None:
            return []
        if not permitted(your_cat, the_cat, game, module.Cat.all_cats):
            return []
        return [cat for cat in result if cat is the_cat]

    module.__filter_group = group
    module.__filter_standing = standing
    module._validate_cat = validate
    module._ww_living_spirit_contact = True
