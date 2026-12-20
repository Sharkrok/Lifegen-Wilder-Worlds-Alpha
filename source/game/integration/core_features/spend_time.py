from copy import deepcopy
from dataclasses import dataclass, field, replace
from random import Random

from integration.quarter_moon.clock import Calendar
from integration.quarter_moon import rewards
from wilder_worlds_core.clan_relations import FOUNDING_GROUP
from wilder_worlds_core.hearing_jurisdiction import current_group, member, shunned
from wilder_worlds_core.services import optional_callback

from . import camp_visit, camp_work, journal


KEY = 'ww_social_time'
ACTIONS = {'visit': 'Ask to visit', 'comfort': 'Offer comfort', 'practice': 'Practice hunting'}
SIGNALS = ('ready', 'moving', 'watching')
SUPPORT_CHOICES = {'quiet': 'Keep them company', 'listen': 'Listen to them'}


def calendar(game):
    return Calendar.load(game.clan.age, getattr(game.clan, '_ww_weekly_clock', None))


@dataclass(frozen=True)
class Invitation:
    clan: object
    actor: object
    target: object
    stamp: Calendar
    group: str | None = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, 'group', current_group(self.actor, self.clan))

    @classmethod
    def open(cls, game, target):
        return cls(game.clan, game.clan.your_cat, target, calendar(game))

    def current(self, game, target):
        return (game.clan is self.clan and game.clan.your_cat is self.actor
                and target is self.target and current_group(self.actor, self.clan) == self.group
                and calendar(game) == self.stamp)


@dataclass(frozen=True)
class Practice:
    invitation: Invitation
    action: str
    signals: tuple[str, ...]
    turns: int = 0
    retried: bool = False
    missed: bool = False

    @property
    def complete(self):
        return self.turns == len(self.signals)

    @property
    def failed(self):
        return self.missed and self.retried

    def take_turn(self, move):
        if self.complete or self.missed or move not in ('wait', 'pounce'):
            raise ValueError('Choose an available practice move.')
        expected = 'pounce' if self.signals[self.turns] == 'ready' else 'wait'
        return replace(self, turns=self.turns + 1) if move == expected else replace(self, missed=True)

    def retry(self):
        if not self.missed or self.retried:
            raise ValueError('There is no practice retry available.')
        return replace(self, missed=False, retried=True)


@dataclass(frozen=True)
class Comfort:
    invitation: Invitation
    wants_to_talk: bool
    choice: str | None = None

    def reason(self, choice):
        if choice == 'listen' and not self.wants_to_talk:
            return 'They would rather have quiet company for now.'
        return ''

    def choose(self, choice):
        if choice not in (*SUPPORT_CHOICES, 'leave') or self.choice is not None:
            raise ValueError('Choose an available way to offer support.')
        refusal = self.reason(choice)
        if refusal:
            raise ValueError(refusal)
        return replace(self, choice=choice)

    def outcome(self, saved):
        if self.choice == 'listen' and (not self.wants_to_talk or camp_visit.reserved(self.invitation)):
            raise ValueError('They would rather have quiet company for now.')
        text = camp_visit.comfort_words(self.invitation, self.choice)
        if self.choice == 'leave':
            return False, 0, {}, text
        if self.choice == 'quiet':
            effects = {'trust': 4, 'comfort': 8}
        elif self.choice == 'listen':
            effects = {'trust': 8, 'comfort': 4}
        else:
            raise ValueError('Choose a way to offer support before recording the result.')
        work = camp_work.CampWork.load(saved, self.invitation.stamp, self.invitation.group)
        if work.fresh_bedding(self.invitation.stamp):
            effects['comfort'] += 4
            text += ' The fresh moss gives softly beneath you.'
        return True, 0, effects, text


def state(game):
    saved = getattr(game.clan, '_ww_journal', None)
    if saved is None or saved.error or saved.save_error:
        raise ValueError('The journal must be available before spending time together.')
    return saved


def ledger(saved):
    data = saved.extra.get(KEY, {'schema': 1, 'last': {}})
    if (not isinstance(data, dict) or type(data.get('schema')) is not int
            or data['schema'] != 1 or not isinstance(data.get('last'), dict)):
        raise ValueError('Saved social records need review.')
    for identifier, stamp in data['last'].items():
        if (not isinstance(identifier, str) or not isinstance(stamp, list) or len(stamp) != 2
                or stamp[0] not in ('week', 'moon') or type(stamp[1]) is not int or stamp[1] < 0):
            raise ValueError('Saved social timing needs review.')
    return data


