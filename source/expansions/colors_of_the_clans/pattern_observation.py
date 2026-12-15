"""Non-allelic provenance for markings illustrated during partial inheritance."""

from .genetics import GeneticsError

KEY = "wilder_worlds_pattern_observation"


def validate(value):
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "illustrated"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or value["illustrated"] is not True
    ):
        raise GeneticsError("Unsupported marking observation; preserve it for review")
    return value


def illustrated(cat):

    beginning = getattr(getattr(cat, "history", None), "beginning", None)
    if beginning is None:
        return False
    if not isinstance(beginning, dict):
        raise GeneticsError("Saved marking history needs review")
    if KEY not in beginning:
        return False
    validate(beginning[KEY])
    return True


def set_illustrated(cat, value):
    if type(value) is not bool:
        raise GeneticsError("Marking provenance needs a boolean decision")
    illustrated(cat)
    beginning = cat.history.beginning
    if value:
        if beginning is None:
            beginning = {}
            cat.history.beginning = beginning
        beginning[KEY] = {"schema": 1, "illustrated": True}
    elif beginning is not None:
        beginning.pop(KEY, None)
