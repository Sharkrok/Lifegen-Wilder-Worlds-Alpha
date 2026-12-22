from copy import deepcopy

KEY = "ww_foreign_leader_lives"


class Counter:
    def __init__(self, cat, game):
        self.cat, self.game = cat, game

    def authority(self):
        cat, game = self.cat, self.game
        if cat is game.clan.leader:
            return "home"
        if str(cat.status.rank) != "leader" or cat.status.group != "other_clan":
            return None
        group = cat.status.group_ID
        if (
            not isinstance(group, str)
            or not group
            or game.used_group_IDs.get(group) != "other_clan"
            or sum(str(clan.group_ID) == group for clan in game.clan.all_other_clans)
            != 1
        ):
            raise ValueError("Foreign leader life authority needs review.")
        return group

    def record(self):
        beginning = self.cat.history.beginning
        if beginning is not None and not isinstance(beginning, dict):
            raise ValueError("Foreign leader history needs review.")
        if beginning is None or KEY not in beginning:
            return None
        row = beginning[KEY]
        if (
            not isinstance(row, dict)
            or type(row.get("schema")) is not int
            or row["schema"] != 1
            or not isinstance(row.get("groups"), dict)
        ):
            raise ValueError("Foreign leader lives schema needs review.")
        for group, count in row["groups"].items():
            if (
                not isinstance(group, str)
                or not group
                or group == "1"
                or type(count) is not int
                or not 0 <= count <= 9
            ):
                raise ValueError("Foreign leader remaining lives need review.")
        return row

    @property
    def remaining(self):
        authority = self.authority()
        if authority == "home":
            return self.game.clan.leader_lives
        if authority is None:
            return 0
        row = self.record()
        return row["groups"].get(authority, 9) if row is not None else 9

    @remaining.setter
    def remaining(self, value):
        authority = self.authority()
        previous = self.remaining
        if authority == "home":
            self.game.clan.leader_lives = value
            self.lost(previous, value)
            return
        if authority is None:
            return
        if type(value) is not int or value > 9:
            raise ValueError("Foreign leader remaining lives need review.")
        row = self.record()
        proposed = deepcopy(row) if row is not None else dict(schema=1, groups={})
        proposed["groups"][authority] = max(0, value)
        beginning = (
            deepcopy(self.cat.history.beginning)
            if self.cat.history.beginning is not None
            else {}
        )
        beginning[KEY] = proposed
        self.cat.history.beginning = beginning
        self.lost(previous, max(0, value))

    def lost(self, previous, remaining):
        if (
            type(previous) is int
            and type(remaining) is int
            and 0 < remaining < previous
        ):
            from .services import optional_callback

            recorder = optional_callback(self.game, "native.leader.loss-record")
            if recorder is not None:
                recorder(self.cat, previous, remaining)
            callback = optional_callback(self.game, "native.leader.life-loss")
            if callback is not None:
                callback(self.cat, previous, remaining)


def counter(cat, game):
    return Counter(cat, game)


def multiple_loss(cat, game, randint):

    remaining = counter(cat, game).remaining
    if remaining <= 2:
        return max(0, min(1, remaining))
    return randint(2, remaining - 1)


def notice(cat, game, native):
    lives = counter(cat, game)
    from .afterlife_notices import destination

    realm = destination(cat)
    if cat.dead:
        if realm is None:
            return ""
        import i18n

        key = "df" if realm == "the Dark Forest" else "sc"
        return i18n.t("cat.history.leader_lives_left_" + key, count=0)
    if lives.authority() == "home":
        return native()
    import i18n

    return i18n.t("cat.history.leader_lives_left_sc", count=lives.remaining)
