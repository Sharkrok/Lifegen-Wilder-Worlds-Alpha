"""Core-only native interaction information at actual profile/scene boundaries."""
from functools import wraps
from . import feelings_ui,interaction_results


def install_profile(cls):
    if getattr(cls,'_ww_context_installed',False):return
    original_build,original_event,original_exit=cls.build_profile,cls.handle_event,cls.exit_screen
    @wraps(original_build)
    def build(self,*args,**kwargs):
        feelings_ui.close_window(self)
        result=original_build(self,*args,**kwargs)
        feelings_ui.attach(self,self.the_cat)
        return result
    @wraps(original_event)
    def handle(self,event):
        if feelings_ui.handle(self,event):return
        return original_event(self,event)
    @wraps(original_exit)
    def leave(self,*args,**kwargs):
        feelings_ui.close(self)
        return original_exit(self,*args,**kwargs)
    cls.build_profile,cls.handle_event,cls.exit_screen=build,handle,leave
    cls.affect_relationship=interaction_results.record_action(cls.affect_relationship)
    cls._ww_context_installed=True


def install_talk(cls):
    if getattr(cls,'_ww_context_installed',False):return
    original_enter,original_event,original_exit=cls.screen_switches,cls.handle_event,cls.exit_screen
    @wraps(original_enter)
    def enter(self,*args,**kwargs):
        result=original_enter(self,*args,**kwargs)
        feelings_ui.attach(self,self.the_cat)
        return result
    @wraps(original_event)
    def handle(self,event):
        if feelings_ui.handle(self,event):return
        return original_event(self,event)
    @wraps(original_exit)
    def leave(self,*args,**kwargs):
        feelings_ui.close(self)
        return original_exit(self,*args,**kwargs)
    cls.screen_switches,cls.handle_event,cls.exit_screen=enter,handle,leave
    cls._ww_context_installed=True


def install_dialogue(cls):
    if getattr(cls,'_ww_context_installed',False):return
    cls.handle_scene_effects=interaction_results.record_scene(cls.handle_scene_effects)
    cls._ww_context_installed=True
