"""Temporary poses, seasonal bedding and owned toys in dens and on profiles."""
from copy import copy
from html import escape

from .cosmetic_inventory import nest_items
from .services import skill_paths


def bedding(game, size):
    import pygame
    from scripts.cat.sprites.display_sprites import sprites

    art = sprites.get_platform(game.clan.biome, game.clan.current_season, True, None)
    return pygame.transform.scale(art.subsurface(art.get_bounding_rect()), size)


def decorate(moss, occupants, scale, *, apprentice=False):
    """Use adult art pixels at the parent's scale. Find clear moss near each owner."""
    import pygame
    from scripts.cat.sprites.display_sprites import generate_sprite

    toys = [(kit, box, item) for kit, _, box in occupants if apprentice or kit.moons < 6
            for item in nest_items(kit)]
    if not toys:
        return
    free = pygame.mask.from_surface(moss)
    for _, sprite, box in occupants:
        free.erase(pygame.mask.from_surface(sprite), box.topleft)
    for kit, box, item in toys:
        art = generate_sprite(kit, life_state="adult", disable_sick_sprite=True,
                              only_accessory=True, accessory_to_render=item)
        bounds = art.get_bounding_rect()
        if not bounds:
            continue
        size = (round(bounds.width * scale), round(bounds.height * scale))
        icon = pygame.transform.scale(art.subsurface(bounds), size)
        shape = pygame.mask.from_surface(icon)
        # Keep oversized items behind the family if no totally clear patch exists.
        def cost(pos):
            x, y = pos
            dx = x + size[0] // 2 - box.centerx
            dy = y + size[1] // 2 - box.bottom
            return -free.overlap_area(shape, pos), dx * dx + dy * dy

        step = max(2, round(scale))
        spots = ((x, y) for y in range(0, moss.get_height() - size[1] + 1, step)
                 for x in range(0, moss.get_width() - size[0] + 1, step))
        spot = min(spots, key=cost, default=icon.get_rect(center=moss.get_rect().center).topleft)
        moss.blit(icon, spot)
        free.erase(shape, spot)


