"""Read-only profile details. Opening a profile never rolls the simulation's RNG."""
from hashlib import blake2b
from html import escape

from .talk_facts import visible

PREY = {
    "forest": ("shrew", "vole", "dormouse", "robin", "wood mouse", "blackbird", "mole"),
    "mountain": ("shrew", "woodpecker", "blackbird", "squirrel", "rabbit"),
    "plains": ("prairie dog", "packrat", "woodrat", "cottontail", "prairie shrew"),
    "desert": ("rock squirrel", "kangaroo rat", "lizard", "quail", "woodrat"),
    "beach": ("eel", "sea bass", "auklet", "gull", "woodrat", "squid"),
    "wetlands": ("crayfish", "eel", "bullfrog", "blackbird", "rice rat", "muskrat"),
}


def appearance(cat, clan):
    key = f"{clan.name}/{cat.ID}"
    a, b, c, d = blake2b(key.encode(), digest_size=4).digest()
    build = ("wiry", "stocky", "slender", "broad", "lanky", "compact")[a % 6]
    size = ("small", "average", "average", "large")[b % 4]
    lines = [("Build", build), ("Size", size)]
    if cat.moons >= 2:
        prey = PREY.get(str(clan.biome).lower(), PREY["forest"])
        first = c % len(prey)
        second = (first + 1 + d % (len(prey) - 1)) % len(prey)
        lines.extend((("Favorite prey", prey[first]), ("Dislikes", prey[second])))
    return lines


def standing(cat, cats):
    """Summarize how Clanmates feel about this cat, in the incoming direction."""
    opinions = []
    for other in cats:
        if (other is cat or other.dead or not other.status.alive_in_player_clan
                or other.status.group_ID != cat.status.group_ID):
            continue
        rel = other.relationships.get(cat.ID)
        if rel is not None:
            opinions.append(rel)
    if not opinions:
        return []
    respect = round(sum(r.respect for r in opinions) / len(opinions))
    trust = round(sum(r.trust for r in opinions) / len(opinions))
    reputation = "respected" if respect >= 10 else "in doubt" if respect <= -10 else "ordinary"
    confidence = "strong" if trust >= 10 else "shaky" if trust <= -10 else "steady"
    return [("Reputation", f"{reputation} ({respect:+})"), ("Clan trust", f"{confidence} ({trust:+})")]


def outlook(cat, clan):
    illnesses = visible(cat.illnesses)
    if "grief stricken" in illnesses:
        return "grieving", "familiar company"
    if cat.moons < 1:
        return "sleepy", "warmth"
    pile = getattr(clan, "freshkill_pile", None)
    nutrition = getattr(pile, "nutrition_info", {}).get(cat.ID)
    if nutrition and nutrition.percentage < 50:
        return "hungry", "fresh-kill"
    if (illnesses or set(visible(cat.injuries)) - {"pregnant", "recovering from birth"}):
        return "worn out", "some rest"
    if cat.status.is_shunned():
        return "lonely", "a friendly face"
    if cat.moons < 6:
        return ("curious", "to explore camp") if cat.moons >= 3 else ("playful", "a playmate")
    if cat.status.rank.is_any_apprentice_rank():
        return ("eager", "a lesson") if cat.mentor else ("uncertain", "a mentor")
    if cat.personality.sociability >= 11:
        return "chatty", "company"
    if cat.personality.sociability <= 4:
        return "quiet", "some peace"
    if cat.apprentice:
        return "focused", "to train a pupil"
    if str(cat.status.rank) == "elder":
        return "relaxed", "a sunny spot"
    return "content", "a little free time"


def health_summary(cat, details, translate, caption):
    """Use the same clock and disclosure rules as the original condition view."""
    if getattr(cat, "faded", False) or cat.moons < 0:
        return ""
    groups = (("injuries", cat.injuries), ("illnesses", cat.illnesses),
              ("permanent_conditions", cat.permanent_condition))
    rows = []
    for kind, entries in groups:
        for key, data in entries.items():
            if data.get("revealed") is False:
                continue
            if kind == "permanent_conditions" and data.get("born_with") and data.get("moons_until") != -2:
                continue
            if key in ("an infected wound", "a festering wound") and any(
                    row.get("complication") and row.get("revealed", True)
                    for row in (*cat.injuries.values(), *cat.permanent_condition.values())):
                continue
            token = f"conditions.{kind}.{key}"
            label = translate(token)
            label = caption(key, label if label != token else key)
            parts = details(key).split("<br><br>")
            if parts[0].startswith("has been ") and " for " in parts[0]:
                parts[0] = parts[0].split(" for ", 1)[1]
            short = {"0 weeks": "This week", "0 moons": "This moon", "infectious!": "Contagious",
                     "Can't work with this condition": "Can't work", "born with this condition": "Since birth"}
            info = " · ".join(short.get(part, part) for part in parts)
            rows.append(f"<b>{label[:1].upper() + label[1:]}</b>  {info}")
    if rows:
        return "<br>".join(rows)
    return "" if cat.dead else "No known conditions"


