from html import escape


def health_summary(cat, details, translate, caption):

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
    health = screen.health_summary()
    nutrition = [line for line in clan if line.lower().startswith("nutrition: ")]
    if nutrition:
        clan.remove(nutrition[0])
    if len(about) >= 2:
        about[:2] = ["Gender: " + about[0], "Life stage: " + about[1]]
    for index, line in enumerate(about):
        if line.startswith("Age: "):
            age = about.pop(index)
            if cat.moons < 6 and len(about) >= 2 and about[1].startswith("Life stage: "):
                age += " (" + about.pop(1).partition(": ")[2] + ")"
            about.insert(0, age)
            break

    # Keep the filtered family links and training information together.
    family = [line for line in about if line.casefold().startswith(
        ("parent: ", "parents: ", "mate: ", "mates: "))]
    about = [line for line in about if line not in family]
    traits = [line for line in clan if line.casefold().startswith(("trait: ", "skill: ", "skills: "))]
    clan = [line for line in clan if line not in traits]
    about.extend(traits)
    clan.extend(family)
    from .outsider_regions import location, same_region

    place = location(cat)
    if place and (cat is game.clan.your_cat or same_region(cat, game.clan.your_cat)):
        clan.insert(1, "Residence: " + escape(place[0]))
        from .outsider_reputation import label

        clan.insert(2, "Reputation: " + label(cat))
    elif place:
        from .hearing_jurisdiction import current_group
        from .outsider_reputation import records, trust_label

        group = current_group(game.clan.your_cat, game.clan)
        if group and records(cat, group):
            clan.insert(1, "Clan's view: " + trust_label(cat, group))
    elif not cat.dead and not getattr(cat, "faded", False):
        from .outsider_reputation import observation

        until = observation(cat, game.clan.age)
        if until:
            clan.insert(1, f"Status: Under observation ({until} moons)")
    def clan_order(line):
        label = line.partition(": ")[0].casefold()
        if label == "role":
            return 0
        if label == "experience":
            return 1
        if label.startswith(("mentor", "apprentice", "former apprentice")):
            return 2
        if label in ("background", "origin"):
            return 3
        if label in ("parent", "parents"):
            return 4
        return 5

    clan.sort(key=clan_order)
    columns = [("About", about), ("Outsider life" if place else "Clan life", clan)]
    return [(title, "<br>".join(label_line(line) for line in lines if line))
            for title, lines in columns if lines], health, nutrition


def faith_score(cat):
    if cat.dead or cat.faded or cat.moons < 6:
        return None
    return max(-9, min(9, round(cat.get_effective_faith())))


def close_health_tab(screen):
    panel = getattr(screen, "_ww_health_tab_panel", None)
    if panel is not None:
        panel.kill()
        screen._ww_health_tab_panel = None


def health_tab(screen, game, owner):
    import pygame
    import i18n
    from pygame_gui.elements import UIImage
    from scripts.game_structure import image_cache
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui

    close_health_tab(screen)
    _, health, nutrition = groups(screen, game, owner)
    score = faith_score(screen.the_cat)
    panel = ui.inset(None, (48, 456, 702, 160))
    screen._ww_health_tab_panel = panel
    ui.text(panel, (9, 5, 164, 27), "<b>Health</b>", centered=True)
    details = health or "No health record available"
    width = 522 if nutrition else 676
    UITextBoxTweaked(
        details, ui_scale(pygame.Rect(12, 32, width, 65)),
        object_id="#text_box_22_horizleft", line_spacing=1,
        container=panel, manager=MANAGER, pre_parsing_enabled=False,
    )
    if nutrition:
        value = nutrition[0].partition(": ")[2]
        ui.text(panel, (548, 21, 144, 71), "<b>Nutrition</b><br>" + value, small=True, centered=True)

    # Keep the full belief meter and spiritual skill together.
    faith = ui.inset(panel, (5, 101, 692, 54))
    ui.text(faith, (8, 10, 80, 30), "<b>Faith</b>", centered=True)
    if score is None:
        ui.text(faith, (94, 10, 560, 30), "Beliefs unavailable", small=True)
        return
    image = image_cache.load_image(f"resources/images/faith{score}.png").convert_alpha()
    rect = ui_scale(pygame.Rect(95, 7, 374, 22))
    bar = UIImage(rect, pygame.transform.scale(image, rect.size), manager=MANAGER, container=faith)
    description = screen.get_faith_text(score)
    bonus = getattr(getattr(screen.the_cat, "skills", None), "faith_skill", None)
    if bonus is not None:
        skill = escape(i18n.t(f"cat.skills.{bonus.skill}"))
        description += "<br>Faith skill: " + skill
        ui.text(faith, (95, 28, 580, 23), "<b>Faith skill</b>  " + skill, small=True)
    bar.set_tooltip(description)


def build(screen, game, owner, theme):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.scale import ui_scale
    from . import feature_ui as ui

    thought = screen.profile_elements.get("cat_thought")
    if getattr(thought, "scroll_bar", None) is not None:
        from .leader_memories import plain

        thought.set_tooltip(escape(plain(thought.html_text.replace("<br>", " "))))
    columns, _, _ = groups(screen, game, owner)
    width = 528 // len(columns)
    top, height = 194, 218
    for index, (heading, body) in enumerate(columns):
        panel = ui.inset(None, (253 + index * width, top, width - 6, height))
        screen.profile_elements[f"info_frame{index}"] = panel
        ui.text(panel, (6, 4, width - 18, 26), f"<b>{heading}</b>", centered=True)
        screen.profile_elements[f"cat_info_column{index + 1}"] = UITextBoxTweaked(
            body, ui_scale(pygame.Rect(6, 27, width - 18, height - 31)),
            object_id="#text_box_26_horizleft_verttop_pad_14_0_10", line_spacing=1,
            container=panel, manager=MANAGER, pre_parsing_enabled=True,
        )
    if screen.open_tab == "health":
        health_tab(screen, game, owner)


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
        screen.accessories_tab_button = tab(750 - width, "Wardrobe", ButtonStyles.PROFILE_RIGHT)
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
    from scripts.ui.generate_button import ButtonStyles
    from . import feature_ui as ui

    screen._ww_settings_cat = screen.the_cat
    screen._ww_settings_labels = []
    screen._ww_settings_scroll = ui.scroll(None, (224, 450, 176, 168), 306)
    for _, actions in SETTING_GROUPS:
        for field, label in actions:
            setattr(screen, field, ui.button(screen._ww_settings_scroll, (2, 0, 150, 34), label,
                                             style=ButtonStyles.LADDER_MIDDLE))


def refresh_settings(screen):
    from scripts.ui.scale import ui_scale_offset, ui_scale_dimensions

    buttons = [getattr(screen, field) for _, actions in SETTING_GROUPS for field, _ in actions]
    mentor = getattr(screen, "_ww_embers_button", None)
    if mentor is not None:
        buttons.append(mentor)
    shown = 0
    for button in buttons:
        if not button.is_enabled:
            button.hide()
            continue
        button.set_relative_position(ui_scale_offset((2, shown * 34)))
        button.show()
        shown += 1
    screen._ww_settings_scroll.set_scrollable_area_dimensions(ui_scale_dimensions((156, max(168, shown * 34))))


def close_settings(screen):
    screen._ww_settings_scroll.kill()
    screen._ww_settings_scroll = None
    screen._ww_settings_labels = []
    screen._ww_settings_cat = None
