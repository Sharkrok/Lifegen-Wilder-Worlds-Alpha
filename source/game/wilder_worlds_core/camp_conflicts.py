from copy import deepcopy

from .hearing_jurisdiction import current_group
from .services import history_beginning


IDENTIFIER = "gen_injury_clawwound_anymultitraitmultiage1"
ACCOUNTS = "ww_camp_arguments"


def scenes():
    return [
        {
            "identifier": "gen_injury_clawwound_anymultitraitmultiage1",
            "source_hash": "a8cb6357970dae12c4aaa08ec721d2601676dc43a3e35ea477602684cf141052",
            "mode": "camp_argument",
            "camp": True,
            "camp_argument": True,
            "camp_helper": "clanmate",
            "preserve_partner": True,
            "minimum_moons": 6,
            "helper_minimum_moons": 6,
            "helper_roles": [
                "warrior",
                "deputy",
                "leader",
                "medicine cat",
                "mediator",
                "elder",
                "queen",
                "apprentice",
                "medicine cat apprentice",
                "mediator apprentice",
                "queen's apprentice",
            ],
            "source_m_c": {
                "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
                "status": ["any"],
                "relationship_status": [],
                "skill": ["MEDIATOR,1"],
                "not_skill": [],
                "trait": ["calm", "compassionate", "thoughtful", "wise"],
                "not_trait": [],
                "backstory": [],
                "dies": False,
                "gender": [],
            },
            "source_r_c": {
                "age": ["adolescent", "young adult", "adult", "senior adult", "senior"],
                "status": ["any"],
                "relationship_status": ["dislikes"],
                "skill": [],
                "not_skill": [],
                "trait": [
                    "bloodthirsty",
                    "bold",
                    "childish",
                    "daring",
                    "fierce",
                    "insecure",
                    "righteous",
                    "shameless",
                    "strict",
                    "troublesome",
                    "vengeful",
                ],
                "not_trait": [],
                "backstory": [],
                "dies": False,
                "gender": [],
            },
            "source_season": ["any"],
            "source_optional": {"location": ["any"], "sub_type": []},
            "source": {
                "history": [
                    {
                        "cats": ["m_c"],
                        "scar": "m_c was scarred by r_c.",
                        "death": "m_c died from {PRONOUN/m_c/poss} wounds after r_c hurt "
                        "{PRONOUN/m_c/object} for trying to stop an argument.",
                    }
                ],
                "injury": [{"cats": ["m_c"], "injuries": ["claw-wound"]}],
                "tags": ["clan:warrior"],
                "relationships": [
                    {
                        "cats_from": ["m_c"],
                        "cats_to": ["r_c"],
                        "mutual": False,
                        "values": ["respect", "trust", "comfort", "like"],
                        "amount": -20,
                        "log": {
                            "cats_from": "cat_from tried to break up cat_to's argument "
                            "with a Clanmate and got a clawed pelt for "
                            "{PRONOUN/cat_from/poss} trouble."
                        },
                    }
                ],
            },
            "text": "m_c steps between r_c and n_c:0 as their argument grows heated. r_c lashes out at the "
            "interruption. n_c:0 backs away while m_c retreats, fresh clawmarks scored through "
            "{PRONOUN/m_c/poss} pelt.",
            "injury": [{"cats": ["m_c"], "injuries": ["claw-wound"]}],
            "history": [
                {
                    "cats": ["m_c"],
                    "scar": "m_c was scarred by r_c.",
                    "death": "m_c died from {PRONOUN/m_c/poss} wounds after r_c hurt "
                    "{PRONOUN/m_c/object} for trying to stop an argument.",
                }
            ],
            "relationships": [
                {
                    "cats_from": ["m_c"],
                    "cats_to": ["r_c"],
                    "mutual": False,
                    "values": ["respect", "trust", "comfort", "like"],
                    "amount": -20,
                    "log": {
                        "cats_from": "cat_from tried to break up cat_to's argument with a "
                        "Clanmate and got a clawed pelt for "
                        "{PRONOUN/cat_from/poss} trouble."
                    },
                },
                {
                    "cats_from": ["r_c"],
                    "cats_to": ["n_c:0"],
                    "mutual": True,
                    "values": ["like"],
                    "amount": -3,
                    "log": {
                        "cats_from": "cat_from and cat_to argued until their Clanmate was "
                        "hurt while trying to intervene."
                    },
                },
                {
                    "cats_from": ["n_c:0"],
                    "cats_to": ["r_c"],
                    "mutual": False,
                    "values": ["trust", "respect"],
                    "amount": -4,
                    "log": {
                        "cats_from": "cat_from saw cat_to lash out at the Clanmate who tried "
                        "to stop their argument."
                    },
                },
            ],
            "onset_conditions": ["claw-wound"],
            "suppress_additional": True,
        }
    ]


def _negative(first, second):
    relation = first.relationships.get(second.ID)
    value = getattr(relation, "total_relationship_value", None)
    return type(value) in (int, float) and value < 0


