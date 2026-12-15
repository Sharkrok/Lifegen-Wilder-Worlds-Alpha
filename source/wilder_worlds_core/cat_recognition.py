from .border_marks import familiar


def knows_name(observer, subject, group, game, *, known=None):
    if observer is subject or subject.ID in getattr(observer, "mate", ()):
        return True
    if not familiar(observer, subject, game):
        return False
    if known is None:
        from scripts.cat.enums import CatStanding

        standings = subject.status.get_standing_with_group(group) or ()
        known = any(
            value in standings for value in (CatStanding.KNOWN, CatStanding.MEMBER)
        )
    return bool(known)
