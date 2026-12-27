"""Shared private visit presentation for both weekly planners."""
from html import escape

from wilder_worlds_core import feature_ui as ui, bond_bars
from wilder_worlds_core.talk_replies import TALK_TOPICS
from . import visit_evening as evening

# Ground anchors are in the existing 300 px location illustrations.
SPOTS = {"ww_sunning_rocks": (113, 237), "ww_lake": (164, 266), "fourtrees": (108, 211),
         "ww_twoleg_place": (192, 238), "ww_waterfall": (114, 274), "ww_deepwood": (142, 270),
         "ww_stepping_stones": (136, 274), "ww_windswept_tree": (120, 253)}
EDGES = {"beach": "ww_sunning_rocks", "mountainous": "ww_sunning_rocks",
         "mountains": "ww_sunning_rocks", "plains": "ww_windswept_tree",
         "wetlands": "ww_lake", "swamp": "ww_lake", "twolegplace": "ww_twoleg_place",
         "city": "ww_twoleg_place", "desert": "ww_windswept_tree"}


def sky(hour, *, backdrop=False):
    import pygame
    canvas = pygame.Surface((106, 38))
    top, bottom = (("#423d66", "#ffa377") if hour == 0 else
                   ("#372e56", "#b7625d") if hour == 1 else
                   ("#303955", "#cf8790") if hour == 7 else
                   ("#729bbb", "#ffe3a3") if hour == 8 else
                   ("#5397ca", "#c2e6ec") if hour == 9 else ("#111632", "#4d6087"))
    for y in range(38):
        pygame.draw.line(canvas, pygame.Color(top).lerp(bottom, y / 37), (0, y), (105, y))
    if backdrop:
        return canvas
    if hour < 8:
        for i in range(22):
            canvas.set_at(((11 + i * 13) % 104, (i * i * 7 + i) % 29), "#d5dfef")
        if hour < 7:
            pygame.draw.circle(canvas, "#ffface", (11 + hour * 13, (28, 21, 16, 11, 12, 19, 26)[hour]), 6)
    if hour == 9:
        pygame.draw.circle(canvas, "#fff5b4", (61, 11), 8)
    elif hour >= 7:
        pygame.draw.circle(canvas, "#ffe2a0", (21, 34 if hour == 7 else 23), 8)
    pygame.draw.polygon(canvas, "#23263a", [(0, 38), (0, 24), (15, 30), (26, 29),
                                            (49, 35), (77, 28), (91, 32), (106, 23), (106, 38)])
    return canvas


def landscape(game, context, hour):
    import pygame
    from scripts.game_structure import image_cache

    place = context["place"]
    key = next((k for k in (place.get("art"), place.get("id")) if k in SPOTS),
               EDGES.get(str(game.clan.biome).lower(), "ww_deepwood"))
    x, y = SPOTS[key]
    picture = pygame.transform.scale(sky(hour, backdrop=True), (300, 146))
    if key == "ww_windswept_tree":
        pygame.draw.rect(picture, "#817749", (0, 106, 300, 40))
    picture.blit(image_cache.load_image(f"resources/images/ww_locations/{key}.png"), (0, 119 - y))
    if key == "ww_deepwood":
        pygame.draw.ellipse(picture, "#485739", (-70, 99, 451, 120))
        pygame.draw.ellipse(picture, "#374834", (66, 106, 175, 27))
    shade = (244, 206, 171) if hour in (0, 8) else (184, 188, 224) if hour in (1, 7) else (136, 158, 210)
    if hour != 9:
        picture.fill(shade, special_flags=pygame.BLEND_RGB_MULT)
    # The pair sits just in front of the Gathering clearing, below the Great Rock.
    return picture, x, 0.92 if key == "fourtrees" else 1.85


def picture(view, rect, surface, cat=None):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from wilder_worlds_core.name_cards import bind_sprite

    box = ui_scale(pygame.Rect(rect))
    widget = UIImage(box, pygame.transform.scale(surface, box.size), manager=MANAGER, container=view.window)
    if cat is None:
        widget.disable()
    else:
        bind_sprite(widget, cat)
    view.widgets.append(widget)
    return widget


