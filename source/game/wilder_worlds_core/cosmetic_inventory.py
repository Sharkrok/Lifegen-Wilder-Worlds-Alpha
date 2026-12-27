"""Convert supported accessory IDs and retain unavailable items without rendering them."""
from copy import deepcopy

KEY = 'ww_unavailable_cosmetics'
CATALOGUE_KEY = 'ww_wardrobe_catalogue'
NEST_KEY = 'ww_nest_keepsakes'


KIT_LEAVES = frozenset(("MINTLEAF", "SINGULARCLOVER"))


def nursery_age(cat):
    moons = getattr(cat, "moons", None)
    if moons is not None and moons < 6:
        return "newborn" if moons <= 0 else "kitten"
    role = str(getattr(getattr(cat, "status", None), "rank", ""))
    return role if role in ("kitten", "newborn") else None


def can_wear(stage, item):
    return stage not in ("newborn", "kitten") or (stage == "kitten" and item in KIT_LEAVES)


def put_aside(cat, *, starting=False):
    """Keep ownership even when an outfit is too big for its wearer."""
    pelt = getattr(cat, "pelt", None)
    stage = nursery_age(cat)
    if not stage or not pelt or not getattr(pelt, "accessory", ()):
        return
    owned = ensure_owned(cat)
    saved = [item for item in pelt.accessory if starting or not can_wear(stage, item)]
    if not saved:
        return
    pelt.accessory = tuple(item for item in pelt.accessory if item not in saved)
    cat._ww_wardrobe_borrowed = tuple(i for i in borrowed_items(cat) if i in pelt.accessory)
    pelt.rebuild_sprite = True
    if not nest_items(cat):
        first = next((i for i in saved if i in owned), None)
        if first is not None:
            cat._ww_nest = (first,)


def nest_capacity(cat):
    from .services import rank

    # An early apprentice has moved dens but still wears a kit-sized outfit.
    role = rank(cat) if getattr(cat, "status", None) else ""
    if role.endswith("apprentice"):
        return 2
    if nursery_age(cat):
        return 1
    if role in ("loner", "rogue", "kittypet") and getattr(cat, "moons", 12) < 12:
        return 2
    return 6 if role == "leader" else 3


def nest_items(cat):
    """The display points at owned items. Gifts and worn pieces leave the nest."""
    saved = getattr(cat, "_ww_nest", ())
    if not saved:
        return ()
    pelt = getattr(cat, "pelt", None)
    if pelt is None:
        # Faded cats have no inventory to render, but keep their saved references.
        return tuple(saved)
    usable = set(pelt.inventory or ()).difference(pelt.accessory or ())
    return tuple(item for item in saved if item in usable)[:nest_capacity(cat)]


def toggle_keepsake(cat, item):
    shown = nest_items(cat)
    if item in shown:
        cat._ww_nest = tuple(value for value in shown if value != item)
    elif (item in cat.pelt.inventory and item not in cat.pelt.accessory
          and len(shown) < nest_capacity(cat)):
        cat._ww_nest = (*shown, item)
    else:
        return False
    return True



def _items(value):
    if not isinstance(value, (list, tuple)) or any(not isinstance(item, str) or not item for item in value):
        raise ValueError('Malformed saved accessory inventory')
    return list(dict.fromkeys(value))


def _record(value):
    if (not isinstance(value, dict) or set(value) != {'schema', 'inventory', 'accessory'}
            or type(value['schema']) is not int or value['schema'] != 1):
        raise ValueError('Unsupported unavailable cosmetic record; preserve this save for a newer version')
    return dict(schema=1, inventory=_items(value['inventory']), accessory=_items(value['accessory']))


def _catalogue_record(value):
    if (not isinstance(value, dict) or set(value) != {"schema", "enabled", "borrowed"}
            or type(value["schema"]) is not int or value["schema"] != 1
            or type(value["enabled"]) is not bool):
        raise ValueError("Unsupported wardrobe catalogue record")
    return dict(schema=1, enabled=value["enabled"], borrowed=_items(value["borrowed"]))


