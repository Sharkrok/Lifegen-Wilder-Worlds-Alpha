from wilder_worlds_core.clan_foundation import calendar_moon
from html import escape, unescape
from .selection import tick
from .state import current, news_summary, player_group, read


DELEGATE_BUTTON_WIDTH = 525
ACTIVE_CONTENT_X = 14
ACTIVE_CONTENT_WIDTH = 730
ACTIVE_TAB_WIDTHS = (243, 244, 243)
ACTIVE_NEWS_TOP = 118
ACTIVE_CONTENT_BOTTOM = 580
READING_PANES = ("body_text", "keyboard_detail")
ACTIVE_FOOTER_Y = 624
KEYBOARD_HINT = "Tab: move focus. Up/Down: highlight. Enter: select."
DELEGATION_NOTE = (
    "Warriors, apprentices and mediators can attend once every three moons."
)


def gv_ids(report):
    return {identifier for ids in report["delegations"].values() for identifier in ids}


def service(game, name, *args):
    result = game._wilder_worlds_runtime.get("echoes-of-the-clans." + name)(
        *args, expected_clan=game.clan, expected_tick=tick(game)
    )
    if name == "toggle-delegates" and result is False:
        return result
    host = getattr(game, "_gv_host", None)
    if host:
        host.save_button.reset_save()
    scene = getattr(game, "_gathering_island_scene", None)
    if scene and scene.get("save"):
        scene["save"].set_text("Save")
    return result


def save_control(scene):
    from scripts.game_structure.game.settings import game_setting_get

    if scene.get("save"):
        return
    phase = scene["phase"]
    rect = {
        "selection": (15, 480, 135, 32),
        "invitation": (15, 185, 75, 32),
        "farewell": (15, 185, 75, 32),
        "active": (20, ACTIVE_FOOTER_Y, 170, 32),
    }[phase]
    if scene.get("welcome"):
        rect = (22, 386, 152, 32)
    scene["save"] = gv_button(scene["window"], rect, "Save")
    primary = {
        "selection": "confirm",
        "invitation": "go",
        "farewell": "finish",
        "active": "end",
    }[phase]
    menu_rect = {
        "selection": (430, 480, 135, 32),
        "invitation": (320, 185, 95, 32),
        "farewell": (345, 185, 95, 32),
        "active": (578, ACTIVE_FOOTER_Y, 170, 32),
    }[phase]
    if scene.get("welcome"):
        menu_rect = (456, 386, 152, 32)
    scene["main_menu"] = gv_button(scene["window"], menu_rect, "Main menu")
    scene["footer_buttons"] = {
        "save": scene["save"],
        primary: scene[primary],
        "main_menu": scene["main_menu"],
    }
    if game_setting_get("keybinds"):
        hint_rect = {
            "selection": (10, 557, 560, 28),
            "invitation": (15, 219, 400, 28),
            "farewell": (15, 219, 430, 28),
            "active": (276, 592, 460, 28),
        }[phase]
        if scene.get("welcome"):
            hint_rect = (10, 421, 610, 27)
        hint = KEYBOARD_HINT
        if (
            phase in ("invitation", "farewell")
            and scene["body_text"].scroll_bar is not None
        ):
            hint = "Tab: focus. Enter: select. PgUp/PgDn: read."
        gv_text(scene["window"], hint_rect, hint, True)


def show(game, report, screen, *, active_view="island", view_states=None):
    game._gv_host = screen
    if report["phase"] == "selection":
        gv_select_view(game, report)
    elif report["phase"] == "invitation":
        gv_invitation(game, report)
    elif report["phase"] == "farewell":
        gv_farewell(game, report)
    elif report["phase"] == "active":
        _open_active_view(game, report, active_view, view_states)
    else:
        gs_close(game)
    scene = getattr(game, "_gathering_island_scene", None)
    if scene:
        scene.update(expected_clan=game.clan, expected_tick=tick(game))
        save_control(scene)


def refresh_hearing_notice(game, scene):
    if (
        getattr(game, "_gathering_island_scene", None) is not scene
        or scene["expected_clan"] is not game.clan
        or scene["expected_tick"] != tick(game)
    ):
        return
    from scripts.cat.cats import Cat
    from .leadership import urgent

    try:
        required = (
            urgent(game, owner=Cat, group=player_group(scene["report"])) is not None
        )
    except ValueError:
        return
    notice = scene.get("hearing_notice")
    if required and notice is None:
        scene["hearing_notice"] = gv_text(
            scene["window"], (515, 660, 229, 22), "Council hearing required."
        )
    elif not required and notice is not None:
        notice.kill()
        del scene["hearing_notice"]
    end = scene.get("end")
    if end is not None and not scene.get("floor_action"):
        automatic = (
            not required
            and not scene["report"].get("resolved")
            and bool((read(game) or {}).get("pending"))
        )
        end.set_text("Finish automatically" if automatic else "End Gathering")
        end.set_tooltip(
            "Your character will take part and decide which remaining announcements to share. Decisions you already made are kept."
            if automatic
            else "A council hearing is required before this Gathering can end."
            if required
            else None
        )


def gathering_floor(game, scene, row):
    from scripts.cat.cats import Cat
    from wilder_worlds_core import feature_ui as ui
    from . import gathering_evening as evening
    from .profile_ui import bind_attendees

    window, report = scene["window"], scene["report"]
    player = game.clan.your_cat
    if not row:
        scene["seat_choices"], scene["decline_choices"] = {}, {}
        positions = evening.places(report, player, {}, Cat)
        offers = evening.company(report, player, Cat, positions)
        requests = [(cat, group, note) for cat, group, note in offers if note]
        asking = scene.get("requests_open")
        label = "All open places" if asking else f"Requests ({len(requests)})"
        control = gv_button(window, (535, 87, 206, 32), label)
        scene["tabs"][id(control)] = "news" if asking else "seat_requests"
        scene["news_buttons"]["requests"] = control
        title = "Who’s saving you a place?" if asking else "Who will you sit with?"
        ui.text(window, (22, 85, 502, 42), "<b>" + title + "</b>")
        options = requests if asking else offers
        hint = ("Choose a place or turn down an invitation." if asking else
                "Left and right are as you see them at Fourtrees.")
        if not options:
            hint = ("No one’s beckoning you over right now." if asking else
                    "There’s no room beside a familiar face. You can still mingle or sit on your own.")
        top = ui.text(window, (22, 128, 716, 56), escape(scene.get("reaction") or hint))
        bind_attendees(top, report)
        height = 110 if asking else 52
        panel = scene["action_panel"] = ui.scroll(window, (22, 186, 718, 350), max(350, len(options)*height))
        for n, (cat, group, note) in enumerate(options):
            x, _ = evening.open_seat(positions, cat.ID)
            side = "Left" if x < positions[cat.ID]["x"] else "Right"
            y = n * height
            if asking:
                invite = ui.text(panel, (4, y, 678, 63), escape(f"{cat.name} {note}"))
                bind_attendees(invite, report)
                y += 65
                decline = ui.button(panel, (504, y, 174, 34), "Decline")
                scene["decline_choices"][id(decline)] = cat.ID
            elif note:
                ui.text(panel, (504, y, 174, 39), "Invited you", centered=True)
            label = f"{side} of {cat.name}  -  {report['labels'][group]}"
            btn = ui.button(panel, (3, y, 486, 35), ui.fitted(label, 456), tooltip=label)
            scene["seat_choices"][id(btn)] = cat.ID
            scene["action_buttons"]["seat", (cat.ID,)] = btn
        return
    lineup = evening.speakers(report, Cat)
    index = row["step"] - 1
    if index < 0:
        title = "A moment together" if row.get("touch") else "Where you’ve settled"
        text = escape(evening.beside(row, Cat))
        if row.get("touch") and row["step"] == 0:
            title = "Around you"
            text = "You turn your ears to the voices closest to you."
        if row["step"] == 0 and row.get("reactions"):
            text += "<br><br>" + "<br>".join(map(escape, row["reactions"]))
        if row["step"] == 0 and row["heard"]:
            text += "<br><br><b>Within earshot</b><br><br>" + "<br><br>".join(map(escape, row["heard"]))
        if row["step"] == 0:
            text += "<br><br>A call for silence rises above the chatter."
    else:
        group, speaker = lineup[index]
        title = f"{report['labels'][group]} - {speaker['name']} ({index+1}/{len(lineup)})"
        text = evening.speech(report, Cat, lineup, index, clan_announcements(report, Cat, group))
    if index < 0:
        faces = [player, Cat.all_cats.get(row["friend"])]
    else:
        faces = [Cat.all_cats.get(speaker["id"])]
    faces = [cat for cat in faces if cat is not None]
    for n, cat in enumerate(faces):
        from scripts.cat.sprites.display_sprites import generate_sprite
        portrait = ui.portrait(window, cat, 321 + (2*n - len(faces) + 1)*37, 75, 118)
        if cat.not_working():
            portrait.set_image(generate_sprite(cat, disable_sick_sprite=True))
    panel = ui.panel(window, (20, 200, 722, 368))
    body = scene["body_text"] = ui.text(panel, (16, 14, 688, 334), "<b>" + escape(title) + "</b><br><br>" + text)
    bind_attendees(body, report)


