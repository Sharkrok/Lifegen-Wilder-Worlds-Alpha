from contextvars import ContextVar
from functools import wraps


_ROLES = ContextVar("ww_dialogue_grief_reference_roles", default=frozenset())


def reference_roles(blocks, relationships):

    if not isinstance(blocks, dict) or not isinstance(relationships, (list, tuple)):
        return frozenset()
    result = set()
    for edge in relationships:
        if not isinstance(edge, dict):
            continue
        first, second, tags = (
            edge.get(k) for k in ("cats_from", "cats_to", "relationship")
        )
        if (
            not isinstance(first, (list, tuple))
            or len(first) != 1
            or not isinstance(second, (list, tuple))
            or len(second) != 1
            or not isinstance(tags, (list, tuple))
        ):
            continue
        for role, mourner, tag in (
            (first[0], second[0], "dead/grieving"),
            (second[0], first[0], "grieving/dead"),
        ):
            if (
                tag not in tags
                or mourner not in ("y_c", "t_c")
                or not isinstance(role, str)
                or not role.startswith("r_c:")
                or not role[4:].isdigit()
            ):
                continue
            spec = blocks.get(role)
            if isinstance(spec, dict) and spec.get("residence") == ["any"]:
                result.add(role)
    return frozenset(result)


def install(module):
    if getattr(module, "_ww_grief_reference_roles", False):
        return
    from integration.core_features import dialogue_saved_context

    native_choose = module.choose_random_cats
    native_offscreen = dialogue_saved_context.offscreen_role

    @wraps(native_offscreen)
    def offscreen(role, blocks):
        return role in _ROLES.get() or native_offscreen(role, blocks)

    @wraps(native_choose)
    def choose(*args, **kwargs):
        blocks = kwargs.get("cats_block", args[0] if args else {})
        relationships = kwargs.get("rel_block", args[1] if len(args) > 1 else [])
        token = _ROLES.set(reference_roles(blocks, relationships))
        try:
            return native_choose(*args, **kwargs)
        finally:
            _ROLES.reset(token)

    dialogue_saved_context.offscreen_role = offscreen
    module.choose_random_cats = choose
    module._ww_grief_reference_roles = True