def individual_access(cat):
    return getattr(cat, "_ww_wardrobe_all", False) is True


def full_access(cat, global_enabled=None):
    if global_enabled is None:
        from scripts.clan_package.settings import get_clan_setting
        global_enabled = bool(get_clan_setting("all accessories"))
    return individual_access(cat) or global_enabled


def catalogue():
    from scripts.cat.pelts import Pelt
    from scripts.game_structure.game import game_setting_get

    values = Pelt.all_lifegen_accessories if game_setting_get("lifegen_sprite_changes") else Pelt.all_clangen_accessories
    return list(dict.fromkeys(values))


def borrowed_items(cat):
    return tuple(getattr(cat, "_ww_wardrobe_borrowed", ()))


def ensure_owned(cat):
    """Maintain legacy ownership of ordinary worn items, excluding temporary catalogue items."""
    pelt = cat.pelt
    borrowed = set(borrowed_items(cat))
    for item in pelt.accessory:
        if item not in borrowed and item not in pelt.inventory:
            pelt.inventory.append(item)
    return pelt.inventory


def reconcile(cat, global_enabled=None):
    """Release temporary equipment when the applicable catalogue access is turned off."""
    pelt = getattr(cat, "pelt", None)
    if pelt is None or not hasattr(pelt, "inventory"):
        return
    put_aside(cat)
    temporary = set(borrowed_items(cat)) - set(pelt.inventory)
    if not temporary:
        cat._ww_wardrobe_borrowed = ()
        return
    allowed = set(catalogue()) if full_access(cat, global_enabled) else set()
    worn = tuple(item for item in pelt.accessory if item not in temporary or item in allowed)
    if worn != tuple(pelt.accessory):
        pelt.accessory = worn
        pelt.rebuild_sprite = True
    cat._ww_wardrobe_borrowed = tuple(item for item in worn if item in temporary)


def available(cat):
    reconcile(cat)
    owned = ensure_owned(cat)
    supported = catalogue()
    return supported if full_access(cat) else [item for item in owned if item in supported]


def set_equipped(cat, worn):
    """Change worn items without adding catalogue-only choices to the owned inventory."""
    ensure_owned(cat)
    pelt = cat.pelt
    permitted = set(pelt.inventory)
    if full_access(cat):
        permitted.update(catalogue())
    if any(not can_wear(nursery_age(cat), item) for item in worn):
        raise ValueError("Keep this in the nest until apprenticeship.")
    if any(item not in permitted for item in worn):
        raise ValueError("This accessory is unavailable for the cat.")
    pelt.accessory = tuple(worn)
    if getattr(cat, "_ww_nest", ()):
        cat._ww_nest = nest_items(cat)
    cat._ww_wardrobe_borrowed = tuple(item for item in worn if item not in pelt.inventory)
    pelt.rebuild_sprite = True


def set_individual_access(cat, enabled):
    cat._ww_wardrobe_all = bool(enabled)
    reconcile(cat)
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def reconcile_clan(global_enabled=None, *, mark_changed=False):
    from scripts.cat.cats import Cat

    for cat in Cat.all_cats.values():
        reconcile(cat, global_enabled)
    if mark_changed:
        from scripts.game_structure.game.switches import Switch, switch_set_value
        switch_set_value(Switch.saved_clan, False)


