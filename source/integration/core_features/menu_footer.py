"""Space menu socials while retaining native version and audio placement."""
from functools import wraps


def restore(screen):
    for element,anchors,position in getattr(screen,'_ww_menu_footer_positions',[]):
        if element.alive():
            element.set_anchors(anchors)
            element.set_relative_position(position)
    screen._ww_menu_footer_positions=[]


def layout(screen):
    from scripts.screens.screens_core import screens_core
    from scripts.ui.scale import ui_scale_value
    socials=[screen.social_buttons.get(name) for name in ('twitter_button','tumblr_button','discord_button')]
    # Version and audio keep the native bottom-right anchors and positions.
    # Match the visible artwork baseline, accounting for icon transparency.
    elements=[element for element in socials if element is not None and element.alive()]
    if [id(row[0]) for row in getattr(screen,'_ww_menu_footer_positions',[])]==[id(element) for element in elements]:return
    restore(screen)
    screen._ww_menu_footer_positions=[(element,dict(element.anchors),element.relative_rect.topleft) for element in elements]
    left=ui_scale_value(12)
    gap=ui_scale_value(8)
    for element,_,_ in screen._ww_menu_footer_positions:
        anchors={'left':'left','right':'left','top':'bottom','bottom':'bottom'}
        element.set_anchors(anchors)
        # Native 20px icons have different transparent bottom padding.
        inset=4 if element is socials[0] else 3
        element.set_relative_position((left,-element.rect.height-ui_scale_value(inset)))
        left+=element.rect.width+gap



def install_core(owner):
    if getattr(owner,'_ww_version_rebuild_installed',False):return
    original=owner.rebuild_core
    @wraps(original)
    def rebuild(*args,**kwargs):
        previous=[owner.version_number,owner.dev_watermark,*owner.menu_buttons.values(),*owner.moon_phases]
        result=original(*args,**kwargs)
        current=[owner.version_number,owner.dev_watermark,*owner.menu_buttons.values(),*owner.moon_phases]
        current_ids={id(element) for element in current}
        for element in previous:
            if element is not None and id(element) not in current_ids and callable(getattr(element,'alive',None)) and element.alive():element.kill()
        import sys
        module=sys.modules.get('scripts.screens.Screens')
        screens=getattr(module,'Screens',None) if module is not None else None
        if screens is not None:screens.menu_buttons=owner.menu_buttons
        return result
    owner.rebuild_core=rebuild;owner._ww_version_rebuild_installed=True


def install(owner):
    if getattr(owner,'_ww_menu_footer_installed',False):return
    original=owner.screen_switches
    @wraps(original)
    def enter(screen,*args,**kwargs):
        restore(screen)
        result=original(screen,*args,**kwargs)
        layout(screen)
        return result
    original_exit=owner.exit_screen
    @wraps(original_exit)
    def leave(screen,*args,**kwargs):
        restore(screen)
        return original_exit(screen,*args,**kwargs)
    original_use=owner.on_use
    @wraps(original_use)
    def use(screen,*args,**kwargs):
        layout(screen)
        return original_use(screen,*args,**kwargs)
    owner.screen_switches=enter;owner.exit_screen=leave;owner.on_use=use
    owner._ww_menu_footer_installed=True
