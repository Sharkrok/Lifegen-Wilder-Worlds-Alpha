CAMP_AREAS = (
    "nursery",
    "leader",
    "elder",
    "medicine",
    "apprentice",
    "clearing",
    "warrior",
)
SPRITE_SIZE = (50, 50)
SEAT_OFFSET = 15


MOUNTAIN_CAMP_5 = {
    "nursery": (
        (495, 255),
        (507, 290),
        (540, 264),
        (537, 311),
        (574, 314),
        (609, 309),
        (649, 307),
        (686, 292),
        (683, 255),
        (653, 235),
        (605, 215),
    ),
    "leader": (
        (303, 229),
        (332, 219),
        (353, 226),
        (378, 232),
        (409, 235),
        (444, 227),
        (470, 224),
        (484, 249),
        (446, 255),
        (348, 240),
        (385, 240),
    ),
    "elder": (
        (456, 456),
        (490, 467),
        (477, 501),
        (482, 542),
        (451, 567),
        (412, 582),
        (375, 571),
        (401, 510),
        (365, 518),
        (402, 540),
        (437, 541),
        (465, 520),
    ),
    "medicine": (
        (45, 215),
        (82, 207),
        (122, 204),
        (156, 205),
        (195, 214),
        (202, 254),
        (169, 271),
        (129, 273),
        (88, 264),
        (65, 247),
        (211, 279),
        (225, 232),
    ),
    "apprentice": (
        (28, 399),
        (25, 435),
        (42, 468),
        (71, 495),
        (113, 497),
        (139, 479),
        (163, 458),
        (152, 515),
        (53, 518),
        (90, 530),
        (122, 527),
        (77, 436),
        (117, 437),
        (152, 441),
        (179, 434),
    ),
    "clearing": (
        (287, 290),
        (303, 275),
        (466, 286),
        (486, 320),
        (484, 362),
        (450, 397),
        (411, 398),
        (372, 397),
        (331, 385),
        (292, 370),
        (282, 338),
        (319, 350),
        (340, 328),
        (421, 326),
        (456, 329),
        (382, 323),
    ),
    "warrior": (
        (503, 408),
        (538, 405),
        (530, 450),
        (571, 459),
        (603, 463),
        (523, 487),
        (560, 492),
        (600, 493),
        (517, 524),
        (551, 528),
        (586, 535),
        (620, 534),
        (697, 531),
        (530, 561),
        (553, 555),
    ),
}


def _distance(first, second):
    return (first[0] - second[0]) ** 2 + (first[1] - second[1]) ** 2


def _camp_seats(layout, layout_name):
    authored, overflow, area_by_anchor = {}, {}, {}
    for area in CAMP_AREAS:
        seats, nearby = set(), set()
        positions = layout.get(area + " place", ())
        for raw_anchor, offsets in positions:
            anchor = x, y = tuple(raw_anchor)
            area_by_anchor.setdefault(anchor, area)
            seats.add((anchor, anchor))
            shifted_y = y + SEAT_OFFSET if "y" in offsets else y
            if "y" in offsets:
                seats.add(((x, shifted_y), anchor))
            if "x" in offsets:
                seats.update(
                    ((x + dx, shifted_y), anchor) for dx in (-SEAT_OFFSET, SEAT_OFFSET)
                )
            if layout_name != "Mountainouscamp5":
                for dx in range(-45, 46, SEAT_OFFSET):
                    for dy in range(0, 46, SEAT_OFFSET):
                        if dx * dx + dy * dy <= 45 * 45:
                            nearby.add(((x + dx, y + dy), anchor))
        if layout_name == "Mountainouscamp5":
            anchors = [tuple(anchor) for anchor, _ in positions]
            for point in MOUNTAIN_CAMP_5[area]:
                anchor = min(anchors, key=lambda candidate: _distance(point, candidate))
                nearby.add((point, anchor))
        authored[area] = seats
        overflow[area] = nearby - seats
    return authored, overflow, area_by_anchor


