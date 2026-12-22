"""Native Core footer with one visible baseline and restored shared controls."""
from functools import wraps


def restore(owner):
    for widget,anchors,position in getattr(owner,'_ww_core_footer_saved',[]):
        if widget.alive():
            widget.set_anchors(anchors);widget.set_relative_position(position)
    owner._ww_core_footer_saved=[]


def position(widget,x,y):
    widget.set_anchors({'left':'left','right':'left','top':'top','bottom':'top'})
    widget.set_relative_position((x,y))


def layout(owner):
    import pygame,pygame_gui
    from pygame_gui.core import ObjectID
    from scripts.game_structure import screen_settings as ss
    from scripts.screens.screens_core import screens_core
    from scripts.ui.scale import ui_scale_value
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import get_button_dict,ButtonStyles
    offset_x, offset_y = ss.offset
    gap=ui_scale_value(8)
    version=screens_core.dev_watermark or screens_core.version_number
    audio=[screens_core.menu_buttons[key] for key in ('mute_button','unmute_button')]
    shared=[version,*audio]
    owner._ww_core_footer_saved=[(widget,dict(widget.anchors),widget.relative_rect.topleft) for widget in shared if widget is not None and widget.alive()]
    if version is None:raise ValueError('The native version label is unavailable.')
    # Retain the native version position, including its transparent text padding.
    baseline=version.get_abs_rect().top+version.image.get_bounding_rect().bottom-offset_y
    def align(widget,left):
        ink=widget.image.get_bounding_rect()
        position(widget,left,baseline-ink.bottom)
        return widget.get_abs_rect().move(ink.left,ink.top).left
    version_left=version.get_abs_rect().left-offset_x
    align(version,version_left)
    audio_left=version_left-gap-max(widget.rect.width for widget in audio)
    for widget in audio:align(widget,audio_left)
    left=ui_scale_value(12)
    for key in ('twitter_button','tumblr_button','discord_button'):
        widget = owner.social_buttons[key]
        position(widget, left, baseline - widget.rect.height)
        left += widget.rect.width + gap
    warning_left=left+gap
    warning_width=audio_left-gap-ui_scale_value(56)-gap-warning_left
    if warning_width<ui_scale_value(160):raise ValueError('The native footer needs more horizontal space.')
    text=owner.warning_label.html_text
    owner.warning_label.kill();owner.warning_label_background.kill()
    owner.warning_label=pygame_gui.elements.UITextBox(text,pygame.Rect(warning_left,0,warning_width,-1),
        wrap_to_height=True,object_id=ObjectID('#text_box_26_horizcenter','#dark'),manager=ss.MANAGER,starting_height=2)
    height=owner.warning_label.rect.height
    position(owner.warning_label,warning_left,baseline-height)
    scale=ss.screen_scale
    dimensions=(max(1,round(warning_width/scale)),max(1,round(height/scale)))
    owner.warning_label_background=UISurfaceImageButton(pygame.Rect(warning_left,baseline-height,warning_width,height),'',
        get_button_dict(ButtonStyles.ROUNDED_RECT,dimensions),object_id='@buttonstyles_rounded_rect',manager=ss.MANAGER)
    owner.warning_label_background.disable()
    owner._ww_footer_baseline=baseline


def install(cls):
    if cls.__dict__.get('_ww_core_menu_layout',False):return
    original_enter,original_exit=cls.screen_switches,cls.exit_screen
    @wraps(original_enter)
    def enter(owner,*args,**kwargs):
        restore(owner);result=original_enter(owner,*args,**kwargs);layout(owner);return result
    @wraps(original_exit)
    def leave(owner,*args,**kwargs):
        restore(owner);return original_exit(owner,*args,**kwargs)
    cls.screen_switches,cls.exit_screen=enter,leave
    cls._ww_core_menu_layout=True