def clearing(view, saved, partner):
    import pygame
    from wilder_worlds_core.nest_art import seated_sprite
    player = view.game.clan.your_cat
    date = saved["context"].get("date")
    hour = ({"dawn": 8, "daytime": 9, "dusk": 0, "night": 3 + min(2, len(saved["topics"]))}[saved["period"]]
            if date else evening.hour(saved))
    bg, x, scale = landscape(view.game, saved["context"], hour)
    picture(view, (20, 41, 438, 213), bg)
    edge = 20 + round(438 * x / 300)
    inset = round(2 * scale)
    feet = 244 if saved["context"]["place"].get("id") == "fourtrees" else 215
    view.pair = []
    for cat, right in ((player, False), (partner, True)):
        sprite = seated_sprite(cat, right)
        clip = sprite.get_bounding_rect()
        if not clip:
            continue
        art = sprite.subsurface(clip).copy()
        tint = (255, 240, 225) if hour in (0, 8) else (212, 220, 252)
        if hour != 9:
            art.fill(tint, special_flags=pygame.BLEND_RGB_MULT)
        size = round(clip.width * scale), round(clip.height * scale)
        left = edge - inset if right else edge + inset - size[0]
        rect = pygame.Rect(left, feet - size[1], *size)
        view.pair.append((picture(view, rect, art, cat), rect, art))
    picture(view, (468, 41, 212, 86), sky(hour))
    bars = bond_bars.panel(partner, player, 468, 134, container=view.window,
                           before=saved.get("starting_opinion"))
    if bars is not None:
        view.widgets.append(bars)
    label = escape(str(partner.name) + " · " + saved["context"]["place"]["name"])
    view.text((20, 4, 660, 35), f"<b>{label}</b>", centered=True)
    if date:
        stage = {"arrive": "A date for two", "finish": "One last moment", "completed": "On the way home"}
        words = stage.get(saved["phase"], "Time together")
        view.text((20, 256, 660, 30), f"<b>{saved['period'].capitalize()}</b> · {words}",
                  small=True, centered=True)
        return
    warning = ("You’ll need to leave before nightfall." if saved.get("return_by_night") else
               "You’re almost out of time. Both camps will be waking soon." if hour >= 7 else
               "You’re both losing sleep. Someone may notice your empty nests." if hour >= 5 else
               "You still have time to talk.")
    if saved["phase"] == "completed":
        warning = "It’s time to go home."
    view.text((20, 256, 660, 30), f"<b>{evening.HOURS[hour]}</b> · {warning}", small=True, centered=True)


def draw(view, row, saved):
    from wilder_worlds_core.name_cards import set_context
    phase, context = saved["phase"], saved["context"]
    partner = view.owner.all_cats[context["partner"]]
    view.revision, view.session_revision = row["revision"], saved["revision"]
    met = phase == "conversation" or row.get("meeting", {}).get("met")
    if met:
        clearing(view, saved, partner)
    else:
        ui.visit_scene(view, row, saved, partner)
    top = 285 if met else 170
    buttons = []
    scene = saved.get("scene") or {}
    two_columns = False
    if phase == "completed":
        full = bool(getattr(view, "topics", False))
        body = escape(saved["result"] if full else saved.get("goodbye", saved["result"]))
        if saved.get("goodbye"):
            view.button((20, 592, 225, 33), "Back to goodbye" if full else "Read the whole visit", ("menu", not full))
    elif view.confirm:
        body = ("Head home now?<br><br>You’ll remember what you’ve said so far. This time is already spent."
                if met else "Turn back before you meet?<br><br>You won’t get this time back.")
        buttons = [("Head home" if met else "Turn back", ("choose", "end")), ("Continue the visit", ("keep",))]
        two_columns = True
    elif phase == "approach":
        body = ui.leaving_camp(partner, view.owner.all_cats.get(context["guard"]))
        buttons = [("Leave quietly", ("choose", "quiet"))]
        if context["guard"] is not None:
            buttons.append(("Speak to the guard", ("choose", "ask")))
        if context["can_dismiss"]:
            buttons.append(("Order the guard to bed early", ("choose", "dismiss")))
    elif saved.get("question"):
        question = saved["question"]
        body = escape(question["prompt"])
        buttons = [(question["label"], ("choose", "ask_more")), ("Just listen", ("choose", "topic_listen"))]
    else:
        topics = [(label, ("choose", "topic:" + key)) for key, label in TALK_TOPICS.items()
                  if key not in saved.get("topics", ())]
        prompt = scene["prompt"].format(partner=str(partner.name))
        latest = saved.get("latest")
        menu = getattr(view, "topics", None)
        if saved.get("answered") or (latest if menu is None else menu):
            two_columns = True
            body = escape(latest or "What would you like to ask?")
            buttons = topics
            if not saved.get("answered"):
                buttons.append(("Back to the conversation", ("menu", False)))
        else:
            body = escape(prompt if saved.get("exchange") else saved["departure"] + "\n\n" + prompt)
            buttons = [(answer["label"].strip("“”"), ("choose", "stay:" + answer["id"]))
                       for answer in scene["replies"]]
            if topics and scene["id"] != "pause":
                view.button((20, 592, 225, 33), "Talk about...", ("menu", True))
    if view.notice:
        body = escape(view.notice) + "<br><br>" + body
    count = (len(buttons) + 1) // 2 if two_columns else len(buttons)
    bottom = 581 - count * 39
    area = ui.panel(view.window, (20, top, 660, bottom - top))
    view.details = ui.text(area, (12, 5, 634, bottom - top - 10), body.replace("\n", "<br>"))
    view.widgets.extend((area, view.details))
    litter = [view.owner.all_cats[key] for key in scene.get("kit_ids", ()) if key in view.owner.all_cats]
    set_context(view.details, [partner, *litter], whole=False)
    for i, (label, action) in enumerate(buttons):
        x, y, width = (20 + 335 * (i % 2), i // 2, 325) if two_columns else (20, i, 660)
        view.button((x, bottom + 5 + y * 39, width, 34), label, action)
    if not view.confirm and phase != "completed":
        view.button((253, 592, 194, 33), "Head home" if met else "Turn back", ("end",))
    view.button((530, 592, 150, 33), "Close" if phase == "completed" else "Pause visit", ("close",))
    ui.focus(view.actions, None, fallback=("close",))
