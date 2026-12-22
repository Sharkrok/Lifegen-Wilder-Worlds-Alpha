from copy import copy, deepcopy
from html import escape

from . import conception_sources, social_news as news
from .hearing_jurisdiction import current_group
from .litter_news import joined_names
from .parentage_visibility import public_blood
from .recovery_moments import present
from .services import history_beginning

KEY = "ww_nursery_births"


def public_litter(kit, mother, members, when):
    history = news.history(kit) or {}
    row = history.get("ww_litter_news")
    if (
        not isinstance(row, dict)
        or row.get("kind") != "birth"
        or row.get("moon") != when // 4
        or row.get("members") != members
        or not isinstance(row.get("parents"), list)
        or mother not in row["parents"]
        or mother not in public_blood(kit)
        or conception_sources.concealed_elsewhere(kit)
    ):
        return False
    if conception_sources.BIRTH not in history:
        return mother in (kit.parent1, kit.parent2)
    birth = history[conception_sources.BIRTH]
    return (
        conception_sources.valid_birth(birth)
        and birth["tick"] == when
        and birth["members"] == members
        and birth["conception"]["source"]["mother"] == mother
        and mother in birth["public"]
    )


def capture(mother, owner, game, start):
    if len(game.cur_events_list) <= start:
        return
    group = current_group(mother, game.clan)
    when = news.tick(game)
    for event in game.cur_events_list[start:]:
        cast = getattr(event, "cat_dict", {})
        if (
            cast.get("m_c") is not mother
            or "birth_death" not in getattr(event, "types", ())
            or any("private" in str(kind) for kind in event.types)
            or getattr(event, "_brook_private_news", False)
        ):
            continue
        other = cast.get("r_c")
        kits = [
            cat for i in event.cats_involved
            if (cat := owner.all_cats.get(i)) is not None
            and cat is not mother and cat is not other and cat.moons == 0
        ]
        if not kits:
            continue
        from .personal_feed import BIRTH_ATTENDANCE

        fields = dict(getattr(event, "_ww_event_unknown_fields", {}) or {})
        if BIRTH_ATTENDANCE in fields:
            continue
        fields[BIRTH_ATTENDANCE] = [mother.ID]
        event._ww_event_unknown_fields = fields
        if group is None or not present(mother, owner, game):
            continue
        first = (news.history(kits[0]) or {}).get("ww_litter_news")
        if not isinstance(first, dict) or not isinstance(first.get("members"), list):
            continue
        members = first["members"]
        if (
            not all(isinstance(i, str) and i for i in members)
            or len(set(members)) != len(members)
            or {cat.ID for cat in kits} != set(members)
        ):
            continue
        if not all(
            current_group(kit, game.clan) == group
            and public_litter(kit, mother.ID, members, when)
            for kit in kits
        ):
            continue
        # A family tree tells us who the parents are. Only a parent actually
        # named in this event and at the nest can give a firsthand account.
        witnesses = [mother]
        if (
            other is not None and other is not mother
            and other.ID in event.cats_involved
            and current_group(other, game.clan) == group
            and present(other, owner, game)
            and all(
                other.ID in public_blood(kit)
                and other.ID in news.history(kit)["ww_litter_news"]["parents"]
                for kit in kits
            )
        ):
            witnesses.append(other)
        fields[BIRTH_ATTENDANCE] = [cat.ID for cat in witnesses]
        source = dict(
            kind="nursery_birth", world=str(game.clan.name), group=group,
            tick=when, mother=mother.ID, members=list(members),
            names={cat.ID: str(cat.name) for cat in (mother, *kits)},
            witnesses=[cat.ID for cat in witnesses],
        )
        uid = news.seal(source)
        people = [*kits, *witnesses]
        if any(
            news.history(cat) is None or not isinstance(news.history(cat).get(KEY, {}), dict)
            for cat in people
        ):
            continue
        for cat in people:
            history_beginning(cat).setdefault(KEY, {}).setdefault(uid, deepcopy(source))
        viewer = game.clan.your_cat
        if (viewer not in witnesses and viewer not in kits and viewer.moons >= 2
                and current_group(viewer, game.clan) == group and present(viewer, owner, game)):
            from .event_records import stamp

            notice = copy(event)
            names = joined_names([escape(source["names"][i]) for i in members])
            naming = "The kit is named" if len(members) == 1 else "The kits have been named"
            notice.text = f"You notice {escape(str(mother.name))} has a new litter in the nursery. {naming} {names}."
            notice.types = ["birth_death", "observed_change"]
            notice.cats_involved = [viewer.ID, mother.ID, *members]
            notice.cat_dict = {"y_c": viewer}
            notice._ww_event_unknown_fields = {}
            game.cur_events_list.append(stamp(notice, game, [group]))


def verified(source, uid, owner, game):
    if (
        not isinstance(source, dict)
        or source.get("kind") != "nursery_birth"
        or source.get("world") != str(game.clan.name)
        or type(source.get("tick")) is not int
        or not 0 <= news.tick(game) - source["tick"] <= news.MAX_NEWS_AGE
        or not isinstance(source.get("members"), list) or not source["members"]
        or not isinstance(source.get("witnesses"), list)
        or not isinstance(source.get("names"), dict)
        or uid != news.seal(source)
    ):
        return False
    mother = source.get("mother")
    if not isinstance(mother, str) or mother not in source["witnesses"]:
        return False
    for identifier in [mother, *source["members"]]:
        if not isinstance(identifier, str) or not isinstance(source["names"].get(identifier), str):
            return False
        cat = owner.all_cats.get(identifier)
        if cat is None:
            return False
        records = (news.history(cat) or {}).get(KEY)
        if not isinstance(records, dict) or records.get(uid) != source:
            return False
        if identifier == mother:
            continue
        if not public_litter(cat, mother, source["members"], source["tick"]):
            return False
        if not all(i in public_blood(cat) for i in source["witnesses"]):
            return False
    return True


def statement(source, speaker):
    names = source["names"]
    litter = joined_names([names[i] for i in source["members"]])
    subject = "I" if speaker == source["mother"] else names[source["mother"]]
    return f"{subject} gave birth to {litter}."


def facts(speaker, owner, game):
    records = (news.history(speaker) or {}).get(KEY)
    if not isinstance(records, dict):
        return []
    facts = []
    for uid, source in records.items():
        if (
            not isinstance(source, dict)
            or not isinstance(source.get("witnesses"), list)
            or speaker.ID not in source["witnesses"]
            or not verified(source, uid, owner, game)
        ):
            continue
        fact = dict(
            schema=1, uid=uid, origin=deepcopy(source), world=source["world"],
            kind="announcement", private=False, tick=source["tick"],
            actors=[source["mother"], *source["members"]],
            title="News from the nursery", statement=statement(source, speaker.ID),
            source_text="They're my kits." if speaker.ID == source["mother"] else "I was there when the kits were born.",
            chain=[], firsthand=True, topic="nursery_birth", witnesses=list(source["witnesses"]),
        )
        if news.valid(fact, game, owner):
            facts.append(fact)
    return facts