def active(
    game,
    report,
    view="island",
    *,
    roster_group="all",
    news_filter="all",
    plan_filter="open",
    reaction="",
):
    from scripts.ui.generate_button import ButtonStyles

    from . import gathering_evening as evening

    gs_close(game)
    player = game.clan.your_cat
    row = evening.evening(player, report)
    before = not row.get("finished") and not report.get("resolved") and report.get("attended", True)
    requests_open = view == "seat_requests"
    if requests_open:
        view = "news"
    if before and row:
        view = "island" if view == "seated" else "news"
    window = gv_window((6, 6, 788, 688), "Gathering")
    scene = dict(
        id=report["id"],
        phase="active",
        window=window,
        report=report,
        view=view,
        tabs={},
        actions={},
        requests_open=requests_open,
        reaction=reaction,
        tab_buttons={},
        news_buttons={},
        action_buttons={},
        cat_ids={},
        expected_clan=game.clan,
        expected_tick=tick(game),
        roster_group=roster_group,
        news_filter=news_filter,
        plan_filter=plan_filter,
    )
    game._gathering_island_scene = scene
    tabs = (
        ("island", "Fourtrees", ButtonStyles.MENU_LEFT),
        ("news", ("Speeches" if row else "Choose a seat") if before else "Clan news", ButtonStyles.MENU_MIDDLE),
        ("delegates", "Attending cats", ButtonStyles.MENU_RIGHT),
    )
    x = ACTIVE_CONTENT_X
    for (key, label, style), width in zip(tabs, ACTIVE_TAB_WIDTHS):
        button = gv_button(window, (x, 42, width, 30), label, style=style)
        scene["tabs"][id(button)] = "seated" if before and row and key == "island" else key
        scene["tab_buttons"][key] = button
        if key == view or (before and row and key == "delegates"):
            button.disable()
        x += width
    scene["end"] = gv_button(window, (300, ACTIVE_FOOTER_Y, 200, 32), "End Gathering")
    save_control(scene)
    if before:
        if row:
            from scripts.cat.cats import Cat
            count = len(evening.speakers(report, Cat))
            label = "Review news" if row["step"] >= count else "Next speaker" if row["step"] else "Hear the leaders"
            if row["step"] < 0:
                label = "Listen in"
            if view == "island":
                label = "Back to Gathering"
                scene["floor_action"] = "resume"
            else:
                scene["floor_action"] = "next"
        elif view == "news":
            label = "Sit on my own"
            scene["floor_action"] = "alone"
        else:
            label = "Choose a seat"
            scene["floor_action"] = "choose"
        scene["end"].set_text(label)
        if view == "news":
            if not row and any(d["player_choice"] and d["decision"] is None for d in report.get("disclosures", ())):
                control = gv_button(window, (255, 550, 242, 32), "Choose news to share")
                scene["tabs"][id(control)] = "disclosures"
                scene["news_buttons"]["disclosures"] = control
            gathering_floor(game, scene, row)
            return
    refresh_hearing_notice(game, scene)
    if view == "island":
        island_view(game, scene)
        return
    if view == "delegates":
        roster_view(game, scene)
        return
    from .leaders import attending_officials

    diplomatic_targets = {}
    resident = player_group(report)
    if (
        not report.get("diplomacy_committed")
        and attending_officials(report, resident)
        and str(game.clan.your_cat.ID)
        in report.get("selection", {}).get(resident, {}).get("authority", [])
    ):
        diplomatic_targets = {
            group: label
            for group, label in report["labels"].items()
            if group != resident and attending_officials(report, group)
        }
    announcements = [
        row for row in report.get("disclosures", []) if row["player_choice"]
    ]
    undecided = [
        row
        for row in announcements
        if row["decision"] is None and not report.get("resolved")
    ]
    if view in ("disclosures", "diplomacy", "response", "plans"):
        scene["news_buttons"]["back"] = gv_button(
            window, (305, 80, 178, 30), "Back to seats" if before else "Back to Clan news"
        )
    if view == "plans":
        from .plan_ui import draw as plans_workspace

        plans_workspace(game, scene)
        return
    if view in ("news", "response") and undecided:
        label = f"Share news ({len(undecided)})"
        button = gv_button(window, (305 if view == "news" else 505, 80, 178, 30), label)
        scene["news_buttons"]["disclosures"] = button
        scene["tabs"][id(button)] = "disclosures"
    if view == "news":
        text = news_summary(report)
        button = gv_button(window, (105, 80, 178, 30), "Plans and reports")
        scene["news_buttons"]["plans"] = button
        scene["tabs"][id(button)] = "plans"
        if diplomatic_targets:
            button = gv_button(window, (505, 80, 178, 30), "Diplomacy")
            scene["news_buttons"]["diplomacy"] = button
            scene["tabs"][id(button)] = "diplomacy"
        news_workspace(game, scene)
        return
    elif view == "diplomacy":
        text = "<b>Clan diplomacy</b><br>Choose how to approach each Clan represented by its leader or deputy."
    elif view == "response":
        text = response_text(report)
        if undecided:
            noun = "announcement" if len(undecided) == 1 else "announcements"
            text += (
                f"<br><br><b>Before you take part</b><br>You still have {len(undecided)} {noun} to decide. "
                "Use Share news first. Anything you leave undecided stays private when you take part."
            )
        if not report.get("resolved") and (read(game) or {}).get("pending"):
            text += (
                "<br><br>Choose below or use Finish automatically to let your cat decide."
            )
            if undecided:
                text += " Your character also decides which remaining announcements to share."
    else:
        if undecided:
            text = (
                "<b>What do you want to tell the other Clans?</b><br>"
                "Each choice is final. If you finish automatically, your cat decides "
                "what else to share."
            )
            text += "".join("<br><br>" + escape(row["text"]) for row in undecided)
        elif announcements:
            text = "There are no more announcement choices."
        else:
            text = "There are no announcements for you to decide."
        for row in announcements:
            if row["decision"] is not None:
                decision = "Shared" if row["decision"] == "shared" else "Kept private"
                text += "<br><br>" + decision + ": " + escape(row["label"])
    news_response = view == "response" and (read(game) or {}).get("pending")
    if view == "response":
        height = 250 if news_response else ACTIVE_CONTENT_BOTTOM - ACTIVE_NEWS_TOP
    elif view == "diplomacy":
        height = 100
    else:
        height = 212 if undecided else ACTIVE_CONTENT_BOTTOM - ACTIVE_NEWS_TOP
    body_rect = (ACTIVE_CONTENT_X, ACTIVE_NEWS_TOP, ACTIVE_CONTENT_WIDTH, height)
    body_bottom = body_rect[1] + body_rect[3]
    scene["body_rect"] = body_rect
    from wilder_worlds_core import feature_ui as workspace_ui

    scene["body_container"] = workspace_ui.panel(window, body_rect)
    scene["body_content_rect"] = (12, 8, body_rect[2] - 24, body_rect[3] - 16)
    body_rect = (
        body_rect[0] + 12,
        body_rect[1] + 8,
        body_rect[2] - 24,
        body_rect[3] - 16,
    )
    scene["body_rect"] = body_rect
    body = scene["body_text"] = gv_text(
        scene["body_container"], scene["body_content_rect"], text
    )
    from scripts.game_structure.game.settings import game_setting_get

    if game_setting_get("keybinds") and body.scroll_bar is not None:
        gv_text(window, (20, 592, 248, 28), "PgUp/PgDn to read.", True)
    import pygame
    from scripts.events_module.text_adjust import shorten_text_to_fit
    from scripts.ui.scale import ui_scale, ui_scale_dimensions, ui_scale_value
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.modified_scrolling_container import (
        UIModifiedScrollingContainer,
    )

    actions = []
    if news_response:
        from scripts.cat.cats import Cat
        from .response import options

        actions = [
            (label, "respond", (action, context))
            for action, label, context in options(Cat, game, report)
        ]
    elif view == "diplomacy":
        for group, label in diplomatic_targets.items():
            for choice in ("befriend", "provoke"):
                selected = report.get("diplomacy", {}).get(group) == choice
                actions.append(
                    (
                        ("[Selected] " if selected else "")
                        + choice.title()
                        + " "
                        + label,
                        "choose-diplomacy",
                        (group, choice),
                    )
                )
    elif view == "disclosures":
        for row in undecided:
            for share in (True, False):
                actions.append(
                    (
                        ("Share: " if share else "Keep private: ") + row["label"],
                        "choose-disclosure",
                        (row["key"], share),
                    )
                )
    if not actions:
        return
    content_height = len(actions) * 43
    action_width = ACTIVE_CONTENT_WIDTH - 32
    panel_y = body_bottom + 10
    panel_height = ACTIVE_CONTENT_BOTTOM - panel_y
    panel = UIModifiedScrollingContainer(
        ui_scale(
            pygame.Rect(ACTIVE_CONTENT_X, panel_y, ACTIVE_CONTENT_WIDTH, panel_height)
        ),
        manager=MANAGER,
        container=window,
        allow_scroll_y=content_height > panel_height,
        allow_scroll_x=False,
        should_grow_automatically=False,
    )
    scene["action_panel"] = panel
    for n, (label, name, args) in enumerate(actions):
        visible_label = shorten_text_to_fit(
            label, action_width - 20, 16, font_type="clangen"
        )
        button = gv_button(panel, (5, n * 43, action_width, 36), visible_label)
        if visible_label != label:
            button.set_tooltip(escape(label), wrap_width=ui_scale_value(440))
        scene["actions"][id(button)] = (name, args)
        scene["action_buttons"][name, args] = button
    panel.set_scrollable_area_dimensions(
        ui_scale_dimensions((action_width + 5, max(panel_height, content_height)))
    )


