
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
    'fern_bank': ('Remember that bank of ferns?', 'Mm. We should go back before the fronds turn brown.'),
    'camp_path': ('We walked all the way around camp that day.', 'I remember. We were still talking when we got back.'),
    'pool_found': ('Remember how we found that pool?', 'I could hear the water long before I could see it.'),
    'stone_skipped': ('Think I can make another stone skip like that?', 'Only one way to find out. Find us a flat one next time.'),
    'stone_splashed': ('That stone I threw sank like a lump of clay.', 'What a splash, though!'),
    'mouse_caught': ('Remember the mouse we brought back together?', 'I do. That walk to the fresh-kill pile felt awfully good.'),
    'quiet': ('Last time we sat here, we hardly said a word.', 'I liked that. I didn’t have to think of anything to say.'),
    'appreciate': ('Remember what I said about liking your company?', 'I remember. You can tell me again, if you like.'),
    'check_in': ('I’ve been thinking about our last talk.', 'You asked how I was. And then you actually waited for an answer.'),
    'patrol': ('I told you about my patrol last time.', 'I remember. It’s your turn to listen next time I have a story.'),
    'visit': ('I liked sitting together last time.', 'I remember. Here’s as good a spot as any.'),
}


def manner(invitation):
    from dialogue.voices import disposition, temperament, upbringing

    cat = invitation.target
    return disposition(cat, invitation.actor), temperament(cat), upbringing(cat)


def reserved(invitation):
    stance, voice, _ = manner(invitation)
    bond = invitation.target.relationships[str(invitation.actor.ID)]
    return (stance in ('hostile', 'guarded') or bond.trust < 25
            or voice == 'quiet' and (bond.trust < 40 or getattr(bond, 'comfort', 0) < 10))


def greeting(invitation, resting=False):
    stance, voice, home = manner(invitation)
    name = invitation.target.name
    if resting:
        if reserved(invitation):
            return f'“Stay if you like,” {name} murmurs. “Just let me close my eyes.”'
        if voice == 'blunt':
            return f'{name} shifts in the nest. “I’m sick of staring at the den wall. Got a moment?”'
        if stance in ('devoted', 'close'):
            return f'“Oh, it’s you.” {name} lets out a long breath. “Come sit. I could use an ear.”'
        return f'{name} lifts a tired head. “Have you got time to listen?”'
    if stance == 'hostile':
        return f'{name} keeps one ear turned back. “Make it quick.”'
    if stance == 'guarded':
        return f'“You can sit there.” {name} leaves a tail-length between you.'
    if stance == 'devoted':
        return f'{name} sees you coming and shifts over. “There you are.”'
    if voice == 'quiet':
        return f'{name} flicks the tip of a tail at the space beside them.'
    if home == 'kittypet':
        return f'“Best seat in the house.” {name} pats the ground beside them.'
    if voice == 'wry':
        return f'“You’re just in time.” {name} yawns. “I was about to get up.”'
    if voice == 'blunt':
        return f'{name} looks up. “What’s on your mind?”'
    return f'{name} makes room for you. “Come on, then.”'


def refusal(invitation):
    stance, voice, _ = manner(invitation)
    name = invitation.target.name
    if stance == 'hostile':
        return f'“With you? No.” {name} turns away. You let it go.'
    if stance == 'guarded':
        return f'“I’d rather be on my own.” You leave {name} in peace.'
    if stance in ('close', 'devoted'):
        return f'“Another day?” {name} brushes your shoulder in passing. “I really can’t today.”'
    if voice == 'blunt':
        return f'“Not today.” {name} is already heading off. You step aside.'
    return f'{name} shakes their head. “Sorry. I’ve got other things to see to.”'


