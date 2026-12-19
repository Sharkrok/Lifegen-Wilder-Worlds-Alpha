from wilder_worlds_core import clan_relations, clan_wars
from wilder_worlds_core.hearing_jurisdiction import member, official
from wilder_worlds_core.services import optional_callback, rank
from . import intrigue_state as state, mentorship, stolen_kits
DARK = {'bloodthirsty', 'cold', 'vengeful', 'cunning', 'sneaky', 'ambitious', 'arrogant', 'manipulative', 'bullying'}

def evil(cat):
    return bool(cat is not None and (cat.joined_df or str(cat.personality.trait).lower() in DARK or (cat.personality.lawfulness <= 4 and cat.personality.aggression >= 11) or (cat.history.beginning or {}).get('brook_leader_child', {}).get('dark_hearted')))

def working(cat, group, game):
    away = optional_callback(game, 'native.camp.away_on_journey')
    return member(cat, group) and (not cat.faded) and (cat.moons >= 12) and (not cat.not_working()) and (rank(cat) in ('warrior', 'deputy', 'leader')) and (not (away and away(cat)))

def roster(owner, game, group):
    return [cat for cat in owner.all_cats_list if working(cat, group, game)]

def close(cat, other):
    rel = cat.relationships.get(other.ID)
    return rel is not None and rel.like >= 45 and (rel.trust >= 35)

def allies(leader, group, owner, game):
    available = [cat for cat in roster(owner, game, group) if cat is not leader and cat is not game.clan.your_cat]
    dark = [cat for cat in available if cat.joined_df]
    return [cat for cat in available if close(leader, cat) or any((cat is not teacher and close(teacher, cat) for teacher in dark))]

def strength(cats):
    result = 0
    for cat in cats:
        fighter = max((skill.tier for skill in (cat.skills.primary, cat.skills.secondary) if skill and skill.path.name in ('FIGHTER', 'BRAWLER', 'AMBUSHER', 'CLEVER')), default=0)
        result += 25 + float(cat.experience) + fighter * 25 + float(getattr(cat, 'courage', 0)) * 2
    return result

def kits(owner, group):
    return [cat for cat in owner.all_cats_list if member(cat, group) and (not cat.faded) and (0 <= cat.moons < 6) and (rank(cat) in ('kitten', 'newborn')) and (stolen_kits.origin(cat) is None)]

def territory_key(first, second):
    return '|'.join(sorted((first, second)))

def plots(book, first, second):
    pair = territory_key(first, second)
    return book['territory'].get(pair, 0) * (1 if first < second else -1)

def scope(game, group):
    from wilder_worlds_core.residence_resources import resource_scope
    return resource_scope(game, dict(category='clangen', residence=dict(kind='home' if group == '1' else 'foreign', group=group, group_type='player_clan' if group == '1' else 'other_clan')))

def prey(game, group, amount=None):
    pile = game.clan.freshkill_pile
    if pile is None:
        return 0
    with scope(game, group):
        before = pile.total_amount
        if amount is not None:
            if amount > 0:
                pile.add_freshkill(amount, apply_outsider_yield=False)
            else:
                pile.remove_freshkill(min(before, -amount))
                pile.update_total_amount()
        return pile.total_amount if amount is None else pile.total_amount - before

def plan(leader, group, target, kind, owner, game, rng, *, patrol=None):
    mentorship.require(group != target and {group, target} <= clan_relations.groups(game.clan).keys() and (official(owner, game.clan, group, 'leader') is leader) and working(leader, group, game) and (kind in ('kits', 'prey', 'territory')), 'The raid leadership or target changed')
    friends = allies(leader, group, owner, game)
    mentorship.require(len(friends) >= 2, 'The leader has too few willing allies for this raid')
    party = [leader, *rng.sample(friends, k=min(3, len(friends)))] if patrol is None else patrol
    mentorship.require(party[0] is leader and len({cat.ID for cat in party}) == len(party) and (len(party) >= 3) and all((cat in friends for cat in party[1:])), 'The raiding party changed')
    defenders = roster(owner, game, target)
    mentorship.require(bool(defenders), 'No defending patrol is available')
    defenders = rng.sample(defenders, k=min(len(party), len(defenders)))
    chosen = kits(owner, target) if kind == 'kits' else []
    if kind == 'kits':
        mentorship.require(bool(chosen), 'The target Clan has no kits available to abduct')
        chosen = rng.sample(chosen, k=min(len(chosen), rng.randint(1, 3)))
    return dict(clan_group=group, opponent_group=target, kind=kind, leader_id=leader.ID, patrol_ids=[cat.ID for cat in party], defender_ids=[cat.ID for cat in defenders], kit_ids=[cat.ID for cat in chosen], moon=game.clan.age)

def casualties(cats, opponents, owner, game, rng, details, reckless):
    injured, dead = ([], [])
    for cat in cats:
        if cat.dead:
            continue
        if rng.random() < (0.08 if reckless else 0.02) and (not cat.status.is_leader) and (cat is not game.clan.your_cat):
            killer = rng.choice([other for other in opponents if not other.dead] or opponents)
            text = f'{cat.name} was killed while fighting {killer.name} during a Clan raid.'
            cat.history.add_death(text, other_cat=killer)
            cat.die()
            dead.append(cat.ID)
            state.emit(owner, game, [cat, killer], 'clan_raid_death', text, dict(details, public=True))
        elif rng.random() < (0.85 if reckless else 0.55):
            cat.get_injured('claw-wound', event_triggered=True, lethal=False, severity='major')
            injured.append(cat.ID)
    return dict(injured=injured, dead=dead)

