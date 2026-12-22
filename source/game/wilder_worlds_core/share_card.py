from html import unescape
from pathlib import Path
import os
import re

from . import clan_colors


def identity(cat, game):
    from integration.quarter_moon.display import age_suffix

    group = clan_colors.groups(game.clan).get(clan_colors.affiliation(cat, game.clan))
    home = clan_colors.title(group)
    rank = str(cat.status.rank).capitalize()
    gender = cat.genderalign_string if cat.genderalign and cat.genderalign != cat.gender else cat.gender_string
    age = "Unborn" if cat.moons < 0 else f"{cat.moons} moon" + ("" if cat.moons == 1 else "s")
    return home, rank, str(gender), age + age_suffix(cat)


def filename(name):
    clean = re.sub(r'[\x00-\x1f\\/:*?"<>|]', "", str(name)).strip(" .")[:90]
    return (clean or "Cat") + " - Wilder Worlds.png"


def choose_path(name):
    import ctypes as c
    from ctypes.wintypes import DWORD, HWND, WORD, LPCWSTR, LPWSTR
    import pygame

    class FileDialog(c.Structure):
        _fields_ = [
            ("size", DWORD), ("owner", HWND), ("instance", HWND),
            ("filters", LPCWSTR), ("custom", LPWSTR), ("custom_size", DWORD),
            ("index", DWORD), ("file", LPWSTR), ("capacity", DWORD),
            ("file_title", LPWSTR), ("title_size", DWORD), ("directory", LPCWSTR),
            ("title", LPCWSTR), ("flags", DWORD), ("offset", WORD), ("extension", WORD),
            ("default", LPCWSTR), ("data", c.c_void_p), ("hook", c.c_void_p),
            ("template", LPCWSTR), ("reserved", c.c_void_p), ("unused", DWORD),
            ("flags_ex", DWORD),
        ]

    buf = c.create_unicode_buffer(name, 32768)
    dialog = FileDialog(
        size=c.sizeof(FileDialog), owner=pygame.display.get_wm_info().get("window"),
        filters="PNG image\0*.png\0\0", index=1, file=c.cast(buf, LPWSTR),
        capacity=len(buf), title="Save cat card", default="png",
        # Ask before replacing a file and leave the game's resource directory alone.
        flags=0x00000002 | 0x00000008 | 0x00000800 | 0x00080000,
    )
    api = c.windll.comdlg32
    if api.GetSaveFileNameW(c.byref(dialog)):
        return buf.value
    if api.CommDlgExtendedError():
        raise OSError("Could not open Save As")
    return ""


def lines(text):
    value = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    value = re.sub(r"^<b>([^<]+)</b>\s+", r"\1: ", value, flags=re.M | re.I)
    value = unescape(re.sub(r"<[^>]*>", "", value))
    return [line.strip() for line in value.splitlines() if line.strip()]


def wrap(text, font, limit):
    while text:
        end = len(text)
        while end > 1 and font.size(text[:end])[0] > limit:
            end -= 1
        if end < len(text):
            space = text.rfind(" ", 0, end + 1)
            if space > 0:
                end = space
        yield text[:end]
        text = text[end:].lstrip()


def render(screen, game):
    import pygame

    cat = screen.the_cat
    home, rank, gender, age = identity(cat, game)
    forest, pine, gold, paper = "#183936", "#29544b", "#e0b573", "#fff1d1"
    ink, moss = "#243938", "#386454"

    def font(size, weight="Medium"):
        return pygame.font.Font(f"resources/fonts/NotoSans-{weight}.ttf", size)

    regular, bold = font(23), font(23, "Bold")
    # Read only the visible profile fields. This keeps private history and hidden relatives
    # out of the exported card, even if another expansion changes the profile.
    columns = []
    personal = screen.profile_elements.get("cat_info_column3")
    extra = lines(personal.html_text) if personal is not None else []
    repeated = {gender.casefold(), age.casefold(), f"{home} {rank}".casefold()}
    for index, key in enumerate(("cat_info_column1", "cat_info_column2")):
        rows = []
        panel = screen.profile_elements.get(key)
        for text in lines(getattr(panel, "html_text", "")) + (extra[4:] if index else extra[:4]):
            if text.casefold() in repeated or text == "???":
                continue
            field, _, value = text.partition(": ")
            if field in ("Age", "Gender", "Role") and value.casefold() in repeated:
                continue
            if field == "Age" and value.startswith(age + " (") and value.endswith(")"):
                text = "Life stage: " + value[len(age) + 2:-1]
            if text.lower() == "parents: unknown parent and unknown parent":
                text = "Parents: Unknown"
            if key == "cat_info_column1" and not rows and ":" not in text:
                text = "Life stage: " + text
            elif text == str(cat.personality.trait):
                text = "Personality: " + text
            elif cat.moons >= 1 and text == cat.skills.skill_string():
                text = "Skills: " + text
            field, _, value = text.partition(": ")
            if value and len(field) <= 24:
                rows.append((field[:1].upper() + field[1:], True))
                text = value
            rows.extend((s, False) for s in wrap(text[:1].upper() + text[1:], regular, 442))
        columns.append(rows)

    height = 496 + 36 * max(map(len, columns))
    card = pygame.Surface((1080, height), pygame.SRCALPHA, 32)
    card.fill(forest)
    draw = pygame.draw

    def rgba(surface):
        return pygame.image.frombytes(
            pygame.image.tobytes(surface, "RGBA"), surface.get_size(), "RGBA"
        )

    def label(value, face, color, x, y, width, center=False):
        if not value:
            return
        surface = rgba(face.render(value, True, pygame.Color(color)))
        if surface.get_width() > width:
            surface = pygame.transform.smoothscale(surface, (width, surface.get_height()))
        card.blit(surface, surface.get_rect(**{"center" if center else "midleft": (x, y)}))

    def star(x, y, size):
        for a, b in ((1, 5), (3, 3), (5, 1)):
            draw.rect(card, gold, (x - a * size, y - b * size, a * size * 2, b * size * 2))

    draw.rect(card, pine, (27, 27, 1026, 319), border_radius=28)
    draw.rect(card, gold, (15, 15, 1050, height - 30), 3, border_radius=34)
    draw.circle(card, gold, (204, 186), 141)
    draw.circle(card, paper, (204, 186), 136)
    draw.ellipse(card, "#ddd3ac", (110, 263, 188, 23))
    sprite = rgba(cat.sprite)
    crop = sprite.get_bounding_rect()
    if crop.width and crop.height:
        scale = min(224 / crop.width, 216 / crop.height)
        image = pygame.transform.scale(sprite.subsurface(crop), (round(crop.width * scale), round(crop.height * scale)))
        card.blit(image, image.get_rect(midbottom=(204, 276)))
    for x, y, size in ((74, 78, 3), (325, 291, 2), (976, 76, 3), (1002, 106, 1)):
        star(x, y, size)
    label(home, font(31, "Bold"), gold, 382, 86, 550)
    label(str(cat.name), font(68, "ExtraBold"), paper, 378, 154, 630)
    label(rank + ("  ·  Deceased" if cat.dead else ""), font(32), paper, 383, 222, 622)
    label(gender.capitalize() + "  ·  " + age, font(27), "#bde0ce", 383, 282, 622)
    draw.rect(card, paper, (27, 357, 1026, height - 444), border_radius=24)
    draw.line(card, "#d4bd94", (540, 390), (540, height - 119), 2)
    for x, rows in zip((65, 579), columns):
        for n, (text, heading) in enumerate(rows):
            label(text, bold if heading else regular, moss if heading else ink, x, 400 + n * 36, 442)
    for x in (386, 694):
        star(x, height - 53, 2)
    label("Wilder Worlds", font(32, "ExtraBold"), gold, 540, height - 53, 268, True)
    return card


