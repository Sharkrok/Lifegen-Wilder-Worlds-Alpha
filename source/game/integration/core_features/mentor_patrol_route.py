
from functools import wraps
from . import journal,lesson_support as social

TICKET='_ww_mentor_patrol_ticket'


def native_screen():
    from scripts.screens import all_screens
    from scripts.screens.enums import GameScreen
    return all_screens.get_screen(GameScreen.PATROL)


def handoff_reason(game,s):
    from scripts.cat.cats import Cat
    from .mentor_contexts import here
    plan=s.get('social',{}).get('patrol',{})
    if plan.get('status') not in ('prepared','queued','opened') or s['clock']!=list(social.clock(game)):return 'Prepare a patrol in the current period first.'
    if s['facts'].get('pupil_requested_break'):return 'The apprentice asked for a break. Leave this patrol plan for now.'
    if str(game.clan.your_cat.ID) not in plan.get('formation',{}).get('members',()):return 'The player is not in this patrol formation.'
    for key in plan['formation']['members']:
        c=Cat.all_cats.get(key)
        if c is None or not here(game,c) or c.not_working() or bool(getattr(c.pelt,'paralyzed',False)) or key in set(map(str,getattr(game,'patrolled',()))):return 'Every planned member must still be ready for a patrol.'
    screen=native_screen()
    if any(getattr(screen,key,None) is not None and getattr(screen,key).is_alive() for key in ('start_patrol_thread','proceed_patrol_thread')):
        return 'Finish the current native patrol operation first.'
    from wilder_worlds_core.patrol_authority import pending_patrol
    cached = pending_patrol(screen, game)
    if cached is not None:
        ids = {str(c.ID) for c in cached.get('current_patrol', ())}
        if cached.get('patrol_stage')!='choose_cats' or ids and (ids!=set(plan['formation']['members']) or cached.get('patrol_type')!=plan['kind']):return 'Finish or clear the other selected native patrol first.'
    return ''


def install(cls):
    if getattr(cls,'_ww_mentor_patrol_handoff',False):return
    enter,start=cls.screen_switches,cls.run_patrol_start
    @wraps(enter)
    def opening(self,*args,**kwargs):
        result=enter(self,*args,**kwargs)
        from scripts.game_structure import game
        ticket=getattr(game,TICKET,None)
        if ticket is not None:
            delattr(game,TICKET)
            apply(self,game,ticket)
        return result
    @wraps(start)
    def starting(self,*args,**kwargs):
        result=start(self,*args,**kwargs)
        ticket=getattr(self,'_ww_mentor_applied_ticket',None)
        if ticket is not None:
            from scripts.game_structure import game
            if mark(game,ticket,'started',getattr(self,'patrol_obj',None)):
                from .mentor_trust import install_patrol
                install_patrol(type(self.patrol_obj));self.patrol_obj._ww_mentor_trust_ticket=ticket
                self._ww_mentor_applied_ticket=None
        return result
    cls.screen_switches=opening;cls.run_patrol_start=starting;cls._ww_mentor_patrol_handoff=True


def request(game,teacher,pupil,uid):
    from . import mentor_lessons as host
    value=host.data(game);s=value['sessions'].get(uid)
    if s is None or (s['mentor'],s['pupil'])!=(str(teacher.ID),str(pupil.ID)):raise ValueError('That patrol plan is unavailable.')
    error=handoff_reason(game,s)
    if error:raise ValueError(error)
    if getattr(game,TICKET,None) is not None:raise ValueError('Another planned patrol is already opening.')
    from wilder_worlds_core.patrol_authority import pending_patrol
    screen = native_screen()
    install(type(screen))
    screen.in_progress_data = pending_patrol(screen, game)
    setattr(game,TICKET,dict(clan=game.clan,player=game.clan.your_cat,clock=list(social.clock(game)),session=uid,
        mentor=str(teacher.ID),pupil=str(pupil.ID),source=s['social']['patrol']['source'],members=list(s['social']['patrol']['formation']['members']),kind=s['social']['patrol']['kind']))


