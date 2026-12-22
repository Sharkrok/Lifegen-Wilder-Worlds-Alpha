from functools import wraps
from random import Random
from weakref import ref


def tier(faith):
    strength = abs(faith)
    if strength >= 8:
        return 3
    if strength >= 6:
        return 2
    if strength >= 4:
        return 1
    return 0


def install_skills(cls, skill_type, paths):
    """Faith is a third, independently earned skill."""
    if getattr(cls, "_ww_faith_skills", False):
        return
    spiritual_paths = {paths.STAR, paths.DARK}
    native_random = paths.get_random
    native_requirement = cls.meets_skill_requirement

    @wraps(native_random)
    def regular_random(exclude=(), cat_group=None):
        blocked = {exclude} if isinstance(exclude, paths) else set(exclude or ())
        return native_random(blocked | spiritual_paths, cat_group)

    def faith_skill(skills):
        owner = getattr(skills, "_ww_faith_owner", None)
        cat = owner() if owner else None
        if cat is None or not all(hasattr(cat, name) for name in ("faith", "lock_faith", "no_faith")):
            return None
        faith = cat.get_effective_faith()
        level = tier(faith)
        if not level:
            return None
        return skill_type(paths.STAR if faith > 0 else paths.DARK,
                          points=skill_type.tier_ranges[level - 1][0])

    @wraps(native_requirement)
    def meets(skills, path, min_tier=0):
        if isinstance(path, str) and path in ("STAR", "DARK"):
            path = paths[path]
        if path in spiritual_paths:
            bonus = skills.faith_skill
            if min_tier == -1:
                return bonus is None or bonus.path != path
            return bonus is not None and bonus.path == path and bonus.tier >= min_tier
        return native_requirement(skills, path, min_tier)

    def all_skills(skills):
        return tuple(skill for skill in (skills.primary, skills.secondary, skills.faith_skill)
                     if skill is not None)

    paths.get_random = staticmethod(regular_random)
    cls.faith_skill = property(faith_skill)
    cls.all_skills = all_skills
    cls.meets_skill_requirement = meets
    cls._ww_faith_skills = True


def install_cat(cls, skills_type, skill_type, paths, group_unique):
    if cls.__dict__.get("_ww_faith_skill_owner", False):
        return
    spiritual_paths = {paths.STAR, paths.DARK}
    unique_paths = {path for collection in group_unique.values() for path in collection}

    def bind(cat, skills):
        if not isinstance(skills, skills_type):
            return skills
        owner = getattr(skills, "_ww_faith_owner", None)
        if owner is None or owner() is not cat:
            skills._ww_faith_owner = ref(cat)
        identifier = getattr(cat, "ID", None)
        if identifier is None:
            return skills

        # Older saves may have rolled a spiritual path in an ordinary slot.
        # Keep its points and interest stage when assigning a regular replacement.
        occupied = {skill.path for skill in (skills.primary, skills.secondary)
                    if skill is not None and skill.path not in spiritual_paths}
        for slot in ("primary", "secondary"):
            old = getattr(skills, slot)
            if old is None or old.path not in spiritual_paths:
                continue
            blocked = occupied | spiritual_paths | unique_paths
            candidates = [path for path in paths if path not in blocked]
            chosen = Random(f"{identifier}:{slot}:{old.path.name}").choice(candidates)
            setattr(skills, slot, skill_type(chosen, points=old.points,
                                           interest_only=old.interest_only))
            occupied.add(chosen)
        return skills

    def get(cat):
        if "skills" not in vars(cat):
            raise AttributeError("skills")
        return bind(cat, vars(cat)["skills"])

    def set_skills(cat, skills):
        vars(cat)["skills"] = bind(cat, skills)

    cls.skills = property(get, set_skills)
    cls._ww_faith_skill_owner = True
