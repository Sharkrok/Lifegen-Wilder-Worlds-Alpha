
from dataclasses import dataclass
from collections import defaultdict

from wilder_worlds_core import clan_wars
from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups
from wilder_worlds_core.foreign_leader_den import Target
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.starting_families import family_tree_only

from .guidance import skill_info, role_ideas


def residence_labels(clan):
    home = str(clan.displayname).removesuffix('Clan') + 'Clan'
    names = {'1': home, '2': 'StarClan', '3': 'Unknown residence',
             '4': 'Dark Forest', '5': 'Rogue group', '6': 'Loner group', '7': 'Household',
             'exiled': 'Exiled from ' + home}
    names.update({str(other.group_ID): str(other.name).removesuffix('Clan') + 'Clan'
                  for other in clan.all_other_clans})
    return names


@dataclass(frozen=True)
class SocialScore:
    cat_id: str
    coverage: int
    like: float
    respect: float
    trust: float
    disliked: int


@dataclass(frozen=True)
class Ranking:
    cat_id: str
    name: str
    detail: str


def residence_key(cat):
    group = str(cat.status.group_ID or '')
    if group in ('2', '3', '4'):
        return group
    if group not in ('', '1', '5', '6', '7') and not getattr(cat.status, 'is_outsider', True):
        return group
    if cat.status.is_exiled('1'):
        return 'exiled'
    return group or 'unassigned-' + str(cat.status.rank)


def residence_groups(cats, player=None):
    groups = defaultdict(list)
    for cat in cats.values():
        if cat.moons >= 0 and not family_tree_only(cat, player):
            groups[residence_key(cat)].append(cat)
    return {key: tuple(sorted(rows, key=lambda cat: (str(cat.name).casefold(), str(cat.ID))))
            for key, rows in groups.items()}


def social_scores(members):

    ids = {str(cat.ID) for cat in members}
    incoming = defaultdict(list)
    for source in members:
        for target_id, relationship in source.relationships.items():
            target = str(target_id)
            if (target not in ids or target == str(source.ID)
                    or str(relationship.cat_from.ID) != str(source.ID)
                    or str(relationship.cat_to.ID) != target):
                continue
            incoming[target].append(relationship)
    return tuple(SocialScore(identifier, len(rows),
                            sum(r.like for r in rows) / len(rows),
                            sum(r.respect for r in rows) / len(rows),
                            sum(r.trust for r in rows) / len(rows),
                            sum(r.like < 0 for r in rows))
                 for identifier, rows in sorted(incoming.items()))


def area_rankings(members):
    cats = {str(cat.ID): cat for cat in members}
    def row(cat, detail):
        return Ranking(str(cat.ID), str(cat.name), detail)
    def tie(cat):
        return str(cat.name).casefold(), str(cat.ID)
    result = {'Experience': tuple(row(cat, f'{cat.experience} experience') for cat in
                                  sorted(members, key=lambda c: (-c.experience, *tie(c)))[:3])}
    fighters, fits = [], defaultdict(list)
    for cat in members:
        skills = skill_info(cat)
        fighting = [s for s in skills if s.path in ('FIGHTER', 'BRAWLER', 'AMBUSHER') and s.tier > 0]
        if fighting:
            best = max(fighting, key=lambda s: (s.tier, s.points))
            fighters.append((cat, best))
        for idea in role_ideas(skills):
            if idea.tier > 0:
                fits[idea.role].append((cat, idea))
    fighters.sort(key=lambda pair: (-pair[1].tier, -pair[1].points, -pair[0].experience, *tie(pair[0])))
    result['Fighting'] = tuple(row(cat, f'{skill.label} | tier {skill.tier} | {skill.points} points')
                               for cat, skill in fighters[:3])
    best_fits = []
    for role, candidates in sorted(fits.items()):
        cat, idea = min(candidates, key=lambda pair: (-pair[1].tier, -pair[0].experience, *tie(pair[0])))
        best_fits.append(row(cat, f'{role}: {idea.fit}'))
    result['Role fits'] = tuple(best_fits)
    social = social_scores(members)
    for title, attribute in (('Respect', 'respect'), ('Like', 'like'), ('Trust', 'trust')):
        values = sorted(social, key=lambda s: (-getattr(s, attribute), *tie(cats[s.cat_id])))[:3]
        result[title] = tuple(row(cats[s.cat_id], f'{getattr(s, attribute):.1f} average {attribute} | {s.coverage} incoming records')
                               for s in values)
    disliked = sorted((s for s in social if s.disliked),
                      key=lambda s: (-s.disliked, s.like, *tie(cats[s.cat_id])))[:3]
    result['Dislike'] = tuple(row(cats[s.cat_id], f'{s.disliked} negative opinions | {s.like:.1f} average like | {s.coverage} records')
                              for s in disliked)
    result['Age'] = tuple(row(cat, f'{cat.moons} moons | {cat.status.rank}') for cat in
                          sorted(members, key=lambda c: (-c.moons, *tie(c)))[:3])
    return result


def other_clan_records(clan):
    player = getattr(clan, 'your_cat', None)
    group = current_group(player, clan) if player is not None else FOUNDING_GROUP
    if group is None:
        return ()
    war = clan_wars.active(clan, group)
    duration = clan_wars.duration(clan, group)
    rows = []
    for other_group, other in groups(clan).items():
        if other_group == group:
            continue
        target = other if group == FOUNDING_GROUP else Target(clan, group, other_group, other)
        name = str(getattr(other, 'displayname', None) or other.name).removesuffix('Clan') + 'Clan'
        rows.append(dict(name=name, group=other_group, relations=target.relations,
                         standing=target.get_standing(), temperament=tuple(target.temperament),
                         war_duration=duration if war is not None and war.opponent == other_group else None))
    return tuple(rows)
