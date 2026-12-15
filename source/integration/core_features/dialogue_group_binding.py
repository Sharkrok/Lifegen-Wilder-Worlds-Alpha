"""Preserve native realm policy while enforcing concrete saved group identity."""
from functools import wraps


def same_saved_group(cat, anchor):
    first = getattr(getattr(cat, 'status', None), 'group_ID', None)
    second = getattr(getattr(anchor, 'status', None), 'group_ID', None)
    if first is None or second is None:
        return cat is anchor
    return str(first) == str(second)


def install(module):
    if getattr(module, '_ww_saved_group_binding', False):
        return
    native = module.__filter_group

    @wraps(native)
    def group(block, cat, your_cat):
        if not native(block, cat, your_cat):
            return False
        explicit = block.get('group')
        if (explicit is None and 'residence' not in block
                or explicit is not None and 'your_group' in explicit):
            return same_saved_group(cat, your_cat)
        return True

    module.__filter_group = group
    module._ww_saved_group_binding = True