def seated_cat(cat, face_left):
    """Project a sitting pose without changing the cat or its cached sprite."""
    from copy import copy

    guest = copy(cat)
    guest.pelt = copy(cat.pelt)
    # The long-haired sitting pose looks left. The short-haired one looks right.
    long_fur = cat.pelt.length == "long"
    pose = "adult_long0" if long_fur else "adult_short1"
    guest.pelt.cat_sprites = dict(cat.pelt.cat_sprites, adult=pose, newborn=pose)
    guest.pelt.reverse = face_left != long_fur
    guest.pelt.paralyzed = False
    return guest


def sprite(scene, container, cat, x, y, size=45, *, seated_left=None):
    if cat is None:
        return
    import pygame
    from scripts.ui.elements.sprite_button import UISpriteButton
    from scripts.ui.scale import ui_scale
    from scripts.game_structure.screen_settings import MANAGER

    if seated_left is not None:
        from scripts.cat.sprites.display_sprites import generate_sprite

        image = generate_sprite(
            seated_cat(cat, seated_left), life_state="adult", disable_sick_sprite=True
        )
        if cat.moons < 12:
            size = round(size * (.7 if cat.moons < 6 else .88))
        silhouette = image.get_bounding_rect(min_alpha=128)
        x -= round(silhouette.centerx * size / image.get_width())
        y -= round((silhouette.bottom - 1) * size / image.get_height())
    else:
        image = cat.sprite.copy()
        mask = None if scene["view"] == "delegates" else cat.sprite_mask
        if cat.not_working():
            from scripts.cat.sprites.display_sprites import generate_sprite

            image = generate_sprite(cat, disable_sick_sprite=True)
            mask = None
    rect = ui_scale(pygame.Rect(x, y, size, size))
    if seated_left is not None:
        mask = pygame.transform.scale(image, rect.size)
    tooltip = escape(str(cat.name))
    if seated_left is not None:
        tooltip = f"{tooltip} (ID {escape(str(cat.ID))})" if scene["hover_names"] else None
    button = UISpriteButton(
        rect,
        image,
        mask=mask,
        cat_id=cat.ID,
        tool_tip_text=tooltip,
        manager=MANAGER,
        container=container,
        starting_height=2 + max(0, int(y) // 25),
        mask_padding=0 if seated_left is not None else None,
    )
    scene["cat_ids"][id(button)] = str(cat.ID)
    scene["cat_ids"][id(button.button)] = str(cat.ID)
    return button.button


def fourtrees_background(art, placements):
    """The clearing has a transparent sky. Put the full moon behind the branches."""
    import pygame
    from random import Random

    image = pygame.Surface(art.get_size())
    for y in range(art.get_height()):
        light = max(0, min(90, y - 68))
        pygame.draw.line(image, (24 + light // 2, 31 + light * 2 // 3, 61 + light * 2 // 3),
                         (0, y), (art.get_width(), y))
    moon = (112, 116)
    glow = pygame.Surface(art.get_size(), pygame.SRCALPHA)
    for radius in range(55, 15, -1):
        pygame.draw.circle(glow, (165, 208, 227, (55 - radius) * 3), moon, radius)
    image.blit(glow, (0, 0))
    rng = Random("Fourtrees")
    for _ in range(104):
        image.set_at((rng.randrange(30, 270), rng.randrange(69, 166)),
                     rng.choice(((170, 190, 213), (246, 237, 202))))
    pygame.draw.circle(image, (185, 215, 224), moon, 17)
    pygame.draw.circle(image, (253, 243, 207), moon, 16)
    for x, y, radius in ((103, 112, 3), (107, 108, 2), (117, 125, 3), (122, 121, 1)):
        pygame.draw.circle(image, (236, 229, 201), (x, y), radius)
    image.blit(art, (0, 0))
    shadows = pygame.Surface(art.get_size(), pygame.SRCALPHA)
    for pos in placements.values():
        pygame.draw.ellipse(shadows, (20, 18, 35, 90), (pos["x"] - 6, pos["y"] - 1, 13, 3))
    image.blit(shadows, (0, 0))
    return image


def island_view(game, scene):
    import pygame
    import pygame_gui
    from scripts.ui.scale import ui_scale
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.game_structure.image_cache import load_image
    from scripts.cat.cats import Cat
    from .island import ART_CROP, VENUE
    from scripts.clan_package.settings import get_clan_setting
    from wilder_worlds_core.play_options import HOVER_NAMES

    scene["hover_names"] = bool(get_clan_setting(HOVER_NAMES, default=False))
    scene["hover_button"] = gv_button(
        scene["window"], (570, 4, 174, 30),
        "Hover Names (On)" if scene["hover_names"] else "Hover Names (Off)",
    )

    crop = pygame.Rect(ART_CROP)
    artwork_height = round(ACTIVE_CONTENT_WIDTH * crop.height / crop.width)
    artwork = pygame.Rect(ACTIVE_CONTENT_X, 82, ACTIVE_CONTENT_WIDTH, artwork_height)
    report = scene["report"]
    from .gathering_observations import observe

    observe(Cat, game, report)
    from .gathering_evening import evening, places

    player = game.clan.your_cat
    placements = places(report, player, evening(player, report), Cat)
    image = fourtrees_background(
        load_image(f"resources/images/ww_locations/{VENUE}.png"), placements
    )
    scaled_artwork = ui_scale(artwork.copy())
    pygame_gui.elements.UIImage(
        scaled_artwork,
        pygame.transform.scale(image.subsurface(crop), scaled_artwork.size),
        manager=MANAGER,
        container=scene["window"],
    )
    healers = sum(p["role"] in ("medicine cat", "medicine cat apprentice") for p in placements.values())
    for identifier, pos in sorted(placements.items(), key=lambda item: item[1]["y"]):
        x = artwork.x + round((pos["x"] - crop.x) * artwork.width / crop.width)
        y = artwork.y + round((pos["y"] - crop.y) * artwork.height / crop.height)
        size = 43 if pos["zone"] == "leaders" else 40
        if "spacing" in pos:
            # The opaque sitting pose fills about four fifths of its sprite.
            size = min(34, 3 * pos["spacing"])
        if healers > 4 and pos["role"] in ("medicine cat", "medicine cat apprentice"):
            size = 28
        sprite(
            scene,
            scene["window"],
            Cat.fetch_cat(identifier),
            x,
            y,
            size,
            seated_left=pos["x"] >= crop.centerx,
        )
    from wilder_worlds_core import spirit_visits, spirit_visits_ui

    encounter = spirit_visits.visit(Cat, game, report)
    if encounter:
        # On the roots beside the rock, outside every delegation and seating choice.
        scene["visitor"] = spirit_visits_ui.Visitor(
            game, encounter, (506, 350, 34, 34), container=scene["window"],
            names=scene["hover_names"],
        )
    caption_rect = (
        (artwork.x, 592, 248, 28)
        if game_setting_get("keybinds")
        else (artwork.x, artwork.bottom + 2, artwork.width, 32)
    )
    gv_text(
        scene["window"],
        caption_rect,
        "Moon "
        + str(calendar_moon(game.clan, report["moon"]))
        + " - "
        + str(len(placements))
        + (" cats • The Clans settle down to listen" if scene.get("floor_action") == "resume"
           else " cats • Talk to cats before choosing your seat" if scene.get("floor_action")
           else " cats • Choose a cat to talk"),
        True,
    )


def _roster_text(panel, x, y, width, label):
    box = gv_text(panel, (x, y, width, 32), escape(label), True)
    if box.scroll_bar is not None:
        box.kill()
        box = gv_text(panel, (x, y, width, -1), escape(label), True)
    return box


def response_text(report):
    if report.get("outcome"):
        return "<b>What happened</b><br><br>" + escape(report["outcome"])
    return "<b>Your turn</b><br>What do you do while the leaders are speaking?"


def speaker_name(row, cats):
    from wilder_worlds_core.name_mentions import recorded_text

    identifier = row["id"]
    return recorded_text(row["name"], cats, [identifier], {identifier: row["name"]})


def announcement_line(text, facts, cats):
    from collections import Counter
    from wilder_worlds_core.name_mentions import recorded_text
    from .news import announcement_names

    exact = [row for row in facts if row["text"] == text]
    names = {}
    for row in exact or facts:
        names.update(announcement_names(row, cats))
    counts = Counter(names.values())
    unique = [key for key, name in names.items() if counts[name] == 1]
    return recorded_text(text, cats, unique, names)


def public_reports(report, cats=None):
    from wilder_worlds_core.gathering_privacy import visible_facts
    from wilder_worlds_core.name_mentions import bound
    from .state import NEWS_HEADING

    # Start with the filtered text so private announcements stay private.
    groups = {}
    facts = {}
    for fact in visible_facts(report):
        facts.setdefault(fact.get("group"), []).append(fact)
    for key, attendees in report.get("attendance", {}).items():
        label = escape(report["labels"][key])
        fallback = label + (" delegates announce:" if attendees else " news:")
        groups.setdefault(fallback, {})[key] = None
        for row in attendees:
            if row["role"] in ("leader", "deputy"):
                name = escape(row["name"])
                if row["role"] == "deputy":
                    name += " (deputy, speaking for the Clan)"
                heading = name + " announces:"
                groups.setdefault(heading, {})[key] = row
    blocks = []
    for block in news_summary(report).removeprefix(NEWS_HEADING).split("<br><br>"):
        heading, _, body = block.partition("<br>")
        candidates = groups.get(heading, {})
        lines = [line for line in body.split("<br>") if line.strip()]
        if len(candidates) > 1:
            matches = {key: {escape(f["text"]) for f in facts.get(key, ())}.intersection(lines)
                       for key in candidates}
            candidates = {key: row for key, row in candidates.items()
                          if all(matches[other] < matches[key] for other in candidates if other != key)}
        if len(candidates) == 1 and lines:
            key, row = next(iter(candidates.items()))
            if row:
                person = heading.removesuffix(" announces:")
                if cats is not None:
                    person = speaker_name(row, cats) + person[len(escape(row["name"])):]
                heading = f"<b>{escape(report['labels'][key])}</b> - {person}"
            if cats is not None:
                lines = [announcement_line(unescape(line), facts.get(key, ()), cats) for line in lines]
            block = heading + "<br>" + "<br>".join("- " + line for line in lines)
        elif cats is not None and heading.endswith((" announces:", " delegates announce:", " news:")):
            block = bound(block, {})
        if block.strip():
            blocks.append(block)
    return "<br><br>".join(blocks) or "No Clan had news to share."


def clan_announcements(report, owner, group, *, linked=False):
    from wilder_worlds_core.gathering_privacy import visible_facts
    from .news import announcements

    speakers = {
        row["id"]
        for row in report["attendance"].get(group, ())
        if row["role"] in ("leader", "deputy")
    }
    shared = [
        row for row in report.get("disclosures", ())
        if row["decision"] == "shared" and row["speaker_id"] in speakers
    ]
    explained = {
        row["key"].removesuffix("|cause")
        for row in shared if row["kind"] == "death_cause"
    }
    facts = [row for row in visible_facts(report) if row["group"] == group]
    texts = [row["text"] for row in facts if row.get("key") not in explained]
    lines = announcements(texts, owner, group) + [row["text"] for row in shared]
    if linked:
        return [announcement_line(line, facts, owner.all_cats) for line in lines]
    return lines


def news_workspace(game, scene):
    from wilder_worlds_core import feature_ui as ui
    from scripts.cat.cats import Cat
    report = scene["report"]
    window = scene["window"]
    from .gathering_observations import observe

    observe(Cat, game, report)
    left = ui.panel(window, (14, 122, 198, 458))
    right = ui.panel(window, (224, 122, 520, 458))
    ui.text(left, (12, 8, 174, 32), "<b>Reports</b>")
    choices = {
        "all": "All public reports",
        **{group: label for group, label in report["labels"].items()},
        "around": "Around you",
        "exchanges": "Gathering exchanges",
    }
    selected = scene.get("news_filter", "all")
    if selected not in choices:
        selected = "all"
    scene["news_filter"] = selected
    scene["report_filters"] = {}
    scene["report_filter_buttons"] = {}
    # Keep Take part in reach even when more Clans attend than fit in the list.
    row_height = 38
    list_height = 8 * row_height
    parent = left
    x, top, width = 10, 42, 178
    scene.pop("report_panel", None)
    if len(choices) * row_height > list_height:
        parent = ui.scroll(left, (x, top, width, list_height), len(choices) * row_height)
        scene["report_panel"] = parent
        x, top, width = 0, 0, width - 20
    for n, (key, label) in enumerate(choices.items()):
        control = ui.button(
            parent,
            (x, top + n * row_height, width, 32),
            "Exchanges" if key == "exchanges" else ui.fitted(label, width - 23),
            selected=key == selected,
            tooltip=label,
        )
        scene["report_filters"][id(control)] = key
        scene["report_filter_buttons"][key] = control
    pending = bool((read(game) or {}).get("pending"))
    if pending or report.get("outcome"):
        ui.text(left, (12, 354, 174, 38), "<b>Your turn</b>" if pending else "<b>Your choice</b>")
        control = ui.button(
            left, (10, 400, 178, 32), "Take part" if pending else "Read again"
        )
        scene["news_buttons"]["response"] = control
        scene["tabs"][id(control)] = "response"
        if pending and any(
            row["player_choice"] and row["decision"] is None
            for row in report.get("disclosures", ())
        ):
            control.set_tooltip("Use Share news first if you want to make an announcement.")
    if selected == "all":
        title = f"Clan news, moon {calendar_moon(game.clan, report['moon'])}"
        text = public_reports(report, Cat.all_cats)
        if report.get("personal_observations"):
            text += "<br><br><b>What you notice</b><br>" + "<br><br>".join(
                escape(row["text"])
                + (
                    "<br><br>" + escape(row["remembrance"])
                    if row.get("remembrance")
                    else ""
                )
                for row in report["personal_observations"]
            )
        if report.get("outcome"):
            text += "<br><br><b>Your gathering choice</b><br>" + escape(
                report["outcome"]
            )
        for row in report.get("diplomatic_outcomes", ()):
            text += "<br><br>" + escape(row["text"])
    elif selected == "around":
        from .clearing import around_you

        title = "Around you"
        text = ("Choose a cat from the Gathering and open Talk to join in or listen.<br><br>"
                + (around_you(report, Cat, game.clan.your_cat) or "The crowd has quieted down."))
    elif selected == "exchanges":
        from .feed_attendance import heard_exchanges

        title = "Gathering exchanges"
        text = (
            "<br><br>".join(escape(row["text"]) for row in heard_exchanges(game, report))
            or "You haven’t heard any of the conversations yet."
        )
    else:
        title = report["labels"][selected]
        rows = clan_announcements(report, Cat, selected, linked=True)
        speaker = next(
            (
                speaker_name(row, Cat.all_cats)
                for row in report["attendance"].get(selected, ())
                if row["role"] == "leader"
            ),
            next(
                (
                    speaker_name(row, Cat.all_cats) + " (deputy)"
                    for row in report["attendance"].get(selected, ())
                    if row["role"] == "deputy"
                ),
                None,
            ),
        )
        from .territorial import published_patrols

        text = ""
        if rows and speaker:
            text = "<b>" + speaker + " reports:</b><br><br>"
        lines = rows
        lines.extend(published_patrols(game, report, selected).values())
        text += "<br><br>".join(lines) or "No new public developments were reported."
    ui.text(right, (14, 8, 492, 54), "<b>" + escape(title) + "</b>")
    scene["body_rect"] = (238, 192, 492, 376)
    scene["body_text"] = ui.text(right, (14, 70, 492, 376), text)
    if selected in ("around", "exchanges"):
        from .profile_ui import bind_attendees

        bind_attendees(scene["body_text"], report)


def roster_view(game, scene):
    from math import ceil
    import i18n
    import pygame
    from scripts.cat.cats import Cat
    from scripts.events_module.text_adjust import shorten_text_to_fit
    from scripts.ui.scale import ui_scale, ui_scale_dimensions
    from scripts.game_structure.screen_settings import MANAGER, screen_scale
    from scripts.ui.elements.modified_scrolling_container import (
        UIModifiedScrollingContainer,
    )
    from scripts.ui.elements.dropdown import UIDropDown
    from .roster_groups import ALL, LIVING_DF, choices, attendees
    from wilder_worlds_core.name_cards import set_context

    group_choices = choices(scene["report"])
    selected = scene["roster_group"]
    label = next(
        (label for label, key in group_choices.items() if key == selected),
        "All attending cats",
    )
    scene["roster_group"] = group_choices[label]
    menu = UIDropDown(
        pygame.Rect(7, 80, 240, 34),
        label,
        tuple(group_choices),
        manager=MANAGER,
        container=scene["window"],
        starting_height=90,
        starting_selection=[label],
        parent_reflect_selection=True,
    )
    scene["roster_group_menu"] = menu
    scene["roster_group_choices"] = group_choices
    scene["filter_buttons"] = {"group": menu.parent_button, **menu.child_button_dicts}
    gv_text(
        scene["window"],
        (272, 83, 472, 30),
        "Only cats attending this Gathering are shown.",
    )
    panel = UIModifiedScrollingContainer(
        ui_scale(pygame.Rect(ACTIVE_CONTENT_X, 118, ACTIVE_CONTENT_WIDTH, 472)),
        manager=MANAGER,
        container=scene["window"],
        allow_scroll_y=True,
        allow_scroll_x=False,
        should_grow_automatically=False,
    )
    scene["roster_panel"] = panel
    scene["roster_buttons"] = {}
    scene["roster_labels"] = {}
    cell_width = 140
    content_width = 5 * cell_width
    default_height = ui_scale_dimensions((1, 32))[1]
    y = 0
    filtered = attendees(scene["report"], Cat, scene["roster_group"])
    for group, rows in filtered.items():
        if not rows and scene["roster_group"] in (ALL, LIVING_DF):
            continue
        heading = _roster_text(
            panel, 5, y, content_width, scene["report"]["labels"][group]
        )
        heading_height = ceil(heading.get_abs_rect().height / screen_scale)
        y += max(34, heading_height + 2)
        for start in range(0, len(rows), 5):
            row_height = 105
            for column, row in enumerate(rows[start : start + 5]):
                x = 5 + column * cell_width
                delegate = Cat.fetch_cat(row["id"])
                portrait = sprite(scene, panel, delegate, x + 45, y, 50)
                label = shorten_text_to_fit(row["name"], cell_width - 16)
                caption = gv_text(
                    panel, (x, y + 49, cell_width, 33), escape(label), True
                )
                set_context(caption, (delegate,) if delegate is not None else False)
                role_name = i18n.t(
                    f"general.{row['role']}", count=1, default=row["role"]
                )
                role = _roster_text(panel, x, y + 73, cell_width, role_name)
                if role.get_abs_rect().height > default_height:
                    row_height = max(
                        row_height, 79 + ceil(role.get_abs_rect().height / screen_scale)
                    )
                if portrait is not None:
                    identifier = str(row["id"])
                    scene["roster_buttons"][identifier] = portrait
                    focus_rect = (x + 6, y + 48, cell_width - 12, 29)
                    scene["roster_labels"][identifier] = (
                        caption,
                        role,
                        focus_rect,
                        row["name"],
                    )
            y += row_height
        y += 15
    if not any(filtered.values()):
        message = (
            "No living Dark Forest followers are attending this Gathering."
            if scene["roster_group"] == LIVING_DF
            else "This Clan has no attending cats."
        )
        gv_text(panel, (5, y, content_width, 64), message, True)
        y += 64
    panel.set_scrollable_area_dimensions(
        ui_scale_dimensions((5 + content_width, max(472, y)))
    )


def before_skip(screen, game):
    worker = getattr(screen, "events_thread", None)
    result = game._wilder_worlds_runtime.get("echoes-of-the-clans.before-advance")(
        expected_clan=game.clan,
        expected_tick=tick(game),
        worker_running=worker is not None and worker.is_alive(),
    )
    if result["status"] == "visit":
        show(game, result["report"], screen)
    elif result["status"] == "hearing_required":
        from wilder_worlds_core.hearing_ui import open_window

        gs_close(game)
        open_window(screen, game, result["accused_id"])
    return result["status"] != "advance"


def _display_scrollbars(scene):
    for key in ("selection_panel", "roster_panel", "action_panel", "report_panel"):
        panel = scene.get(key)
        if panel is not None and panel.vert_scroll_bar is not None:
            yield key, panel.vert_scroll_bar


def _scroll_positions(scene):
    from integration.core_features.journal_ui import reading_position

    positions = {key: bar.start_percentage for key, bar in _display_scrollbars(scene)}
    positions.update(
        (key, reading_position(scene[key])) for key in READING_PANES if key in scene
    )
    return positions


def _restore_scroll_positions(scene, positions):
    from integration.core_features.journal_ui import restore_reading_position

    for key, bar in _display_scrollbars(scene):
        if key in positions:
            bar.set_scroll_from_start_percentage(positions[key])
            scene[key].update(0)
    for key in READING_PANES:
        if key in scene and key in positions:
            restore_reading_position(scene[key], positions[key])


def _view_state(scene):
    return dict(
        scroll=_scroll_positions(scene),
        keyboard_focus=scene.get("keyboard_focus"),
        roster_group=scene.get("roster_group", "all"),
        news_filter=scene.get("news_filter", "all"),
        plan_filter=scene.get("plan_filter", "open"),
    )


def _remember_active_views(scene):
    return scene.get("view_states", {}) | {scene["view"]: _view_state(scene)}


def _restore_view(scene, state):
    if state is None:
        return
    focused_button = None
    if state["keyboard_focus"] is not None:
        group, key = state["keyboard_focus"]
        focused_button = scene.get(group, {}).get(key)
        if focused_button is not None and (
            group == "tab_buttons" or focused_button.is_enabled
        ):
            _highlight_keyboard(scene, group, key)
    _restore_scroll_positions(scene, state["scroll"])
    if focused_button is not None and group == "action_buttons":
        _reveal_keyboard(scene, group, focused_button)


def _open_active_view(game, report, view, view_states=None):
    roster_group = (view_states or {}).get("delegates", {}).get("roster_group", "all")
    news_filter = (view_states or {}).get("news", {}).get("news_filter", "all")
    plan_filter = (view_states or {}).get("plans", {}).get("plan_filter", "open")
    active(
        game,
        report,
        view,
        roster_group=roster_group,
        news_filter=news_filter,
        plan_filter=plan_filter,
    )
    scene = game._gathering_island_scene
    scene["view_states"] = view_states or {}
    _restore_view(scene, scene["view_states"].get(view))


def _return_to_news(game, scene):
    _open_active_view(game, scene["report"], "news", _remember_active_views(scene))
    from scripts.game_structure.game.settings import game_setting_get

    if not game_setting_get("keybinds"):
        return
    news = game._gathering_island_scene
    button = news["news_buttons"].get(scene["view"])
    if button is not None and button.is_enabled:
        _highlight_keyboard(news, "news_buttons", scene["view"])
    else:
        _highlight_keyboard(news, "tab_buttons", "news")


def _reveal_row(panel, rect):
    viewport = panel.get_abs_rect()
    if viewport.contains(rect):
        return True
    bar = panel.vert_scroll_bar
    if bar is not None and bar.visible:
        offset = (
            rect.top - viewport.top - 1
            if rect.top < viewport.top
            else rect.bottom - viewport.bottom + 1
        )
        content = panel.scrollable_container.get_abs_rect()
        position = (viewport.top - content.top + offset) / content.height
        if position > 0.5:
            position += (
                viewport.height / content.height
                - bar.sliding_button.rect.height / bar.scrollable_height
            )
        bar.set_scroll_from_start_percentage(position)
    return False


def _reveal_keyboard(scene, group, button):
    if group == "report_filter_buttons" and "report_panel" in scene:
        return _reveal_row(scene["report_panel"], button.get_abs_rect())
    if group == "action_buttons":
        return _reveal_row(scene["action_panel"], button.get_abs_rect())
    if group == "bundle_buttons":
        return _reveal_row(scene["selection_panel"], button.get_abs_rect())
    if group == "roster_buttons":
        role = scene["roster_labels"][scene["keyboard_focus"][1]][1]
        bounds = button.get_abs_rect().unionall(
            (scene["roster_highlight"].get_abs_rect(), role.get_abs_rect())
        )
        return _reveal_row(scene["roster_panel"], bounds)
    return True


def _select_roster_caption(scene, key):
    from scripts.events_module.text_adjust import shorten_text_to_fit

    label, _, rect, name = scene["roster_labels"][key]
    label.hide()
    caption = shorten_text_to_fit(name, rect[2] - 18, 16, font_type="clangen")
    button = gv_button(scene["roster_panel"], rect, caption)
    button.select()
    if caption != name:
        button.set_tooltip(escape(name))
    scene["cat_ids"][id(button)] = key
    scene["roster_highlight"] = button


def _show_keyboard_detail(scene, label):
    detail = scene.get("keyboard_detail")
    body = scene.get("body_text")
    if label:
        if detail is None:
            detail = gv_text(
                scene.get("body_container", scene["window"]),
                scene.get("body_content_rect", scene["body_rect"]),
                "",
            )
            scene["keyboard_detail"] = detail
            body.hide()
        heading = "<b>Highlighted choice</b>"
        contents = "<br>" + label + "<br><br>" + body.html_text
        detail.set_text(heading + contents)
        if detail.scroll_bar is not None:
            detail.set_text(heading + " (Page Up / Page Down to read)" + contents)
            detail.scroll_bar.set_scroll_from_start_percentage(0)
    elif detail is not None:
        detail.kill()
        del scene["keyboard_detail"]
        body.show()


def _highlight_keyboard(scene, group, key, *, reveal=False):
    previous = scene.get("keyboard_focus")
    if previous is not None:
        old_group, old_key = previous
        old = scene[old_group][old_key]
        if old_group == "roster_buttons":
            old_caption = scene.pop("roster_highlight")
            del scene["cat_ids"][id(old_caption)]
            old_caption.kill()
            scene["roster_labels"][old_key][0].show()
        elif old.is_enabled:
            old.unselect()
    button = scene[group][key]
    scene["keyboard_focus"] = group, key
    if group == "roster_buttons":
        _select_roster_caption(scene, key)
    elif button.is_enabled:
        button.select()
    _show_keyboard_detail(
        scene, button.tool_tip_text if group == "action_buttons" else None
    )
    if reveal:
        _reveal_keyboard(scene, group, button)


def _keyboard_groups(scene):
    groups = {}
    for group in (
        "tab_buttons",
        "news_buttons",
        "report_filter_buttons",
        "plan_buttons",
        "filter_buttons",
        "roster_buttons",
        "action_buttons",
        "bundle_buttons",
        "footer_buttons",
    ):
        order = tuple(
            key
            for key, button in scene.get(group, {}).items()
            if group == "tab_buttons" or (button.is_enabled and button.visible)
        )
        if order:
            groups[group] = order
    return groups


def _keyboard_button(scene, key, modifiers):
    import pygame

    if key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
        body = scene.get("keyboard_detail", scene.get("body_text"))
        if body is not None and body.scroll_bar is not None:
            bar = body.scroll_bar
            direction = 1 if key == pygame.K_PAGEDOWN else -1
            bar.set_scroll_from_start_percentage(
                bar.start_percentage + direction * bar.visible_percentage
            )
        return None

    focus = scene.get("keyboard_focus")
    active_tab = scene.get("view")
    if active_tab in ("disclosures", "diplomacy", "response"):
        active_tab = "news"
    if focus is None and scene["phase"] == "active":
        focus = "tab_buttons", active_tab
    backwards = key == pygame.K_UP or (
        key == pygame.K_TAB and modifiers & pygame.KMOD_SHIFT
    )
    direction = -1 if backwards else 1
    groups = _keyboard_groups(scene)
    if focus is None:
        if groups and key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
            group = next(reversed(groups) if backwards else iter(groups))
            order = groups[group]
            _highlight_keyboard(
                scene, group, order[-1 if backwards else 0], reveal=True
            )
        return None

    group, current = focus
    if group not in groups or current not in groups[group]:
        group, current = "filter_buttons", "group"
        _highlight_keyboard(scene, group, current)
    if key == pygame.K_TAB and len(groups) > 1:
        group_order = tuple(groups)
        group = group_order[(group_order.index(group) + direction) % len(group_order)]
        current = active_tab if group == "tab_buttons" else groups[group][0]
        _highlight_keyboard(scene, group, current, reveal=True)
        return None
    if key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
        order = groups[group]
        _highlight_keyboard(
            scene,
            group,
            order[(order.index(current) + direction) % len(order)],
            reveal=True,
        )
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        button = scene[group][current]
        if button.is_enabled and _reveal_keyboard(scene, group, button):
            return button
    return None


def capture_display(screen, game):
    scene = getattr(game, "_gathering_island_scene", None)
    if (
        not scene
        or getattr(game, "_gv_host", None) is not screen
        or not scene["window"].alive()
        or scene.get("expected_clan") is not game.clan
        or scene.get("expected_tick") != tick(game)
    ):
        return None
    identity = dict(
        id=scene["id"],
        phase=scene["phase"],
        clan=scene["expected_clan"],
        tick=scene["expected_tick"],
    )
    if scene["phase"] == "active":
        return dict(
            identity, view=scene["view"], view_states=_remember_active_views(scene)
        )
    return dict(identity, view_state=_view_state(scene))


def recover(screen, game, *, display_state=None):
    resume = getattr(game, "_echoes_profile_context", None)
    if resume and resume.get("returning"):
        game._echoes_profile_context = None
    else:
        resume = None
    saved = read(game) or {}
    visits = [
        row
        for row in saved.get("reports", [])
        if row.get("flow_version") == 2
        and row.get("phase") in ("selection", "invitation", "active", "farewell")
    ]
    if len(visits) > 1:
        raise ValueError("Multiple unfinished Gathering visits need review")
    if not visits:
        return
    report = visits[0]
    if (
        display_state
        and display_state["clan"] is game.clan
        and display_state["tick"] == tick(game)
        and display_state["id"] == report["id"]
        and display_state["phase"] == report["phase"]
    ):
        show(
            game,
            report,
            screen,
            active_view=display_state.get("view", "island"),
            view_states=display_state.get("view_states"),
        )
        _restore_view(game._gathering_island_scene, display_state.get("view_state"))
    elif (
        resume
        and report["phase"] == "active"
        and resume["id"] == report["id"]
        and resume["clan"] is game.clan
        and resume["tick"] == tick(game)
    ):
        show(
            game,
            report,
            screen,
            active_view=resume["view"],
            view_states=resume["view_states"],
        )
        scene = game._gathering_island_scene
        if (
            portrait := scene.get("roster_buttons", {}).get(resume.get("roster_focus"))
        ) is not None:
            _reveal_keyboard(scene, "roster_buttons", portrait)
            scene["roster_panel"].update(0)
    else:
        show(game, report, screen)


def after_turn(game):
    return game._wilder_worlds_runtime.get("echoes-of-the-clans.after-advance")(
        expected_clan=game.clan, expected_tick=tick(game)
    )


def handle(screen, event, game):
    import pygame_gui, pygame
    from scripts.game_structure.game.settings import game_setting_get

    scene = getattr(game, "_gathering_island_scene", None)
    if not scene:
        return False
    if scene.get("expected_clan") is not game.clan or scene.get(
        "expected_tick"
    ) != tick(game):
        gs_close(game)
        raise ValueError("The Gathering window belongs to an earlier world state")

    scene["report"] = current(game, scene["id"])
    if scene.get("visitor") and scene["visitor"].handle(game, event):
        return True
    if event.type == pygame.KEYDOWN:
        menu = scene.get("roster_group_menu")
        if (
            menu is not None
            and menu.is_open
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            _highlight_keyboard(scene, "filter_buttons", "group")
            menu.close()
            return True
        if (
            event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
            and scene.get("view") in ("disclosures", "diplomacy", "response")
        ):
            _return_to_news(game, scene)
            return True
        element = (
            _keyboard_button(scene, event.key, getattr(event, "mod", 0))
            if game_setting_get("keybinds")
            else None
        )
        if element is None:
            return True
        if menu is not None and element is menu.parent_button:
            menu.close() if menu.is_open else menu.open()
            return True
    elif event.type == pygame_gui.UI_BUTTON_PRESSED:
        element = event.ui_element
    else:
        return False
    report = scene["report"]
    if element is not None and element is scene.get("hover_button"):
        from scripts.clan_package.settings import set_clan_setting, save_clan_settings
        from wilder_worlds_core.play_options import HOVER_NAMES

        set_clan_setting(HOVER_NAMES, not scene["hover_names"])
        save_clan_settings()
        view = "seated" if scene.get("floor_action") == "resume" else "island"
        _open_active_view(game, report, view, _remember_active_views(scene))
        return True
    selected = scene.get("report_filters", {}).get(id(element))
    if selected is not None:
        state = _remember_active_views(scene)
        state["news"] = dict(
            scroll={},
            keyboard_focus=("report_filter_buttons", selected),
            news_filter=selected,
        )
        _open_active_view(game, report, "news", state)
        return True
    menu = scene.get("roster_group_menu")
    if menu is not None:
        selected = next(
            (
                label
                for label, button in menu.child_button_dicts.items()
                if button is element
            ),
            None,
        )
        if (
            selected is not None
            and scene["roster_group_choices"][selected] != scene["roster_group"]
        ):
            state = _remember_active_views(scene)
            state["delegates"] = dict(
                scroll={},
                keyboard_focus=("filter_buttons", "group"),
                roster_group=scene["roster_group_choices"][selected],
            )
            _open_active_view(game, report, "delegates", state)
            return True
    if element is scene.get("main_menu"):
        worker = getattr(screen, "events_thread", None)
        if worker is None or not worker.is_alive():
            from scripts.ui.windows.save_check import SaveCheckWindow
            from scripts.game_structure.game.switches import Switch, switch_get_value

            if SaveCheckWindow.active() is None:
                SaveCheckWindow(
                    switch_get_value(Switch.cur_screen), True, scene["main_menu"]
                )
        return True
    if element is scene.get("news_buttons", {}).get("back"):
        _return_to_news(game, scene)
        return True
    plan_filter = scene.get("plan_filters", {}).get(id(element))
    if plan_filter is not None:
        states = _remember_active_views(scene)
        states["plans"] = dict(
            scroll={},
            keyboard_focus=("plan_buttons", plan_filter),
            plan_filter=plan_filter,
        )
        _open_active_view(game, report, "plans", states)
        return True
    identifier = scene.get("cat_ids", {}).get(id(element))
    if identifier:
        from . import profile_ui

        profile_ui.open_profile(game, screen, scene, identifier)
        return True
    if element is scene.get("save"):
        worker = getattr(screen, "events_thread", None)
        if worker is not None and worker.is_alive():
            return True
        screen.save_button.reset_save()
        screen.save_button.save_game(screen)

        scene["report"] = current(game, scene["id"])
        from scripts.game_structure.game.switches import Switch, switch_get_value

        if switch_get_value(Switch.saved_clan):
            scene["save"].set_text("Saved")
            if scene.get("keyboard_focus") == ("footer_buttons", "save"):
                _highlight_keyboard(scene, "footer_buttons", "save")
        return True
    mentor = scene.get("selection_buttons", {}).get(id(element))
    if mentor is not None:
        changed = service(game, "toggle-delegates", report["id"], mentor)
        if changed:
            gv_select_view(game, report)
            focus = scene.get("keyboard_focus")
            if focus is not None and focus[0] == "bundle_buttons":
                _highlight_keyboard(scene, *focus)
        scene["selection_note"].set_text(
            DELEGATION_NOTE
            if changed
            else "That mentor group would exceed the delegation limit."
        )
        return True
    if element is scene.get("confirm"):
        service(game, "commit-delegates", report["id"])
        show(game, report, screen)
        return True
    if element is scene.get("go"):
        service(game, "enter-visit", report["id"])
        show(game, report, screen)
        return True
    welcome = scene.get("welcome")
    if welcome and (element is scene["finish"] or element in scene["news_buttons"].values()):
        if element is scene["news_buttons"].get("tell"):
            welcome["told"] = True
        elif element is scene["news_buttons"].get("why"):
            welcome["asked"] = True
        else:
            welcome["done"] = True
        if getattr(game, "_gv_host", None):
            game._gv_host.save_button.reset_save()
        from .waiting_cats import questions
        if homecoming(game, report, questions(game.clan.your_cat, report)):
            return True
    if element is scene.get("finish"):
        if not welcome:
            from scripts.cat.cats import Cat
            from wilder_worlds_core.services import history_beginning
            from . import waiting_cats
            rows = waiting_cats.plan(Cat, game, report)
            if rows:
                history_beginning(game.clan.your_cat)[waiting_cats.KEY] = dict(meeting=report["id"], questions=rows)
                if getattr(game, "_gv_host", None):
                    game._gv_host.save_button.reset_save()
                if homecoming(game, report, rows):
                    return True
        service(game, "finish-visit", report["id"])
        gs_close(game)
        pygame.event.post(
            pygame.event.Event(
                pygame_gui.UI_BUTTON_PRESSED, ui_element=screen.timeskip_button
            )
        )
        return True
    view = scene.get("tabs", {}).get(id(element))
    if view:
        if element.is_enabled:
            _open_active_view(game, report, view, _remember_active_views(scene))
        return True
    action = scene.get("actions", {}).get(id(element))
    if action:
        view_states = _remember_active_views(scene)
        name, args = action
        focus = scene.get("keyboard_focus")
        focused_disclosure = (
            name == "choose-disclosure"
            and focus is not None
            and focus[0] == "action_buttons"
            and focus[1][0] == name
            and focus[1][1][0] == args[0]
        )
        if focused_disclosure:
            action_index = tuple(scene["action_buttons"]).index(focus[1])
        service(game, name, report["id"], *args)
        if name == "respond":
            report = current(game, scene["id"])
            view_states.pop("response", None)
        _open_active_view(game, report, scene["view"], view_states)
        if focused_disclosure:
            opened = game._gathering_island_scene
            choices = tuple(opened["action_buttons"])
            if choices:
                if action_index >= len(choices):
                    action_index = len(choices) - 2 + action_index % 2
                _highlight_keyboard(
                    opened, "action_buttons", choices[action_index], reveal=True
                )
            else:
                _highlight_keyboard(opened, "news_buttons", "back")
        return True
    passed = scene.get("decline_choices", {}).get(id(element))
    if passed:
        from scripts.cat.cats import Cat
        from . import gathering_evening as evening

        player = game.clan.your_cat
        offers = evening.company(report, player, Cat)
        inviter = next((cat for cat, _, note in offers if note and cat.ID == passed), None)
        reaction = evening.decline(report, player, inviter) if inviter else ""
        if inviter and getattr(game, "_gv_host", None):
            game._gv_host.save_button.reset_save()
        active(game, report, "seat_requests", reaction=reaction)
        return True
    companion = scene.get("seat_choices", {}).get(id(element))
    if companion or (element is scene.get("end") and scene.get("floor_action")):
        from scripts.cat.cats import Cat
        from . import gathering_evening as evening

        player = game.clan.your_cat
        if companion or scene["floor_action"] == "alone":
            offers = evening.company(report, player, Cat)
            if companion and not any(cat.ID == companion for cat, _, _ in offers):
                active(game, report, "news", reaction="That space has filled up. Choose another place.")
                return True
            invitations = [cat for cat, _, note in offers if note]
            evening.choose(report, player, Cat, companion, tick(game), invitations=invitations)
        elif scene["floor_action"] == "next":
            row = evening.evening(player, report)
            if row:
                row["step"] += 1
                row["finished"] = row["step"] > len(evening.speakers(report, Cat))
        if scene["floor_action"] != "choose" and getattr(game, "_gv_host", None):
            game._gv_host.save_button.reset_save()
        _open_active_view(game, report, "news", _remember_active_views(scene))
        return True
    if element is scene.get("end"):
        result = service(game, "end-visit", report["id"])
        if result["status"] == "hearing_required":
            from wilder_worlds_core.hearing_ui import open_window

            scene["report"] = result["report"]
            refresh_hearing_notice(game, scene)

            def refresh_current_notice():
                active_scene = getattr(game, "_gathering_island_scene", None)
                if active_scene and active_scene["id"] == report["id"]:
                    active_scene["report"] = current(game, active_scene["id"])
                    refresh_hearing_notice(game, active_scene)

            open_window(
                screen, game, result["accused_id"], on_close=refresh_current_notice
            )
        else:
            show(game, result["report"], screen)
        return True
    return False


def gv_window(rect, title, *, dismissible=False):
    import pygame
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow

    window = GameWindow(
        ui_scale(pygame.Rect(rect)),
        back_button=dismissible,
        click_outside_to_close=False,
    )
    gv_text(window, (32, 5, rect[2] - 64, 34), "<b>" + escape(title) + "</b>", True)
    return window


def gv_button(container, rect, text, *, style=None):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import get_button_dict, ButtonStyles

    style = style or ButtonStyles.SQUOVAL
    images = get_button_dict(style, rect[2:])
    if style == ButtonStyles.SQUOVAL:
        images = dict(images, selected=images["hovered"])
    return UISurfaceImageButton(
        ui_scale(pygame.Rect(rect)),
        text,
        images,
        manager=MANAGER,
        container=container,
        object_id=f"@buttonstyles_{style.value}",
        starting_height=45,
    )


def gv_text(container, rect, text, centered=False):
    import pygame
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale

    text = str(text).replace("Â·", " - ").replace("·", " - ")
    object_id = "#text_box_30_horizcenter" if centered else "#text_box_30_horizleft"
    return UITextBoxTweaked(
        text,
        ui_scale(pygame.Rect(rect)),
        manager=MANAGER,
        container=container,
        object_id=object_id,
        pre_parsing_enabled=False,
    )


def gs_close(game, report_window=True):
    scene = getattr(game, "_gathering_island_scene", None)
    if scene:
        if scene.get("visitor"):
            scene["visitor"].close()
        for key in ("inspector", "window", "modal"):
            if scene.get(key):
                scene[key].kill()
    game._gathering_island_scene = None
    if report_window:
        old = getattr(game, "_brook_gather_window", None)
        if old:
            old.kill()
        game._brook_gather_window = None


def gv_invitation(game, report):
    from html import escape
    from scripts.cat.cats import Cat

    gs_close(game)
    window = gv_window((185, 200, 430, 250), "Chosen for the Gathering")
    scene = {
        "id": report["id"],
        "phase": "invitation",
        "window": window,
        "report": report,
    }
    game._gathering_island_scene = scene
    text = "<b>You've been chosen to attend the Gathering!</b>"
    resident = player_group(report)
    info = report.get("selection", {}).get(resident, {})
    mc = str(game.clan.your_cat.ID)
    apps = [
        Cat.fetch_cat(i)
        for i, m in info.get("escorts", {}).items()
        if m == mc and i in gv_ids(report)
    ]
    apps += [
        Cat.fetch_cat(r["id"])
        for r in report["attendance"].get(resident, [])
        if r["role"] == "medicine cat apprentice"
        and str(getattr(Cat.fetch_cat(r["id"]), "mentor", None)) == mc
    ]
    apps = list({str(c.ID): c for c in apps if c}.values())
    if apps:
        text += (
            "<br><br>"
            + escape(", ".join((str(c.name) for c in apps)))
            + " "
            + ("is" if len(apps) == 1 else "are")
            + " allowed to come with you."
        )
    text += "<br><br>The Clans are gathering in the hollow at Fourtrees."
    scene["body_text"] = gv_text(window, (15, 45, 400, 130), text)
    scene["go"] = gv_button(window, (95, 185, 220, 32), "Go to the Gathering!")


def update_delegate_caption(button, bundle, chosen):
    from scripts.cat.cats import Cat
    from scripts.events_module.text_adjust import shorten_text_to_fit

    names = ", ".join(
        str(cat.name)
        for identifier in bundle["ids"]
        if (cat := Cat.fetch_cat(identifier))
    )
    caption = ("[Selected] " if bundle["mentor"] in chosen else "[Add] ") + names
    label = shorten_text_to_fit(
        caption, DELEGATE_BUTTON_WIDTH - 20, 16, font_type="clangen"
    )
    button.set_text(label)
    button.set_tooltip(escape(names) if label != caption else None)


def gv_select_view(game, report):
    info = report["selection"][player_group(report)]
    chosen = set(info["chosen"])
    count = len(info["required"]) + sum(
        (len(b["ids"]) for b in info["bundles"] if b["mentor"] in chosen)
    )
    heading = (
        "<b>"
        + str(count)
        + " / "
        + str(info["capacity"])
        + " cats selected</b><br>Officials and medical escorts are included. Choose additional delegates below. Eligible apprentices attend with their mentors."
    )
    existing = getattr(game, "_gathering_island_scene", None)
    if (
        existing
        and existing.get("phase") == "selection"
        and (existing.get("id") == report["id"])
        and existing.get("selection_elements")
        and existing["window"].alive()
    ):
        existing["selection_heading"].set_text(heading)
        for button, bundle in existing["selection_elements"]:
            update_delegate_caption(button, bundle, chosen)
        return
    gs_close(game)
    window = gv_window((100, 55, 600, 590), "Choose the Gathering delegation")
    scene = {
        "id": report["id"],
        "phase": "selection",
        "window": window,
        "report": report,
        "selection_buttons": {},
    }
    game._gathering_island_scene = scene
    scene["selection_heading"] = gv_text(window, (10, 45, 560, 90), heading)
    scene["selection_elements"] = []
    scene["bundle_buttons"] = {}
    from scripts.ui.elements.modified_scrolling_container import (
        UIModifiedScrollingContainer,
    )
    from scripts.ui.scale import ui_scale, ui_scale_dimensions
    from scripts.game_structure.screen_settings import MANAGER
    import pygame

    panel = UIModifiedScrollingContainer(
        ui_scale(pygame.Rect(10, 140, 560, 320)),
        manager=MANAGER,
        container=window,
        allow_scroll_y=True,
        allow_scroll_x=False,
        should_grow_automatically=False,
    )
    scene["selection_panel"] = panel
    for n, bundle in enumerate(info["bundles"]):
        button = gv_button(panel, (5, n * 46, DELEGATE_BUTTON_WIDTH, 38), "")
        update_delegate_caption(button, bundle, chosen)
        scene["selection_buttons"][id(button)] = bundle["mentor"]
        scene["selection_elements"].append((button, bundle))
        scene["bundle_buttons"][bundle["mentor"]] = button
    panel.set_scrollable_area_dimensions(
        ui_scale_dimensions((545, max(320, len(info["bundles"]) * 46)))
    )
    scene["confirm"] = gv_button(window, (170, 480, 240, 32), "Go to the Gathering!")
    scene["selection_note"] = gv_text(window, (10, 520, 560, 35), DELEGATION_NOTE, True)


def homecoming(game, report, rows):
    from scripts.cat.cats import Cat
    from wilder_worlds_core import feature_ui as ui
    from wilder_worlds_core.name_cards import set_context
    from . import waiting_cats

    row = next((r for r in rows if not r.get("done")), None)
    if row is None:
        return False
    cat = Cat.all_cats.get(row["speaker"])
    target = Cat.all_cats.get(row.get("subject"))
    if cat is None or cat.dead or ("subject" in row and target is None):
        row["done"] = True
        return homecoming(game, report, rows)
    gs_close(game)
    window = gv_window((75, 115, 650, 470), "Back in camp" if not target else "A quiet word")
    scene = dict(id=report["id"], phase="farewell", window=window, report=report,
                 welcome=row, news_buttons={}, expected_clan=game.clan, expected_tick=tick(game))
    game._gathering_island_scene = scene
    # Keep the 50-pixel line art at an even scale so the outline stays one width.
    ui.portrait(window, cat, 265, 51, 100)
    words = waiting_cats.greeting(row, cat, target)
    if row.get("asked"):
        words += "\n\n“Why do you ask?”\n" + waiting_cats.why(row, cat, target)
    if row.get("told"):
        words = waiting_cats.reply(row, cat, target, report)
    panel = ui.panel(window, (16, 167, 598, 169))
    text = ui.text(panel, (9, 7, 576, 151), escape(words).replace("\n", "<br>"))
    scene["body_text"] = text
    set_context(text, [cat, target] if target else [cat], whole=False)
    if not row.get("told"):
        label = "Tell what you saw" if target else "Share the news"
        scene["news_buttons"]["tell"] = gv_button(window, (38, 345, 264, 32), label)
        if target and not row.get("asked"):
            scene["news_buttons"]["why"] = gv_button(window, (324, 345, 264, 32), "Why do you ask?")
    label = "Continue" if row.get("told") else "Keep it to yourself" if target else "Head to bed"
    scene["finish"] = gv_button(window, (195, 386, 240, 32), label)
    save_control(scene)
    return True


def gv_farewell(game, report):
    from .waiting_cats import questions
    if homecoming(game, report, questions(game.clan.your_cat, report)):
        return
    gs_close(game)
    report["phase"] = "farewell"
    window = gv_window((170, 210, 460, 250), "The Gathering ends")
    scene = {
        "id": report["id"],
        "phase": "farewell",
        "window": window,
        "report": report,
    }
    game._gathering_island_scene = scene
    verdict = report.get("hearing_outcome")
    if verdict:
        farewell = (
            "The Clans exchange farewells and head up the slope.<br><br>"
            + escape(verdict)
        )
    else:
        farewell = "Friends exchange farewells and apprentices find their mentors. One by one, the Clans slip away between the oaks. The hollow falls quiet."
    for row in report.get("diplomatic_outcomes", ()):
        farewell += "<br><br>" + escape(row["text"])
    results = []
    if report.get("outcome"):
        results.append(
            "<b>Your part in the Gathering</b><br>" + escape(report["outcome"])
        )
    decisions = [
        row
        for row in report.get("disclosures", ())
        if row["player_choice"] and row["decision"] is not None
    ]
    if decisions:
        lines = [
            (
                "Shared: " + escape(row["text"])
                if row["decision"] == "shared"
                else "Kept private: " + escape(row["label"])
            )
            for row in decisions
        ]
        results.append("<b>Your announcements</b><br>" + "<br><br>".join(lines))
    if results:
        farewell = "<br><br>".join(results) + "<br><br>" + farewell
    scene["body_text"] = gv_text(window, (15, 45, 430, 130), farewell)
    period = "week" if getattr(game, "_ww_weekly_loop_enabled", False) else "moon"
    scene["finish"] = gv_button(
        window, (105, 185, 230, 32), f"Return home - next {period}"
    )
