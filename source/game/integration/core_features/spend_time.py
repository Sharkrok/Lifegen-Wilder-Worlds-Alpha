
from copy import deepcopy
from dataclasses import dataclass, field, replace
from random import Random

from integration.quarter_moon.clock import Calendar
from integration.quarter_moon import rewards
from wilder_worlds_core.clan_relations import FOUNDING_GROUP
from wilder_worlds_core.hearing_jurisdiction import current_group, member, shunned
from wilder_worlds_core.outsider_regions import location, same_region
from wilder_worlds_core.services import optional_callback
from wilder_worlds_core import camp_social_invites, mate_time, personal_friend_stories

from . import camp_visit, camp_work, journal


KEY = 'ww_social_time'
QUICK_KEY = 'ww_everyday_company'
QUICK_LIMIT = 4
ACTIONS = {'visit': 'Ask to visit', 'comfort': 'Offer comfort', 'practice': 'Practice hunting'}
OUTSIDE_ACTIONS = {'outside_company': 'Sit together', 'outside_groom': 'Share a groom',
                   'outside_stories': 'Exchange stories'}
QUICK_ACTIONS = {
    'quick_company': 'Take a quiet break together',
    'quick_groom': 'Help groom their fur',
    'quick_joke': 'Share a joke',
    'quick_checkin': 'Ask how they are doing',
    'quick_affection': 'Share an affectionate moment',
}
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
    region: str | None = field(init=False)

    def __post_init__(self):
        object.__setattr__(self, 'group', current_group(self.actor, self.clan))
        place = location(self.actor)
        object.__setattr__(self, 'region', place[0] if place else None)

    @classmethod
    def open(cls, game, target):
        invitation = cls(game.clan, game.clan.your_cat, target, calendar(game))
        actor = invitation.actor
        # Older saves and recently admitted cats can be missing one side of a
        # relationship. Establish it before evaluating the activity buttons.
        if (target is not None and target is not actor and not target.dead
                and not actor.dead and actor.in_camp and target.in_camp
                and (member(target, invitation.group) or same_region(actor, target))):
            for first, second in ((actor, target), (target, actor)):
                if second.ID not in first.relationships:
                    first.create_one_relationship(second)
        return invitation

    def current(self, game, target):
        place = location(self.actor)
        return (game.clan is self.clan and game.clan.your_cat is self.actor
                and target is self.target and current_group(self.actor, self.clan) == self.group
                and (place[0] if place else None) == self.region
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


def quick_entries(saved, actor, tick):
    records = saved.extra.get(QUICK_KEY, {})
    row = records.get(str(actor.ID), {}) if isinstance(records, dict) else None
    if (not isinstance(row, dict) or row and (
            type(row.get('tick')) is not int or row['tick'] > tick
            or not isinstance(row.get('entries'), list)
            or any(not isinstance(entry, list) or len(entry) != 2 or not isinstance(entry[0], str)
                   or entry[1] not in QUICK_ACTIONS for entry in row['entries']))):
        raise ValueError('Saved everyday company records need review.')
    return row.get('entries', []) if row.get('tick') == tick else []


def quick_remaining(game, invitation):
    try:
        return max(0, QUICK_LIMIT - len(quick_entries(state(game), invitation.actor, invitation.stamp.tick)))
    except ValueError:
        return None


def quick_refusal(invitation, action):
    one, two = invitation.actor, invitation.target
    phrases = {
        'quick_company': (f'{two.name} apologizes and says they need a moment to themselves.',
                          f'{two.name} waves a tail to {one.name} but has somewhere else to be.'),
        'quick_groom': (f'{two.name} shakes their fur out and tells {one.name} they can manage.',
                        f'{two.name} gently steps away from the offered grooming.'),
        'quick_joke': (f'{two.name} gives {one.name} a distracted look. The joke seems to pass them by.',
                       f'{one.name}\'s joke earns a puzzled blink from {two.name}. Perhaps another time.'),
        'quick_checkin': (f'{two.name} says they are not ready to talk about their week.',
                          f'{two.name} thanks {one.name} for asking, but keeps their worries to themselves.'),
        'quick_affection': (f'{two.name} draws back a little and tells {one.name} they would rather have some space.',
                            f'{one.name} notices {two.name} hesitate and gives them room.'),
    }
    return invitation_rng(invitation, action + '-decline').choice(phrases[action])


def quick_reason(game, invitation, action):
    one, two = invitation.actor, invitation.target
    entries = quick_entries(state(game), one, invitation.stamp.tick)
    if len(entries) >= QUICK_LIMIT:
        return 'You have made time for four small moments this week.'
    if [str(two.ID), action] in entries:
        return 'You have already shared this moment with them this week.'
    if action == 'quick_affection':
        mates = two.ID in one.mate and one.ID in two.mate
        if min(one.moons, two.moons) < 12 or not all(
                cat.is_dateable(other, ignore_no_mates=mates, _ww_local_outsider=bool(invitation.region))
                for cat, other in ((one, two), (two, one))):
            return 'An affectionate moment needs a suitable romantic partner.'
        if not mates and max(two.relationships[one.ID].like, two.relationships[one.ID].romance) < 10:
            return 'Spend more time getting to know them first.'
    return ''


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
    if invitation.region and not same_region(invitation.actor, invitation.target):
        return 'This cat is in another region. Visit them there first.'
    away = optional_callback(game, 'native.camp.away_on_journey')
    if away is not None and (away(invitation.actor) or away(invitation.target)):
        return 'Spend Time is available when both cats are back at camp.'
    return ''


def reason(game, invitation, action):
    from scripts.cat.cats import Cat

    one, two = invitation.actor, invitation.target
    if action not in ACTIONS and action not in OUTSIDE_ACTIONS and action not in QUICK_ACTIONS and action not in camp_social_invites.ACTIONS and action not in mate_time.SPOTS and action not in camp_work.ACTIONS and action not in camp_work.OUTDOOR_ACTIONS:
        return 'Choose a camp activity.'
    if not invitation.current(game, two):
        return 'The cat or week changed. Reopen Spend Time.'
    if getattr(game, '_echoes_profile_context', None) is not None:
        return 'Spend Time is available back at camp.'
    if getattr(game, '_ww_weekly_turn_processing', False):
        return 'Wait for the current week to finish.'
    group = invitation.group
    outside = invitation.region is not None
    if two is None or group is None and not outside:
        return 'Both cats must be available in your Clan camp.'
    if outside and action not in OUTSIDE_ACTIONS and action not in QUICK_ACTIONS:
        return 'Choose an activity suited to life outside the Clans.'
    if not outside and action in OUTSIDE_ACTIONS:
        return 'This activity is for cats living outside the Clans.'
    if one is two:
        return 'Choose another cat to spend time with.'
    # A reply rechecks both cats' physical presence in pending() below.
    if action not in camp_social_invites.ACTIONS:
        refusal = journey_refusal(game, invitation)
        if refusal:
            return refusal
    runtime = game._wilder_worlds_runtime
    duty = runtime.get('the-warriors-path.duty-active') if 'the-warriors-path.duty-active' in runtime.capabilities else None
    for cat in (one, two):
        local = same_region(one, cat) if outside else member(cat, group)
        home = cat.status.group_ID if outside else group
        if (Cat.all_cats.get(str(cat.ID)) is not cat or not local or not cat.in_camp
                or cat.status.is_lost(home) or home is not None and shunned(cat, home)):
            return 'Both cats need to be in the same region.' if outside else 'Both cats must be available in your Clan camp.'
        if cat.moons < 6:
            return 'These choices are for apprentices and older cats.'
        if duty and duty(cat, game):
            return 'Wait until both cats are off tick duty.'
    if str(two.ID) not in one.relationships or str(one.ID) not in two.relationships:
        return 'Both cats need a relationship record. Check their Profile before trying again.'
    saved = state(game)
    if not outside and action not in camp_social_invites.ACTIONS:
        from wilder_worlds_core.medical_care import contagious
        if contagious(one) or contagious(two):
            return "Keep a safe distance while a cat is in isolation."
    if action in QUICK_ACTIONS:
        return quick_reason(game, invitation, action)
    if action in camp_social_invites.ACTIONS:
        row = camp_social_invites.pending(one, two, game)
        return '' if action in camp_social_invites.choices(row) else 'That cat has no current invitation for this response.'
    if action in mate_time.SPOTS:
        return mate_time.reason(game, invitation, action, saved)
    last = ledger(saved)['last'].get(str(one.ID))
    if last is not None:
        if last[0] != 'week' or last[1] > invitation.stamp.tick:
            return 'Saved social timing needs review.'
        if last[1] == invitation.stamp.tick:
            return 'You have already asked to spend time with a cat this week.'
    if outside:
        from wilder_worlds_core.outsider_reputation import read

        read(one)
        read(two)
        return ''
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
    chance = .65 + (relation.like + relation.trust) / 500
    if action == 'quick_affection':
        mates = two.ID in one.mate and one.ID in two.mate
        chance = (.78 if mates else .28) + (relation.romance + relation.trust) / 220
    elif action in mate_time.SPOTS:
        chance = mate_time.acceptance(one, two, action)
    elif action == 'quick_groom':
        chance = .55 + (relation.trust + relation.comfort) / 400
    elif action == 'quick_joke':
        chance += (getattr(two.personality, 'sociability', 8) - 8) / 50
    if action in OUTSIDE_ACTIONS:
        from wilder_worlds_core.outsider_reputation import score

        chance += max(-.15, min(.15, score(one) / 300))
    chance = max(.1, min(.95, chance))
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
    if action in QUICK_ACTIONS:
        rng = invitation_rng(invitation, action + '-words')
        lines = {
            'quick_company': ({'like': 3, 'comfort': 3}, (
                f'{one.name} stops beside {two.name} for a little while. Neither of them feels the need to fill the silence.',
                f'{two.name} stretches and makes room for {one.name}. The two rest until their paws feel lighter.',
                f'{one.name} listens to the birds with {two.name}. By the time they part, both are in better spirits.',
            )),
            'quick_groom': ({'trust': 3, 'comfort': 4}, (
                f'{two.name} lowers their head, letting {one.name} smooth a stubborn patch of fur behind their ears.',
                f'{one.name} picks a stray piece of moss from {two.name}\'s coat. {two.name} returns the favor.',
                f'{two.name} purrs softly as {one.name} works a small tangle loose.',
            )),
            'quick_joke': ({'like': 4, 'comfort': 2}, (
                f'{one.name} attempts to imitate an especially indignant bird. {two.name} stifles a laugh.',
                f'{two.name} tells {one.name} about the time they startled themselves with their own tail.',
                f'{one.name} and {two.name} make up ridiculous names for the shapes in the clouds.',
            )),
            'quick_checkin': ({'trust': 4, 'comfort': 2}, (
                f'{two.name} admits that the week has felt longer than usual. They are grateful that {one.name} took the time to ask.',
                f'{one.name} asks what has been on {two.name}\'s mind lately. {two.name} talks for a little while and thanks them for listening.',
                f'{two.name} shares something they are looking forward to in the coming weeks. {one.name} promises to ask how it goes.',
            )),
            'quick_affection': ({'romance': 4, 'comfort': 3}, (
                f'{two.name} brushes their cheek against {one.name}\'s and murmurs that they are glad to see them.',
                f'{one.name} settles close beside {two.name}. Their tails meet and rest together.',
                f'{one.name} offers a little compliment. {two.name} looks away, smiling, before returning it.',
            )),
        }
        if action == 'quick_checkin' and visible_condition(two):
            condition = next((name for entries in (two.injuries, two.illnesses, two.permanent_condition)
                              for name, data in entries.items() if data.get('revealed', True)
                              and name not in ('pregnant', 'recovering from birth')), None)
            return True, 1, {'trust': 4, 'comfort': 3}, (
                f'{one.name} asks how {two.name} has been coping with their {condition or "condition"}. '
                f'{two.name} appreciates being able to speak without being hurried.')
        effects, wording = lines[action]
        return True, 1, effects, rng.choice(wording)
    if action in mate_time.SPOTS:
        return mate_time.outcome(invitation, action, invitation_rng(invitation, action + '-words'))
    if action == 'outside_company':
        words = {
            'City': 'watch the street from a quiet ledge until the Twoleg crowds thin',
            'Farm': 'rest among the warm hay and listen to the noises from the fields',
            'Twolegplace': 'find a patch of sunlight beneath the garden hedge and settle together',
            'Carrionplace': 'find a sheltered spot between the old crates and share a quiet moment',
        }
        return True, 1, {'like': 4, 'comfort': 5}, f'{one.name} and {two.name} {words[invitation.region]}.'
    if action == 'outside_groom':
        return True, 1, {'trust': 4, 'comfort': 7}, f'{two.name} lets {one.name} tease the dust and tangles out of their fur. They return the favor before the two part.'
    if action == 'outside_stories':
        return True, 1, {'like': 4, 'respect': 3}, f'{one.name} and {two.name} trade stories about their favorite places in {invitation.region}, and where they hope to go next.'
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
        quick = action in QUICK_ACTIONS
        invited = action in camp_social_invites.ACTIONS
        date = action in mate_time.SPOTS
        if invited:
            uid = journal.digest([camp_social_invites.KEY, actor, target, stamp])
        elif date:
            uid = journal.digest([mate_time.DATE_KEY, actor, stamp])
        else:
            uid = journal.digest([QUICK_KEY, actor, target, action, stamp] if quick else [KEY, actor, stamp])
        if uid in saved.records:
            raise ValueError('This invitation is already recorded.')
        extra = saved.extra.copy()
        if quick:
            timings = deepcopy(saved.extra.get(QUICK_KEY, {}))
            timings[actor] = dict(tick=invitation.stamp.tick,
                                  entries=[*quick_entries(saved, one, invitation.stamp.tick), [target, action]])
            extra[QUICK_KEY] = timings
        elif date:
            timings = deepcopy(saved.extra.get(mate_time.DATE_KEY, {}))
            timings[actor] = dict(tick=invitation.stamp.tick, partner=target, spot=action)
            extra[mate_time.DATE_KEY] = timings
        elif not invited:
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
        accepted = (action != 'decline_invitation' if invited else
                    any(draft is not None for draft in (practice, visit, comfort, search, stones, walk, gathering))
                    or accepts(invitation, action))
        work_receipt = pool_receipt = None
        if invited:
            invitation_row = camp_social_invites.pending(one, two, game)
            effects, text = camp_social_invites.outcome(invitation_row, one, two, accepted, action)
            completed, turns = accepted, int(accepted)
        elif not accepted:
            completed, turns, effects = False, 0, {}
            text = (quick_refusal(invitation, action)
                    if quick else f'{two.name} gently turns down the date. You agree to leave it for another time.'
                    if date else f'{two.name} says they have other things to do in {invitation.region} today.'
                    if action in OUTSIDE_ACTIONS else camp_visit.refusal(invitation))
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
        if date:
            record['social_action']['date_spot'] = mate_time.SPOTS[action][0]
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
        # The visit belongs to the player who made the invitation. Other
        # cats' relationship logs don't carry a copy of the conversation.
        log_text = text
        if invited and not accepted:
            log_text = f'{one.name} politely declines an invitation from {two.name}.'
        elif action in ('visit', 'comfort') or not accepted:
            record['social_action']['ww_visit_actor'] = actor
            if not accepted:
                log_text = f'{two.name} declined an invitation from {one.name}.'
            elif not completed:
                log_text = f'{one.name} and {two.name} parted early.'
            else:
                log_text = f'{one.name} and {two.name} spent time together in camp.'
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
        outside_histories = [(cat, cat.history.beginning) for cat in (one, two)] if action in OUTSIDE_ACTIONS or quick or invited or date else []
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
            if invited:
                for cat, _ in outside_histories:
                    cat.history.beginning = deepcopy(cat.history.beginning)
                camp_social_invites.resolve(one, two, game, accepted, action, reply=text)
            if (quick or invited or date) and accepted:
                from wilder_worlds_core.relationship_options import remember_conversation

                for cat, _ in outside_histories:
                    cat.history.beginning = deepcopy(cat.history.beginning)
                remember_conversation(one, two, player=one)
                if quick:
                    personal_friend_stories.fulfilled(one, two, action, invitation.stamp.tick)
                if date:
                    mate_time.remember(one, two, action, invitation.stamp.tick)
            if action in OUTSIDE_ACTIONS and accepted:
                from wilder_worlds_core.outsider_reputation import append

                for cat, other in ((one, two), (two, one)):
                    cat.history.beginning = deepcopy(cat.history.beginning)
                    append(cat, dict(id='social|' + uid, action='local_company', group=None,
                                     witness=other.ID, tick=invitation.stamp.tick,
                                     reputation=1, trust=0, decision=None))
            switch_set_value(Switch.saved_clan, False)
        except Exception:
            for cat, beginning in outside_histories:
                cat.history.beginning = beginning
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