def confidence(invitation):
    """One worry and a matching follow-up, drawn from the cat's own experience."""
    stance, voice, home = manner(invitation)
    from dialogue.voices import confiding

    if stance not in ('close', 'devoted') or not confiding(invitation.target, invitation.actor):
        if voice == 'wry':
            return '“I’m trying to have a lazy day. I’m making a terrible job of it.”', '“You could help. Sit still and set me a good example.”'
        return '“All right, I think. I’ve been wanting a bit of peace.”', '“It gets noisy here sometimes. I like this better.”'
    if home == 'kittypet':
        return ('“Do you ever miss a sound? I keep thinking of the little click the door made when my housefolk came home.”',
                '“I like it here. I just miss knowing exactly who was coming through that door.”')
    if home in ('loner', 'rogue'):
        return ('“I still catch myself counting how many mouths there are around the fresh-kill pile.”',
                '“When I was on my own, another hungry cat meant I might go without. I’m trying to forget that.”')
    if voice == 'quiet':
        return ('“I nearly came looking for you earlier. Then I thought you’d probably rather be somewhere else.”',
                '“I know. I could just ask.” A whisker twitches. “I’m glad you came.”')
    if voice == 'blunt':
        return ('“You ever have a day when every little noise gets under your pelt? I’m having one.”',
                '“You’re fine. If it were you, I’d have told you. Just stay here a bit.”')
    if voice == 'wry':
        return ('“I’ve had a perfectly good argument in my head. Won it, too.”',
                '“I was going to tell you I missed you. That sounded a lot easier before you sat down.”')
    return ('“I’m glad you asked. I’ve been feeling a bit lost in the middle of all these cats.”',
            '“I keep meaning to make time for you. Then the day’s gone and I haven’t even said hello.”')


def comfort_words(invitation, choice):
    stance, voice, home = manner(invitation)
    name = invitation.target.name
    close = stance in ('close', 'devoted')
    if choice == 'leave':
        return f'“I’ll let you sleep.” You step around the edge of {name}’s nest and slip away.'
    if choice == 'quiet':
        if stance in ('hostile', 'guarded'):
            return f'You sit just beyond the edge of the nest. After a while {name} shuts both eyes.'
        if close:
            return f'You tuck your paws under you. Little by little, {name} lets their weight rest against your side.'
        return f'You settle beside {name}. You listen to the soft rise and fall of their breathing.'
    if close and home == 'kittypet':
        words = 'I used to curl up on my housefolk’s bed when I felt like this. I miss that warmth.'
    elif close and home in ('loner', 'rogue'):
        words = 'Out there I’d be trying to find somewhere safe to hide right now. Here I can just lie still.'
    elif close and voice == 'quiet':
        words = 'I hate asking anyone to stay. But when it gets quiet I start worrying. Can you stay a little longer?'
    elif voice == 'wry':
        words = 'I’ve named every twig in that wall. If I start talking to them, come and get me.'
    elif voice == 'blunt':
        words = 'I know I need rest. I wish every cat who walked in here didn’t feel the need to tell me.'
    elif close:
        words = 'I keep listening for your pawsteps. It’s a long day in here without you.'
    else:
        words = 'It’s strange how long a day feels when you spend it all in one nest.'
    return f'“{words}” {name} pauses. You stay and listen.'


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
    fact: dict

    def tell(self, invitation, game, owner):
        from wilder_worlds_core import social_news

        speaker, listener = invitation.actor, invitation.target
        if not social_news.record_heard(speaker, listener, owner, game, self.fact):
            raise ValueError('They already heard that story. Reopen Spend Time.')
        social_news.remember_words(speaker, listener, game, self.fact, 'intro', self.text)


def patrol_recap(saved, invitation, game, owner):
    from dialogue.voices import disposition
    from wilder_worlds_core import patrol_accounts, social_news

    speaker, listener = invitation.actor, invitation.target
    stamp = invitation.stamp
    if game.clan.your_cat is not speaker or saved is not getattr(game.clan, '_ww_journal', None):
        return None
    latest = 0
    result = None
    for fact in social_news.report_facts(speaker, owner, game):
        origin = fact['origin']
        if (not fact['firsthand'] or fact['tick'] != stamp.tick or origin['group'] != invitation.group
                or speaker.ID not in fact['witnesses'] or listener.ID in fact['witnesses']
                or social_news.already_present(fact, listener, owner, game)):
            continue
        uid = origin['record']
        row = saved.records[uid]
        sequence = row.get('interaction_sequence')
        patrol = row['patrol']
        public = patrol['public_report']
        if (row.get('types') != ['patrol_result'] or row.get('observed_moon') != stamp.moon
                or row.get('observed_week') != stamp.week or type(sequence) is not int or sequence <= latest
                or uid != journal.digest(['patrol', stamp.moon, sequence])
                or patrol.get('path') not in ('proceed', 'antag') or patrol['path'] != public['path']
                or type(patrol.get('success')) is not bool or patrol['success'] is not public['success']):
            continue
        if (disposition(speaker, listener) in ('hostile', 'guarded')
                and patrol_accounts.hunting_lesson(fact, speaker, owner, True, True, False)):
            continue
        speak = patrol_accounts.for_kit if listener.moons < 6 else patrol_accounts.spoken
        words = speak(fact, speaker, listener, owner)[0]
        latest, result = sequence, PatrolRecap(uid, words, fact)
    return result


