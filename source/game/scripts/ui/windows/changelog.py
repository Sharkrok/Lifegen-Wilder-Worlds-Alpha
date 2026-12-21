from html import escape
from pathlib import Path

import pygame
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.scale import ui_scale


def update_text():
    try:
        notes = Path("changelog.txt").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return "Couldn't open the update notes. Check that you extracted the whole game."

    links = {
        "Download Buttergen (ZIP)": "https://github.com/Tropicaluwu/Buttergen/archive/refs/heads/stable.zip",
        "How to play": "https://github.com/Tropicaluwu/Buttergen",
        "Join Buttergen’s Discord": "https://discord.gg/Kxdvk5eXC9",
    }
    invite = "https://discord.gg/26ccZuJUK"
    lines = []
    for paragraph in notes.strip().split("\n\n"):
        if paragraph.startswith("Lifegen Wilder Worlds | "):
            continue
        text = escape(paragraph, quote=False).replace("\n- ", "<br><br>• ")
        if text.startswith("- "):
            text = "• " + text[2:]
        elif "<br><br>• " in text:
            heading, body = text.split("<br><br>• ", 1)
            text = f"<b>{heading}</b><br><br>• {body}"
        elif len(text) < 45:
            text = f"<b>{text}</b>"
        for label, url in links.items():
            text = text.replace(f"{label}  {url}", f'<a href="{url}">{label}</a>')
        text = text.replace(invite, f'<a href="{invite}">{invite}</a>')
        lines.append(text.replace("\n", "<br>"))
    return "<br><br>".join(lines)


class ChangelogWindow(GameWindow):
    def __init__(self):
        super().__init__(
            ui_scale(pygame.Rect((150, 150), (500, 400))),
        )

        self.changelog_popup_title = UITextBoxTweaked(
            '<b>Wilder Worlds</b>',
            ui_scale(pygame.Rect((0, 10), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_title",
            container=self,
            anchors={"centerx": "centerx"},
        )

        self.changelog_popup_subtitle = UITextBoxTweaked(
            'Alpha v0.1.09 Hotfix 1',
            ui_scale(pygame.Rect((0, 35), (500, -1))),
            line_spacing=1,
            object_id="#changelog_popup_subtitle",
            container=self,
            anchors={"centerx": "centerx"},
        )

        self.changelog_text = UITextBoxTweaked(
            update_text(),
            ui_scale(pygame.Rect((10, 65), (480, 325))),
            object_id="#text_box_30",
            line_spacing=0.95,
            starting_height=2,
            container=self,
            manager=MANAGER,
        )