def prepare(row, available, aliases):
    """Update one detached load row only after every value has been validated.

    Unavailable items remain in a versioned save record. They are never inserted
    into native sprite controls. Reappearing assets return to inventory without
    silently changing the cat's currently equipped accessories.
    """
    supported = frozenset(available)
    retained = _record(row[KEY]) if KEY in row else dict(schema=1, inventory=[], accessory=[])
    worn = _items(row.get('accessories', row.get('accessory', [])))
    access = (_catalogue_record(row[CATALOGUE_KEY]) if CATALOGUE_KEY in row
              else dict(schema=1, enabled=False, borrowed=[]))
    borrowed = set(access["borrowed"])
    inventory = _items(row.get('inventory', [item for item in worn if item not in borrowed]))
    converted_aliases = dict(aliases)
    # The native legacy converter emits an ID absent from both native catalogs.
    converted_aliases.update({'LUNA MOTH': 'LUNAR MOTH', 'SMALL LUNA': 'LUNAR MOTH',
                              'LARGE LUNA': 'LUNAR MOTH'})

    def resolve(item):
        seen = set()
        while item in converted_aliases:
            if item in seen:
                raise ValueError('Cyclic accessory conversion')
            seen.add(item)
            item = converted_aliases[item]
            if not isinstance(item, str) or not item:
                raise ValueError('Accessory conversion would discard a saved item')
        return item

    active_inventory, unavailable_inventory, unavailable_worn = [], [], []
    for item in inventory + [item for item in worn if item not in borrowed] + retained['inventory'] + retained['accessory']:
        current = resolve(item)
        target = active_inventory if current in supported else unavailable_inventory
        if current not in target:
            target.append(current)
    active_worn = []
    for item in worn:
        current = resolve(item)
        if current not in supported and item in borrowed and item not in inventory:
            continue
        target = active_worn if current in supported else unavailable_worn
        if current not in target:
            target.append(current)
    # Retain the old equipment information for inspection, without re-equipping.
    for item in retained['accessory']:
        current = resolve(item)
        if current not in supported and current not in unavailable_worn:
            unavailable_worn.append(current)
    result = dict(schema=1, inventory=unavailable_inventory, accessory=unavailable_worn)
    row['inventory'], row['accessory'] = active_inventory, active_worn
    row.pop('accessories', None)
    borrowed_resolved = {resolve(item) for item in borrowed}
    access["borrowed"] = [item for item in active_worn if item in borrowed_resolved and item not in active_inventory]
    if access["enabled"] or access["borrowed"]:
        row[CATALOGUE_KEY] = access
    else:
        row.pop(CATALOGUE_KEY, None)
    if result['inventory'] or result['accessory']:
        row[KEY] = result
    else:
        row.pop(KEY, None)


def restore(cat, row):
    cat._ww_unavailable_cosmetics = _record(row[KEY]) if KEY in row else None
    access = (_catalogue_record(row[CATALOGUE_KEY]) if CATALOGUE_KEY in row
              else dict(schema=1, enabled=False, borrowed=[]))
    cat._ww_wardrobe_all = access["enabled"]
    cat._ww_wardrobe_borrowed = tuple(access["borrowed"])
    display = row.get(NEST_KEY)
    if isinstance(display, (tuple, list)):
        cat._ww_nest = tuple(dict.fromkeys(i for i in display if isinstance(i, str) and i))[:6]
    else:
        cat._ww_nest = ()
    put_aside(cat)


def save(cat, row):
    # Native events can equip an ordinary item without adding it to inventory.
    # Preserve that ownership while keeping catalogue-only equipment temporary
    # across save and load.
    temporary = set(borrowed_items(cat))
    equipped = []
    if 'inventory' in row and 'accessory' in row:
        owned = _items(row['inventory'])
        worn = _items(row['accessory'])
        row['inventory'] = _items([*owned, *(item for item in worn if item not in temporary)])
        equipped = [item for item in worn if item in temporary and item not in owned]
    shown = nest_items(cat)
    if shown:
        row[NEST_KEY] = list(shown)
    else:
        row.pop(NEST_KEY, None)
    if individual_access(cat) or equipped:
        row[CATALOGUE_KEY] = dict(schema=1, enabled=individual_access(cat), borrowed=equipped)
    retained = getattr(cat, '_ww_unavailable_cosmetics', None)
    if retained is not None:
        row[KEY] = deepcopy(_record(retained))
    return row