def memory_detail(result):
    action = result.get('action')
    if action == 'visit':
        visit = result.get('visit')
        topics = visit.get('topics') if isinstance(visit, dict) else None
        if isinstance(topics, list) and len(topics) == 2:
            if visit.get('asked_for_quiet') is True:
                return 'quiet'
            return next((key for key in ('check_in', 'patrol', 'appreciate', 'quiet')
                         if key in topics), 'visit')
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
                or not isinstance(row.get('cats'), list) or len(row['cats']) != 2
                or not all(isinstance(cat, str) and cat in pair for cat in row['cats'])
                or row['cats'][0] == row['cats'][1] or not row.get('uid')):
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
    def start(cls, invitation, saved, game=None, owner=None):
        memory, route = latest_memory(saved, invitation)
        story = patrol_recap(saved, invitation, game, owner) if game is not None else None
        return cls(invitation, memory, reserved(invitation), story, memory_route=route)

    @property
    def complete(self):
        return len(self.topics) == 2

    @property
    def reply(self):
        return self.replies[-1] if self.replies else greeting(self.invitation)

    @property
    def asked_for_quiet(self):
        return self.private and 'check_in' in self.topics

    def reason(self, topic):
        if topic in self.topics:
            return 'You already did this during the visit.'
        if self.asked_for_quiet and topic != 'quiet':
            return f'{self.invitation.target.name} asked to sit quietly.'
        if topic == 'remember' and self.memory is None:
            return 'Finish a visit or outing together to make a shared memory.'
        if topic == 'patrol' and self.patrol is None:
            return 'Join a Clan patrol this week to tell its story.'
        return ''

    def choices(self):
        if self.complete:
            return {}
        options = {key: value for key, value in TOPICS.items() if not self.reason(key)}
        if self.topics == ('check_in',) and not self.private and not reserved(self.invitation):
            options['listen'] = 'Give them time to go on'
        if self.topics == ('patrol',) and self.invitation.target.moons >= 6:
            from wilder_worlds_core.patrol_accounts import flank_attack

            stance = manner(self.invitation)[0]
            attack = flank_attack(self.patrol.fact['account'])
            if (attack and attack['victim'] == str(self.invitation.actor.name)
                    and stance not in ('hostile', 'guarded')):
                options['scent'] = 'Tell them about the scent'
        return options

    def choose(self, topic):
        if self.complete or topic not in self.choices():
            raise ValueError('Choose an available conversation option.')
        name = self.invitation.target.name
        stance, voice, _ = manner(self.invitation)
        close = stance in ('devoted', 'close')
        wary = stance in ('hostile', 'guarded')
        if topic == 'quiet':
            if self.asked_for_quiet:
                reply = f'You let the silence settle. After a while, {name}’s ears relax.'
            elif close:
                reply = 'Your tails touch. Neither of you moves away.'
            elif wary:
                reply = f'You leave a little space between you. {name} watches the camp entrance.'
            else:
                reply = 'For a while you sit together, listening to paws scuff the earth.'
        elif topic == 'check_in':
            if self.private:
                answer = ('“I don’t want to get into it. Can we just sit?”' if wary
                          else '“Could we be quiet for a bit? I’d like that.”')
            else:
                answer = confidence(self.invitation)[0]
            reply = f'“How are you, {name}?”\n{answer}'
        elif topic == 'listen':
            reply = confidence(self.invitation)[1]
        elif topic == 'scent':
            reply = ('“I wish you’d been there. The scent faded so fast.”' if close
                     else '“There was hardly any scent left by the time I turned around.”')
            if close:
                reply += f'\n“Next time, come and find me. I’ll go with you.” {name} touches their nose to your cheek.'
            elif voice == 'blunt':
                reply += '\n“Then we’d better keep our ears open.”'
            else:
                reply += f'\n{name} looks toward the camp entrance. “I’ll watch for them.”'
        elif topic == 'appreciate':
            if stance == 'hostile':
                answer = '“I can’t say the same. At least you’re honest.”'
            elif wary:
                answer = '“Do you?” A doubtful look. “I’ll take your word for it.”'
            elif voice == 'quiet':
                answer = '“You do? I thought I was being too quiet.”'
            elif voice == 'wry':
                answer = '“Even when I talk this much?”'
            elif close:
                answer = '“Good. Because I’m going to come looking for you again.”'
            else:
                answer = '“I’m glad you came over.”'
            reply = f'“I like spending time with you, {name}.”\n{answer}'
        elif topic == 'remember':
            question, answer = MEMORY_REPLIES.get(self.memory_route, MEMORY_REPLIES['visit'])
            if wary:
                answer = 'I remember. That was a while ago.'
            elif voice == 'quiet' and close:
                answer = 'I didn’t think you’d remember. I do.'
            reply = f'“{question}”\n“{answer}”'
        else:
            from wilder_worlds_core.patrol_accounts import flank_attack

            fact = self.patrol.fact
            attack = flank_attack(fact['account'])
            if fact.get('nursery_topic') == 'loss' or fact['source_text'].startswith('The death was reported'):
                reaction = f'{name} lowers their head. For a while neither of you speaks.'
            elif wary:
                reaction = f'“Is that all?” {name} turns away before you can answer.'
            elif attack and self.invitation.target.moons >= 6 and attack['victim'] != str(self.invitation.actor.name):
                reaction = f'“How deep was the cut? Has anyone seen to {attack["victim"]} yet?”'
            elif attack and self.invitation.target.moons >= 6:
                if close:
                    reaction = f'“What if they followed you?” {name} glances at the camp entrance.'
                elif voice == 'blunt':
                    reaction = '“Would you know their scent?”'
                else:
                    reaction = '“Did you get a good whiff of them? Would you know them again?”'
            elif fact.get('warning_animal'):
                reaction = ('“Come here. Let me look at you. Are you hurt?”' if close else
                            '“How close did you get?”')
            elif close and voice == 'wry':
                reaction = '“Next time, take me along. I keep missing all the good bits.”'
            elif close:
                reaction = f'“I wondered when you’d get back.” {name} presses against your side.'
            elif voice == 'quiet':
                reaction = f'{name} leans a little closer. “Go on.”'
            else:
                reaction = ('“You went all that way by yourself?”' if len(fact['witnesses']) == 1
                            else f'{name} pricks up both ears. “Go on, I’m listening.”')
            reply = f'“{self.patrol.text}”\n{reaction}'
        return replace(self, topics=(*self.topics, topic), replies=(*self.replies, reply))

    def outcome(self):
        name = self.invitation.target.name
        if not self.complete:
            if not self.topics:
                return False, 0, {}, f'You leave before you and {name} can settle down together.'
            return False, len(self.topics), {}, self.reply + f'\n\nYou say goodbye to {name} and head off.'
        effects = {}
        if 'quiet' in self.topics or 'listen' in self.topics:
            effects['comfort'] = 4
        wary = manner(self.invitation)[0] in ('hostile', 'guarded')
        if not wary and ('appreciate' in self.topics or 'remember' in self.topics):
            effects['like'] = 4
        if not wary and ('remember' in self.topics or 'patrol' in self.topics
                         or ('check_in' in self.topics and not self.private)):
            effects['trust'] = 4
        summary = [f'You sit down with {name}.', *self.replies]
        return True, len(self.topics), effects, '\n\n'.join(summary)

    def receipt(self):
        result = {
            'topics': list(self.topics), 'asked_for_quiet': self.asked_for_quiet,
            'memory': self.memory if 'remember' in self.topics else None,
        }
        if 'patrol' in self.topics:
            result['patrol'] = self.patrol.uid
        return result
