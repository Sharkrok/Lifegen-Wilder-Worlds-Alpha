"""Native confirmation for a reviewed current-life relationship repair."""
from html import escape
import pygame_gui
from scripts.game_structure import game
from scripts.ui.windows.window_base_class import GameWindow
from .review_ui import Panel,ChangeList,FullRecord
from . import native_interaction_repair as runtime


class RepairConfirm(Panel):
    def __init__(self,owner,proposal):
        if not runtime.native(proposal.row):raise ValueError("This confirmation requires a native relationship repair.")
        self.start(owner,(95,80,610,530));self.proposal=proposal;plan=proposal.plan;meta=proposal.row['queue_repair']
        direct=True
        body='Repair interactions for '+str(proposal.target.name)+' (ID '+proposal.target.ID+')\n\n'
        body+=str(plan.added)+' missing relationship records will be restored or added. Records without saved values start neutral.\n'
        body+=str(plan.repaired)+' existing directional records need corrected links or flags.\n'
        count=len(plan.actor_changes)
        body+=str(count)+(' cat has' if count==1 else ' cats have')+' mentor, apprentice or mate links to repair.\n\n'
        body+='Existing relationship scores and history are kept. This action keeps the cat alive, preserves their health and does not reset actions already used this turn.\n\n'
        body+='Review all changes before applying. A recovery copy is kept first; normal LifeGen Save writes the result and '+('repair history.' if direct else 'queue progress.')
        if direct:
            body = 'Apply relationship fixes for '+str(proposal.target.name)+'?\n\n'
            body += 'Restore missing relationship entries and correct the links shown in See proposed changes. Saved feelings and memories are kept; entries with no saved feelings begin neutral.\n\n'
            body += 'This does not make cats friends, introduce them, or use up any actions.\n\n'
            body += 'A recovery copy is kept before changes are applied. Use the normal Save button afterward to keep the result in your save.\n\n'
            body += 'Choose Apply fixes to continue, or Back to cancel.'
        self.text((20,15,565,310),body,True)
        self.view_changes=self.add_button((95,340,190,30),'See proposed changes')
        self.evidence=self.add_button((325,340,190,30),'Technical details')
        self.message=self.text((20,395,565,55),'You can cancel without changing any cats.' if direct else 'Later queued requests stay pending until this review is applied or cancelled.',True)
        self.apply=self.add_button((115,465,170,30),'Apply fixes' if direct else 'Apply repair');self.back=self.add_button((325,465,145,30),'Back')

    def process_event(self,event):
        if self.child_event(event):return True
        if event.type!=pygame_gui.UI_BUTTON_START_PRESS:return super().process_event(event)
        if event.ui_element is self.back:self.kill();return True
        if event.ui_element is self.view_changes:
            self._ww_review=ChangeList(self,self.proposal.row['queue_repair']['changes'],'Proposed interaction repairs');return True
        if event.ui_element is self.evidence:
            meta=self.proposal.row['queue_repair'];self._ww_review=FullRecord(self,'Complete interaction repair evidence',meta['before'],meta['after']);return True
        if event.ui_element is self.apply:
            try:
                target=runtime.apply(game,self.proposal)
            except ValueError as exc:self.message.set_text(escape(str(exc)));return True
            root=self.owner;self.kill()
            while isinstance(root.owner,GameWindow):root=root.owner
            screen=root.owner;root.kill();screen.exit_screen()
            from scripts.game_structure.game.switches import Switch,switch_set_value
            from scripts.screens import all_screens
            from scripts.screens.enums import GameScreen
            switch_set_value(Switch.cat,target.ID);switch_set_value(Switch.cur_screen,GameScreen.PROFILE)
            all_screens.get_screen(GameScreen.PROFILE).screen_switches();return True
        return super().process_event(event)
