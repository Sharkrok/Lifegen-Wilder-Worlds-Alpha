from copy import deepcopy
from . import journal, lesson_support as social, lesson_support as confidence, lesson_support as camp
ACTIONS = {'hunt_plan': 'Prepare a hunting patrol', 'patrol_audience': 'Gather a training patrol', 'public_stance': 'Correct the stance publicly', 'public_objection': 'Hear the public objection', 'compare_peer': 'Compare another apprentice', 'comparison_objection': 'Hear the comparison objection', 'intervention': 'Hear a patrolmate speak up', 'peer_help': 'Observe help for a younger peer', 'muddy_return': 'Return along the muddy trail', 'pile_avoidance': 'Pass the freshkill pile', 'begin_patrol': 'Open the planned patrol'}

def host():
    from . import mentor_lessons
    return mentor_lessons

def here(game, cat):
    return social.present(game, cat) and cat.moons >= 6

def candidates(game, teacher, pupil, *, rank=None, younger=False, ready_patrol=False):
    from scripts.cat.cats import Cat
    return _ww_mentor_watchers(host(), game, teacher, pupil, sorted((c for c in Cat.all_cats.values() if c not in (teacher, pupil) and here(game, c) and (str(c.status.rank) == rank if rank else str(c.status.rank) in ('leader', 'deputy', 'warrior', 'apprentice')) and (c.moons < pupil.moons if younger else True) and (not c.not_working() and (_ww_shared_mentor_clock(game) or str(c.ID) not in set(map(str, getattr(game, 'patrolled', ())))) if ready_patrol else True) and (str(c.ID) in teacher.relationships) and (str(teacher.ID) in c.relationships) and (str(c.ID) in pupil.relationships) and (str(pupil.ID) in c.relationships)), key=lambda c: (str(c.status.rank) != 'leader', str(c.ID)))) if ready_patrol else sorted((c for c in Cat.all_cats.values() if c not in (teacher, pupil) and here(game, c) and (str(c.status.rank) == rank if rank else str(c.status.rank) in ('leader', 'deputy', 'warrior', 'apprentice')) and (c.moons < pupil.moons if younger else True) and (not c.not_working() and (_ww_shared_mentor_clock(game) or str(c.ID) not in set(map(str, getattr(game, 'patrolled', ())))) if ready_patrol else True) and (str(c.ID) in teacher.relationships) and (str(teacher.ID) in c.relationships) and (str(c.ID) in pupil.relationships) and (str(pupil.ID) in c.relationships)), key=lambda c: (str(c.status.rank) != 'leader', str(c.ID)))

def audience(game, s):
    from scripts.cat.cats import Cat
    context = s.get('social', {})
    plan = context.get('patrol')
    if not plan or context.get('audience_place') != s['scene']['place']:
        return []
    result = []
    for key in context.get('audience', []):
        cat = Cat.all_cats.get(key)
        if cat is None or not here(game, cat):
            return []
        result.append(cat)
    return result

def validate(value, s):
    context = s.get('social')
    if context is None:
        return
    if not isinstance(context, dict) or not isinstance(context.get('participants'), list):
        raise ValueError('A public lesson lost its participants.')
    plan = context.get('patrol')
    if plan:
        event = value['receipts']['events'].get(plan.get('source'))
        if event is None or event['kind'] != 'mentor_native_patrol_formed' or event['metadata'].get('session') != s['uid'] or (plan.get('formation') != event['metadata'].get('formation')) or (plan.get('kind') not in ('training', 'hunting')) or (plan['formation'].get('type') != plan['kind']) or (set(plan['formation'].get('members', ())) != {s['mentor'], s['pupil'], *context.get('audience', [])}) or (plan.get('status') not in ('prepared', 'queued', 'opened', 'started')):
            raise ValueError('The lesson lost its actual native patrol formation.')

def can_reopen(game, s):
    plan = s.get('social', {}).get('patrol', {})
    return plan.get('status') in ('prepared', 'queued', 'opened') and s['clock'] == list(social.clock(game))