def png_data(screen, game):
    import io
    import pygame

    card = render(screen, game)
    # Export a canonical 24-bit RGB surface rather than the window pixel format.
    rgb = pygame.image.frombytes(
        pygame.image.tobytes(card, "RGB"), card.get_size(), "RGB"
    )
    data = io.BytesIO()
    pygame.image.save(rgb, data, "card.png")
    return data.getvalue()


def save_copy(directory, name, data):
    from itertools import count

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = Path(filename(name)).stem
    for n in count():
        path = directory / (stem + (f"_{n}" if n else "") + ".png")
        try:
            stream = path.open("xb")
        except FileExistsError:
            continue
        try:
            with stream:
                stream.write(data)
        except OSError:
            path.unlink(missing_ok=True)
            raise
        return path


def card_prompt(screen, game):
    import pygame
    import pygame_gui
    import subprocess
    import sys
    from html import escape
    from scripts.housekeeping.datadir import get_saved_images_dir
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui
    from .name_cards import profile_known

    cat = screen.the_cat

    class CardWindow(GameWindow):
        def __init__(self):
            super().__init__(ui_scale(pygame.Rect(183, 251, 434, 198)))
            self.path = None
            ui.text(self, (16, 18, 398, 32), "<b>Save cat card</b>", centered=True)
            self.message = ui.text(
                self, (18, 56, 394, 77),
                f"Save a PNG of {escape(str(cat.name))} in your saved_images folder?",
                centered=True,
            )
            self.cancel = ui.button(self, (33, 142, 166, 32), "Cancel")
            self.action = ui.button(self, (231, 142, 166, 32), "Save PNG")

        def process_event(self, event):
            if event.type != pygame_gui.UI_BUTTON_START_PRESS:
                return super().process_event(event)
            if event.ui_element is self.cancel:
                self.kill()
                return True
            if event.ui_element is not self.action:
                return super().process_event(event)
            if self.path is not None:
                command = "open" if sys.platform == "darwin" else "xdg-open"
                try:
                    subprocess.Popen([command, str(self.path.parent)])
                except OSError:
                    self.message.set_text("Your card is in the saved_images folder inside the game’s data folder.")
                return True
            if screen.the_cat is not cat or not profile_known(cat, game):
                self.kill()
                return True
            try:
                self.path = save_copy(get_saved_images_dir(), cat.name, png_data(screen, game))
            except (OSError, ValueError, ImportError, pygame.error):
                self.message.set_text("Couldn’t save this card. Check that the game can write to saved_images and try again.")
            else:
                self.message.set_text(f"Saved in saved_images<br>{escape(self.path.name)}")
                self.action.set_text("Open folder")
                self.cancel.set_text("Close")
            return True

    return CardWindow()


def save(screen, game):
    from .name_cards import profile_known

    if not profile_known(screen.the_cat, game):
        return
    if os.name != "nt":
        return card_prompt(screen, game)

    import pygame
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui

    try:
        choice = choose_path(filename(screen.the_cat.name))
        if not choice:
            return
        path = Path(choice)
        if path.suffix.lower() != ".png":
            raise ValueError("Choose a PNG filename")
        data = png_data(screen, game)
        import tempfile

        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(data)
            os.replace(temporary, path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        message = "Cat card saved."
    except (OSError, ValueError, ImportError, pygame.error):
        message = "Couldn't save the card. Try a different folder and a name ending in .png."
    window = GameWindow(ui_scale(pygame.Rect(206, 284, 388, 132)))
    ui.text(window, (16, 34, 350, 84), message, centered=True)
