"""Convert supported accessory IDs and retain unavailable items without rendering them."""
from copy import deepcopy

KEY = 'ww_unavailable_cosmetics'


def _items(value):
    if not isinstance(value, (list, tuple)) or any(not isinstance(item, str) or not item for item in value):
        raise ValueError('Malformed saved accessory inventory')
    return list(dict.fromkeys(value))


def _record(value):
    if (not isinstance(value, dict) or set(value) != {'schema', 'inventory', 'accessory'}
            or type(value['schema']) is not int or value['schema'] != 1):
        raise ValueError('Unsupported unavailable cosmetic record; preserve this save for a newer version')
    return dict(schema=1, inventory=_items(value['inventory']), accessory=_items(value['accessory']))


def prepare(row, available, aliases):
    """Update one detached load row only after every value has been validated.

    Unavailable items remain in a versioned save record. They are never inserted
    into native sprite controls. Reappearing assets return to inventory without
    silently changing the cat's currently equipped accessories.
    """
    supported = frozenset(available)
    retained = _record(row[KEY]) if KEY in row else dict(schema=1, inventory=[], accessory=[])
    worn = _items(row.get('accessories', row.get('accessory', [])))
    inventory = _items(row.get('inventory', worn))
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
    for item in inventory + worn + retained['inventory'] + retained['accessory']:
        current = resolve(item)
        target = active_inventory if current in supported else unavailable_inventory
        if current not in target:
            target.append(current)
    active_worn = []
    for item in worn:
        current = resolve(item)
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
    if result['inventory'] or result['accessory']:
        row[KEY] = result
    else:
        row.pop(KEY, None)


def restore(cat, row):
    cat._ww_unavailable_cosmetics = _record(row[KEY]) if KEY in row else None


def save(cat, row):
    # Native events can equip an item without adding it to the inventory list.
    # Loading already recognizes worn items as owned. Serialize that same
    # ownership so a save/load does not change the observed inventory.
    if 'inventory' in row and 'accessory' in row:
        row['inventory'] = _items([*_items(row['inventory']), *_items(row['accessory'])])
    retained = getattr(cat, '_ww_unavailable_cosmetics', None)
    if retained is not None:
        row[KEY] = deepcopy(_record(retained))
    return row
