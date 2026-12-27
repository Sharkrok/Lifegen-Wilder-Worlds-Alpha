from collections import defaultdict

_CONTAINERS = frozenset((dict, defaultdict, list, set, tuple))


class Graph:
    # A failed action must restore the same containers, not substitute copies.
    # Screens and other cats can still hold references to these dictionaries.
    # Remember each container once so shared references stay shared on rollback.

    def __init__(self):
        self.seen = set()
        # A patrol can reach thousands of history entries. Keep the originals
        # and copies in step so we only have to pair them if the patrol fails.
        self._targets = []
        self._copies = []
        self._shallow = {}
        self._factories = []

    def history(self, history):
        """Checkpoint the mutable part of a patrol or meeting history."""
        beginning = getattr(history, "beginning", None)
        if not isinstance(beginning, dict):
            self.object(history)
            return
        self.object(history, shallow_fields=("beginning",))
        # The nested relationship transaction sees this same history again.
        # It already has an index snapshot and the mutable rows below.
        self.seen.add(id(vars(history)))
        # These actions append life events, and publish new knowledge and
        # map records by replacement. Roll back the index and list themselves.
        # Keep tracing unfinished, unversioned and other live records.
        for key, value in beginning.items():
            if key == "brook_life_events" and isinstance(value, list):
                self.shallow(value)
            elif key == "brook_gatherings" and isinstance(value, dict):
                # Patrols publish new evidence by replacing the list. The
                # current Gathering and pending news can still change in place.
                self.shallow(value)
                for field, records in value.items():
                    if field in ("patrol_reports", "reports") and type(records) is list:
                        self.shallow(records)
                        if field == "reports" and records:
                            self.visit(records[-1])
                    else:
                        self.visit(records)
            elif key == "ww_known_deaths" and type(value) is dict:
                self.shallow(value)  # Each learned death adds a new receipt.
            elif key == "ww_contact_baseline" and type(value) is dict and value.keys() == {"prior"}:
                self.shallow(value)
                self.shallow(value["prior"])  # First impressions are set once.
            elif (key in ("brook_pois", "ww_residence_maps", "brook_personal_knowledge")
                  and isinstance(value, dict) and value.get("version") == 1):
                self.shallow(value)
            else:
                self.visit(value)

    def relationships(self, cat):
        # Logs and interactions can lead back to other cats. Keep those references
        # and save just the containers that a relationship change can mutate.
        self.shallow(cat.relationships)
        for relationship in cat.relationships.values():
            self.object(relationship)

    def object(self, value, *, shallow_fields=()):
        if value is None or not hasattr(value, "__dict__"):
            return
        fields = vars(value)
        if not shallow_fields:
            self.visit(fields)
            return
        self.shallow(fields)
        for key, entry in fields.items():
            if key in shallow_fields:
                self.shallow(entry)
            else:
                self.visit(entry)

    def shallow(self, value):
        if id(value) in self.seen or id(value) in self._shallow:
            return
        kind = type(value)
        if kind in (dict, defaultdict):
            saved = dict.copy(value)
            if kind is defaultdict:
                self._factories.append((value, value.default_factory))
        elif kind is list:
            saved = list(value)
        elif kind is set:
            saved = set(value)
        else:
            return
        self._shallow[id(value)] = saved
        self._targets.append(value)
        self._copies.append(saved)

    def visit(self, value):
        if id(value) in self.seen:
            return
        pending = [value]
        seen = self.seen
        targets = self._targets
        copies = self._copies
        shallow = self._shallow
        containers = _CONTAINERS
        while pending:
            current = pending.pop()
            kind = type(current)
            if kind not in containers:
                continue
            identity = id(current)
            if identity in seen:
                continue
            seen.add(identity)
            if kind is tuple:
                children = current
            elif shallow and identity in shallow:
                # The journal may share a row with a live activity. Follow the
                # original links if that activity needs a full savepoint.
                saved = shallow.pop(identity)
                children = saved.values() if kind is dict or kind is defaultdict else saved
            elif not current:
                # The original empty collection is enough to restore its identity.
                # Check shallow snapshots first in case it was emptied mid-action.
                if kind is defaultdict:
                    self._factories.append((current, current.default_factory))
                targets.append(current)
                copies.append(None)
                continue
            elif kind is dict or kind is defaultdict:
                saved = dict.copy(current)
                targets.append(current)
                copies.append(saved)
                if kind is defaultdict:
                    self._factories.append((current, current.default_factory))
                children = saved.values()
            elif kind is list:
                saved = current.copy()
                targets.append(current)
                copies.append(saved)
                children = saved
            else:
                targets.append(current)
                copies.append(current.copy())
                continue

            if (kind is list or kind is tuple) and len(children) > 8 and type(children[0]) is str:
                try:
                    "".join(children)
                except TypeError:
                    pass
                else:
                    continue
            for entry in children:
                if type(entry) in containers:
                    pending.append(entry)

    def restore(self):
        for target, factory in self._factories:
            target.default_factory = factory
        for target, saved in zip(self._targets, self._copies, strict=True):
            if saved is None:
                target.clear()
            elif type(target) in (dict, defaultdict):
                target.clear()
                target.update(saved)
            elif type(target) is list:
                target[:] = saved
            else:
                target.clear()
                target.update(saved)