def supervised(one, two):
    one_adult = one.moons >= 12 and not one.status.rank.is_any_apprentice_rank()
    two_adult = two.moons >= 12 and not two.status.rank.is_any_apprentice_rank()
    return (one_adult and two_adult
            or one_adult and two.mentor == one.ID
            or two_adult and one.mentor == two.ID)


def visible_condition(cat):
    return (any(row.get('revealed', True) is True for row in cat.illnesses.values())
            or any(name not in ('pregnant', 'recovering from birth') and row.get('revealed', True) is True
                   for name, row in cat.injuries.items()))


def journey_refusal(game, invitation):
    away = optional_callback(game, 'native.camp.away_on_journey')
    if away is not None and (away(invitation.actor) or away(invitation.target)):
        return 'Spend Time is available when both cats are back at camp.'
    return ''


def reason(game, invitation, action):
    from scripts.cat.cats import Cat

    one, two = invitation.actor, invitation.target
    if action not in ACTIONS and action not in camp_work.ACTIONS and action not in camp_work.OUTDOOR_ACTIONS:
        return 'Choose a camp activity.'
    if not invitation.current(game, two):
        return 'The cat or week changed. Reopen Spend Time.'
    if getattr(game, '_echoes_profile_context', None) is not None:
        return 'Spend Time is available back at camp.'
    if getattr(game, '_ww_weekly_turn_processing', False):
        return 'Wait for the current week to finish.'
    group = invitation.group
    if group is None or two is None:
        return 'Both cats must be available in your Clan camp.'
    if one is two:
        return 'Choose another cat to spend time with.'
    refusal = journey_refusal(game, invitation)
    if refusal:
        return refusal
    runtime = game._wilder_worlds_runtime
    duty = runtime.get('the-warriors-path.duty-active') if 'the-warriors-path.duty-active' in runtime.capabilities else None
    for cat in (one, two):
        if (Cat.all_cats.get(str(cat.ID)) is not cat or not member(cat, group) or not cat.in_camp
                or cat.status.is_lost(group) or shunned(cat, group)):
            return 'Both cats must be available in your Clan camp.'
        if cat.moons < 6:
            return 'These choices are for apprentices and older cats.'
        if duty and duty(cat, game):
            return 'Wait until both cats are off tick duty.'
    if str(two.ID) not in one.relationships or str(one.ID) not in two.relationships:
        return 'Both cats need a relationship record. Check their Profile before trying again.'
    saved = state(game)
    last = ledger(saved)['last'].get(str(one.ID))
    if last is not None:
        if last[0] != 'week' or last[1] > invitation.stamp.tick:
            return 'Saved social timing needs review.'
        if last[1] == invitation.stamp.tick:
            return 'You have already asked to spend time with a cat this week.'
    if action == 'comfort':
        if not visible_condition(two):
            return 'Offer comfort to a cat with a known illness or injury.'
        camp_work.CampWork.load(saved, invitation.stamp, group)
    outdoor = action in camp_work.OUTDOOR_ACTIONS
    if action == 'practice' or action in camp_work.ACTIONS or outdoor:
        if one.not_working() or two.not_working():
            return 'Choose a quiet visit while either cat needs to rest.'
        if outdoor and not supervised(one, two):
            if action == 'short_walk':
                return 'Apprentices need their current mentor for this walk.'
            if action == 'mouse_hunt':
                return 'Apprentices need their current mentor for this hunt.'
            return 'Apprentices need their current mentor to visit the pool.'
        if action in ('practice', 'gather') and not supervised(one, two):
            return ('Apprentices need their current mentor to gather materials.'
                    if action == 'gather' else 'Apprentices need their current mentor for hunting practice.')
    if action in camp_work.ACTIONS:
        return camp_work.CampWork.load(saved, invitation.stamp, group).reason(action, invitation.stamp)
    if action == 'mouse_hunt':
        pile = invitation.clan.freshkill_pile
        if pile is None:
            return 'This hunt needs the Clan fresh-kill pile.'
        if group == FOUNDING_GROUP:
            key = pile.PLAYER_CLAN_KEY
        elif 'beyond-the-borders.residence-read' in runtime.capabilities:
            from wilder_worlds_core.residence_resources import clan_store_key

            key = clan_store_key(group)
        else:
            return 'This hunt needs the Clan fresh-kill pile.'
        if pile.active_pile_key != key:
            return 'This hunt needs the Clan fresh-kill pile.'
        if camp_work.biome(game, invitation) not in camp_work.MOUSE_HABITATS:
            return 'Look for mice in a forest, wetland, or plains camp.'
    if action == 'short_walk' and camp_work.biome(game, invitation) not in camp_work.WOODED_BIOMES:
        return 'This walk needs a wooded area near camp.'
    if action in camp_work.POOL_ACTIONS:
        return camp_work.pool_reason(game, saved, invitation, action)
    return ''


