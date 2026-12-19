
from scripts.ui.windows.window_base_class import GameWindow


def suspend_parents(owner):
    hidden = []
    while isinstance(owner, GameWindow):
        for element in (getattr(owner, 'fade', None), getattr(owner, 'box', None), owner):
            if element is not None and element.visible:
                hidden.append(element)
                element.hide()
        owner = getattr(owner, 'owner', None)
    return hidden


def resume_parents(elements):
    for element in reversed(elements):
        if element.alive():
            element.show()


def restore_focus(control):
    if control is not None and control.alive() and control.visible and control.is_enabled:
        from scripts.game_structure.screen_settings import MANAGER

        MANAGER.set_focus_set(control)


def install_frame_layers():

    if GameWindow.__dict__.get('_ww_frame_layers',False):return
    original=GameWindow.change_layer
    def change_layer(self,layer):
        result=original(self,layer)
        for element in (getattr(self,'fade',None),getattr(self,'box',None)):
            if element is not None and element.alive():element.change_layer(self.layer)
        return result
    GameWindow.change_layer=change_layer
    GameWindow._ww_frame_layers=True


install_frame_layers()
