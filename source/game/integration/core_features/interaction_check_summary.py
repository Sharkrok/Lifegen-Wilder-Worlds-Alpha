"""Player-facing explanation of relationship maintenance findings."""

def summary(name, added, repaired, actors, unsaved):
    problems = bool(added or repaired or actors)
    if problems:
        text = name + " has relationship data that can be updated.\n\n"
        if added:
            text += "Some cats are missing relationship entries. Existing saved feelings will be restored where available; otherwise they start neutral. This does not mean those cats have met or become friends.\n\n"
        if repaired or actors:
            text += "Some relationship, mate or mentor links need correction. Choose See proposed changes to check which cats are affected.\n\n"
        text += "Choose Review fixes to continue, or Back to leave things as they are."
    elif unsaved:
        text = "No relationship fixes are needed.\n\nUse the game's normal Save button to save the current relationship data."
    else:
        text = "No relationship fixes are needed.\n\nYou can close this window and keep playing."
    return text + "\n\nExisting feelings and memories are preserved. This check does not use up any interactions."
