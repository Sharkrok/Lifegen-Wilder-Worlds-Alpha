from .resident_injuries import Residence as NativeResidence
from .hearing_jurisdiction import current_group, shunned
from .clan_relations import groups


ENCOUNTERS = {
    "dst_misc_any_loner1": (("meeting", "loner", "exists"),),
    "gen_misc_any_hardtofind_kittypet2": (("meeting", "kittypet", "exists"),),
    "gen_misc_any_hardtofind_outsider1": (("meeting", "loner", "exists"),),
    "gen_misc_any_hardtofind_outsider2": (("meeting", "loner", "exists"),),
    "gen_misc_any_hardtofind_outsider3": (("meeting", "loner", "exists"),),
    "gen_misc_any_hardtofind_rogue1": (("meeting", "rogue", "exists"),),
    "gen_misc_any_hardtofind_rogue3": (("meeting", "rogue", "exists"),),
    "gen_misc_any_hardtofind_rogue4": (("meeting", "rogue", "exists"),),
    "gen_misc_any_medicinecatscandolous2": (
        ("loner", "meeting", "backstory:wandering_healer2", "exists"),
    ),
    "gen_misc_any_nothostile_otherclanapp1": (
        ("meeting", "clancat", "age:adolescent"),
    ),
    "gen_misc_any_nothostile_strangermeeting1": (
        ("exists", "meeting", "loner", "rogue"),
    ),
    "gen_misc_any_nothostile_strangermeeting2": (("exists", "meeting", "kittypet"),),
    "gen_misc_any_scandalous_loner1": (("meeting", "loner", "exists"),),
    "gen_misc_any_scandalous_loner2": (("meeting", "loner", "exists"),),
    "gen_misc_any_scandalous_loner3": (("meeting", "loner", "exists"),),
    "gen_misc_any_scandalous_rogue1": (("meeting", "rogue", "exists"),),
    "gen_misc_any_scandalous_rogue2": (("meeting", "rogue", "exists"),),
    "gen_misc_any_scandalous_rogue3": (("meeting", "rogue", "exists"),),
    "gen_misc_any_welcoming_strangermeeting1": (
        ("exists", "meeting", "loner", "rogue"),
    ),
    "gen_misc_any_welcoming_strangermeeting2": (
        (
            "exists",
            "meeting",
            "loner",
            "rogue",
            "status:medicine cat",
            "backstory:wandering_healer1, wandering_healer2",
        ),
    ),
    "gen_misc_hitmanfailedmurder1": (("age:adult", "rogue", "meeting", "exists"),),
    "gen_misc_hitmanfailedmurder2": (
        ("age:adult", "rogue", "meeting", "dead", "exists"),
    ),
    "gen_misc_war_kittypetendwar": (("exists", "meeting", "kittypet"),),
    "gen_misc_war_kittypetnaive": (("exists", "meeting", "kittypet"),),
    "gen_misc_war_lonerendwar": (("exists", "meeting", "loner"),),
    "gen_misc_war_nosykittypet": (("exists", "meeting", "loner"),),
    "gen_misc_war_nosyloner": (("exists", "meeting", "loner"),),
    "multi_misc_any_hardtofind_kittypet1": (("meeting", "kittypet", "exists"),),
    "multi_misc_any_hardtofind_rogue2": (("meeting", "rogue", "exists"),),
    "multi_misc_any_scandalous_kittypet1": (("meeting", "kittypet", "exists"),),
    "multi_misc_any_scandalous_kittypet2": (("meeting", "kittypet", "exists"),),
    "multi_misc_any_scandalous_kittypet3": (("meeting", "kittypet", "exists"),),
    "multi_misc_any_scandalous_kittypet4": (("meeting", "kittypet", "exists"),),
    "multi_misc_any_scandalous_kittypet5": (("meeting", "kittypet", "exists"),),
}


class Residence(NativeResidence):
    def __init__(self, game, owner, group, clans):
        super().__init__(game, owner, group, clans)
        self.officials = {
            alias: cat if cat is not None and not shunned(cat, group) else None
            for alias, cat in self.officials.items()
        }
        self.officials["med_name"] = max(
            (
                cat
                for cat in self.population()
                if str(cat.status.rank) == "medicine cat"
                and not cat.not_working()
                and not shunned(cat, group)
                and not getattr(cat, "example", False)
            ),
            key=lambda cat: cat.moons,
            default=None,
        )

    def permits_encounters(self, event):
        if not event.new_cat_attributes:
            return True
        return tuple(
            tuple(block) for block in event.new_cat_attributes
        ) == ENCOUNTERS.get(event.event_id)


def context(subject, game, owner):
    group = current_group(subject, game.clan)
    if group in (None, "1"):
        return None
    return Residence(game, owner, group, groups(game.clan))