def reason(game, teacher, pupil, s, command):
    f = s['facts']
    context = s.get('social', {})
    members = audience(game, s)
    if command == 'begin_patrol':
        if not can_reopen(game, s):
            return 'Prepare a current patrol before opening it.'
        from .mentor_patrol_route import handoff_reason
        return handoff_reason(game, s)
    if command in ('hunt_plan', 'patrol_audience') and context.get('patrol'):
        return 'A patrol has already been prepared for this lesson.'
    if (command in ('hunt_plan', 'patrol_audience') and any((str(c.ID) in set(map(str, getattr(game, 'patrolled', ()))) for c in (teacher, pupil)))) and (not _ww_shared_mentor_clock(game)):
        return 'The mentor and apprentice must still be ready for a patrol this period.'
    if command == 'patrol_audience' and (not candidates(game, teacher, pupil, ready_patrol=True)):
        return 'An available patrolmate is needed to watch.'
    if command in ('public_stance', 'public_objection'):
        if len(members) != len(context.get('audience', [])) or not members or context.get('patrol', {}).get('kind') != 'training':
            return 'Gather a present training patrol first.'
        if command == 'public_stance' and (not f.get('missed')):
            return 'Observe a missed turn before correcting the stance.'
        if command == 'public_objection' and (not context.get('public_stance')):
            return 'There has been no public stance correction to object to.'
    if command == 'compare_peer' and (not candidates(game, teacher, pupil, rank='apprentice')):
        return 'Another real apprentice is needed for this comparison.'
    if command == 'comparison_objection' and (not context.get('comparison')):
        return 'There is no recorded comparison to object to.'
    if command == 'intervention':
        if not f.get('shouted') or not members:
            return 'A present patrolmate must have witnessed the sharp order.'
        source = host().data(game)['receipts']['events'].get(f.get('harsh_source'), {})
        if not any((str(c.ID) in source.get('observers', ()) for c in members)):
            return 'The nearby patrolmates did not witness this order.'
    if command == 'peer_help' and (not candidates(game, teacher, pupil, rank='apprentice', younger=True)):
        return 'A present younger apprentice with relationship records is needed.'
    if command == 'muddy_return':
        if s['scene']['weather'] != 'rain' or s['attempts'] == 0:
            return 'This muddy return needs actual practice on a rainy day.'
        if len(candidates(game, teacher, pupil, rank='apprentice')) < 2:
            return 'At least two other apprentices must be present to react.'
    if command == 'pile_avoidance':
        leader = social.leader(game)
        if not f.get('shouted') or leader in (None, teacher, pupil) or (not here(game, leader)) or (str(leader.status.rank) != 'leader'):
            return 'This scene needs a separate present Clan leader and an actual sharp order.'
        source = host().data(game)['receipts']['events'].get(f.get('harsh_source'), {})
        if str(leader.ID) not in source.get('observers', ()):
            return 'The leader must have witnessed this lesson incident.'
        if getattr(game.clan, 'freshkill_pile', None) is None:
            return 'The Clan needs its actual freshkill pile.'
    if command in ('public_stance', 'peer_help', 'muddy_return', 'hunt_plan', 'patrol_audience'):
        if any((c.not_working() or bool(getattr(c.pelt, 'paralyzed', False)) for c in (teacher, pupil))):
            return 'Choose quiet company while either cat needs to rest.'
    if command in s['commands']:
        return 'That choice has already been made this lesson.'
    return ''

def actor_snapshot(cat):
    return dict(id=str(cat.ID), age=cat.moons, rank=str(cat.status.rank), in_camp=bool(cat.in_camp), alive=True)

def assessment_feature(game):
    runtime = getattr(game, '_wilder_worlds_runtime', None)
    if runtime is None:
        cached = getattr(game, '_ww_combined_core_runtime', None)
        if isinstance(cached, tuple) and len(cached) == 3:
            runtime = cached[2]
    return bool(runtime is not None and 'the-warriors-path' in getattr(runtime, 'selected', ()) and ('the-warriors-path.assessment' in getattr(runtime, 'capabilities', ())))

def assessment_delay_eligible(game, pupil, attempt):
    if not assessment_feature(game):
        return False
    state = (pupil.history.beginning or {}).get('brook_warrior_assessment', {})
    attempts = state.get('attempts', [])
    now = list(social.clock(game))
    if not attempts or attempts[-1] is not attempt or attempt.get('passed') is not False or (pupil.moons < 12) or (attempt.get('moon') != game.clan.age) or (state.get('passed') is not False):
        return False
    if now[0] == 'week':
        return attempt.get('week_tick') == now[1] and state.get('retry_week_tick') == now[1] + 4
    return state.get('retry_moon') == now[1] + 1

def transaction(game, teacher, pupil, operation, extras, checkpoint=None):
    h = host()
    saved = social.state(game)
    with saved.lock:
        histories = [(c.history, c.history.beginning) for c in extras]
        try:
            for history, old in histories:
                history.beginning = deepcopy(old)
            return confidence.transaction(game, teacher, pupil, operation, checkpoint, namespace=h.KEY, reader=h.data)
        except Exception:
            for history, old in histories:
                history.beginning = old
            raise

