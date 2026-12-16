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
    if os.name != "nt":
        from tkinter.filedialog import asksaveasfilename

        return asksaveasfilename(title="Save cat card", initialfile=name,
                                 defaultextension=".png", filetypes=[("PNG", "*.png")])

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
    # Read the two visible columns. This keeps private history and hidden relatives
    # out of the exported card, even if another expansion changes the profile.
    columns = []
    for key in ("cat_info_column1", "cat_info_column2"):
        rows = []
        for text in lines(screen.profile_elements[key].html_text):
            if text.lower() in (gender.lower(), age.lower(), f"{home} {rank}".lower(), "???"):
                continue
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
    card = pygame.Surface((1080, height))
    card.fill(forest)
    draw = pygame.draw

    def label(value, face, color, x, y, width, center=False):
        surface = face.render(value, True, color)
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
    sprite = cat.sprite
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


def save(screen, game):
    import pygame
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui
    from .name_cards import profile_known

    if not profile_known(screen.the_cat, game):
        return
    try:
        choice = choose_path(filename(screen.the_cat.name))
        if not choice:
            return
        path = Path(choice)
        if path.suffix.lower() != ".png":
            raise ValueError("Choose a PNG filename")
        import io
        data = io.BytesIO()
        pygame.image.save(render(screen, game), data, "card.png")
        import tempfile

        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(data.getvalue())
            os.replace(temporary, path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        message = "Cat card saved."
    except (OSError, ValueError, ImportError, pygame.error):
        message = "Couldn't save the card. Try a different folder and a name ending in .png."
    window = GameWindow(ui_scale(pygame.Rect(206, 284, 388, 132)))
    ui.text(window, (16, 34, 350, 84), message, centered=True)