def invitation_rng(invitation, action):
    return Random(journal.digest([invitation.clan.name, str(invitation.actor.ID),
                                  str(invitation.target.ID), action, ['week', invitation.stamp.tick]]))


def accepts(invitation, action):
    one, two = invitation.actor, invitation.target
    relation = two.relationships[str(one.ID)]
    chance = max(.1, min(.95, .65 + (relation.like + relation.trust) / 500))
    return invitation_rng(invitation, action).random() < chance


def begin_hunt(game, invitation, action):
    refusal = reason(game, invitation, action)
    if refusal:
        raise ValueError(refusal)
    if not accepts(invitation, action):
        return None
    signals = list(SIGNALS)
    invitation_rng(invitation, f'{action}-signals').shuffle(signals)
    return Practice(invitation, action, tuple(signals))


def practice_experience(cat):
    return int(cat.experience < cat.experience_levels_range['master'][1])


def begin_visit(game, invitation):
    refusal = reason(game, invitation, 'visit')
    if refusal:
        raise ValueError(refusal)
    if not accepts(invitation, 'visit'):
        return None
    from scripts.cat.cats import Cat
    return camp_visit.Visit.start(invitation, state(game), game, Cat)


def begin_comfort(game, invitation):
    refusal = reason(game, invitation, 'comfort')
    if refusal:
        raise ValueError(refusal)
    if not accepts(invitation, 'comfort'):
        return None
    return Comfort(invitation, not camp_visit.reserved(invitation))


def begin_stones(game, invitation):
    refusal = reason(game, invitation, 'skip_stones')
    if refusal:
        raise ValueError(refusal)
    if not accepts(invitation, 'skip_stones'):
        return None
    return camp_work.StoneSkipping(invitation)


def begin_pool_search(game, invitation):
    refusal = reason(game, invitation, 'explore_water')
    if refusal:
        raise ValueError(refusal)
    if not accepts(invitation, 'explore_water'):
        return None
    return camp_work.PoolSearch(invitation)


def begin_walk(game, invitation):
    refusal = reason(game, invitation, 'short_walk')
    if refusal:
        raise ValueError(refusal)
    if not accepts(invitation, 'short_walk'):
        return None
    return camp_work.ShortWalk(invitation)


def begin_gathering(game, invitation):
    refusal = reason(game, invitation, 'gather')
    if refusal:
        raise ValueError(refusal)
    return invitation if accepts(invitation, 'gather') else None


def accepted_outcome(invitation, action, practice, visit):
    one, two = invitation.actor, invitation.target
    if action == 'visit':
        if visit is None:
            raise ValueError('Start the visit before recording its result.')
        return visit.outcome()
    if practice is None:
        raise ValueError('Start the hunt before recording its result.')
    if action == 'mouse_hunt':
        if practice.complete:
            return True, practice.turns, {'like': 4, 'trust': 4}, (
                f'{one.name} and {two.name} catch a mouse and bring it back to the fresh-kill pile.')
        text = (f'The mouse bolts into cover. {one.name} and {two.name} return empty-pawed.'
                if practice.failed else f'{one.name} and {two.name} head back without a catch.')
        return False, practice.turns, {}, text
    if practice.complete:
        return True, practice.turns, {'like': 4, 'trust': 8}, f'{one.name} and {two.name} finish their hunting practice together.'
    text = (f'{one.name} and {two.name} lose their rhythm and call off practice.'
            if practice.failed else f'{one.name} and {two.name} end their hunting practice early.')
    return False, practice.turns, {}, text