def advance(game, teacher, pupil, uid, command, *, decision=None, checkpoint=None):
    from scripts.cat.cats import Cat
    h = host()
    if command not in ACTIONS:
        raise ValueError('Choose a lesson context action.')
    if game.clan.your_cat not in (teacher, pupil):
        raise ValueError('The active player changed.')
    current = h.data(game)['sessions'].get(uid, {})
    if command == 'patrol_audience':
        extras = candidates(game, teacher, pupil, ready_patrol=True)[:2]
    elif command == 'compare_peer':
        extras = candidates(game, teacher, pupil, rank='apprentice')[:1]
    elif command == 'peer_help':
        extras = candidates(game, teacher, pupil, rank='apprentice', younger=True)[:1]
    elif command == 'muddy_return':
        extras = candidates(game, teacher, pupil, rank='apprentice')[:2]
    elif command == 'pile_avoidance':
        extras = [social.leader(game)] if social.leader(game) not in (None, teacher, pupil) else []
    else:
        extras = audience(game, current) if current else []

    def operation(value, saved):
        s = value['sessions'].get(uid)
        if s is None or (s['mentor'], s['pupil']) != (str(teacher.ID), str(pupil.ID)):
            raise ValueError('That lesson is unavailable.')
        error = h.action_reason(game, teacher, pupil, s, command)
        if error:
            raise ValueError(error)
        if any((not here(game, c) for c in extras)):
            raise ValueError('A lesson participant moved away. Review the scene again.')
        context = s.setdefault('social', dict(participants=[], audience=[]))
        f = s['facts']
        text = ''
        facts = {}
        seen = []
        speaker = pupil

        def choose(label, options):
            return h.choose(game, s, label, options, decision)

        def willing(requester, cat, label):
            return cat is game.clan.your_cat or social.willing(requester, cat, label, list(social.clock(game)), game.clan.name)

        def remember(cat):
            if str(cat.ID) not in context['participants']:
                context['participants'].append(str(cat.ID))
            if cat not in seen:
                seen.append(cat)
        if command in ('hunt_plan', 'patrol_audience'):
            accepted = willing(teacher, pupil, 'mentor_' + command) and willing(pupil, teacher, 'mentor_' + command)
            h.event(value, game, teacher, pupil, 'mentor_patrol_invitation', dict(session=uid, kind=command, accepted=accepted), sources=[uid], outcome='accepted' if accepted else 'declined')
            if not accepted:
                s['phase'] = 'boundary'
                f['pupil_requested_break'] = True
                h.emit(value, saved, game, s, teacher, pupil, 'refusal', 'They decide not to prepare another patrol right now.')
                s['commands'].append(command)
                h.seal(value, game, s, teacher, pupil)
                return deepcopy(s)
            watchers = []
            if command == 'patrol_audience':
                for cat in extras:
                    if willing(teacher, cat, 'watch_training_patrol'):
                        watchers.append(cat)
                if not watchers:
                    h.emit(value, saved, game, s, teacher, pupil, 'refusal', 'The invited patrolmates would rather carry on with their own work.')
                    s['commands'].append(command)
                    h.seal(value, game, s, teacher, pupil)
                    return deepcopy(s)
            from scripts.events_module.patrol.patrol import Patrol
            kind = 'hunting' if command == 'hunt_plan' else 'training'
            party = Patrol()
            allowances = [(items, list(items)) for key in ('patrolled', 'dated_cats') if isinstance((items := getattr(game, key, None)), list)]
            try:
                _ww_form_mentor_patrol(party, game, teacher, pupil, s, [teacher, pupil, *watchers], kind)
            finally:
                for items, previous in allowances:
                    items[:] = previous
            formation = dict(type=kind, members=[str(c.ID) for c in party.patrol_cats], native_class=type(party).__module__ + '.' + type(party).__name__, snapshots=[actor_snapshot(c) for c in party.patrol_cats], native_formation_completed=True, patrol_started=False)
            assert set(formation['members']) == {str(c.ID) for c in (teacher, pupil, *watchers)}
            source = h.event(value, game, teacher, pupil, 'mentor_native_patrol_formed', dict(session=uid, formation=formation), sources=[uid], observers=formation['members'])
            context.update(patrol=dict(kind=kind, source=source['uid'], formation=formation, status='prepared'), audience=[str(c.ID) for c in watchers], audience_place=s['scene']['place'])
            _ww_attach_mentor_patrol(party, game, s, context['patrol'])
            for cat in watchers:
                remember(cat)
            if command == 'hunt_plan':
                facts = dict(native_hunt_prepared=True, no_departure_yet=True)
                text = f'{teacher.name} and {pupil.name} prepare a hunting patrol. They are still in camp, with time to eat before leaving.'
            else:
                text = f'{teacher.name}, {pupil.name} and their invited patrolmates gather for a training patrol. The patrolmates agree to watch the next correction.'
        elif command == 'public_stance':
            seen.extend(audience(game, s))
            agrees = teacher is game.clan.your_cat or (willing(pupil, teacher, 'public_stance_correction') and choose('mentor_public_correction', ('decline', 'agree')) == 'agree')
            if agrees:
                reaction = choose('public_stance_reaction', ('bristle', 'quiet'))
                before = pupil.relationships[str(teacher.ID)].trust
                pupil.relationships[str(teacher.ID)].trust = before - 1
                proof = h.event(value, game, teacher, pupil, 'stance_corrected_before_patrol', dict(session=uid, party=context['patrol']['source'], reaction=reaction, native_trust_before=before, native_trust_after=pupil.relationships[str(teacher.ID)].trust), sources=[context['patrol']['source']], observers=[str(teacher.ID), str(pupil.ID), *[str(c.ID) for c in seen]])
                context['public_stance'] = proof['uid']
                facts = dict(real_patrol_present=True, all_members_watched=True, pupil_bristled=reaction == 'bristle')
                text = f"{teacher.name} corrects {pupil.name}'s stance while every member of the training patrol watches. " + (f'{pupil.name} bristles.' if reaction == 'bristle' else f'{pupil.name} keeps quiet.')
            else:
                text = f'{teacher.name} decides to offer the correction privately instead.'
        elif command == 'public_objection':
            seen.extend(audience(game, s))
            objects = willing(teacher, pupil, 'object_public_correction')
            facts = dict(actual_public_correction=True, pupil_chose_objection=objects)
            text = f'{pupil.name} ' + ('objects to being corrected in front of the assembled patrol.' if objects else 'keeps their response to themself.')
        elif command == 'compare_peer':
            if not extras:
                raise ValueError('The other apprentice is no longer available.')
            other = extras[0]
            remember(other)
            agrees = teacher is game.clan.your_cat or (willing(pupil, teacher, 'mentor_peer_comparison') and choose('mentor_peer_comparison', ('decline', 'agree')) == 'agree')
            if agrees:
                proof = h.event(value, game, teacher, pupil, 'apprentice_compared_to_peer', dict(session=uid, other_apprentice=str(other.ID), other_snapshot=actor_snapshot(other), comparison_spoken=True, performance_superiority_proved=False), sources=[uid], observers=[str(teacher.ID), str(pupil.ID), str(other.ID)])
                context['comparison'] = proof['uid']
                text = f"{teacher.name} tells {pupil.name} to follow {other.name}'s example, comparing the two apprentices. The comparison is the mentor's judgment."
            else:
                text = f"{teacher.name} chooses to discuss {pupil.name}'s own progress instead of comparing apprentices."
        elif command == 'comparison_objection':
            objects = willing(teacher, pupil, 'object_peer_comparison')
            facts = dict(actual_comparison=True, pupil_chose_objection=objects)
            text = f'{pupil.name} ' + ('asks to be taught as themself rather than compared to another apprentice.' if objects else 'says nothing about the comparison.')
        elif command == 'intervention':
            source = value['receipts']['events'][f['harsh_source']]
            watchers = [c for c in audience(game, s) if str(c.ID) in source['observers']]
            intervenor = next((c for c in watchers if willing(pupil, c, 'intervene_after_shouting')), None)
            seen.extend(watchers)
            if intervenor:
                speaker = intervenor
                remember(intervenor)
                facts = dict(witness_intervened=True, intervenor=str(intervenor.ID), witness_saw_order=True)
                text = f'{intervenor.name} speaks up after hearing the sharp order.'
            else:
                text = 'The patrolmates remain quiet; none offers an intervention.'
        elif command == 'peer_help':
            if not extras:
                raise ValueError('The younger apprentice is no longer available.')
            young = extras[0]
            accepted = willing(teacher, pupil, 'offer_peer_help') and willing(pupil, young, 'accept_peer_help')
            if accepted:
                remember(young)
                h.event(value, game, teacher, pupil, 'younger_apprentice_helped', dict(session=uid, teacher=str(pupil.ID), learner=str(young.ID), younger_snapshot=actor_snapshot(young), original_mentor_waited=True, help_completed=True, experience_awarded=False), sources=[uid], observers=[str(teacher.ID), str(pupil.ID), str(young.ID)])
                facts = dict(peer_help_completed=True, younger_age=young.moons, pupil_age=pupil.moons, mentor_waited_until_finished=True, praise_offered=True)
                text = f'{pupil.name} helps {young.name} set their paws for the turn. {teacher.name} stays back until they finish, then offers praise.'
            else:
                text = 'The apprentices decide not to practise together right now.'
        elif command == 'muddy_return':
            peers = extras
            gathered = [c for c in peers if willing(teacher, c, 'watch_training_return')]
            reactions = {str(c.ID): choose('mud_reaction:' + str(c.ID), ('stifle_laugh', 'quiet')) for c in gathered}
            for c in gathered:
                remember(c)
            s['scene']['place'] = 'camp_clearing'
            context['mud'] = dict(cat=str(pupil.ID), whiskers=True, belly=True, origin='current_rainy_training_walk')
            facts = dict(rainy_training_walk_completed=True, mud_on_whiskers=True, mud_on_belly=True, peer_count=len(gathered), all_peers_stifled_laughter=len(gathered) >= 2 and all((r == 'stifle_laugh' for r in reactions.values())))
            h.event(value, game, teacher, pupil, 'muddy_training_return_observed', dict(session=uid, mud=deepcopy(context['mud']), peer_reactions=reactions, cosmetic_scene_only=True, injury_awarded=False), sources=[uid], observers=[str(teacher.ID), str(pupil.ID), *reactions])
            text = f'{pupil.name} comes back along the rain-soaked training trail, with mud on their whiskers and belly fur. ' + ('The waiting apprentices struggle not to laugh.' if facts['all_peers_stifled_laughter'] else 'The nearby apprentices watch them return.')
        elif command == 'pile_avoidance':
            leader = social.leader(game)
            remember(leader)
            leader_joins = willing(teacher, leader, 'visit_freshkill_pile_after_lesson')
            avoids = pupil is game.clan.your_cat or choose('pupil_pile_response', ('avoid', 'greet')) == 'avoid'
            silent = leader_joins and choose('leader_lesson_response', ('silent', 'speak')) == 'silent'
            s['scene']['place'] = 'freshkill_pile'
            context['pile_positions'] = {str(teacher.ID): 'pile_edge', str(pupil.ID): 'opposite_edge' if avoids else 'beside_mentor'}
            if leader_joins:
                context['pile_positions'][str(leader.ID)] = 'beside_pile'
                h.event(value, game, teacher, pupil, 'leader_response_to_seen_lesson', dict(session=uid, leader=str(leader.ID), leader_witnessed_source=f['harsh_source'], chose_silence=silent, scope='this_observed_training_incident'), sources=[f['harsh_source']], observers=[str(teacher.ID), str(pupil.ID), str(leader.ID)])
            facts = dict(pupil_chose_avoidance=avoids, real_pile_reached=True, separate_leader_present=leader_joins, leader_observed_order=True, leader_chose_silence=silent)
            text = f'{pupil.name} ' + ('keeps to the other side of the freshkill pile rather than passing near ' + str(teacher.name) + '.' if avoids else 'passes near ' + str(teacher.name) + ' at the freshkill pile.')
            if leader_joins:
                text += ' ' + str(leader.name) + (' says nothing about the lesson.' if silent else ' asks to hear both sides before judging the lesson.')
        elif command == 'begin_patrol':
            context['patrol']['status'] = 'queued'
            s['phase'] = 'closed'
            text = f"{teacher.name} and {pupil.name} prepare to choose their patrol's next step."
        stage = 'hunt_plan' if command == 'hunt_plan' else command
        h.emit(value, saved, game, s, teacher, pupil, stage, text, facts, observers=[str(teacher.ID), str(pupil.ID), *[str(c.ID) for c in seen]], writing_target=speaker)
        s['commands'].append(command) if command not in s['commands'] else None
        h.seal(value, game, s, teacher, pupil)
        return deepcopy(s)
    return transaction(game, teacher, pupil, operation, extras, checkpoint)

from wilder_worlds_core.mentor_field_route import form as _ww_form_mentor_patrol, attach as _ww_attach_mentor_patrol
from wilder_worlds_core.mentor_field_route import watchers as _ww_mentor_watchers, shared_clock as _ww_shared_mentor_clock
