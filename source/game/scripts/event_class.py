# pylint: disable=line-too-long
"""

TODO: Docs


"""
from copy import deepcopy
from wilder_worlds_core.event_records import KNOWN
'\n\nTODO: Docs\n\n\n'

# pylint: enable=line-too-long
class Single_Event:
    """A class to hold info regarding a single event"""

    def __init__(self, text, types=None, cats_involved=None, cat_dict=None):
        """text: The event text.
        types: Which types of event, in a list or tuple. Current options are:
                "relation", "ceremony", "birth_death", "health", "other_clans", "misc"
        cat_involved: list or tuples of the IDs of cats involved in the event
        cat_dict: dict suitable for event_text_adjust containing the
        """
        self.text = text
        if isinstance(types, str):
            self.types = []
            self.types.append(types)
        elif isinstance(types, list) or isinstance(types, tuple):
            self.types = list(types)
        else:
            self.types = []
        self.cat_dict = cat_dict if cat_dict else {}
        if isinstance(cats_involved, str):
            self.cats_involved = []
            self.cats_involved.append(cats_involved)
        elif isinstance(cats_involved, list) or isinstance(cats_involved, tuple):
            self.cats_involved = list(cats_involved)
        else:
            self.cats_involved = []
        # if cats involved wasn't specified but cats dict was, use that as cats involved
        if self.cat_dict and self.cats_involved == []:
            self.cats_involved = [cat.ID for cat in self.cat_dict.values()]
        self._ww_rescue_fresh = True

    def to_dict(self):
        """
        Convert Single_Event to dictionary.
        """
        cat_dict = deepcopy(getattr(self, '_ww_unresolved_cat_dict', {}))
        cat_dict.update(self.cat_dict.copy() if self.cat_dict else {})
        if self.cat_dict:
            for abbr, kitty in self.cat_dict.items():
                cat_dict[abbr] = kitty.ID
        result = {key: deepcopy(value) for key, value in getattr(self, '_ww_event_unknown_fields', {}).items() if key not in KNOWN}
        result.update({'text': self.text, 'types': self.types, 'cats_involved': self.cats_involved, 'cat_dict': cat_dict})
        return result

    @staticmethod
    def from_dict(record, Cat):
        """
        Return new Single_Event based on dict.

        dict: The dictionary to convert to Single_Event.
        """
        # Wilder Worlds behavior:
        # Return new Single_Event based on dict.
        # 
        # record: The dictionary to convert to Single_Event.
        if not isinstance(record, dict) or 'text' not in record:
            return None
        if not isinstance(record['text'], (str, list)) or (isinstance(record['text'], list) and any((not isinstance(part, str) for part in record['text']))):
            return None
        cat_dict = deepcopy(record.get('cat_dict', None))
        unresolved = {}
        if cat_dict:
            for abbr, kitty in cat_dict.copy().items():
                kitty_exists = _ww_event_cat(Cat, kitty)
                if kitty_exists:
                    cat_dict[abbr] = kitty_exists
                else:
                    unresolved[abbr] = kitty
                    del cat_dict[abbr]
        event = Single_Event(text=record['text'], types=record.get('types', None), cats_involved=record.get('cats_involved', None), cat_dict=cat_dict)
        event._ww_event_unknown_fields = {key: deepcopy(value) for key, value in record.items() if key not in KNOWN}
        event._ww_unresolved_cat_dict = unresolved
        event._ww_rescue_fresh = False
        return event

    def __eq__(self, obj):
        return self.text == obj.text
from wilder_worlds_core.historical_cats import safe_fetch as _ww_event_cat
from wilder_worlds_core import remembrance as _ww_remembrance
_ww_remembrance.install_events(Single_Event)