def fighting(first, second, text):
    changes = {}
    for party, opponents in ((first, second), (second, first)):
        for cat in party:
            for other in opponents:
                relation = cat.relationships.get(other.ID) or cat.create_one_relationship(other)
                actual = {}
                for field, penalty in (('like', 12), ('trust', 20), ('comfort', 10), ('respect', 8)):
                    before = getattr(relation, field)
                    setattr(relation, field, max(-100, before - penalty))
                    actual[field] = getattr(relation, field) - before
                relation.log.append(text)
                changes.setdefault(cat.ID, {})[other.ID] = actual
    return changes

def execute(book, request, owner, game, rng):
    from copy import deepcopy
    from wilder_worlds_core import leader_injury_reactions as resentment
    group, target, kind = (request[key] for key in ('clan_group', 'opponent_group', 'kind'))
    party = [owner.all_cats.get(ident) for ident in request['patrol_ids']]
    defenders = [owner.all_cats.get(ident) for ident in request['defender_ids']]
    leader = owner.all_cats.get(request['leader_id'])
    chosen = [owner.all_cats.get(ident) for ident in request['kit_ids']]
    mentorship.require(official(owner, game.clan, group, 'leader') is leader and party[0] is leader and all((working(cat, group, game) for cat in party)) and all((working(cat, target, game) for cat in defenders)) and all((cat in kits(owner, target) for cat in chosen)), 'The raid participants are no longer available')
    intelligence = max(0, min(1, float(getattr(leader, 'intelligence', 0)) / 20))
    trait = str(leader.personality.trait).lower()
    stealth = trait in ('cunning', 'sneaky', 'careful', 'methodical') or (intelligence >= 0.65 and rng.random() < intelligence)
    reckless = leader.personality.stability <= 4 or trait in ('reckless', 'bold', 'daring', 'spontaneous')
    attack, defense = (strength(party), strength(defenders))
    chance = max(0.12, min(0.88, 0.5 + (attack - defense) / max(attack + defense, 1) * 0.55 + intelligence * 0.15 + (0.15 if stealth else -0.12 if reckless else 0)))
    success = rng.random() < chance
    approach = 'planned stealth raid' if stealth else 'reckless assault' if reckless else 'coordinated raid'
    details = dict(deepcopy(request), attack_strength=attack, defense_strength=defense, success_chance=chance, success=success, approach=approach, public=True)
    text = f'{leader.name} leads a {approach} against {state.label(game, target)} to ' + dict(kits='steal kits', prey='steal prey', territory='seize hunting ground')[kind] + '. '
    clan_relations.change(game, group, target, -30)
    if not (success and stealth):
        details['relationship_changes'] = fighting(party, defenders, text)
        before = resentment.snapshot(party)
        details['raider_casualties'] = casualties(party, defenders, owner, game, rng, details, reckless)
        details['defender_casualties'] = casualties(defenders, party, owner, game, rng, details, reckless)
        details['injury_reactions'] = [row['cat'].ID for row in resentment.apply(party, before, f"{leader.name}'s orders sent the raiders into danger.", {'leader': leader}, source=dict(kind='clan_raid', moon=game.clan.age, group=group), accountable=leader)]
        if not any((not cat.dead for cat in party)):
            success = details['success'] = False
    if success and kind == 'kits':
        for cat in chosen:
            stolen_kits.mark(cat, target, group, party, owner, game)
            stolen_kits.move(cat, group, owner, game)
        text += 'The raiders abduct ' + ', '.join((str(cat.name) for cat in chosen)) + f' and take them to {state.label(game, group)}.'
    elif success and kind == 'prey':
        amount = -prey(game, target, -max(2, len(party) * rng.randint(2, 4)))
        prey(game, group, amount)
        details['prey_stolen'] = amount
        text += f"The patrol takes {amount:g} portions of prey from the other Clan's stores." if amount else 'The prey stores are empty, and the patrol returns without prey.'
        if amount:
            text += f' When confronted, {leader.name} denies ordering the theft.' if stealth else f' {leader.name} refuses to apologize for taking the prey.'
    elif success:
        pair = territory_key(group, target)
        sign = 1 if group < target else -1
        book['territory'][pair] = max(-3, min(3, book['territory'].get(pair, 0) + sign))
        text += "The raiders claim a stretch of hunting ground, changing both Clans' monthly prey yields."
    else:
        text += 'The raid fails, and the surviving patrol retreats without taking what it sought.'
    text += f' {state.label(game, target)} is openly hostile toward {state.label(game, group)}.'
    if success and stealth:
        text += ' Careful planning lets the raiders escape without injuries.'
    state.emit(owner, game, [*party, *defenders, *chosen], 'evil_clan_raid', text, details)
    for observer in owner.all_cats_list:
        if not member(observer, group) or observer in party or observer.moons < 6 or evil(observer):
            continue
        changes = {}
        for culprit in party:
            relation = observer.relationships.get(culprit.ID) or observer.create_one_relationship(culprit)
            actual = {}
            for field, leader_penalty, ally_penalty in (('like', 25, 12), ('trust', 35, 20), ('respect', 20, 10)):
                old = getattr(relation, field)
                setattr(relation, field, max(-100, old - (leader_penalty if culprit is leader else ally_penalty)))
                actual[field] = getattr(relation, field) - old
            relation.log.append(text)
            changes[culprit.ID] = actual
        from wilder_worlds_core.life_events import brook_record_life
        brook_record_life([observer, *party], game.clan.age, state.label(game, group), 'cruel_leader_disapproval', f'{observer.name} distrusts {leader.name} and the raiders after their attack on {state.label(game, target)}.', dict(clan_group=group, opinion_changes=changes))
    book['last_raid'][group] = game.clan.age
    from wilder_worlds_core.mission_heat import complete_raid
    complete_raid(request, details, owner, game)
    return details
