from .services import optional_callback


def attempt(cat, clan, pregnancy, game, same_sex):
    callback = optional_callback(game, "native.pregnancy.anonymous_litter")
    return False if callback is None else callback(cat, clan, pregnancy, same_sex)


def selected_outsider(cat, partner, clan, pregnancy, game, same_sex):
    callback = optional_callback(game, "native.pregnancy.outsider_litter")
    return (
        False if callback is None else callback(cat, partner, clan, pregnancy, same_sex)
    )
