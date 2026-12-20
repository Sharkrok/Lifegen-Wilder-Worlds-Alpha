import pygame
from pygame_gui.core import IContainerLikeInterface

from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.scale import ui_scale


class UICheckbox(UIImageButton):


    def __init__(
        self,
        position: tuple,
        container: IContainerLikeInterface,
        manager,
        visible: bool = True,
        tool_tip_text: str = None,
        starting_height: int = 1,
        check: bool = False,
        anchors=None,
    ):
        self.checked = check

        relative_rect = ui_scale(pygame.Rect(position, (34, 34)))

        if check:
            object_id = "@checked_checkbox"
        else:
            object_id = "@unchecked_checkbox"

        super().__init__(
            relative_rect=relative_rect,
            text="",
            container=container,
            tool_tip_text=tool_tip_text,
            starting_height=starting_height,
            visible=visible,
            manager=manager,
            object_id=object_id,
            anchors=anchors,
        )

    def check(self):


        self.checked = True
        self.change_object_id("@checked_checkbox")

    def uncheck(self):


        self.checked = False
        self.change_object_id("@unchecked_checkbox")

    def hover_point(self, hover_x: float, hover_y: float) -> bool:


        container_clip_rect = self.ui_container.get_container().get_rect().copy()
        if self.ui_container.get_container().get_image_clipping_rect() is not None:
            container_clip_rect.size = (
                self.ui_container.get_container().get_image_clipping_rect().size
            )
            container_clip_rect.left += (
                self.ui_container.get_container().get_image_clipping_rect().left
            )
            container_clip_rect.top += (
                self.ui_container.get_container().get_image_clipping_rect().top
            )


        return bool(self.rect.collidepoint(hover_x, hover_y)) and bool(
            container_clip_rect.collidepoint(hover_x, hover_y)
        )
