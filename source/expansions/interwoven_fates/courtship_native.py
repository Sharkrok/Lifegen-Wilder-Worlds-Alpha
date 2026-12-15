from copy import deepcopy
import random
from . import courtship, cross_clan_records as records
from .joining_native import _event
from .joining_transaction import atomic

def apply_promise(pair, first, second, game):
    updated = deepcopy(pair)
    updated['stage'] = 'secret_mates'
    updated['mates_since'] = game.clan.age
    for actor, other in ((first, second), (second, first)):
        actor.relationships[other.ID].mate = False
    text = f'{first.name} and {second.name} promise themselves to each other as '
    text += 'cross-Clan mates. Both Clans already know about their bond.' if updated['revealed'] else 'secret cross-Clan mates, keeping their bond from both Clans.'
    from scripts.cat.cats import Cat
    from .bond_announcements import describe
    response, reactions = describe(updated, first, second, Cat, game)
    text += response
    _event(game, [first, second], 'public_cross_clan_mates' if updated['revealed'] else 'secret_cross_clan_mates', text, dict(pair_key=updated['key'], known_to_clans=updated['revealed'], clan_reactions=reactions))
    from expansions.echoes_and_embers.lifetime_bonds import touch
    touch(first, second, game)
    return updated

def promise(game, first, second, *, expected_clan, expected_tick, expected_revision, rng=random):
    from scripts.cat.cats import Cat
    from .native import available, tick
    if not available(game):
        raise ValueError('Interwoven Fates is not selected')
    if game.clan is not expected_clan or type(expected_tick) is not int or tick(game) != expected_tick or (type(expected_revision) is not int):
        raise ValueError('The active game changed. Reopen the cross-Clan bond.')
    if first is second or any((Cat.all_cats.get(str(cat.ID)) is not cat for cat in (first, second))):
        raise ValueError('The cross-Clan participants changed')
    if game.clan.your_cat is not first and game.clan.your_cat is not second:
        raise ValueError("This promise requires the player's own bond")
    pair = records.find(first, second) or courtship.new_acquaintance(first, second, game.clan.age)
    if pair.get('revision', 0) != expected_revision:
        raise ValueError('The saved bond changed. Reopen the choice.')
    if pair['stage'] == 'secret_mates':
        return dict(status='already_promised', pair=pair)
    if not courtship.can_promise(pair, first, second):
        return dict(status='promise_unavailable')
    with atomic(game, [first, second], rng=rng):
        updated = apply_promise(pair, first, second, game)
        saved = records.store(updated, first, second, expected_revision=expected_revision)
        return dict(status='promised', pair=saved)
