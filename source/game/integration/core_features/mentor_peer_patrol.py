
from copy import deepcopy
from functools import wraps
import logging
from . import lesson_support as social,mentor_peers as host,mentor_graduation as graduation

TICKET='_ww_mentor_peer_patrol_ticket'


def native_screen():
    from scripts.screens import all_screens
    from scripts.screens.enums import GameScreen
    return all_screens.get_screen(GameScreen.PATROL)


def prepare(game,teacher,graduate,s):
    from scripts.events_module.patrol.patrol import Patrol
    party=Patrol();allowances=[(items,list(items)) for key in ('patrolled','dated_cats') if isinstance(items:=getattr(game,key,None),list)]
    try:party.add_patrol_cats([teacher,graduate],game.clan,'hunting')
    finally:
        for items,old in allowances:items[:]=old
    members=[str(c.ID) for c in party.patrol_cats]
    if set(members)!={str(teacher.ID),str(graduate.ID)}:raise ValueError('The native patrol formation changed.')
    return dict(status='prepared',formation=dict(members=members,kind='hunting',native_class=type(party).__module__+'.'+type(party).__name__),
        graduate_chooses=True,route_comment_policy='silent_first_hunt')


def handoff_reason(game,s):
    from scripts.cat.cats import Cat
    if not has_locations(game):return 'This planned hunt needs selectable hunting destinations.'
    plan=s.get('patrol',{})
    if plan.get('status') not in ('prepared','opened') or s['clock']!=list(social.clock(game)):return 'Prepare a hunting patrol during this period first.'
    teacher,graduate=(Cat.all_cats.get(s.get(key)) for key in ('teacher','graduate'))
    if teacher is None or graduate is None:return 'A participant is unavailable.'
    error=host.participants(game,teacher,graduate)
    if error:return error
    if any(str(c.status.rank) not in ('warrior','deputy','leader') for c in (teacher,graduate)):return 'This fellow-warrior hunt needs two active warriors.'
    if any(c.not_working() or bool(getattr(c.pelt,'paralyzed',False)) or str(c.ID) in set(map(str,getattr(game,'patrolled',()))) for c in (teacher,graduate)):
        return 'Both Clanmates must still be ready for a patrol.'
    screen=native_screen()
    if any(getattr(screen,key,None) is not None and getattr(screen,key).is_alive() for key in ('start_patrol_thread','proceed_patrol_thread')):return 'Finish the current patrol operation first.'
    from wilder_worlds_core.patrol_authority import pending_patrol
    cached = pending_patrol(screen, game)
    if cached is not None:
        ids = {str(c.ID) for c in cached.get('current_patrol', ())}
        if cached.get('patrol_stage')!='choose_cats' or ids and (ids!=set(plan['formation']['members']) or cached.get('patrol_type')!='hunting'):
            return 'Finish or clear the other selected patrol first.'
    return ''


def valid(game,ticket):
    return ticket and ticket.get('clan') is game.clan and ticket.get('player') is game.clan.your_cat and ticket.get('clock')==list(social.clock(game))


def request(game,teacher,graduate,uid):
    s=host.data(game)['sessions'].get(uid)
    if s is None or (s['teacher'],s['graduate'])!=(str(teacher.ID),str(graduate.ID)):raise ValueError('That patrol plan is unavailable.')
    error=handoff_reason(game,s)
    if error:raise ValueError(error)
    if getattr(game,TICKET,None) is not None:raise ValueError('Another former-mentor patrol is opening.')
    from wilder_worlds_core.patrol_authority import pending_patrol
    screen = native_screen()
    install(type(screen))
    screen.in_progress_data = pending_patrol(screen, game)
    setattr(game,TICKET,dict(clan=game.clan,player=game.clan.your_cat,clock=list(social.clock(game)),session=uid,teacher=str(teacher.ID),
        graduate=str(graduate.ID),members=list(s['patrol']['formation']['members']),source=s['patrol']['source'],kind='hunting'))


def actors(ticket):
    from scripts.cat.cats import Cat
    return Cat.all_cats.get(ticket['teacher']),Cat.all_cats.get(ticket['graduate'])


