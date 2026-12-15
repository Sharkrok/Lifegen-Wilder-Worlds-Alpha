from integration.quarter_moon.clock import Calendar, KEY as WEEKLY_CLOCK

KEY = "ww_group_history_schema"
SCHEMA = 1


def needs_legacy_conversion(data):
    if KEY not in data:
        if WEEKLY_CLOCK in data:
            if data[WEEKLY_CLOCK] is None:
                raise ValueError("The saved weekly Clan clock is empty")
            Calendar.load(data["clanage"], data[WEEKLY_CLOCK])
            return False
        return True
    if type(data[KEY]) is not int or data[KEY] != SCHEMA:
        raise ValueError("The saved group-history encoding needs review")
    return False
