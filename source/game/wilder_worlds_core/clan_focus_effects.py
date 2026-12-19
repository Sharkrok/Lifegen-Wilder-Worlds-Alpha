from types import SimpleNamespace
import random
from . import clan_focus as rules, clan_relations
from .hearing_jurisdiction import member, current_group, shunned
from .services import optional_callback
from .residence_resources import resource_scope
from .leadership_journey import savepoint
from .object_graph import Graph


class Scope:
    def __init__(self, owner, game, group):
        self.owner, self.game, self.group = owner, game, group
        self.row = rules.read(game, group)
        self.events = []
        self.food_events = []
        self.view = SimpleNamespace(
            freshkill_pile=game.clan.freshkill_pile,
            herb_supply=game.clan.herb_supply,
            clans_in_focus=self.row["targets"],
            all_other_clans=[
                SimpleNamespace(group_ID=key, name=clan.name)
                for key, clan in clan_relations.groups(game.clan).items()
                if key != group
            ],
        )

    def people(self):
        return [cat for cat in self.owner.all_cats.values() if member(cat, self.group)]

    def member(self, cat):
        return member(cat, self.group)

    def available(self, cat):
        away = optional_callback(self.game, "native.camp.away_on_journey")
        return (
            self.member(cat)
            and cat.in_camp
            and not cat.not_working()
            and not shunned(cat, self.group)
            and (away is None or not away(cat))
        )

    def find_roles(self, ranks, *, working=False, sort=False):
        people = [
            cat
            for cat in self.people()
            if cat.status.rank in ranks and (not working or self.available(cat))
        ]
        return (
            sorted(people, key=lambda cat: cat.moons, reverse=True) if sort else people
        )

    def setting(self, name):
        if self.view.freshkill_pile is None and self.row["code"] in (
            "hunting",
            "hoarding",
            "raid_other_clans",
        ):
            return name == "business_as_usual"
        return (
            self.row["code"] == name
            if name in rules.CODES
            else rules.native_settings().get(name)
        )

    def change_reputation(self, amount):
        rules.change_reputation(self.game, self.group, amount)

    def change_relations(self, target, amount):
        return clan_relations.change(self.game, self.group, target.group_ID, amount)


def process(game, owner, native):

    for group in clan_relations.groups(game.clan):
        row = rules.read(game, group)
        if row["effect_tick"] == rules.tick(game):
            continue
        scope = Scope(owner, game, group)
        if scope.setting("business_as_usual") or scope.setting("rest_and_recover"):
            data = rules.store(game.clan)
            data["clans"][group] = dict(
                row, effect_tick=rules.tick(game), effect_revision=row["revision"]
            )
            setattr(game.clan, rules.FIELD, data)
            continue
        context = (
            dict(category="clangen")
            if group == "1"
            else dict(
                category="lifegen",
                residence=dict(kind="foreign", group=group, group_type="other_clan"),
            )
        )
        stock = Graph()
        stock.object(game.clan.freshkill_pile)
        stock.object(game.clan.herb_supply)
        try:
            with savepoint(owner, game, random):
                with resource_scope(game, context):
                    native(scope)
                data = rules.store(game.clan)
                data["clans"][group] = dict(
                    row, effect_tick=rules.tick(game), effect_revision=row["revision"]
                )
                setattr(game.clan, rules.FIELD, data)
                if current_group(game.clan.your_cat, game.clan) == group:
                    for event in reversed(scope.events):
                        game.cur_events_list.insert(0, event)
                    game.freshkill_event_list.extend(scope.food_events)
        except BaseException:
            stock.restore()
            raise