def opponents(actor, aggressor, owner, game):
    from .outdoor_incidents import _present

    if (
        actor is None
        or aggressor is None
        or actor is aggressor
        or getattr(actor.status, "is_outsider", False)
        or getattr(aggressor.status, "is_outsider", False)
        or not _present(actor, owner, game)
        or not _present(aggressor, owner, game)
    ):
        return []
    group = current_group(actor, game.clan)
    if group is None or current_group(aggressor, game.clan) != group:
        return []
    return [
        cat
        for cat in owner.all_cats.values()
        if cat is not actor
        and cat is not aggressor
        and cat.moons >= 6
        and not getattr(cat, "example", False)
        and not getattr(cat.status, "is_outsider", False)
        and current_group(cat, game.clan) == group
        and _present(cat, owner, game)
        and (_negative(aggressor, cat) or _negative(cat, aggressor))
    ]


def bind(event, owner, game, choose):
    if event.event_id != IDENTIFIER:
        return True
    from .outdoor_incidents import _scene, _camp, _camp_partner

    scene = _scene(event)
    if (
        scene is None
        or not _camp(scene, event.main_cat, owner, game)
        or not _camp_partner(scene, event.main_cat, event.random_cat, owner, game)
    ):
        return False
    pool = opponents(event.main_cat, event.random_cat, owner, game)
    if not pool:
        return False
    third = choose(pool)
    if not any(third is cat for cat in pool):
        return False
    event.new_cats.append([third])
    if third.ID not in event.all_involved_cat_ids:
        event.all_involved_cat_ids.append(third.ID)
    return True


def capture(row, notice, owner, game):
    from . import social_news as news

    ids = [row["actor"], row["companion"], row["argument_opponent"]]
    if len(set(ids)) != 3 or set(ids) != set(getattr(notice, "cats_involved", ())):
        return
    cats = [owner.all_cats.get(i) for i in ids]
    if any(cat is None for cat in cats) or "claw-wound" not in cats[0].injuries:
        return
    group = current_group(cats[0], game.clan)
    for cat in cats:
        history = news.history(cat)
        if (
            not group or current_group(cat, game.clan) != group
            or history is None or not isinstance(history.get(ACCOUNTS, {}), dict)
        ):
            return
    # The treatment can end before the cat feels ready to talk about it.
    # Keep the incident separate from the list of current injuries.
    source = dict(
        world=str(game.clan.name), group=group, tick=row["reported_tick"],
        incident=news.seal(row), participants=ids, names=[str(cat.name) for cat in cats],
    )
    uid = news.seal(source)
    for cat in cats:
        history_beginning(cat).setdefault(ACCOUNTS, {}).setdefault(uid, deepcopy(source))


def confirmed(uid, source, owner, game):
    from . import outdoor_incidents, social_news as news

    if (
        not isinstance(source, dict) or source.get("world") != str(game.clan.name)
        or type(source.get("tick")) is not int
        or not 0 <= news.tick(game) - source["tick"] <= news.MAX_NEWS_AGE
        or any(
            not isinstance(source.get(key), list) or len(source[key]) != 3
            or any(not isinstance(v, str) or not v for v in source[key])
            for key in ("participants", "names")
        )
        or len(set(source["participants"])) != 3 or news.seal(source) != uid
    ):
        return False
    for identifier in source["participants"]:
        cat = owner.all_cats.get(identifier)
        if cat is None or getattr(cat, "faded", False):
            return False
        accounts = (news.history(cat) or {}).get(ACCOUNTS)
        if not isinstance(accounts, dict) or accounts.get(uid) != source:
            return False
    injured = owner.all_cats[source["participants"][0]]
    records = (news.history(injured) or {}).get(outdoor_incidents.RECEIPTS)
    return isinstance(records, list) and any(
        isinstance(row, dict) and row.get("source") == IDENTIFIER
        and row.get("reported_tick") == source["tick"]
        and [row.get("actor"), row.get("companion"), row.get("argument_opponent")]
        == source["participants"]
        and news.seal(row) == source.get("incident")
        for row in records
    )


def confidences(speaker, player, owner, game):
    from . import social_news as news

    accounts = (news.history(speaker) or {}).get(ACCOUNTS)
    if not isinstance(accounts, dict) or not news.confides(speaker, player):
        return []
    result = []
    for uid, source in accounts.items():
        if not confirmed(uid, source, owner, game):
            continue
        ids = source["participants"]
        if speaker.ID not in ids or player.ID in ids:
            continue
        injured, aggressor, opponent = source["names"]
        if speaker.ID == ids[0]:
            words = (
                f"I tried to break up a fight between {aggressor} and {opponent}. "
                f"Next thing I knew, I could feel {aggressor}’s claws in my pelt."
            )
            detail = "I thought if they had to look at me instead of each other, they might stop."
            role = "injured"
        elif speaker.ID == ids[1]:
            words = (
                f"I hurt {injured}. I was arguing with {opponent}, and when "
                f"{injured} got between us… I clawed them."
            )
            detail = f"{opponent} backed away. All I could see were the marks I’d left on {injured}."
            role = "aggressor"
        else:
            words = (
                f"{aggressor} and I were arguing. {injured} tried to stop us. "
                f"I saw {aggressor} rake their claws across {injured}’s pelt."
            )
            detail = f"I backed away as soon as {aggressor} struck. I keep wondering what I could’ve done."
            role = "opponent"
        origin = dict(kind="camp_argument", world=source["world"], incident=uid, speaker=speaker.ID)
        result.append(dict(
            schema=1, uid=news.seal(origin), origin=origin, world=source["world"],
            kind="confidence", private=True, tick=source["tick"], actors=ids.copy(),
            title="An argument in camp", statement=words, source_text=detail,
            chain=[], firsthand=True, topic="camp_argument", role=role,
        ))
    return result