def label_line(line):
    label, sep, value = line.partition(": ")
    if not sep or "<" in label:
        return line
    label = {"Background": "Origin", "fur length": "Fur"}.get(label, label)
    return f"<b>{label[:1].upper() + label[1:]}</b>  {value}"


def groups(screen, game, owner):
    cat = screen.the_cat
    about = screen.generate_column1(cat).strip().splitlines()
    clan = screen.generate_column2(cat).strip().splitlines()
    extra = []
    health = screen.health_summary()
    if not cat.faded and cat.moons >= 0:
        traits = appearance(cat, game.clan)
        extra.append(("Build", f"{traits[1][1]}, {traits[0][1]}"))
        if not cat.dead and cat.status.alive_in_player_clan:
            mood, wish = outlook(cat, game.clan)
            extra.extend((("Mood", mood), ("Wants", wish)))
            ceremony = cat.history.app_ceremony or {}
            if ceremony.get("honor"):
                clan.append("Honored for: " + escape(str(ceremony["honor"])))
            for label, value in standing(cat, owner.all_cats.values()):
                clan.append(f"{label}: {value}")
        extra.extend(traits[2:])
    nutrition = [line for line in clan if line.lower().startswith("nutrition: ")]
    if nutrition:
        clan.remove(nutrition[0])
    personal = [line for line in clan if line.startswith(("Trait: ", "Background: "))]
    clan = [line for line in clan if line not in personal]
    personal.extend(f"{key}: {escape(str(value))}" for key, value in extra)
    if len(about) >= 2:
        about[:2] = ["Gender: " + about[0], "Life stage: " + about[1]]
    for index, line in enumerate(about):
        if line.startswith("Age: "):
            age = about.pop(index)
            if cat.moons < 6 and len(about) >= 2 and about[1].startswith("Life stage: "):
                age += " (" + about.pop(1).partition(": ")[2] + ")"
            about.insert(0, age)
            break
    mates = [line for line in about if line.casefold().startswith(("mate: ", "mates: "))]
    about = [line for line in about if line not in mates]
    clan.extend(mates)
    columns = [("About", about), ("Clan life", clan), ("Personal", personal)]
    return [(title, "<br>".join(label_line(line) for line in lines if line))
            for title, lines in columns if lines], health, nutrition


def faith_score(cat):
    if cat.dead or cat.faded or cat.status.is_outsider or cat.moons < 6:
        return None
    return round(cat.get_effective_faith())


def faith_row(screen, score, top):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.game_structure import image_cache
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui

    panel = ui.inset(None, (253, top, 522, 36))
    screen.profile_elements["faith_panel"] = panel
    ui.text(panel, (8, 5, 78, 27), "<b>Faith</b>", centered=True)
    image = image_cache.load_image(f"resources/images/faith{score}.png").convert_alpha()
    rect = ui_scale(pygame.Rect(112, 7, 374, 22))
    bar = UIImage(rect, pygame.transform.scale(image, rect.size), manager=MANAGER, container=panel)
    bar.set_tooltip(screen.get_faith_text(score))
    screen.profile_elements["faith_bar"] = bar


