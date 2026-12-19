"""Read-only native relationship repair snapshots and recorded changes."""
import pygame_gui
from scripts.game_structure import game
from .review_ui import Panel,FullRecord,ChangeList
from . import interaction_repair_history as history,journal

class RepairHistory(Panel):
    def __init__(self,owner,*,cat_id=None):
        self.start(owner,(80,55,640,590));self.clan=game.clan;self.moon=game.clan.age;self.week=journal.calendar_week(game.clan)
        self.cat_id=cat_id;self.page=0;self.selected=None;self.draw()

    def current(self):
        if game.clan is not self.clan or game.clan.age!=self.moon or journal.calendar_week(game.clan)!=self.week:raise ValueError('The Clan or week changed. Reopen repair history.')

    def draw(self):
        from scripts.cat.cats import Cat
        from scripts.events_module.text_adjust import shorten_text_to_fit
        self.clear();self.entries=[];self.entry=None;self.details=None;error=''
        try:
            self.current();self.entries=history.read(game)
            if self.cat_id is not None:self.entries=[entry for entry in self.entries if self.cat_id in entry['record']['cats']]
        except ValueError as exc:error=str(exc)
        pages=max(1,(len(self.entries)+3)//4);self.page=min(self.page,pages-1)
        if self.selected not in {entry['record']['uid'] for entry in self.entries}:self.selected=self.entries[self.page*4]['record']['uid'] if self.entries else None
        self.entry=next((entry for entry in self.entries if entry['record']['uid']==self.selected),None)
        self.text((20,10,590,40),'Interaction repair history')
        self.text((20,55,590,45),'Review relationship repairs and retained recovery copies.',True)
        for index,entry in enumerate(self.entries[self.page*4:self.page*4+4]):
            row = entry['record']
            identifier = row['cats'][0]
            name = row.get('actors', {}).get(identifier, {}).get('name') or 'ID ' + identifier
            number = row['interaction_sequence']
            date = journal.date_label(row)
            caption = shorten_text_to_fit(f'#{number} {name} - {date}', 185, 16, 'clangen')
            tooltip = f'Repair #{number} - {date}\n' + row['text']
            widget = self.add_button((20, 115 + index * 55, 205, 30), caption, tooltip)
            self.links[widget] = row['uid']
            if row['uid']==self.selected:widget.disable()
        body=error or 'No recorded relationship repairs.'
        if self.entry is not None:
            self.details=history.inspect(self.entry,Cat.all_cats,self.moon)
            record = self.entry['record']
            body = (f"Repair #{record['interaction_sequence']} - {journal.date_label(record)}\n\n"
                    + record['text'] + '\n\n' + self.details['status']
                    + '\n\nStored in: ' + ', '.join(self.entry['locations']))
        self.text((245,110,365,270),body,True)
        self.previous=self.add_button((20,355,90,30),'Previous');self.next=self.add_button((130,355,90,30),'Next')
        if not self.page:self.previous.disable()
        if self.page+1==pages:self.next.disable()
        self.text((20,395,205,35),f'{self.page+1} / {pages}',True)
        self.saved=self.add_button((245,400,170,30),'Saved snapshots');self.compare=self.add_button((435,400,170,30),'Current / result');self.compare.disable()
        self.diff=self.add_button((245,445,170,30),'Recorded changes');self.record=self.add_button((435,445,170,30),'Complete record')
        if self.entry is None or error:
            for widget in (self.saved,self.diff,self.record):widget.disable()
        self.recover=self.add_button((20,495,190,30),'Review recovery');self.recover.disable()
        self.refresh=self.add_button((235,495,140,30),'Refresh');self.back=self.add_button((445,495,120,30),'Back')
        self.message=self.text((20,540,590,35),error or 'Read-only repair history.',True)

    def process_event(self,event):
        if self.child_event(event):return True
        if event.type!=pygame_gui.UI_BUTTON_START_PRESS:return super().process_event(event)
        element=event.ui_element
        if element is self.back:self.kill();return True
        try:
            self.current()
            if element in (self.previous,self.next):self.page+=-1 if element is self.previous else 1;self.selected=None
            elif element in self.links:self.selected=self.links[element]
            elif element is self.refresh:pass
            elif element in (self.saved,self.diff,self.record) and element.is_enabled:
                fresh=next((entry for entry in history.read(game) if entry['record']['uid']==self.selected),None)
                if fresh!=self.entry:raise ValueError('Repair history changed. Refresh the browser.')
                row=fresh['record'];meta=row['queue_repair']
                if element is self.record:child=FullRecord(self,'Complete relationship repair record',None,row,current_label=None,saved_label='Stored repair record')
                elif element is self.diff:child=ChangeList(self,history.changes(fresh),'Recorded relationship changes',before_label='Saved before',after_label='Saved result',empty_text='No recorded field differences.')
                else:child=FullRecord(self,'Saved relationship repair snapshots',meta['before'],meta['after'],current_label='Saved before',saved_label='Saved result')
                self._ww_review=child;return True
            else:return super().process_event(event)
        except ValueError as exc:
            from html import escape
            self.message.set_text(escape(str(exc)));return True
        self.draw();return True