def apply(screen,game,ticket):
    import pygame,pygame_gui
    from scripts.cat.cats import Cat
    from scripts.game_structure.game.switches import Switch,switch_get_value
    if not valid(game,ticket) or screen.patrol_stage!='choose_cats':return False
    s=host.data(game)['sessions'].get(ticket['session'])
    if not s or handoff_reason(game,s) or s['patrol']['source']!=ticket['source']:return False
    expected=set(ticket['members']);current={str(c.ID) for c in screen.current_patrol}
    if current and current not in (expected,{str(game.clan.your_cat.ID)}):return False
    def click(key):
        widget=screen.elements.get(key)
        if widget is None or not widget.is_enabled:raise ValueError('A native patrol control is unavailable.')
        screen.handle_choose_cats_events(pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS,ui_element=widget))
    if switch_get_value(Switch.patrol_category)!='clangen':click('cat_icon')
    for key in ticket['members']:
        cat=Cat.all_cats.get(key)
        if cat in screen.current_patrol:continue
        if cat is None or cat not in screen.able_cats:return False
        for _ in range(max(1,len(screen.able_cats))):
            widget=next((b for b in screen.cat_buttons.values() if b.return_cat_object() is cat and getattr(b,'button',b).is_enabled and getattr(b,'button',b).visible),None)
            if widget is not None:
                screen.handle_choose_cats_events(pygame.event.Event(pygame_gui.UI_BUTTON_DOUBLE_CLICKED,ui_element=widget));break
            following=screen.elements.get('next_page')
            if following is None or not following.is_enabled:return False
            click('next_page')
        if cat not in screen.current_patrol:return False
    if screen.patrol_type!='hunting':click('mouse')
    if {str(c.ID) for c in screen.current_patrol}!=expected or screen.patrol_type!='hunting':return False
    screen._ww_peer_applied=ticket
    teacher,graduate=actors(ticket)
    def operation(value,saved):
        s=value['sessions'][ticket['session']];s['patrol']['status']='opened';host.seal(value,game,s,teacher,graduate)
    host.transaction(game,teacher,graduate,operation);return True


def propose(screen, game, original_handle=None):
    ticket = getattr(screen, '_ww_peer_applied', None)
    view = getattr(screen, '_ww_destination_window', None)
    if (not valid(game, ticket) or view is None or not view.window.alive()
            or view.reports_only or view.category != 'clangen' or view.kind != 'hunting'
            or getattr(view, '_ww_peer_choice', None) is ticket):
        return
    teacher, graduate = actors(ticket)
    native_activate = view.activate
    if game.clan.your_cat is teacher:
        choices = [(action[1], str(button.text)) for button, action in view.actions.items()
                   if action[0] == 'destination' and (button.is_enabled or action[1] == view.site_id)]
        if not choices:
            return
        index = int(host.journal.digest([str(graduate.ID), ticket['session']])[:8], 16) % len(choices)
        ticket['choice'], ticket['choice_name'] = choices[index]
        native_activate(('destination', ticket['choice']))
        view.notice = f'{graduate.name} has chosen {ticket["choice_name"]}. Confirm that route, or cancel this outing.'
        view.draw()
    else:
        ticket['choice'] = view.site_id

    def activate(action, **kwargs):
        kind = action[0]
        if kind == 'cancel':
            screen._ww_peer_applied = None
            return native_activate(action, **kwargs)
        refusal = ''
        if not valid(game, ticket):
            refusal = 'The planned outing changed. Cancel and reopen the conversation.'
        elif kind == 'type' and action[1] != 'hunting':
            refusal = 'This is the hunting patrol you agreed to take together.'
        elif kind == 'destination' and game.clan.your_cat is teacher and action[1] != ticket.get('choice'):
            refusal = f'{graduate.name} chooses the destination. Confirm their route, or cancel this outing.'
        elif kind == 'confirm' and (view.kind != 'hunting' or view.site_id != ticket.get('choice')
                or not ticket.get('choice') or {str(cat.ID) for cat in screen.current_patrol} != set(ticket['members'])):
            refusal = 'Choose the graduate’s hunting route with both Clanmates before setting out.'
        if refusal:
            view.notice = refusal
            view.draw()
            return True
        if kind == 'destination' and game.clan.your_cat is graduate:
            ticket['choice'] = action[1]
        return native_activate(action, **kwargs)

    view.activate = activate
    view._ww_peer_choice = ticket


