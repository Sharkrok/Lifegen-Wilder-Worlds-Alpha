from functools import wraps

from .hearing_jurisdiction import current_group


def local_pair(first, second, world):

    groups = [current_group(cat, world) for cat in (first, second)]
    if (
        not first.dead
        and not second.dead
        and first.status.is_outsider != second.status.is_outsider
        and second.ID in first.mate
        and first.ID in second.mate
    ):
        return False
    return None in groups or groups[0] == groups[1]


def short_allowed(event, first, second, world):

    return second is None or local_pair(first, second, world)


def candidates(event, cats, first, world):
    return [cat for cat in cats if short_allowed(event, first, cat, world)]


def install_short(owner, game):

    if owner.__dict__.get("_ww_local_social_residence", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if not short_allowed(self, self.main_cat, self.random_cat, game.clan):
            return None
        return native(self, *args, **kwargs)

    owner.execute_event = execute
    owner._ww_local_social_residence = True


def mate_text(key, poly, first, second, world, rng):

    groups = [current_group(cat, world) for cat in (first, second)]
    if (
        not first.dead
        and not second.dead
        and first.status.is_outsider != second.status.is_outsider
        and any(group is not None for group in groups)
    ):
        outcomes = {
            "rejected": "Away from camp, m_c asks r_c to become mates. r_c does not return those feelings, and they go their separate ways.",
            "makeup_fail": "m_c meets r_c away from camp and asks to be mates again. r_c refuses to renew their partnership.",
            "high_romantic_makeup": "Away from camp, m_c and r_c talk through their separation and choose to become mates again. They still have separate homes to return to.",
            "low_romantic_makeup": "m_c and r_c renew their promise after a quiet conversation away from camp. Each keeps their own home.",
            "like_to_romance": "Meeting away from camp, m_c and r_c admit their friendship has grown into love. They choose to be mates while keeping their separate lives.",
            "high_romantic": "m_c and r_c meet away from camp and promise themselves to each other. Their new partnership does not change where either cat lives.",
            "low_romantic": "Away from camp, m_c and r_c exchange a hesitant promise as mates before going their separate ways.",
        }
        if key not in outcomes:
            raise ValueError("This outsider mate decision has no contextual account.")
        return outcomes[key]
    if None in groups or groups[0] == groups[1]:
        return None
    if key == "rejected":
        options = (
            "At the border, m_c asks r_c to become mates, but r_c does not return those feelings. They leave for their separate Clans.",
            "m_c finds a quiet moment at the border to confess to r_c. The answer is no, and m_c heads home alone.",
        )
    elif key == "makeup_fail":
        options = (
            "m_c meets r_c at the border and asks to be mates again. r_c refuses; they return to their separate Clans without renewing their promise.",
            "At the border, m_c admits to missing their old relationship. r_c does not want to try again, and they part without reconciling.",
        )
    elif key in ("high_romantic_makeup", "low_romantic_makeup"):
        options = (
            "m_c and r_c meet at the border to talk through their separation. They choose to become mates again, although they still have different Clans to return to.",
            "After talking at the border, m_c and r_c renew their promise as mates. Making up does not change either cat's Clan; they part when it is time to go home.",
        )
    elif key == "like_to_romance":
        options = (
            "At the border, m_c and r_c admit that their friendship has grown into love. They choose each other as mates before returning to their separate Clans.",
            "m_c and r_c linger at the border, reluctant to end their conversation. This time they part as mates, with the distance between their Clans still ahead of them.",
        )
    elif key in ("high_romantic", "low_romantic"):
        cautious = any(
            str(cat.personality.trait).casefold()
            in ("careful", "nervous", "reserved", "responsible", "loyal")
            for cat in (first, second)
        )
        options = (
            (
                "At the border, m_c and r_c exchange a hesitant promise as mates. Neither can ignore the loyalties waiting in their separate Clans.",
            )
            if cautious
            else (
                "m_c and r_c meet at the border and choose each other as mates. When they part, each still has a different Clan to return to.",
                "Beneath the open sky at the border, m_c and r_c promise to remain mates despite the distance between their Clans.",
            )
        )
    else:
        raise ValueError("This cross-Clan mate decision has no contextual account.")
    return rng.choice(options)