def profile(screen, game):
    from .childhood import young

    cat = screen.the_cat
    background = screen.profile_elements.get("backgrounds")
    if not background or not young(cat):
        return

    import pygame
    from scripts.cat.sprites.display_sprites import sprites

    portrait = screen.profile_elements["cat_image"]
    width, height = background.rect.size
    box = portrait.rect.move(-background.rect.x, -background.rect.y)
    paws = portrait.image.get_bounding_rect().bottom + box.top
    moss = bedding(game, (width * 9 // 10, height // 2))
    bed = moss.get_rect(center=(width // 2, min(height * 11 // 20, paws - height // 9)))
    box.move_ip(-bed.x, -bed.y)
    decorate(moss, [(cat, portrait.image, box)], box.width / sprites.size)
    layer = pygame.Surface((width, height), pygame.SRCALPHA)
    layer.blit(moss, bed)
    background.set_image(layer)


def seated_cat(cat, face_left):
    """Project a sitting pose without changing the cat or its cached sprite."""
    guest = copy(cat)
    guest.pelt = copy(cat.pelt)
    # The long-haired sitting pose looks left. The short-haired one looks right.
    long_fur = cat.pelt.length == "long"
    pose = "adult_long0" if long_fur else "adult_short1"
    guest.pelt.cat_sprites = dict(cat.pelt.cat_sprites, adult=pose, newborn=pose)
    guest.pelt.reverse = face_left != long_fur
    guest.pelt.paralyzed = False
    return guest


def seated_sprite(cat, left):
    from scripts.cat.sprites.display_sprites import generate_sprite

    if cat.pelt.paralyzed or cat.moons < 6:
        return cat.sprite
    return generate_sprite(seated_cat(cat, left), life_state="adult", disable_sick_sprite=True)


def litter_label(kits, adults, owner):
    from .kit_care import _parent_ids

    known = set(_parent_ids(kits[0]))
    for child in kits[1:]:
        known.intersection_update(_parent_ids(child))
    parents = [cat for uid in known if (cat := owner.all_cats.get(uid)) and not cat.faded]
    parents.sort(key=lambda c: (c.gender != "female", c.ID))
    if parents:
        return " and ".join(escape(str(c.name)) for c in parents[:2]) + "’s litter", parents[:2]
    if adults:
        return "In " + escape(str(adults[0].name)) + "’s care", adults[:1]
    return "A litter of " + str(len(kits)) if len(kits) > 1 else "A kit in the nursery", []


def resting(cat):
    from scripts.cat.sprites.display_sprites import generate_sprite

    preview = copy(cat)
    preview.pelt = copy(cat.pelt)
    pose = "sick_young0" if cat.moons < 6 else "sick_adult0"
    preview.pelt.cat_sprites = {**cat.pelt.cat_sprites, cat.age: pose}
    return generate_sprite(preview, disable_sick_sprite=True)


def positions(kits, carer, *, visitor=False):
    """Offsets from the moss centre. The resting adult's chin is on the right."""
    side = -1 if carer and carer.pelt.reverse else 1
    behind = [(-61, -48), (90, -57)] if carer else []
    outside = [(-125, 36), (125, 35)]
    inside = [(-29, 21), (-78, 13), (17, 39), (67, 38), (-112, -25),
              (-65, -40), (115, 37), (116, -7), (89, -55), (-118, 49)]
    if visitor:
        behind = behind[:1]
        inside = inside[:7]
    if not carer:
        inside[:4] = [(0, -12), (-48, -8), (48, -7), (-8, 32)]
    special = {}
    for i, kit in enumerate(kits):
        trait = str(kit.personality.trait).lower()
        mobile = kit.moons > 0 and not kit.not_working() and not kit.pelt.paralyzed
        if mobile and outside and (trait in ("rebellious", "independent", "unruly")
                                   or (trait in ("impulsive", "fearless") and kit.personality.lawfulness < 5)):
            x, y = outside.pop(0)
            special[i] = (x, y, False)
        elif (mobile and behind and (len(kits) >= 4 or len(behind) == 2)
              and (trait in ("daydreamer", "shy", "skittish", "secretive")
                   or skill_paths(kit) & {"EXPLORER", "WANDERER", "AMBUSHER", "STEALTH"})):
            x, y = behind.pop(0)
            special[i] = (x, y, True)
    available = iter((u, v, False) for u, v in inside
                     if all(abs(u - x) >= 38 or abs(v - y) >= 38 for x, y, _ in special.values()))
    for i, kit in enumerate(kits):
        x, y, back = special[i] if i in special else next(available)
        yield kit, side * x, y, back


def placer(window, panel):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from .name_cards import bind_sprite

    def place(picture, box, cat=None):
        rect = ui_scale(box)
        image = UIImage(rect, pygame.transform.scale(picture, rect.size), manager=MANAGER, container=panel)
        if cat is not None:
            bind_sprite(image, cat)
            # Transparent corners of a curled parent should not intercept a kit's card.
            hit = image.hover_point
            mask = pygame.mask.from_surface(image.image)
            image.hover_point = lambda x, y: (hit(x, y) and image.rect.collidepoint(x, y)
                                               and mask.get_at((int(x - image.rect.x), int(y - image.rect.y))))
        else:
            image.disable()
        window.widgets.append(image)

    return place


def nest_bond(a, b):
    """Prefer mutual friendships, close littermates and welcome crushes."""
    from .kit_care import _parent_ids

    ab, ba = a.relationships.get(b.ID), b.relationships.get(a.ID)
    if not ab or not ba or min(ab.like, ba.like, ab.trust, ba.trust) < 0:
        return 0
    affection = min(ab.like, ba.like)
    trust = min(ab.trust, ba.trust)
    crush = max(getattr(ab, "romance", 0), getattr(ba, "romance", 0))
    if affection < 12:
        return 0
    litter = (a.history.beginning or {}).get("ww_litter_news") or {}
    siblings = (b.ID in litter.get("members", ()) if isinstance(litter, dict) and litter.get("members")
                else a.moons == b.moons and bool(_parent_ids(a).keys() & _parent_ids(b).keys()))
    if not (affection >= 50 or affection >= 35 and trust >= 35
            or siblings and affection + trust >= 35 or not siblings and crush >= 20):
        return 0
    return affection + trust + (20 if siblings else min(crush, 35))


def apprentice_rows(cats):
    """Seat pairs together before paging, retaining the player's place on page one."""
    pairs = sorted(((nest_bond(a, b), i, j) for i, a in enumerate(cats)
                    for j, b in enumerate(cats) if i < j), key=lambda row: -row[0])
    links = {}
    for score, i, j in pairs:
        if score and i not in links and j not in links:
            links[i], links[j] = j, i
    groups = [[cat, cats[links[i]]] if i in links else [cat]
              for i, cat in enumerate(cats) if i <= links.get(i, i)]
    rows = []
    while groups:
        row = []
        while len(row) < 4 and groups:
            index = next((i for i, group in enumerate(groups) if len(group) + len(row) <= 4), None)
            if index is None:
                break
            row.extend(groups.pop(index))
        rows.append(row)
    return rows


def apprentices(window, panel, rows, *, isolation=False):
    import pygame
    from scripts.cat.sprites.display_sprites import sprites
    from . import feature_ui as ui
    from .name_cards import set_context

    place = placer(window, panel)
    plain = bedding(window.game, (133, 67))
    for r, row in enumerate(rows):
        cy = 88 + 71 * (3 - len(rows)) + r * 142
        centers = [round(325 + 156 * (i - (len(row) - 1) / 2)) for i in range(len(row))]
        bonds = [] if isolation else [(nest_bond(a, b), i) for i, (a, b) in enumerate(zip(row, row[1:]))]
        paired = set()
        for score, i in sorted(bonds, key=lambda item: -item[0]):
            if score and not paired.intersection((i, i + 1)):
                centers[i] += 21
                centers[i + 1] -= 21
                paired.update((i, i + 1))
        for cat, cx in zip(row, centers):
            moss = plain.copy()
            bed = moss.get_rect(center=(cx, cy))
            scale = 91 / sprites.size
            portrait = pygame.transform.scale(cat.sprite, (91, 91))
            bounds = portrait.get_bounding_rect()
            box = portrait.get_rect()
            box.move_ip(moss.get_width() // 2 - bounds.centerx, 39 - bounds.bottom)
            if not isolation:
                decorate(moss, [(cat, portrait, box)], scale, apprentice=True)
            place(moss, bed)
            place(portrait, box.move(bed.topleft), cat)
            label = ui.text(panel, (cx - 57, cy + 34, 114, 34),
                            escape(ui.fitted(cat.name, 110)), small=True, centered=True)
            set_context(label, (cat,))
            window.widgets.append(label)


def nursery_slots(families):
    """Keep a double nest in one row, including at a page break."""
    slots = []
    for family in families:
        wide = sum(c.moons < 6 for c in family) > 10
        if wide and len(slots) % 2:
            slots.append(None)
        slots.append(family)
        if wide:
            slots.append(family)
    return slots


def joined_nest(plain):
    import pygame
    moss = pygame.Surface((513, plain.get_height()), pygame.SRCALPHA)
    moss.blit(plain, (0, 0))
    moss.blit(plain, (moss.get_width() - plain.get_width(), 0))
    return moss


def large_litter(kits, carer):
    """Keep faces clear of the front row. Leave the middle free for the tiniest kits."""
    side = -1 if carer and carer.pelt.reverse else 1
    spots = [(-139, 24), (98, 37), (-87, 39), (148, 31), (-186, 10), (45, 25),
             (-38, 21), (186, -8), (-185, -42), (33, -29), (-28, -32),
             (198, 39), (-231, 37), (181, -55), (-232, -15), (230, -16)]
    scale = 1.75
    if len(kits) > len(spots):
        # Oversized custom litters can take several rows in front of the adults.
        from math import ceil
        columns = max(12, ceil((len(kits) * 8) ** .5))
        rows = ceil(len(kits) / columns)
        scale = min(470 / columns, 49 / rows) / 29
        spots = [(round((i % columns - (columns - 1) / 2) * 480 / columns),
                  round(14 + (i // columns + .5) * 51 / rows)) for i in range(len(kits))]
    return scale, [(kit, side * x, y, False) for kit, (x, y) in zip(kits, spots)]


def nursery(window, panel, families):
    import pygame
    from . import feature_ui as ui
    from .name_cards import set_context

    place = placer(window, panel)

    def portrait(cat, art, x, y):
        # A curled adult has the same art scale as a sitting visitor.
        bounds = art.get_bounding_rect()
        scale = adult_scale if cat.moons >= 12 else kit_scale
        size = (round(bounds.width * scale), round(bounds.height * scale))
        sprite = pygame.transform.scale(art.subsurface(bounds), size)
        people.append((cat, sprite, sprite.get_rect(center=(x + bed.width // 2, y + 68))))

    adult_scale = 2.4
    plain = bedding(window.game, (275, 137))
    for slot in range(4):
        cx, cy = 168 + 311 * (slot % 2), 98 + 219 * (slot // 2)
        bed = plain.get_rect(center=(cx, cy))
        if slot >= len(families) or families[slot] is None:
            place(plain, bed)
            continue
        family = families[slot]
        if slot % 2 and families[slot - 1] is family:
            continue
        adults = [cat for cat in family if cat.moons >= 12]
        carer = adults[0] if adults else None
        kits = [cat for cat in family if cat.moons < 6]
        wide = len(kits) > 10
        side = -1 if carer and carer.pelt.reverse else 1
        if wide:
            cx = 324
            moss = joined_nest(plain)
            bed = moss.get_rect(center=(cx, cy))
            kit_scale, spots = large_litter(kits, carer)
        else:
            moss = plain.copy()
            kit_scale = 1.8 if len(kits) <= 7 else 1.55
            spots = list(positions(kits, carer, visitor=len(adults) > 1))
        people = []
        if len(adults) > 1:
            right = not carer.pelt.reverse
            portrait(adults[1], seated_sprite(adults[1], right), side * (108 if wide else 91), -28)
        for kit, x, y, behind in spots:
            if behind:
                portrait(kit, kit.sprite, x, y)
        if carer:
            portrait(carer, resting(carer), -105 * side if wide else 0, -17)
        for i, (kit, x, y, behind) in enumerate(spots):
            if not behind:
                curled = kit.moons and abs(x) < 105 and i % 2
                portrait(kit, resting(kit) if curled else kit.sprite, x, y)
        decorate(moss, people, adult_scale)
        place(moss, bed)
        for cat, sprite, box in people:
            place(sprite, box.move(bed.topleft), cat)
        names, named = litter_label(kits, adults, window.owner)
        if wide:
            names += f" · {len(kits)} kits, two nests and definitely no more room"
        half = 290 if wide else 148
        label = ui.text(panel, (cx - half, cy + 68, half * 2, 55), names, small=True, centered=True)
        if named:
            set_context(label, named)
        window.widgets.append(label)