def commit(game, invitation, action, *, practice=None, visit=None, comfort=None,
           search=None, stones=None, walk=None, gathering=None, material_route=None):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    if not invitation.current(game, invitation.target):
        raise ValueError('The cat or week changed. Reopen Spend Time.')
    saved = state(game)
    with saved.lock:
        refusal = reason(game, invitation, action)
        if refusal:
            raise ValueError(refusal)
        one, two = invitation.actor, invitation.target
        actor, target = str(one.ID), str(two.ID)
        stamp = ['week', invitation.stamp.tick]
        uid = journal.digest([KEY, actor, stamp])
        if uid in saved.records:
            raise ValueError('This invitation is already recorded.')
        extra = saved.extra.copy()
        timings = deepcopy(ledger(saved))
        timings['last'][actor] = stamp
        extra[KEY] = timings
        counters = [extra.get(key, 0) for key in ('interaction_sequence', 'health_sequence')]
        if any(type(value) is not int or value < 0 for value in counters):
            raise ValueError('Saved interaction ordering needs review.')
        extra['interaction_sequence'] = max(counters) + 1
        if practice is not None and (action != practice.action or practice.invitation is not invitation):
            raise ValueError('That hunt belongs to another invitation.')
        if visit is not None and (action != 'visit' or visit.invitation is not invitation):
            raise ValueError('That visit belongs to another invitation.')
        story = None
        if visit is not None and 'patrol' in visit.topics:
            from scripts.cat.cats import Cat
            from wilder_worlds_core.object_graph import Graph

            story = camp_visit.patrol_recap(saved, invitation, game, Cat)
            if story is None or visit.patrol != story:
                raise ValueError('The patrol account changed. Reopen Spend Time.')
        if (visit is not None and 'remember' in visit.topics
                and (visit.memory, visit.memory_route) != camp_visit.latest_memory(saved, invitation)):
            raise ValueError('The shared memory changed. Reopen Spend Time.')
        if comfort is not None and (action != 'comfort' or comfort.invitation is not invitation):
            raise ValueError('That offer of comfort belongs to another invitation.')
        if search is not None and (action != 'explore_water' or search.invitation is not invitation):
            raise ValueError('That pool search belongs to another invitation.')
        if stones is not None and (action != 'skip_stones' or stones.invitation is not invitation):
            raise ValueError('That pool outing belongs to another invitation.')
        if walk is not None and (action != 'short_walk' or walk.invitation is not invitation):
            raise ValueError('That walk belongs to another invitation.')
        if gathering is not None and (action != 'gather' or gathering is not invitation):
            raise ValueError('That gathering trip belongs to another invitation.')
        if material_route is not None and (gathering is None or material_route not in camp_work.MATERIAL_ROUTES):
            raise ValueError('Choose which materials to bring back on this trip.')
        accepted = (any(draft is not None for draft in (practice, visit, comfort, search, stones, walk, gathering))
                    or accepts(invitation, action))
        work_receipt = pool_receipt = None
        if not accepted:
            completed, turns, effects = False, 0, {}
            text = camp_visit.refusal(invitation)
        elif action == 'gather' and gathering is None:
            raise ValueError('Start gathering materials before recording the trip.')
        elif action == 'gather' and material_route is None:
            completed, turns, effects = False, 0, {}
            text = f'{one.name} and {two.name} head back to camp without gathering supplies.'
        elif action in camp_work.ACTIONS:
            work = camp_work.CampWork.load(saved, invitation.stamp, invitation.group)
            updated, effects, text = work.apply(invitation, action, material_route=material_route)
            extra[camp_work.storage_key(camp_work.KEY, invitation.group)] = updated.encode()
            work_receipt = {
                'moss_change': updated.moss - work.moss,
                'branch_change': updated.branches - work.branches,
                'den': updated.den, 'bedding_moon': updated.bedding_moon,
            }
            if material_route is not None:
                work_receipt['material_route'] = material_route
            completed, turns = True, int(material_route is not None)
        elif action == 'short_walk':
            if walk is None:
                raise ValueError('Start the walk before recording it.')
            completed, turns, effects, text = walk.outcome()
        elif action in camp_work.POOL_ACTIONS:
            text, effects, pool_receipt = camp_work.pool_outcome(
                game, invitation, action, extra, search=search, stones=stones)
            completed = pool_receipt['outcome'] in ('found', 'played')
            turns = (int(search.route is not None) if search is not None
                     else int(stones.stone is not None) + int(stones.complete))
        elif action == 'comfort':
            if comfort is None:
                comfort = Comfort(invitation, False).choose('quiet')
            completed, turns, effects, text = comfort.outcome(saved)
        else:
            completed, turns, effects, text = accepted_outcome(invitation, action, practice, visit)
        experience_before = None
        experience_gain = 0
        if action == 'practice' and completed:
            experience_before = one.experience
            experience_gain = practice_experience(one)
            if experience_gain:
                text += f' {one.name} gains 1 experience.'
            else:
                text += f' {one.name} is already at maximum experience.'
        record = {
            'uid': uid, 'moon': invitation.stamp.moon, 'week': invitation.stamp.week,
            'observed_moon': invitation.stamp.moon, 'observed_week': invitation.stamp.week,
            'category': 'Spend Time', 'types': ['interaction_result', 'social_action'],
            'text': text, 'cats': [actor, target], 'roles': {'actor': actor, 'target': target},
            'actors': {actor: journal.actor_snapshot(one), target: journal.actor_snapshot(two)},
            'interaction_sequence': extra['interaction_sequence'],
            'social_action': {'action': action, 'accepted': accepted, 'completed': completed,
                              'turns': turns, 'clock': stamp},
        }
        if action == 'practice':
            record['social_action']['experience_gain'] = experience_gain
        if action == 'mouse_hunt':
            record['social_action']['prey_added'] = int(completed)
        if practice is not None and accepted:
            record['social_action'].update(retried=practice.retried, stopped=not practice.complete and not practice.failed)
        if visit is not None:
            record['social_action']['visit'] = visit.receipt()
        if comfort is not None:
            record['social_action']['support'] = comfort.choice
        if work_receipt is not None:
            record['camp_work'] = work_receipt
        if pool_receipt is not None:
            record['social_action']['pool'] = pool_receipt
        if walk is not None:
            record['social_action']['walk_route'] = walk.route


        log_text = text
        if action in ('visit', 'comfort') or not accepted:
            record['social_action']['ww_visit_actor'] = actor
            if not accepted:
                log_text = f'{two.name} declined an invitation from {one.name}.'
            elif not completed:
                log_text = f'{one.name} and {two.name} parted early.'
            else:
                log_text = f'{one.name} and {two.name} spent time together in camp.'
        if action=='comfort' and not accepted:
            from .visit_sources import declined_comfort
            text=declined_comfort(game,saved,extra,record,one,two)
        relations = (one.relationships[target], two.relationships[actor])
        fields = ['_' + field for field in effects]
        snapshots = [{field: deepcopy(getattr(rel, field, None))
                      for field in (*fields, '_ww_weekly_social', 'no_longer_neutral', 'log')}
                     for rel in relations]
        pile = invitation.clan.freshkill_pile if action == 'mouse_hunt' and completed else None
        if pile is not None:
            stock = pile.active_pile
            fresh_before, total_before = stock['expires_in_4'], pile.total_amount
        if story is not None:
            histories = Graph()
            for cat in (one, two):
                histories.shallow(vars(cat.history))
                histories.visit(cat.history.beginning)
        try:
            if story is not None:
                story.tell(invitation, game, Cat)
            if pile is not None:
                pile.add_freshkill(1, apply_outsider_yield=False)
            if experience_gain:
                one.experience = experience_before + experience_gain
            for rel in relations:
                for field, value in effects.items():
                    rewards.apply(game, rel, field, value)
                rel.log = [*rel.log, log_text]
            switch_set_value(Switch.saved_clan, False)
        except Exception:
            if story is not None:
                histories.restore()
            if pile is not None:
                stock['expires_in_4'], pile.total_amount = fresh_before, total_before
            if experience_gain:
                one.experience = experience_before
            for rel, snapshot in zip(relations, snapshots):
                for field, value in snapshot.items():
                    setattr(rel, field, value)
            raise
        saved.extra = extra
        saved.records[uid] = record
        saved.dirty = True
        return text
