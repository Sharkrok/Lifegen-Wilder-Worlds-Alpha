import pygame
from pygame_gui.core import UIContainer
from pygame_gui.core.gui_type_hints import RectLike
from pygame_gui.core.interfaces import IUIManagerInterface

from scripts.ui.elements.dropdown_container import UIDropDownContainer
from scripts.ui.elements.scrolling_button_list import UIScrollingButtonList
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.scale import ui_scale


class UIScrollingDropDown(UIDropDownContainer):
    def __init__(
        self,
        relative_rect: RectLike,
        manager: IUIManagerInterface,
        parent_text: str,
        item_list: list,
        dropdown_dimensions: tuple,
        container: UIContainer = None,
        child_dimensions: tuple = None,
        parent_style: ButtonStyles = ButtonStyles.DROPDOWN,
        child_style: ButtonStyles = ButtonStyles.DROPDOWN,
        offset_scroll: bool = True,
        multiple_choice: bool = True,
        disable_selection: bool = False,
        starting_height: int = 1,
        object_id: str = None,
        visible: bool = True,
        anchors: dict = None,
        child_trigger_close=False,
        starting_selection: list = None,
    ):


        super().__init__(
            relative_rect=ui_scale(relative_rect.copy()),
            container=container,
            manager=manager,
            starting_height=starting_height,
            object_id=object_id,
            visible=visible,
            anchors=anchors,
            child_trigger_close=child_trigger_close,
            starting_selection=starting_selection,
        )


        self.parent_button = UISurfaceImageButton(
            ui_scale(relative_rect.copy()),
            parent_text,
            get_button_dict(parent_style, relative_rect.size),
            manager=manager,
            object_id=f"@buttonstyles_{parent_style.value}",
            container=self,
            anchors=anchors,
        )


        if child_dimensions:
            dimensions = child_dimensions
        else:
            dimensions = relative_rect.size

        dropdown_rect = ((relative_rect.x, 0), dropdown_dimensions)
        self.child_button_container = UIScrollingButtonList(
            pygame.Rect(dropdown_rect),
            button_dimensions=dimensions,
            item_list=item_list,
            manager=manager,
            container=self,
            anchors=(
                {
                    "top_target": self.parent_button,
                    "left_target": self.parent_button.anchors.get("left_target"),
                }
                if self.parent_button.anchors.get("left_target")
                else {"top_target": self.parent_button}
            ),
            offset_scroll=offset_scroll,
            button_style=child_style,
            multiple_choice=multiple_choice,
            disable_selection=disable_selection,
            starting_selection=starting_selection,
        )
        self.child_buttons = self.child_button_container.buttons.values()
        self.child_button_dicts = self.child_button_container.buttons

        self.close()

    def update(self, time_delta: float):
        if self.is_open and self.child_trigger_close:
            for button in self.child_buttons:
                if button.pressed:
                    self.close()

        super().update(time_delta)

        self.selected_list = self.child_button_container.selected_list

    def set_selected_list(self, new_list):
        self.child_button_container.set_selected_list(new_list)

    def new_item_list(self, item_list):


        self.child_button_container.new_item_list(item_list)

        self.child_buttons = self.child_button_container.buttons.values()
        self.child_button_dicts = self.child_button_container.buttons
