from .clan_relations import FOUNDING_GROUP, groups, score
from .den_navigation import remember_profile_visit, restore_profile_visit
from .leader_den_relationships import resolve_clan_event


KEY = "ww_resident_den_actions"
FIELD = "_ww_resident_den_actions"
ACTIONS = frozenset(
    ("offend", "praise", "provoke", "befriend", "antagonize", "appease")
)


class Target:
    def __init__(self, world, resident, group, clan):
        self.group_ID = group
        self.name = getattr(clan, "displayname", clan.name)
        self.temperament = clan.temperament
        self.clan = clan
        self.relations = score(world, resident, group)

    @property
    def chosen_symbol(self):
        return self.clan.chosen_symbol

    @chosen_symbol.setter
    def chosen_symbol(self, value):
        self.clan.chosen_symbol = value

    def get_standing(self):
        from scripts.clan import OtherClan

        return OtherClan.get_standing(self)


class Residence:
    def __init__(self, game, owner, *, hearing_group=None):
        self.world = game.clan
        self.player = self.world.your_cat
        registered = groups(self.world)
        group = hearing_group
        if group is None and self.player and not self.player.dead:
            group = str(self.player.status.group_ID)
        self.group = group if group in registered else FOUNDING_GROUP
        self.foreign = self.group != FOUNDING_GROUP
        self.clan = registered[self.group]
        self.territory = str(
            getattr(self.clan, "biome", None) or self.world.biome
        ).lower()

        self.territory = {"wetlands": "forest", "desert": "plains"}.get(
            self.territory, self.territory
        )
        self.camp = str(getattr(self.clan, "camp_bg", None) or "camp1").lower()
        if not self.foreign:
            self.camp = self.world.camp_bg.lower()
            self.leader = self.world.leader
            self.deputy = self.world.deputy
            self.targets = list(self.world.all_other_clans)
        else:
            self.leader = next(
                (
                    cat
                    for cat in owner.all_cats.values()
                    if self.member(cat) and cat.status.is_leader
                ),
                None,
            )
            self.deputy = next(
                (
                    cat
                    for cat in owner.all_cats.values()
                    if self.member(cat) and cat.status.rank.name == "DEPUTY"
                ),
                None,
            )
            self.targets = [
                Target(self.world, self.group, key, clan)
                for key, clan in registered.items()
                if key != self.group
            ]

    def member(self, cat):
        if not self.foreign:
            return cat.status.alive_in_player_clan
        return (
            not cat.dead
            and not cat.faded
            and not cat.status.is_outsider
            and str(cat.status.group_ID) == self.group
        )

    def current(self, game):
        return (
            game.clan is self.world
            and game.clan.your_cat is self.player
            and self.member(self.player)
        )


def working_healers(residence, owner, ranks, native_lookup):
    if not residence.foreign:
        return native_lookup(owner, ranks=ranks, working=True, sort=True)
    return sorted(
        (
            cat
            for cat in owner.all_cats.values()
            if residence.member(cat)
            and not cat.not_working()
            and cat.status.rank in ranks
        ),
        key=lambda cat: cat.moons,
        reverse=True,
    )


def temper_text(residence, translate):
    first, second = residence.clan.temperament
    temperament = translate(
        "screens.leader_den.clan_temper",
        first_temper=translate(f"screens.leader_den.{first}"),
        second_temper=translate(f"screens.leader_den.{second}"),
    )
    text = translate("screens.leader_den.temper_text", temper=temperament)
    if residence.foreign:
        name = translate("general.clan", name=str(residence.clan.name))
        text = text.replace("c_n", name)
    return text


def leader_sprite(residence, native_image, rect, sprite, **kwargs):
    if not residence.foreign:
        return native_image(rect, sprite, **kwargs)
    from scripts.ui.elements.sprite_button import UISpriteButton

    return UISpriteButton(
        rect,
        sprite,
        cat_object=residence.leader,
        **kwargs,
        tool_tip_text=str(residence.leader.name),
    )


def open_leader(screen, game, owner):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.screens.enums import GameScreen

    residence = screen._ww_den
    leader = residence.leader
    if (
        residence.current(game)
        and owner.all_cats.get(leader.ID) is leader
        and residence.member(leader)
        and leader.status.is_leader
    ):
        remember_profile_visit(screen, game)
        switch_set_value(Switch.cat, leader.ID)
        screen.change_screen(GameScreen.PROFILE)


def back_screen(screen, game):
    from .den_navigation import back_screen as destination

    return destination(screen, game)


def _choices(world, value):
    if not isinstance(value, dict):
        raise ValueError("Saved Leader Den actions need review")
    registered = groups(world)
    for group, row in value.items():
        if (
            group == FOUNDING_GROUP
            or group not in registered
            or not isinstance(row, dict)
            or set(row) != {"target", "actor", "action", "success"}
            or not isinstance(row["target"], str)
            or row["target"] not in registered
            or row["target"] == group
            or not isinstance(row["actor"], str)
            or not row["actor"]
            or not isinstance(row["action"], str)
            or row["action"] not in ACTIONS
            or type(row["success"]) is not bool
        ):
            raise ValueError("A saved Leader Den action needs review")
    return value


def save(world, data):
    if (value := getattr(world, FIELD, None)) is not None:
        data[KEY] = _choices(world, value)


def restore(world, data):
    if KEY in data:
        setattr(world, FIELD, _choices(world, data[KEY]))


def pending(residence):
    return getattr(residence.world, FIELD, {}).get(residence.group)


def acknowledge(world, group, target, action):

    actions = getattr(world, FIELD, {})
    queued = actions.get(group)
    if queued and (queued["target"], queued["action"]) == (target, action):
        remaining = dict(_choices(world, actions))
        del remaining[group]
        setattr(world, FIELD, remaining)


def queue(game, residence, target, actor, action, success):
    if (
        not residence.foreign
        or not residence.current(game)
        or target not in residence.targets
        or actor is None
        or not residence.member(actor)
        or actor.not_working()
    ):
        return
    world = residence.world
    queued = dict(getattr(world, FIELD, {}))
    queued[residence.group] = dict(
        target=target.group_ID, actor=actor.ID, action=action, success=success
    )
    setattr(world, FIELD, _choices(world, queued))


def resolve(game, owner, generate, adjust, event_factory, choose, translate):

    world = game.clan
    pending_actions = getattr(world, FIELD, None)
    if not pending_actions:
        return
    registered = groups(world)
    remaining = dict(_choices(world, pending_actions))
    for group, row in pending_actions.items():
        actor = owner.all_cats.get(row["actor"])
        if (
            actor is not None
            and not actor.dead
            and not actor.faded
            and not actor.not_working()
            and not actor.status.is_outsider
            and str(actor.status.group_ID) == group
        ):
            clan = registered[group]
            target = registered[row["target"]]
            events = generate(
                cat=actor,
                other_clan_temper=target.temperament,
                player_clan_temper=clan.temperament,
                event_type="other_clan",
                interaction_type=row["action"],
                success=row["success"],
            )
            resolve_clan_event(
                game,
                owner,
                actor,
                group,
                row["target"],
                events,
                adjust,
                event_factory,
                choose,
                translate,
            )
        remaining.pop(group)
        setattr(world, FIELD, remaining)
