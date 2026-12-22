from hashlib import sha256
import json
import re

from .ceremony_mentors import present
from .litter_apprentices import named_parents
from .services import rank

CONTEXT = {}


def parents(cat, owner, game):
    living, dead = [], []
    for identifier in sorted(named_parents(cat)):
        parent = owner.all_cats.get(identifier)
        if (
            parent is None
            or parent is cat
            or getattr(parent, "example", False)
            or getattr(parent, "faded", False)
        ):
            continue
        if parent.dead:
            dead.append(parent)
        elif present(parent, cat, owner, game) and rank(parent) != "leader":
            living.append(parent)
    return living, dead


def starclan(cat):
    return (
        cat is not None
        and cat.dead
        and not getattr(cat, "faded", False)
        and not getattr(cat, "example", False)
        and str(cat.status.group_ID) == "2"
    )


def policy(identifier, source):
    rule = CONTEXT.get("sources", {}).get(identifier)
    if rule is None:
        return {}
    row = source[identifier]
    digest = sha256(
        json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()
    return rule if digest == rule["sha256"] else None


def eligible(identifiers, source, dead_mentor, dead_parents):
    result = set()
    for identifier in identifiers:
        rule = policy(identifier, source)
        if rule is None:
            continue
        if rule.get("star_mentor") and (
            not starclan(dead_mentor) or rank(dead_mentor) != "medicine cat"
        ):
            continue
        if sum(starclan(parent) for parent in dead_parents) < rule.get(
            "star_parents", 0
        ):
            continue
        result.add(identifier)
    return result


def selected_parents(identifier, source, dead_parents):
    rule = policy(identifier, source)
    if rule is None:
        raise ValueError("The ceremony family source changed after selection.")
    return (
        [parent for parent in dead_parents if starclan(parent)]
        if rule.get("star_parents")
        else dead_parents
    )


def bound_parents(text, living, dead, random_living, random_dead):

    result = []
    for aliases, pool, chosen in (
        (("p1", "p2"), living, random_living),
        (("dead_par1", "dead_par2"), dead, random_dead),
    ):
        used = [alias for alias in aliases if re.search(r"\b" + alias + r"\b", text)]
        if len(used) == 2 and len(pool) >= 2:
            result.extend(pool[:2])
        elif used and chosen is not None:
            result.append(chosen)
    return result


def participants(tags, text, living, dead, random_living, random_dead):
    result = bound_parents(text, living, dead, random_living, random_dead)

    if "parents" in text:
        used = {parent.ID for parent in result}
        if "alive2_parents" in tags and not any(p.ID in used for p in living):
            result.extend(living[:2])
        if "dead2_parents" in tags and not any(p.ID in used for p in dead):
            result.extend(dead[:2])
    return list(dict.fromkeys(parent.ID for parent in result))


def namegiver(identifier, source, dead_mentor, dead_parents, random_dead):
    rule = policy(identifier, source)
    if not rule:
        return None
    actor = rule.get("namegiver")
    if actor == "dead_mentor":
        return dead_mentor if starclan(dead_mentor) else None
    if actor not in ("dead_par1", "dead_par2"):
        return None
    text = source[identifier][1]
    if "dead_par1" in text and "dead_par2" in text and len(dead_parents) >= 2:
        selected = dead_parents[0 if actor == "dead_par1" else 1]
    else:
        selected = random_dead
    return selected if starclan(selected) else None

CONTEXT = {'schema': 1, 'sources': {'app_40': {'star_parents': 1, 'sha256': '288d7d2ca294c3eb13aa90ab6d30595e16cd0727e5cf137cb621498a90edeeda'}, 'app_44': {'star_parents': 1, 'sha256': '17156971eceac4cc0bcf522c4c6a43988da4cdbba88c91fabca0bd5f852cca95'}, 'med_app_17': {'star_parents': 1, 'sha256': 'c99a52565b55281d6cdd53f4defb0c094b295ff7744304590b4366a5c13adf34'}, 'med_app_18': {'star_parents': 1, 'sha256': '63b7f4ce6aa799db362c441e657e40d20aeedb7d1869350b45ae7e46dab6e73a'}, 'med_45': {'star_parents': 1, 'namegiver': 'dead_par1', 'sha256': '9b747c60d4a4f3b4c4e2ed28ca6598afa1a27054b298b3996867896986915066'}, 'med_46': {'star_parents': 1, 'sha256': 'db667e5f252ed146a370da7a010232e8977509f61a7fd4eef263924ba49da226'}, 'app_47': {'star_parents': 2, 'sha256': '666306bbac6f733b92ea8b7c0fea0d8ecfc6519d08df14ef0ef133f63f054fbb'}, 'app_51': {'star_parents': 2, 'sha256': 'bc98b189f13a07cf4a1df1a4f43ac47679474c4e84f53fe410be20588711977a'}, 'med_app_19': {'star_parents': 2, 'sha256': '14000a0e7cf4596e5d7886c58f27315a5e8cb32121125dc08c9b04d3c2b9fcea'}, 'med_app_20': {'star_parents': 2, 'sha256': 'ec5d48815b2e3ccb99becf88a1b662b832fb727286685527c9d98d304616dd6a'}, 'med_47': {'star_parents': 2, 'namegiver': 'dead_par1', 'sha256': 'fd25908cc8814830bb4c59c6b3446a7e04e729f9a272b7c5531a61c686215512'}, 'med_48': {'star_parents': 2, 'namegiver': 'dead_par2', 'sha256': 'ac6f4a857e343d1888886ddcfa064c7f5e70db2a13606013ba84386f0411f209'}, 'med_50': {'star_parents': 2, 'sha256': '34ef35ebabbda23cbf01f721696c1d5a937e152e0a5ae5099f137e878a73310a'}, 'warrior_57': {'star_parents': 2, 'sha256': 'bc015e6f4bbc3331fc0c3891c69956c26e638c626b1b4cb76dd2a7c9fd2c46bd'}, 'warrior_58': {'star_parents': 2, 'sha256': 'abc26669b3f58871fb68d0cfdbde589e85ffa305a22b3414ec0683f15ddfbbfa'}, 'med_1': {'star_mentor': True, 'sha256': '335ec3422cd09269769a9608fc6bc0ccf3df3c9fa3f80f49fc17cdb67deb90ea'}, 'med_2': {'star_mentor': True, 'namegiver': 'dead_mentor', 'sha256': 'f3eb13572d3a070f32c784d5b9ad44c01b64e9c6354a45da33def637136b93ee'}}}
