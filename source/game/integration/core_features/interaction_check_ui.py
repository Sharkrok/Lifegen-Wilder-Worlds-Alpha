
from html import escape
import pygame_gui
from scripts.game_structure import game
from .review_ui import Panel,ChangeList,FullRecord
from . import interaction_repair as model,native_interaction_repair as runtime


class InteractionCheck(Panel):
    def __init__(self,owner,*,resume=None):
        self.start(owner,(95,70,610,550));self.cat=owner.the_cat;self.proposal=None;self.checked=None;self.error=''
        if resume is None:
            self.refresh_check()
        else:
            self.checked, self.proposal, self.error, message = resume
            self.draw()
            self.message.set_text(message)

    def display_state(self):
        return self.checked, self.proposal, self.error, self.message.html_text

    def refresh_check(self):
        self.proposal=None;self.checked=None;self.error=''
        try:
            self.checked=model.stage(game,self.cat)
            try:self.proposal=runtime.prepare_native(game,self.cat,self.checked)
            except ValueError as exc:self.error=str(exc)
        except ValueError as exc:self.error=str(exc)
        self.draw()

    def draw(self):
        from scripts.cat.cats import Cat
        from scripts.game_structure.game.switches import Switch,switch_get_value
        self.clear();self.needs_repair=False;self.before=self.after=None;self.changes=[]
        self.heading((20, 10, 565, 40), f'Relationship check - {self.cat.name}')
        body=self.error or 'Checking current native records.'
        if self.checked is not None:
            plan,world=self.checked;self.before,self.after,self.changes=model.snapshots(plan,world,self.cat)
            unsaved=sum(not info['exists'] or info.get('rows',0)!=len(Cat.all_cats[i].relationships)+len(getattr(Cat.all_cats[i],'_ww_retained_relationships',[])) for i,info in world['files'].items())
            self.needs_repair=bool(self.changes or unsaved and switch_get_value(Switch.saved_clan))
            from .interaction_check_summary import summary
            body=summary(str(self.cat.name),plan.added,plan.repaired,
                len(plan.actor_changes),unsaved)
        self.text((20,55,565,235),body,True)
        self.diff=self.add_button((95,310,190,30),'See proposed changes');self.evidence=self.add_button((325,310,190,30),'Technical details')
        if self.checked is None:self.diff.disable();self.evidence.disable()
        self.review=self.add_button((95,355,190,30),'Review fixes');self.history=self.add_button((325,355,190,30),'Repair history')
        if self.proposal is None or not self.needs_repair:self.review.disable()
        self.message=self.text((20,405,565,55),self.error or 'Nothing changes until you review and confirm. Close this window to leave everything as it is.',True)
        self.refresh=self.add_button((145,485,140,30),'Check again');self.back=self.add_button((335,485,130,30),'Back')

    def process_event(self,event):
        if self.child_event(event):return True
        if event.type!=pygame_gui.UI_BUTTON_START_PRESS:return super().process_event(event)
        element=event.ui_element
        if element is self.back:self.kill();return True
        if element is self.refresh:self.refresh_check();return True
        if element is self.history:
            from .interaction_repair_history_ui import RepairHistory
            self._ww_review=RepairHistory(self,cat_id=self.cat.ID);return True
        if element is self.diff and element.is_enabled:
            self._ww_review = ChangeList(
                self, self.changes, 'Current interaction check',
                empty_text='No relationship fields need changing.',
            )
            return True
        if element is self.evidence and element.is_enabled:self._ww_review=FullRecord(self,'Current interaction evidence',self.before,self.after);return True
        if element is self.review and element.is_enabled:
            try:
                runtime.guard(game,self.proposal)
                from .native_interaction_repair_ui import RepairConfirm
                self._ww_review=RepairConfirm(self,self.proposal);return True
            except ValueError as exc:self.message.set_text(escape(str(exc)));return True
        return super().process_event(event)

    def kill(self):
        if getattr(self.owner,'_ww_interaction_window',None) is self:self.owner._ww_interaction_window=None
        super().kill()
