
from . import journal, lesson_support as social
from wilder_worlds_core import knowledge_receipts as receipts


def previous_visits(game, one, two):
    now = list(social.clock(game))
    result = []
    for row in social.state(game).records.values():
        action = row.get('social_action', {})
        stamp = action.get('clock')
        if (row.get('roles') == dict(actor=str(one.ID), target=str(two.ID))
                and action.get('action') == 'visit' and action.get('accepted') is True
                and action.get('completed') is True and isinstance(stamp, list)
                and receipts.tick(stamp) < receipts.tick(now)
                and row.get('uid') == journal.digest([social.KEY, str(one.ID), stamp])):
            result.append(row)
    return result


def shared_nursery(game, one, two):
    from .kit_play import remembered

    return any(row.get('location') == 'nursery_edge' for row in remembered(game, one, two, 'stone'))
