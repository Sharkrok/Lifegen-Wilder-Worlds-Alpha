from .hearing_jurisdiction import shunned
from .services import optional_callback
from hashlib import sha256
import json

APPRENTICE_TEMPLATES = {
    "med_app_21": "0e003920ce1d39f5a7622cc173543611606d7a47698f818fb4b2dccfc991e4a5",
    "med_app_22": "99b798636f01c08f00b17937de585839ce5473512029b71f378d9aef39c18e64",
    "med_app_23": "b323ac85d008d8001be27f035b320786e9712bfe58a11273ce53ef7feebd9f42",
    "med_app_24": "646e90419428704fd7351b2c0334e67e8328f196cfa200ce5cccd66d91600437",
    "med_app_25": "718a6e5d4ff3a5124a8524d73eb65c84df524fa7616d485c46c240e705109efb",
    "med_app_26": "f43cb291ff8533c396185389e81076512e4f9a08858d30449a0d1419fa0f94ba",
    "med_app_27": "56fc2c2a98b95864a9011d3dc1c009a1145db136940681091da09b35e9f827f8",
    "med_app_28": "b5601374e0ac5bc46c96ce10887f925657a2a300ca0dce6475b77e23810078fe",
}


def present(mentor, cat, owner, game):
    group = cat.status.group_ID
    if (
        group is None
        or mentor is None
        or mentor is cat
        or owner.all_cats.get(mentor.ID) is not mentor
        or mentor.dead
        or mentor.faded
        or getattr(mentor, "example", False)
        or not mentor.in_camp
        or mentor.status.group_ID != group
        or mentor.status.is_outsider
        or shunned(mentor, group)
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not away(mentor)


def apprentice_templates(source):

    result = dict(source)
    for key, digest in APPRENTICE_TEMPLATES.items():
        if key not in source:
            continue
        row = source[key]
        if (
            sha256(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()
            ).hexdigest()
            != digest
        ):
            continue
        tags = row[0].copy()
        tags[tags.index("general_mentor")] = (
            "yes_present_mentor_audience"
            if key == "med_app_26"
            else "yes_present_mentor"
        )
        tags.insert(2, "general_parents")
        result[key] = [tags, row[1]]
    return result


def extra_tags(mentor, cat, owner, game):
    if not present(mentor, cat, owner, game):
        return ()
    tags = ["yes_present_mentor"]
    if (
        sum(
            other is not mentor and present(other, cat, owner, game)
            for other in owner.all_cats.values()
        )
        >= 2
    ):
        tags.append("yes_present_mentor_audience")
    return tags


def former(cat, owner, game, ranks=None):
    group = cat.status.group_ID
    if group is None:
        return []
    result = []
    for identifier in cat.former_mentor:
        mentor = owner.all_cats.get(identifier)
        if (
            not present(mentor, cat, owner, game)
            or ranks is not None
            and mentor.status.rank not in ranks
        ):
            continue
        result.append(identifier)
    return result