def apply(screen,game,ticket):
    import pygame,pygame_gui
    from scripts.cat.cats import Cat
    from scripts.game_structure.game.switches import Switch,switch_get_value
    if (ticket.get('clan') is not game.clan or ticket.get('player') is not game.clan.your_cat or ticket.get('clock')!=list(social.clock(game))):return False
    from . import mentor_lessons as host
    value=host.data(game);s=value['sessions'].get(ticket.get('session'))
    if s is None or s.get('social',{}).get('patrol',{}).get('source')!=ticket['source'] or handoff_reason(game,s):return False
    if screen.patrol_stage!='choose_cats':return False
    expected=set(ticket['members']);current={str(c.ID) for c in screen.current_patrol}
    if current and current!=expected and current!={str(game.clan.your_cat.ID)}:return False
    def click(key):
        widget=screen.elements.get(key)
        if widget is None or not widget.is_enabled:raise ValueError('A native patrol control is unavailable.')
        screen.handle_choose_cats_events(pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS,ui_element=widget))
    if current!=expected:


        if switch_get_value(Switch.patrol_category)!='clangen':click('cat_icon')
        for key in ticket['members']:
            cat=Cat.all_cats.get(key)
            if cat in screen.current_patrol:continue
            if cat is None or cat not in screen.able_cats:return False


            for _ in range(max(1,len(screen.able_cats))):
                button=next((b for b in screen.cat_buttons.values() if b.return_cat_object() is cat
                    and getattr(b,'button',b).is_enabled and getattr(b,'button',b).visible),None)
                if button is not None:
                    screen.handle_choose_cats_events(pygame.event.Event(pygame_gui.UI_BUTTON_DOUBLE_CLICKED,ui_element=button))
                    break
                following=screen.elements.get('next_page')
                if following is None or not following.is_enabled:return False
                click('next_page')
            if cat not in screen.current_patrol:return False
    if switch_get_value(Switch.patrol_category)!='clangen':return False
    if screen.patrol_type!=ticket['kind']:click('mouse' if ticket['kind']=='hunting' else 'paw')
    if {str(c.ID) for c in screen.current_patrol}!=expected or screen.patrol_type!=ticket['kind']:return False
    screen._ww_mentor_applied_ticket=ticket;mark(game,ticket,'opened')
    return True


def mark(game,ticket,status,patrol=None):
    from scripts.cat.cats import Cat
    from . import mentor_lessons as host,lesson_support as confidence
    if ticket.get('clan') is not game.clan or ticket.get('clock')!=list(social.clock(game)):return
    teacher,pupil=(Cat.all_cats.get(ticket.get(k)) for k in ('mentor','pupil'))
    if teacher is None or pupil is None:return
    if status=='started':
        actual=list(getattr(patrol,'patrol_cats',()))
        if getattr(patrol,'patrol_event',None) is None or not set(ticket['members'])<={str(c.ID) for c in actual}:return
        if any(Cat.all_cats.get(str(c.ID)) is not c for c in actual):return
    def operation(value,saved):
        s=value['sessions'].get(ticket['session'])
        if s is None:return
        plan=s.get('social',{}).get('patrol',{})
        if plan.get('source')!=ticket['source'] or plan.get('status')=='started':return
        meta=dict(session=s['uid'],formation=plan['source'],status=status,actual_native_controls=True)
        if status=='started':meta.update(actual_members=[str(c.ID) for c in patrol.patrol_cats],patrol_event=str(getattr(patrol.patrol_event,'patrol_id','')))
        host.event(value,game,teacher,pupil,'mentor_native_patrol_'+status,meta,sources=[plan['source']],observers=ticket['members'])
        plan['status']=status;host.seal(value,game,s,teacher,pupil)
        return True
    return confidence.transaction(game,teacher,pupil,operation,namespace=host.KEY,reader=host.data)

from wilder_worlds_core.mentor_field_route import install as _ww_mentor_field_handoff
_ww_mentor_field_handoff(__import__('sys').modules[__name__])
