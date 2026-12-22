
from html import escape
import pygame,pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from .modal import suspend_parents,resume_parents
from . import review_values as labels

def name(identifier):
    from scripts.cat.cats import Cat
    cat=Cat.all_cats.get(str(identifier))
    return str(cat.name) if cat is not None else str(identifier)


def described(value,path):
    from .clan_records import residence_labels
    return labels.value(value,path,name,residence_labels(game.clan))


class Panel(GameWindow):
    def text(self, rect, text, small=False):
        widget = pygame_gui.elements.UITextBox(
            escape(text).replace('\n', '<br>'), ui_scale(pygame.Rect(rect)),
            object_id='#text_box_22_horizleft' if small else '#text_box_30_horizleft',
            manager=MANAGER, container=self,
        )
        self.widgets.append(widget)
        return widget


    def heading(self, rect, title):
        from scripts.events_module.text_adjust import shorten_text_to_fit

        label = shorten_text_to_fit(title, rect[2] - 20, 16)
        widget = self.text(rect, label)
        if label != title:
            widget.set_tooltip(escape(title))
        return widget

    def add_button(self,rect,text,tooltip=None):
        widget=button(rect,text,self,tooltip);self.widgets.append(widget);return widget


    def start(self,owner,rect):
        suspended=suspend_parents(owner)
        try:super().__init__(ui_scale(pygame.Rect(rect)))
        except Exception:resume_parents(suspended);raise
        self.owner,self.suspended=owner,suspended;self.widgets=[];self.links={}
        self._closing=False

    def clear(self):
        for widget in self.widgets:widget.kill()
        self.widgets,self.links=[],{}

    def update(self,time_delta):
        super().update(time_delta)


        for element in (getattr(self,'fade',None),getattr(self,'box',None)):
            if element is not None and element.layer!=self.layer:element.change_layer(self.layer)

    def kill(self):
        self._closing=True
        child=getattr(self,'_ww_review',None)
        if child is not None:child.kill()
        if getattr(self.owner,'_ww_review',None) is self:self.owner._ww_review=None
        super().kill();resume_parents(self.suspended);self.suspended=[]
        refresh=getattr(self.owner,'refresh_after_recovery',None)
        if refresh is not None and self.owner.alive() and not getattr(self.owner,'_closing',False):refresh()

    def child_event(self,event):
        return getattr(self,'_ww_review',None) is not None and hasattr(event,'ui_element')


class FullRecord(Panel):
    def __init__(self,owner,title,current,saved,*,current_label='Current',saved_label='Saved / proposed',
                 rendered_pages=None):
        self.start(owner,(80,60,640,575))
        self.heading((20, 10, 590, 40), title)
        from .record_pages import pages
        self.title = title
        self.pages = pages(current, saved, current_label, saved_label) if rendered_pages is None else rendered_pages
        self.page = 0
        self.body = self.text((20, 55, 590, 395), self.pages[0])
        self.counter=self.text((20,460,195,35),'',True)
        self.page_entry=pygame_gui.elements.UITextEntryLine(ui_scale(pygame.Rect(330,460,80,30)),manager=MANAGER,container=self)
        self.widgets.append(self.page_entry);self.page_entry.set_allowed_characters('numbers')
        self.go=self.add_button((430,460,100,30),'Go to page')
        self.previous=self.add_button((20,515,110,30),'Previous')
        self.next=self.add_button((500,515,110,30),'Next')
        self.back=self.add_button((260,515,120,30),'Back');self.draw_page()

    def draw_page(self):
        self.body.set_text(escape(self.pages[self.page]).replace('\n','<br>'))
        self.counter.set_text(f'Page {self.page+1} / {len(self.pages)}')
        self.page_entry.set_text(str(self.page+1))
        self.previous.enable() if self.page else self.previous.disable()
        self.next.enable() if self.page+1<len(self.pages) else self.next.disable()

    def go_to_page(self):
        value = self.page_entry.get_text()
        if value.isascii() and value.isdecimal() and len(value) <= 10:
            number = int(value)
            if 1 <= number <= len(self.pages):
                self.page = number - 1
                self.draw_page()

    def process_event(self, event):
        if event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED and event.ui_element is self.page_entry:
            self.go_to_page()
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return super().process_event(event)

        element = event.ui_element
        if element is self.back:
            self.kill()
        elif element is self.go:
            self.go_to_page()
        elif element is self.previous and self.page:
            self.page -= 1
            self.draw_page()
        elif element is self.next and self.page + 1 < len(self.pages):
            self.page += 1
            self.draw_page()
        else:
            return super().process_event(event)
        return True


class ChangeList(Panel):
    def __init__(self,owner,changes,heading='Proposed recovery changes',*,before_label='Current',after_label='Proposed',empty_text=None,format_title=None,format_value=None):
        self.start(owner,(80,65,640,560));self.changes=changes;self.title=heading
        self.before_label=before_label;self.after_label=after_label;self.empty_text=empty_text
        self.format_title=format_title or (lambda path:labels.title(path,name))
        self.format_value=format_value or described
        self.page=0;self.selected=0;self.draw()

    def draw(self):
        from scripts.events_module.text_adjust import shorten_text_to_fit
        self.clear();pages=max(1,(len(self.changes)+4)//5);self.page=min(self.page,pages-1)
        self.heading((20, 10, 590, 40), self.title)
        for index,change in enumerate(self.changes[self.page*5:self.page*5+5]):
            caption=self.format_title(change['path'])
            widget=self.add_button((20,65+index*55,215,30),shorten_text_to_fit(caption,195,15),caption)
            self.links[widget]=self.page*5+index
            if self.links[widget]==self.selected:widget.disable()
        self.change=self.changes[self.selected] if self.changes else None
        body=self.empty_text or 'No gameplay fields need changing. Confirming records the reviewed operation.'
        if self.change is not None:
            c=self.change;body=self.format_title(c['path'])+'\n\n'+self.before_label+'\n'+self.format_value(c['before'],c['path'])+'\n\n'+self.after_label+'\n'+self.format_value(c['after'],c['path'])
        self.body = self.text((255,65,355,300),body,True)
        self.previous=self.add_button((80,390,100,30),'Previous');self.next=self.add_button((460,390,100,30),'Next')
        self.text((275,390,90,35),f'{self.page+1} / {pages}',True)
        if not self.page:self.previous.disable()
        if self.page+1==pages:self.next.disable()
        self.full=self.add_button((170,460,150,30),'Full values');self.back=self.add_button((350,460,120,30),'Back')
        if self.change is None:self.full.disable()

    def process_event(self,event):
        if self.child_event(event):return True
        if event.type!=pygame_gui.UI_BUTTON_START_PRESS:return super().process_event(event)
        element=event.ui_element
        if element is self.back:self.kill();return True
        if element in self.links:self.selected=self.links[element]
        elif element in (self.previous,self.next):self.page+=-1 if element is self.previous else 1;self.selected=self.page*5
        elif element is self.full and element.is_enabled:
            c=self.change;self._ww_review=FullRecord(self,self.format_title(c['path']),c['before'],c['after'],current_label=self.before_label,saved_label=self.after_label);return True
        else:return super().process_event(event)
        self.draw();return True