def mark_started(game,screen,ticket):
    patrol=screen.patrol_obj;site=patrol_site(patrol);teacher,graduate=actors(ticket)
    if (not valid(game,ticket) or not site or site.get('id')!=ticket.get('choice') or not patrol.patrol_event
            or {str(c.ID) for c in patrol.patrol_cats}!=set(ticket['members']) or screen.patrol_type!='hunting'):return ''
    def operation(value,saved):
        s=value['sessions'][ticket['session']];plan=s['patrol']
        if plan['status']=='started' or plan['source']!=ticket['source']:return ''
        departures=graduation.data(game)['departures']
        departure_ids=list(getattr(patrol,'_ww_graduate_departures',()))
        first=any(departures.get(uid,{}).get('first_possible_hunt') and departures[uid].get('mentor')==str(teacher.ID)
            and departures[uid].get('graduate')==str(graduate.ID) for uid in departure_ids)
        silent=first or value['policies'].get(host.pair_key(teacher,graduate),{}).get('no_route_comment') is True
        source=host.event(value,game,teacher,graduate,'mentor_peer_native_route_started',dict(session=s['uid'],formation=plan['source'],
            graduate=str(graduate.ID),site=deepcopy(site),native_event=str(patrol.patrol_event.patrol_id),actual_members=list(ticket['members']),
            chosen_by_graduate=True,teacher_accepted=True,teacher_response='silent' if silent else 'may_accept_route'),sources=[plan['source']])
        plan.update(status='started',route_source=source['uid'],site=deepcopy(site),departure=departure_ids)
        stage='route_started' if silent else 'briefing_route'
        row=host.emit(value,saved,game,s,teacher,graduate,stage,f'{graduate.name} chooses {site["name"]}. {teacher.name} silently accepts the route.',
            facts=dict(route_source=source['uid']),context=f'Before setting out for {site["name"]}:')
        plan['route_comment']=row.get('writing_dialogue',{}).get('candidate')=='WW_B047_MENTOR_GRADUATION_NEW_PEERS_03'
        host.seal(value,game,s,teacher,graduate);return row['text']
    return host.transaction(game,teacher,graduate,operation)


def remembered_assessment(teacher, graduate):
    from dialogue.voices import disposition, temperament

    ceremony = graduation.ceremony(graduate)
    history = graduate.history.beginning or {}
    state = history.get("brook_warrior_assessment")
    if not ceremony or not isinstance(state, dict):
        return ""
    attempts = state.get("attempts")
    if not isinstance(attempts, list) or not attempts:
        return ""
    attempt = attempts[-1]
    if (not isinstance(attempt, dict) or attempt.get("passed") is not True
            or attempt.get("mentor") != teacher.ID or attempt.get("assessor") != teacher.ID
            or type(attempt.get("moon")) is not int or not 0 <= attempt["moon"] <= ceremony["moon"]
            or disposition(teacher, graduate) in ("guarded", "hostile")
            or disposition(graduate, teacher) in ("guarded", "hostile")):
        return ""
    if attempt.get("case") == "patient_bird":
        prey, stage, move = "bird", "intercept", "controlled"
    elif attempt.get("case") == "sheltered_mouse":
        prey, stage, move = "mouse", "catch", "low"
    else:
        return ""
    steps, hunts = attempt.get("choices"), attempt.get("exercise_attempts")
    if not isinstance(steps, list) or not isinstance(hunts, list):
        return ""
    if not any(isinstance(step, dict) and step.get("stage") == stage
               and step.get("choice") == move for step in steps):
        return ""
    if not any(isinstance(hunt, dict) and hunt.get("prey") == prey
               and hunt.get("success") is True and isinstance(hunt.get("witnesses"), list)
               and teacher.ID in hunt["witnesses"] and graduate.ID in hunt["witnesses"]
               for hunt in hunts):
        return ""
    wry = temperament(teacher) == "wry"
    if prey == "bird":
        words = ("Remember that bird you caught for your assessment? I nearly pounced with you." if wry else
                 "I still remember that bird you caught for your assessment. You waited until just the right moment.")
    else:
        words = ("Remember that mouse you caught for your assessment? My belly was growling. I was sure it’d hear me." if wry else
                 "The way you kept low when you caught that mouse for your assessment… Who taught you that?")
    return f'On the way home, {teacher.name} falls into step beside {graduate.name}. “{words}”'


