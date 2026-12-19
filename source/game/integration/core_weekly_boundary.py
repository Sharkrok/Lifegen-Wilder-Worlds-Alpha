"""Keep Core weekly play independent of campaign and expedition execution."""
def require_core_save(game):
    if getattr(game.clan, '_ww_campaign', None):
        raise ValueError('This Core candidate does not load campaign saves. Use a separate Core review Clan.')

def visible(game, patient, cats):
    require_core_save(game)
    return True

def retain(game, patient, event_start, herb_start):
    raise ValueError('Campaign remote-health retention is unavailable in this Core candidate')


def require_core_edit(game, action):
    require_core_save(game)
    if not isinstance(action, str) or not action:
        raise ValueError('The requested edit needs an action description')
