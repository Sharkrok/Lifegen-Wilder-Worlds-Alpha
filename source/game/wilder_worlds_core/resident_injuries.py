from contextlib import nullcontext

from . import clan_relations, clan_wars, resident_den_outsiders, river_events
from .clan_foundation import neighbor_age
from .foreign_leader_den import Target
from .hearing_jurisdiction import current_group, member, official
from .services import optional_callback


class Residence:
    def __init__(self, game, owner, group, clans):
        self.game = game
        self.owner = owner
        self.group = group
        self.clan = clans[group]
        self.displayname = str(self.clan.name).removesuffix("Clan")
        self.age = neighbor_age(game.clan, owner.all_cats, group)
        if not hasattr(game.clan, "_ww_resident_injury_events"):
            game.clan._ww_resident_injury_events = {}
        self.seen = game.clan._ww_resident_injury_events.setdefault(group, set())
        self.neighbors = [
            Target(game.clan, group, key, clan)
            for key, clan in clans.items()
            if key != group
        ]
        self.away = optional_callback(game, "native.camp.away_on_journey")
        self.map = {}
        runtime = getattr(game, "_wilder_worlds_runtime", None)
        capability = "beyond-the-borders.residence-map-read"
        if runtime is not None and capability in runtime.capabilities:
            territory = runtime.get(capability)()
            if territory.get("residence_scope", {}).get("group") == group:
                self.map = territory
        self.biome = (
            getattr(self.clan, "override_biome", None)
            or getattr(self.clan, "biome", None)
            or self.map.get("ecology", {}).get("biome")
            or ""
        ).casefold()
        self.camp = (getattr(self.clan, "camp_bg", None) or "").casefold()
        self.officials = {
            "lead_name": self.incumbent("leader"),
            "dep_name": self.incumbent("deputy"),
            "med_name": max(
                (
                    cat
                    for cat in self.population()
                    if cat.status.rank == "medicine cat" and not cat.not_working()
                ),
                key=lambda cat: cat.moons,
                default=None,
            ),
        }

    def present(self, cat):
        return (
            member(cat, self.group)
            and self.owner.all_cats.get(cat.ID) is cat
            and not cat.status.is_lost(self.group)
            and (self.away is None or not self.away(cat))
        )

    def population(self):
        return [cat for cat in self.owner.all_cats.values() if self.present(cat)]

    def incumbent(self, rank):
        cat = official(self.owner, self.game.clan, self.group, rank)
        return cat if self.present(cat) else None

    def has_river(self):
        return (
            river_events.announced_flood(self.clan)
            or river_events.native_river(self.clan)
            or river_events.mapped_river(
                self.map.get("sites", {}),
                biome=getattr(self.clan, "override_biome", None),
            )
        )

    def war(self):
        return clan_wars.active(self.game.clan, self.group)

    def opposing_target(self, war):
        return next(
            (target for target in self.neighbors if target.group_ID == war.opponent),
            None,
        )

    def permits(self, event, other):
        if "war" in event.sub_type:
            war = self.war()
            if (
                war is None
                or clan_wars.target_group(self.game.clan, other) != war.opponent
            ):
                return False
        if (
            event.event_id in (river_events.RIVER_FALL, river_events.RIVER_RESCUE)
            and not self.has_river()
        ):
            return False
        if not self.permits_encounters(event):
            return False
        store = type(self.game.clan.herb_supply)
        for block in event.supplies:
            provider = (
                "_ww_residence_resources"
                if block["type"] == "freshkill"
                else "_ww_residence_herbs"
            )
            core_food = block["type"] == "freshkill" and getattr(
                self.game.clan.freshkill_pile, "_ww_clan_prey", False
            )
            if not getattr(store, provider, False) and not core_food:
                return False
        texts = [
            event.text_template,
            *(
                line
                for block in event.relationships
                for line in block.get("log", {}).values()
            ),
        ]
        if other is None and (
            event.other_clan or any("o_c_n" in line for line in texts)
        ):
            return False
        return all(
            cat is not None or all(alias not in line for line in texts)
            for alias, cat in self.officials.items()
        )

    def permits_encounters(self, event):
        from .war_injury_actors import FRIEND
        from .outsider_encounters import EVENTS as outsider_scenes

        reviewed = (
            event.event_id in outsider_scenes
            and len(event.new_cat_attributes) == 1
            and "meeting" in event.new_cat_attributes[0]
            and outsider_scenes[event.event_id][0] in event.new_cat_attributes[0]
        )
        return (
            event.event_id == FRIEND
            or reviewed
            or not any(
                "meeting" not in block or "rogue" not in block
                for block in event.new_cat_attributes
            )
        )

    def reputation(self):
        return resident_den_outsiders.reputation(self.game.clan, self.group)

    def change_reputation(self, amount):
        resident_den_outsiders.adjust_reputation(self.game.clan, self.group, amount)

    def change_relations(self, other, amount):
        clan_relations.change(self.game, self.group, other.group_ID, amount)


def context(event_type, subject, game, owner):
    if event_type == "misc" and subject is not None:
        from .resident_misc import context as misc_context

        return misc_context(subject, game, owner)
    if (
        event_type not in ("health", "injury", "death", "birth_death")
        or subject is None
    ):
        return None
    world = game.clan
    group = current_group(world.your_cat, world)
    if (
        group is None
        or group == clan_relations.FOUNDING_GROUP
        or not member(subject, group)
    ):
        return None
    return Residence(game, owner, group, clan_relations.groups(world))


def stock_scope(event_type, subject, game):
    scope = getattr(game, "_ww_medical_resource_scope", None)
    if (
        event_type in ("health", "injury", "misc", "death", "birth_death")
        and subject is not None
        and scope is not None
    ):
        if current_group(subject, game.clan) is not None:
            return scope(subject)
    return nullcontext()