def _nearest(seats, point):
    return sorted(seats, key=lambda seat: (_distance(seat[0], point), seat))


def _overflow_seats(anchors, radius=75):

    spots = {}
    upward_reach = radius // 30 * 10 + 5
    for anchor in sorted(anchors):
        for dx in range(-radius, radius + 1, 10):
            for dy in range(-upward_reach, radius + 1, 10):
                point = anchor[0] + dx, anchor[1] + dy
                if _distance(point, anchor) <= radius**2:
                    previous = spots.get(point)
                    if previous is None or _distance(point, anchor) < _distance(
                        point, previous
                    ):
                        spots[point] = anchor
    return spots.items()


def shortcut_rects(game):
    from .hearing_jurisdiction import current_group

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capabilities = runtime.capabilities if runtime is not None else ()
    shortcuts = {"weather": (25, 25, 162, 96)}
    if ("the-warriors-path.weekly-activities" in capabilities
            and current_group(game.clan.your_cat, game.clan) is not None
            and game.clan.your_cat.moons >= 6):
        shortcuts["activities"] = (25, 603, 155, 28)
    elif ("interwoven-fates.weekly-meeting-options" in capabilities
            and game.clan.your_cat.moons >= 6
            and current_group(game.clan.your_cat, game.clan) is not None):
        shortcuts["private_visits"] = (25, 603, 155, 28)
    return shortcuts


def fixed_controls(screen):

    from scripts.screens.screens_core import screens_core

    for widget in screen.menu_buttons.values():
        button = getattr(widget, "parent_button", widget)
        if button.visible:
            yield button
    yield screen.save_button.unsaved_state
    if screens_core.version_number is not None and screens_core.version_number.visible:
        yield screens_core.version_number


def _home_area(cat):
    from scripts.cat.enums import CatRank

    rank = cat.status.rank
    if rank in (CatRank.NEWBORN, CatRank.KITTEN, CatRank.QUEEN):
        return "nursery"
    if rank.is_any_apprentice_rank():
        return "apprentice"
    if rank == CatRank.WARRIOR:
        return "warrior"
    if rank == CatRank.ELDER:
        return "elder"
    if rank.is_any_medicine_rank():
        return "medicine"
    if cat.status.is_leader:
        return "leader"
    return "clearing"