def build(screen, game, owner, theme):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui

    columns, health, nutrition = groups(screen, game, owner)
    faith = faith_score(screen.the_cat)
    width = 528 // len(columns)
    height = 166
    parents = ""
    if faith is None and 0 <= screen.the_cat.moons < 6:
        heading, about = columns[0]
        lines = about.split("<br>")
        if heading == "About" and lines[-1].startswith("<b>Parents</b>  "):
            parents = lines.pop().partition("</b>  ")[2]
            columns[0] = (heading, "<br>".join(lines))
    total = height + (60 if health else 0) + (40 if faith is not None or parents else 0)
    top = 146 + (266 - total) // 2
    for index, (heading, body) in enumerate(columns):
        panel = ui.inset(None, (253 + index * width, top, width - 6, height))
        screen.profile_elements[f"info_frame{index}"] = panel
        ui.text(panel, (6, 4, width - 18, 26), f"<b>{heading}</b>", centered=True)
        screen.profile_elements[f"cat_info_column{index + 1}"] = UITextBoxTweaked(
            body, ui_scale(pygame.Rect(6, 27, width - 18, height - 31)),
            object_id=theme("#text_box_22_horizleft"), line_spacing=1,
            container=panel, manager=MANAGER, pre_parsing_enabled=index < 2,
        )
    top += height + 4
    if health:
        panel = ui.inset(None, (253, top, 522, 56))
        screen.profile_elements["health_panel"] = panel
        ui.text(panel, (8, 12, 78, 28), "<b>Health</b>", centered=True)
        if nutrition:
            value = nutrition[0].partition(": ")[2]
            ui.text(panel, (396, 7, 114, 43), "<b>Nutrition</b><br>" + value, small=True, centered=True)
        single = "<br>" not in health and len(health) <= (55 if nutrition else 75)
        y = 15 if single else 6
        screen.profile_elements["health_summary"] = UITextBoxTweaked(
            health, ui_scale(pygame.Rect(88, y, 304 if nutrition else 420, 50 - y)),
            object_id=theme("#text_box_22_horizleft"), line_spacing=1,
            container=panel, manager=MANAGER, pre_parsing_enabled=False,
        )
        top += 60
    if faith is not None:
        faith_row(screen, faith, top)
    elif parents:
        panel = ui.inset(None, (253, top, 522, 36))
        screen.profile_elements["parents_panel"] = panel
        ui.text(panel, (8, 5, 78, 27), "<b>Parents</b>", centered=True)
        screen.profile_elements["parent_names"] = UITextBoxTweaked(
            parents, ui_scale(pygame.Rect(88, 3, 426, 30)),
            object_id=theme("#text_box_22_horizleft"), line_spacing=1,
            container=panel, manager=MANAGER, pre_parsing_enabled=True,
        )


def bottom_tabs(screen, actions):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale

    if not actions and screen.open_tab == "your tab":
        screen.close_current_tab()
    if (not screen.backstory_tab_button or not screen.backstory_tab_button.alive()
            or actions != bool(screen.your_tab)):
        for control in (screen.backstory_tab_button, screen.your_tab, screen.accessories_tab_button):
            if control:
                control.kill()
        width = 234 if actions else 351

        def tab(x, text, style):
            return UISurfaceImageButton(
                ui_scale(pygame.Rect(x, 622, width, 30)), text,
                get_button_dict(style, (width, 30)),
                object_id="@buttonstyles_" + style.value, manager=MANAGER,
            )

        screen.backstory_tab_button = tab(48, "History", ButtonStyles.PROFILE_LEFT)
        screen.your_tab = tab(282, "My actions", ButtonStyles.PROFILE_MIDDLE) if actions else None
        screen.accessories_tab_button = tab(750 - width, "Accessories", ButtonStyles.PROFILE_RIGHT)
    if screen.the_cat.moons == 0:
        screen.accessories_tab_button.disable()
    else:
        screen.accessories_tab_button.enable()


SETTING_GROUPS = (
    ("Identity", (("change_name_button", "Change name"), ("cis_trans_button", "Gender"),
                  ("specify_gender_button", "Specify gender"))),
    ("Family", (("choose_mate_button", "Choose mate"), ("change_adoptive_parent_button", "Adoptive parents"))),
    ("Training & rank", (("manage_roles", "Manage roles"), ("change_mentor_button", "Change mentor"))),
    ("Options", (("cat_toggles_button", "Cat toggles"),)),
)


def settings(screen):
    from . import feature_ui as ui

    screen._ww_settings_cat = screen.the_cat
    screen._ww_settings_labels = []
    for index, (heading, actions) in enumerate(SETTING_GROUPS):
        x = 50 + 176 * index
        screen._ww_settings_labels.append(
            ui.text(None, (x, 452, 172, 27), f"<b>{heading}</b>", centered=True))
        for offset, (field, label) in enumerate(actions):
            setattr(screen, field, ui.button(None, (x, 482 + offset * 38, 172, 34), label))


def refresh_settings(screen):
    from scripts.ui.scale import ui_scale_offset

    for index, (_, actions) in enumerate(SETTING_GROUPS):
        buttons = [getattr(screen, field) for field, _ in actions]
        if index == 2 and getattr(screen, "_ww_embers_button", None):
            buttons.append(screen._ww_embers_button)
        shown = 0
        for button in buttons:
            if not button.is_enabled:
                button.hide()
                continue
            button.set_relative_position(ui_scale_offset((50 + index * 176, 482 + shown * 38)))
            button.show()
            shown += 1
        label = screen._ww_settings_labels[index]
        label.show() if shown else label.hide()


def close_settings(screen):
    for label in screen._ww_settings_labels:
        label.kill()
    screen._ww_settings_labels = []
    screen._ww_settings_cat = None
    for _, actions in SETTING_GROUPS:
        for field, _ in actions:
            getattr(screen, field).kill()
