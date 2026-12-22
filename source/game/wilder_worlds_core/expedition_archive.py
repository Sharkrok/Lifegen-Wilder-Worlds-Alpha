from copy import deepcopy

KEY = "ww_clan_expeditions"
FIELD = "_ww_saved_expedition_archive"
NEWS_KEY = "ww_expedition_gathering"
NEWS_FIELD = "_ww_expedition_gathering"
FIELDS = ((KEY, FIELD), (NEWS_KEY, NEWS_FIELD))


def restore(clan, data):
    for key, field in FIELDS:
        if key in data:
            setattr(clan, field, deepcopy(data[key]))
        elif hasattr(clan, field):
            delattr(clan, field)


def save(clan, data):
    for key, field in FIELDS:
        if hasattr(clan, field):
            data[key] = deepcopy(getattr(clan, field))