def active_duty(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.duty-active"
    if runtime is not None and key in runtime.capabilities:
        return runtime.get(key)
    return None


def separate(screen, layout_name, den_labels):
    import pygame
    from scripts.game_structure import game, screen_settings
    from scripts.game_structure.game import game_setting_get
    from scripts.ui.scale import ui_scale, ui_scale_value

    bounds = screen.game_bgs[screen.active_bg].get_rect()
    occupied = pygame.Mask(bounds.size)

    dx, dy = screen_settings.offset
    weather = ui_scale(pygame.Rect(shortcut_rects(game)["weather"])).move(dx, dy)
    gap = ui_scale_value(8)
    for label in den_labels:
        rect = label.get_abs_rect()
        if not rect.colliderect(weather):
            continue
        shifted = rect.copy()
        shifted.top = weather.bottom + gap
        others = [other.get_abs_rect() for other in den_labels if other is not label]
        while collisions := [other for other in others if shifted.colliderect(other)]:
            shifted.top = max(other.bottom for other in collisions) + gap
        position = label.get_relative_rect().move(0, shifted.top - rect.top).topleft
        label.set_relative_position(position)
    for widget in (*den_labels, *fixed_controls(screen)):
        rect = widget.get_abs_rect().move(-dx, -dy)
        occupied.draw(pygame.Mask(rect.size, fill=True), rect.topleft)
    for coords in shortcut_rects(game).values():
        rect = ui_scale(pygame.Rect(coords))
        occupied.draw(pygame.Mask(rect.size, fill=True), rect.topleft)
    size = ui_scale(pygame.Rect((0, 0), SPRITE_SIZE)).size
    antialias = not game_setting_get("no sprite antialiasing")
    authored, overflow, area_by_anchor = _camp_seats(screen.layout, layout_name)
    all_authored = set().union(*authored.values())
    all_overflow = set().union(*overflow.values())

    overflow_bounds = ui_scale(pygame.Rect(0, 95, 800, 545))
    reserve = {}
    clan_camp = game.clan.your_cat.status.group.is_any_clan_group()
    duty = active_duty(game) if clan_camp else None

    def available(rect, mask, padding):
        return (
            bounds.contains(rect)
            and occupied.overlap(mask, (rect.x - padding, rect.y - padding)) is None
        )

    pending = []
    for cat in screen.cats_in_camp:
        preferred = tuple(cat.placement)
        sprite = cat.sprite
        scale = (
            pygame.transform.smoothscale
            if antialias and size[0] <= ui_scale_value(sprite.get_height())
            else pygame.transform.scale
        )

        visible = pygame.mask.from_surface(
            scale(sprite.premul_alpha(), size), threshold=63
        )
        click_mask = cat.sprite_mask
        padding = 0
        if click_mask is not None:
            padding = (click_mask.get_size()[0] - size[0]) // 2
            mask = click_mask.copy()
            mask.draw(visible, (padding, padding))
        else:
            mask = visible

        rect = ui_scale(pygame.Rect(preferred, SPRITE_SIZE))
        current = area_by_anchor.get(tuple(screen.taken_spaces[cat.ID]))
        area = _home_area(cat) if clan_camp else current
        if current == "medicine" and duty and duty(cat, game):
            area = current
        if current == area and available(rect, mask, padding):
            occupied.draw(mask, (rect.x - padding, rect.y - padding))
        else:
            pending.append((cat, preferred, mask, padding, area))

    for cat, preferred, mask, padding, area in pending:
        local_seats = authored.get(area, set())
        local_overflow = overflow.get(area, set())

        # A full den can spill into the clearing, but never into another den.
        fallback = "clearing" if clan_camp else None
        options = [
            (local_seats, bounds),
            (local_overflow, overflow_bounds),
        ]
        if area != "clearing" or not clan_camp:
            options.extend((
                (authored.get(fallback, all_authored), bounds),
                (overflow.get(fallback, all_overflow), overflow_bounds),
            ))
        placement = None

        def find(seats, limits):
            for candidate, candidate_anchor in _nearest(seats, preferred):
                if clan_camp and area_by_anchor.get(candidate_anchor) not in (area, "clearing"):
                    continue
                candidate_rect = ui_scale(pygame.Rect(candidate, SPRITE_SIZE))
                if limits.contains(candidate_rect) and available(
                    candidate_rect, mask, padding
                ):
                    return candidate, candidate_anchor, candidate_rect
            return None

        for seats, limits in options:
            placement = find(seats, limits)
            if placement is not None:
                break
        for radius in (75, 125):
            if placement is not None:
                break
            if radius not in reserve:
                reserve[radius] = tuple(_overflow_seats(area_by_anchor, radius))
            placement = find(reserve[radius], overflow_bounds)
        if placement is None:
            screen.taken_spaces.pop(cat.ID, None)
            continue
        position, anchor, rect = placement
        cat.placement = position
        screen.taken_spaces[cat.ID] = anchor
        occupied.draw(mask, (rect.x - padding, rect.y - padding))

    # A visitor uses leftover space. Never displace a Clanmate or cover a control.
    screen._spirit_seat = None
    from .spirit_visits import senses
    if clan_camp and senses(game.clan.your_cat):
        footprint = pygame.Mask(size, fill=True)
        for point, _ in sorted(all_authored | all_overflow):
            rect = ui_scale(pygame.Rect(point, SPRITE_SIZE))
            if overflow_bounds.contains(rect) and available(rect, footprint, 0):
                screen._spirit_seat = (*point, *SPRITE_SIZE)
                break