def returning(game,patrol,ticket,*,checkpoint=None):
    if not valid(game,ticket):return ''
    teacher,graduate=actors(ticket)
    if teacher is None or graduate is None or host.roles(teacher,graduate)!=(teacher,graduate):return ''
    if any(c.dead or c.faded or not social.present(game,c) for c in (teacher,graduate)):return ''
    saved=social.state(game);native=saved.records.get(getattr(patrol,'_ww_patrol_record',None))
    s=host.data(game)['sessions'].get(ticket['session']);plan=s.get('patrol',{}) if s else {}
    if (plan.get('status')!='started' or plan.get('source')!=ticket['source'] or plan.get('return_record') or not native
            or native.get('patrol',{}).get('path')=='decline' or not set(ticket['members'])<=set(native.get('cats',()))
            or (patrol_site(patrol) or {}).get('id')!=plan.get('site',{}).get('id')):return ''
    source=host.data(game)['receipts']['events'].get(plan.get('route_source'),{})
    if (plan.get('route_comment') is not False or source.get('metadata',{}).get('teacher_response')!='silent'
            or native.get('patrol',{}).get('id')!=source.get('metadata',{}).get('native_event')
            or str(getattr(getattr(patrol,'patrol_event',None),'patrol_id',''))!=source.get('metadata',{}).get('native_event')
            or {str(c.ID) for c in patrol.patrol_cats}!=set(ticket['members'])):return ''
    from wilder_worlds_core.clan_stories import willing_pair
    if not willing_pair(teacher, graduate) or not any(c is game.clan.your_cat for c in (teacher, graduate)):return ''
    observed=graduation.data(game);departures=observed['departures']
    first=next((uid for uid in plan.get('departure',()) if departures.get(uid,{}).get('mentor')==str(teacher.ID)
        and departures[uid].get('graduate')==str(graduate.ID) and observed['results'].get(uid,{}).get('native_record')==native['uid']
        and graduation.first_completed_hunt(game,uid)),None)
    if first is None:return ''
    def operation(value,saved):
        s=value['sessions'][ticket['session']];plan=s['patrol']
        row=host.emit(value,saved,game,s,teacher,graduate,'first_fellow_hunt',f'{teacher.name} and {graduate.name} return from their first hunt as fellow warriors, following {graduate.name}’s route.',
            facts=dict(departure=first,native_result=native['uid'],route_source=plan['route_source']),
            context=remembered_assessment(teacher, graduate))
        plan['return_record']=row['uid'];host.seal(value,game,s,teacher,graduate)
        saved.records[native['uid']]['text']+='\n\n'+row['text'];return row['text']
    return host.transaction(game,teacher,graduate,operation,checkpoint)


def install_patrol(cls):
    graduation.install_patrol(cls)
    if getattr(cls,'_ww_peer_return',False):return
    original=cls.proceed_patrol
    @wraps(original)
    def completed(patrol,path,*args,**kwargs):
        result=original(patrol,path,*args,**kwargs);ticket=getattr(patrol,'_ww_peer_ticket',None)
        from wilder_worlds_core.clan_stories import safe_return
        if ticket and path=='proceed' and safe_return(patrol, hunt=True):
            from scripts.game_structure import game
            try:
                addition=returning(game,patrol,ticket)
                if addition and isinstance(result,tuple) and len(result)==4:result=(result[0]+'\n\n'+addition,*result[1:])
            except (ValueError,KeyError,TypeError,AttributeError,OSError):logging.getLogger(__name__).exception('The native hunt remains recorded; its former-mentor conversation is unavailable.')
        patrol._ww_peer_ticket=None;return result
    cls.proceed_patrol=completed;cls._ww_peer_return=True


def install(cls):
    if getattr(cls, '_ww_peer_handoff', False):
        return
    enter, handle, start = cls.screen_switches, cls.handle_event, cls.run_patrol_start

    @wraps(enter)
    def opening(screen, *args, **kwargs):
        result = enter(screen, *args, **kwargs)
        from scripts.game_structure import game

        ticket = getattr(game, TICKET, None)
        if ticket is not None:
            delattr(game, TICKET)
            apply(screen, game, ticket)
        return result

    @wraps(handle)
    def handling(screen, event):
        from scripts.game_structure import game

        result = handle(screen, event)
        propose(screen, game)
        return result

    @wraps(start)
    def starting(screen, *args, **kwargs):
        result = start(screen, *args, **kwargs)
        ticket = getattr(screen, '_ww_peer_applied', None)
        if ticket:
            from scripts.game_structure import game

            addition = mark_started(game, screen, ticket)
            if addition:
                screen.display_text = addition + '\n\n' + screen.display_text
                install_patrol(type(screen.patrol_obj))
                screen.patrol_obj._ww_peer_ticket = ticket
                screen._ww_peer_applied = None
        return result

    cls.screen_switches, cls.handle_event, cls.run_patrol_start = opening, handling, starting
    cls._ww_peer_handoff = True


def has_locations(game):
    runtime = getattr(game, '_wilder_worlds_runtime', None)
    return runtime is not None and 'beyond-the-borders.patrol-sites' in runtime.capabilities

def patrol_site(patrol):
    context = getattr(patrol, '_ww_territory_route', None)
    return context.get('site') if isinstance(context, dict) and context.get('kind') == 'hunting' else None
