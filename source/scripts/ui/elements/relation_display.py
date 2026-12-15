from html import escape

import i18n
import pygame
import pygame_gui

from scripts.cat_relations.enums import RelType
from scripts.ui.elements.relation_status_fill_bar import UIRelationStatusFillBar
from scripts.ui.elements.relation_status_scale_bar import UIRelationStatusScaleBar
from scripts.ui.scale import ui_scale, ui_scale_value


class UIRelationDisplay(pygame_gui.elements.UIAutoResizingContainer):
    def __init__(
        self,
        position: tuple,
        relationship,
        romance: bool = False,
        container=None,
        manager=None,
        anchors=None,
        starting_height=1,
    ):
        dimensions = (0, 0)
        self.rel_elements = {}
        bar_size = (96, 10)

        super().__init__(
            relative_rect=ui_scale(pygame.Rect(position, dimensions)),
            container=container,
            manager=manager,
            anchors=anchors,
            starting_height=starting_height,
        )

        prev_element = None
        for rel_type in [*RelType]:
            if rel_type == RelType.ROMANCE:
                continue
            num, tier = relationship.get_rel_type_attributes(rel_type)
            label = self.stat_label(rel_type, tier, num, prev_element)
            self.rel_elements[f"{rel_type}_text"] = label
            self.rel_elements[f"{rel_type}_bar"] = UIRelationStatusScaleBar(
                ui_scale(pygame.Rect((0, 0), bar_size)),
                tier,
                anchors={"top_target": label},
                scale_position=num,
                container=self,
            )
            prev_element = self.rel_elements[f"{rel_type}_bar"]

            # ROMANCE
        if romance:
            label = self.stat_label(
                RelType.ROMANCE, relationship.romance_tier or "neutral",
                relationship.romance, prev_element,
            )
            self.rel_elements["romance_text"] = label
            self.rel_elements[f"romance_bar"] = UIRelationStatusFillBar(
                ui_scale(pygame.Rect((0, 0), bar_size)),
                relationship.romance,
                container=self,
                anchors={"top_target": label},
            )

        self.romance = romance

    def stat_label(self, rel_type, tier, value, previous):
        rect = ui_scale(pygame.Rect((-2, 0), (100, 20)))
        label = pygame_gui.elements.UILabel(
            rect, "", object_id="#text_box_26_horizcenter", container=self,
            anchors={"top_target": previous} if previous is not None else None,
        )
        text = i18n.t(f"relationships.{tier}")
        tooltip = escape(i18n.t(f"relationships.{rel_type}", count=value))
        shown = text
        wrap_width = None
        if label.font.get_rect(text).width > rect.width:
            while shown and label.font.get_rect(shown.rstrip() + "...").width > rect.width:
                shown = shown[:-1]
            shown = shown.rstrip() + "..."
            tooltip = f"{escape(text)}<br>{tooltip}"
            wrap_width = ui_scale_value(240)
        label.set_text(shown)
        label.set_tooltip(tooltip, wrap_width=wrap_width)
        label.tool_tip_delay = 0
        return label
