
from dataclasses import dataclass, replace

from . import camp_work, journal


TOPICS = {
    'quiet': 'Sit together quietly',
    'check_in': 'Ask how they are doing',
    'appreciate': 'Tell them you enjoy their company',
    'remember': 'Remember a time together',
    'patrol': 'Tell them about your patrol',
}
MEMORY_REPLIES = {
    'fern_bank': 'Your companion remembers resting with you beside the ferns.',
    'camp_path': 'Your companion remembers talking with you along the camp path.',
    'pool_found': 'Your companion remembers following the sound of water with you until you found the pool.',
    'stone_skipped': 'Your companion remembers how far the pebble skipped and asks if you can do it again.',
    'stone_splashed': 'Your companion laughs again about the pebble that sank at the pool.',
    'mouse_caught': 'Your companion remembers bringing a mouse back to the fresh-kill pile with you.',
}


def archive_patrol_recap(game, row, narrative, participants):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    patrol = row['patrol']
    player = game.clan.your_cat
    if (switch_get_value(Switch.patrol_category) != 'clangen'
            or player is None or not any(cat is player for cat in participants)
            or patrol['path'] not in ('proceed', 'antag')
            or type(patrol['success']) is not bool or not narrative.strip()):
        return
    patrol['recap'] = {
        'speaker': str(player.ID),
        'participants': list(dict.fromkeys(str(cat.ID) for cat in participants if cat is not None)),
        'text': narrative,
    }


@dataclass(frozen=True)
class PatrolRecap:
    uid: str
    text: str


def patrol_recap(saved, invitation):
    actor = str(invitation.actor.ID)
    stamp = invitation.stamp
    latest = 0
    result = None
    for row in saved.records.values():
        if (row.get('types') != ['patrol_result'] or row.get('observed_moon') != stamp.moon
                or row.get('observed_week') != stamp.week):
            continue
        sequence = row.get('interaction_sequence')
        patrol = row.get('patrol')
        if (type(sequence) is not int or sequence <= latest or not isinstance(patrol, dict)
                or patrol.get('path') not in ('proceed', 'antag') or type(patrol.get('success')) is not bool):
            continue
        recap = patrol.get('recap')
        uid = journal.digest(['patrol', stamp.moon, sequence])
        if (row.get('uid') != uid or not isinstance(recap, dict) or recap.get('speaker') != actor
                or not isinstance(recap.get('participants'), list) or actor not in recap['participants']
                or not isinstance(recap.get('text'), str) or not recap['text'].strip()):
            continue
        latest, result = sequence, PatrolRecap(uid, recap['text'])
    return result


def memory_detail(result):
    action = result.get('action')
    if action == 'visit':
        visit = result.get('visit')
        topics = visit.get('topics') if isinstance(visit, dict) else None
        if isinstance(topics, list) and len(topics) == 2:
            return 'visit'
    if action == 'short_walk':
        route = result.get('walk_route')
        if isinstance(route, str) and route in camp_work.WALK_ROUTES:
            return route
    if action == 'mouse_hunt' and type(result.get('prey_added')) is int and result['prey_added'] == 1:
        return 'mouse_caught'
    if action in ('explore_water', 'skip_stones'):
        pool = result.get('pool')
        if isinstance(pool, dict):
            if action == 'explore_water' and pool.get('outcome') == 'found' and pool.get('route') == 'water':
                return 'pool_found'
            if action == 'skip_stones' and pool.get('outcome') == 'played':
                skipped = pool.get('stone_skipped')
                if type(skipped) is bool:
                    return 'stone_skipped' if skipped else 'stone_splashed'
    return None


def latest_memory(saved, invitation):
    pair = {str(invitation.actor.ID), str(invitation.target.ID)}
    latest = 0
    memory = (None, None)
    for row in saved.records.values():
        result = row.get('social_action')
        if (not isinstance(result, dict) or result.get('completed') is not True or result.get('accepted') is not True
                or set(row['cats']) != pair):
            continue
        clock = result.get('clock')
        sequence = row.get('interaction_sequence')
        if (not isinstance(clock, list) or len(clock) != 2 or clock[0] != 'week'
                or type(clock[1]) is not int or not 0 <= clock[1] < invitation.stamp.tick
                or type(sequence) is not int or sequence <= latest):
            continue
        detail = memory_detail(result)
        if detail is not None:
            latest = sequence
            memory = (row['uid'], detail if detail != 'visit' else None)
    return memory


@dataclass(frozen=True)
class Visit:
    invitation: object
    memory: str | None
    private: bool
    patrol: PatrolRecap | None = None
    memory_route: str | None = None
    topics: tuple[str, ...] = ()
    replies: tuple[str, ...] = ()

    @classmethod
    def start(cls, invitation, saved):
        actor = str(invitation.actor.ID)
        memory, route = latest_memory(saved, invitation)
        return cls(invitation, memory, invitation.target.relationships[actor].trust < 25,
                   patrol_recap(saved, invitation), memory_route=route)

    @property
    def complete(self):
        return len(self.topics) == 2

    @property
    def reply(self):
        return self.replies[-1] if self.replies else 'Your companion makes room for you beside them.'

    @property
    def asked_for_quiet(self):
        return self.private and 'check_in' in self.topics

    def reason(self, topic):
        if topic in self.topics:
            return 'You already did this during the visit.'
        if self.asked_for_quiet and topic != 'quiet':
            return 'Your companion asked to sit quietly.'
        if topic == 'remember' and self.memory is None:
            return 'Finish a visit or outing together to make a shared memory.'
        if topic == 'patrol' and self.patrol is None:
            return 'Join a Clan patrol this week to tell its story.'
        return ''

    def choose(self, topic):
        if topic not in TOPICS or self.complete or self.reason(topic):
            raise ValueError('Choose an available conversation option.')
        replies = {
            'quiet': 'The two of you sit side by side, listening to camp settle around you.',
            'check_in': ('Your companion says they would rather sit quietly for a while.' if self.private
                         else 'Your companion talks a little about their day, glad you asked.'),
            'appreciate': 'Your companion smiles when you tell them you enjoy spending time together.',
            'remember': MEMORY_REPLIES.get(
                self.memory_route, 'Your companion remembers the last time you sat together and smiles.'),
        }
        reply = self.patrol.text if topic == 'patrol' else replies[topic]
        return replace(self, topics=(*self.topics, topic), replies=(*self.replies, reply))

    def outcome(self):
        one, two = self.invitation.actor, self.invitation.target
        if not self.complete:
            if not self.topics:
                return False, 0, {}, f'{one.name} and {two.name} part before settling into a visit.'
            return False, len(self.topics), {}, self.reply + f'\n\n{one.name} and {two.name} end their visit early.'
        effects = {}
        if 'quiet' in self.topics:
            effects['comfort'] = 4
        if 'appreciate' in self.topics or 'remember' in self.topics:
            effects['like'] = 4
        if 'remember' in self.topics or 'patrol' in self.topics or ('check_in' in self.topics and not self.private):
            effects['trust'] = 4
        summary = [f'{one.name} and {two.name} share a visit in camp.']
        for topic, reply in zip(self.topics, self.replies):
            if topic == 'patrol':
                summary.append(f'{one.name} tells {two.name} what happened on patrol.')
            summary.append(reply)
        return True, len(self.topics), effects, '\n\n'.join(summary)

    def receipt(self):
        result = {
            'topics': list(self.topics), 'asked_for_quiet': self.asked_for_quiet,
            'memory': self.memory if 'remember' in self.topics else None,
        }
        if 'patrol' in self.topics:
            result['patrol'] = self.patrol.uid
        return result
