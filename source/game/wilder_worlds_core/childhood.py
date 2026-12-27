from copy import copy, deepcopy
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from . import childhood_scenes as stories, kit_care
from .hearing_jurisdiction import current_group
from .clan_relations import groups
from .services import rank, optional_callback, history_beginning

KEY = "ww_childhood_moments"
INVITATION = " Open Nursery life to choose what happens next."
SECRET_HINT = "<br><i>Open Nursery life and choose Secret invitation to answer.</i>"
OUTSIDE_INVITATION = " Open Kit life to choose what happens next."
_OLD_INVITATION = " Open Nursery life to choose one moment to spend this week."


class ChildhoodError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ChildhoodError(message)


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def young(cat):
    return (
        cat is not None
        and not cat.dead
        and not cat.faded
        and 0 <= cat.moons < 6
        and rank(cat) in ("newborn", "kitten", "loner", "rogue", "kittypet")
    )


def outside(cat):
    return bool(getattr(cat.status, "is_outsider", False))


def read(actor):
    beginning = actor.history.beginning or {}
    value = beginning.get(KEY)
    if value is None:
        return dict(schema=1, moments=[])
    require(
        isinstance(value, dict)
        and value.get("schema") == 1
        and isinstance(value.get("moments"), list),
        "Your saved nursery memories need review. They have been preserved.",
    )
    previous = -1
    recorded = {}
    for row in value["moments"]:
        require(
            isinstance(row, dict)
            and type(row.get("tick")) is int
            and row["tick"] > previous
            and type(row.get("age")) is int
            and 0 <= row["age"] < 24
            and isinstance(row.get("scene"), str)
            and isinstance(row.get("title"), str)
            and isinstance(row.get("choice"), str)
            and row.get("style") in stories.EFFECTS
            and isinstance(row.get("text"), str)
            and isinstance(row.get("changes"), dict)
            and isinstance(row.get("partner_name"), str)
            and (row.get("group") is None or isinstance(row["group"], str))
            and (row.get("partner") is None or isinstance(row["partner"], str)),
            "A saved nursery moment needs review. Its original record has been preserved.",
        )
        if "continuation_of" in row:
            reference = row["continuation_of"]
            earlier = (
                recorded.get(reference.get("tick"))
                if isinstance(reference, dict) and type(reference.get("tick")) is int
                else None
            )
            require(
                earlier is not None
                and type(reference.get("tick")) is int
                and reference.get("scene") == earlier["scene"]
                and reference.get("choice") == earlier["choice"]
                and reference.get("partner") == earlier["partner"] == row["partner"]
                and row["partner"] is not None,
                "A nursery conversation refers to a missing memory. Its original record has been preserved.",
            )
        if "company" in row:
            people = row["company"]
            require(
                isinstance(people, list)
                and bool(people)
                and row["partner"] == people[0]
                and all(isinstance(i, str) and i for i in people)
                and len(people) == len(set(people)),
                "The company in a nursery memory needs review. Its original record has been preserved.",
            )
        if "company_names" in row:
            people = row.get(
                "company", [row["partner"]] if row["partner"] is not None else []
            )
            require(
                isinstance(row["company_names"], dict)
                and set(row["company_names"]) == set(people)
                and all(
                    isinstance(name, str) and name
                    for name in row["company_names"].values()
                ),
                "The names in a nursery memory need review. Its original record has been preserved.",
            )
        if "source" in row:
            from .childhood_context import valid_source

            require(
                valid_source(row["source"])
                and row["source"]["actor"] == actor.ID
                and row["source"]["tick"] == row["tick"]
                and row["source"]["companions"] == row.get("company")
                and row["source"]["group"] == row["group"],
                "A nursery memory has a different source. Its original record has been preserved.",
            )
        if "news_names" in row:
            names = row["news_names"]
            require(
                "conversation" in row and isinstance(names, dict)
                and row.get("source", {}).get("kind") == "news"
                and names.keys() <= set(news_people(row["source"]["proof"]["fact"]))
                and all(isinstance(name, str) and name for name in names.values()),
                "The names in this nursery story need review.",
            )
        if "conversation" in row:
            source = row.get("source", {})
            heard = row["conversation"]
            require(
                source.get("kind") == "news"
                and isinstance(heard, dict)
                and set(heard) == {"uid", "speaker", "listener", "reply"}
                and heard["listener"] == actor.ID
                and heard["speaker"] == row["partner"] == source["proof"]["speaker"]
                and heard["uid"] == source["proof"]["fact"]["uid"]
                and heard["reply"] == "nursery_thanks",
                "A nursery conversation needs review. Its original record has been preserved.",
            )
        recorded[row["tick"]] = row
        previous = row["tick"]
    return deepcopy(value)


def present(cat, owner, game):
    if (
        cat is None
        or owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or cat.faded
        or not cat.in_camp
    ):
        return False
    physical = optional_callback(game, "native.camp.physical-presence")
    if physical is not None:
        return bool(physical()(cat))
    away = optional_callback(game, "native.camp.away_on_journey")
    return not (away is not None and away(cat))


def available(cat, actor, owner, game, *, allow_hostile=False):
    if (
        cat is actor
        or owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or cat.faded
        or not present(cat, owner, game)
        or cat.status.group_ID != actor.status.group_ID
        or str(cat.status.group) != str(actor.status.group)
        or not kit_care.capable(cat)
    ):
        return False
    if outside(actor):
        from .outsider_regions import same_region

        if not same_region(cat, actor):
            return False
    group = cat.status.group_ID
    if (
        cat.status.is_lost(group)
        or cat.status.is_exiled(group)
        or cat.status.is_shunned(group)
    ):
        return False
    from .recovery_moments import contagious

    if actor.illnesses and contagious(actor):
        _, carer = kit_care.feeding_carer(
            actor, list(owner.all_cats.values()), game=game, direct_only=True
        )
        if cat is not carer and rank(cat) != "medicine cat":
            return False
    if cat.illnesses and contagious(cat):
        return False
    relation = cat.relationships.get(actor.ID)
    return (
        allow_hostile or relation is None or min(relation.like, relation.trust, relation.comfort) > -40
    )


def known_parents(actor):
    from .parentage_visibility import display_blood

    return dict.fromkeys((*display_blood(actor, actor), *(actor.adoptive_parents or ())))


def companion(actor, kind, owner, game):
    from .read_queries import scope

    with scope(game):
        candidates = [
            cat for cat in owner.all_cats.values() if available(cat, actor, owner, game)
        ]
    adults = [cat for cat in candidates if cat.moons >= 12]
    parents = set(known_parents(actor))
    past = read(actor)["moments"]
    familiar = next((row["partner"] for row in reversed(past) if row["partner"]), None)

    def order(cat):
        relation = actor.relationships.get(cat.ID)
        return (
            cat.ID != familiar,
            cat.ID not in parents,
            -(relation.like + relation.comfort if relation else 0),
            str(cat.ID),
        )

    if kind == "play":
        peers = [
            cat for cat in candidates if 1 <= cat.moons < 6 and young(cat)
        ]
        siblings = [cat for cat in peers if parents.intersection(cat.get_parents())]
        if peers:
            return min(siblings or peers, key=order)
    if kind == "elder":
        elders = [cat for cat in adults if rank(cat) == "elder"]
        if elders:
            return min(elders, key=order)
    _, carer = kit_care.feeding_carer(actor, list(owner.all_cats.values()), game=game, direct_only=True)
    if kind == "care" and actor.moons < 3:
        return next((cat for cat in kit_care.direct_carers(actor, owner) if cat in adults),
                    carer if carer in adults else None)
    if carer in adults:
        return carer
    return min(adults, key=order, default=None)


def ordinary(owner, game):
    actor = game.clan.your_cat
    require(
        owner.all_cats.get(actor.ID) is actor and young(actor),
        "Nursery moments are for your character before apprenticeship.",
    )
    require(
        present(actor, owner, game),
        "Return to a safe place in camp before spending a nursery moment.",
    )
    age, now = kit_care.age(actor), tick(game)
    require(
        0 <= age < 24, "Your character is ready for activities beyond nursery life."
    )
    moments = read(actor)["moments"]
    require(
        not moments or moments[-1]["tick"] <= now,
        "Your saved nursery memories are ahead of this week. Reload your last save.",
    )
    previous = next((row for row in reversed(moments) if row["tick"] == now), None)
    if previous is not None:
        return dict(completed=True, actor=actor.ID, tick=now, memory=previous)
    recovering = actor.not_working()
    is_outside = outside(actor)
    scene = stories.outside_scene(age, rank(actor)) if is_outside else stories.SCENES[age]
    other = companion(actor, "care" if recovering else scene.company, owner, game)
    if other is None:
        scene = stories.quiet_scene(age, recovering=recovering)
    elif recovering:
        scene = stories.bedside_scene(age)
    difficult_parent = False
    if other is not None and other.ID in known_parents(actor):
        from dialogue.voices import disposition

        previous_parent = next((row for row in reversed(moments) if row["partner"] == other.ID), None)
        difficult_parent = (any(disposition(one, two) in ("hostile", "guarded") for one, two in ((actor, other), (other, actor)))
                            or previous_parent is not None and previous_parent.get("style") in ("friction", "parent_rebuff", "parent_wary"))
        if difficult_parent:
            cared_for = any(row["kind"] == "family" and row["carer"] == other.ID for row in kit_care.read(actor))
            scene = stories.parent_scene(age, actor, other, previous_parent, cared_for)
    continuation = None
    if other is not None and not recovering and not is_outside and not difficult_parent:
        for memory in reversed(moments):
            if memory["partner"] != other.ID or memory["tick"] >= now:
                continue
            follow_up = stories.follow_up(age, memory)
            if follow_up is not None and (
                follow_up.company != "play"
                or 1 <= other.moons < 6
                and young(other)
            ):
                scene = follow_up
                continuation = dict(
                    tick=memory["tick"],
                    scene=memory["scene"],
                    choice=memory["choice"],
                    partner=other.ID,
                )
                break
    name = str(other.name) if other is not None else ""
    # A later visit with the same cat may have nothing to do with this story.
    # Show the choice that led here, even if the two have met again since.
    remembered = next(
        (
            row
            for row in reversed(moments)
            if other is not None and row["partner"] == other.ID
            and (continuation is None or row["tick"] == continuation["tick"])
        ),
        None,
    )
    result = dict(
        completed=False,
        actor=actor.ID,
        tick=now,
        age=age,
        opportunity="ordinary",
        group=current_group(actor, game.clan),
        scene=scene.key,
        title=scene.title,
        partner=other.ID if other is not None else None,
        partner_name=name,
        opening=scene.opening.format(name=name),
        choices=[
            dict(
                label=choice.label,
                text=choice.result.format(name=name),
                style=choice.style,
            )
            for choice in scene.choices
        ],
        remembered=None
        if remembered is None
        else dict(
            title=remembered["title"],
            choice=remembered["choice"],
            tick=remembered["tick"],
        ),
    )
    if continuation is not None:
        result["continuation_of"] = continuation
    return result


def parent_opportunities(base, owner, game):
    actor = game.clan.your_cat
    parents = known_parents(actor)
    memories = read(actor)["moments"]
    care = kit_care.read(actor)
    result = []
    for identifier in parents:
        parent = owner.all_cats.get(identifier)
        if parent is None or parent.moons < 12 or not available(parent, actor, owner, game, allow_hostile=True):
            continue
        previous = next((row for row in reversed(memories) if row["partner"] == identifier), None)
        cared_for = any(row["kind"] == "family" and row["carer"] == identifier for row in care)
        scene = stories.parent_scene(base["age"], actor, parent, previous, cared_for)
        name = str(parent.name)
        row = dict(base, opportunity="parent:" + identifier, scene=scene.key, title=scene.title,
                   partner=identifier, partner_name=name, opening=scene.opening.format(name=name),
                   choices=[dict(label=choice.label, text=choice.result.format(name=name), style=choice.style)
                            for choice in scene.choices], remembered=None if previous is None else
                   dict(title=previous["title"], choice=previous["choice"], tick=previous["tick"]))
        row.pop("continuation_of", None)
        result.append(row)
    return result


def opportunities(owner, game):
    base = ordinary(owner, game)
    if base["completed"]:
        return [base]
    parents = parent_opportunities(base, owner, game)
    if outside(game.clan.your_cat):
        return [base, *parents]
    from .childhood_context import opportunities as contextual

    return [base, *parents, *contextual(base, owner, game)]


def propose(owner, game, *, opportunity=None):
    if opportunity in (None, "ordinary"):
        return ordinary(owner, game)
    values = opportunities(owner, game)
    if values[0]["completed"]:
        return values[0]
    result = next((row for row in values if row["opportunity"] == opportunity), None)
    require(
        result is not None,
        "That nursery moment is no longer available. Choose from the company present this week.",
    )
    return result


def commit(owner, game, proposal, choice):
    from integration.quarter_moon.acute_boundary import world_lock

    with world_lock(game):
        return _commit(owner, game, proposal, choice)


def news_people(fact):
    people = []
    for field in ("actors", "chain"):
        ids = fact.get(field, [])
        if isinstance(ids, list):
            people.extend(i for i in ids if isinstance(i, str) and i)
    return list(dict.fromkeys(people))


def news_names(fact, cats, clan):
    """Recover the names in a patrol account even if the kit has grown up."""
    origin = fact.get("origin", {})
    snapshots = {}
    if origin.get("kind") == "patrol" and isinstance(origin.get("record"), str):
        records = getattr(getattr(clan, "_ww_journal", None), "records", {})
        row = records.get(origin["record"]) if isinstance(records, dict) else None
        if isinstance(row, dict) and row.get("uid") == origin["record"]:
            patrol = row.get("patrol")
            report = patrol.get("public_report") if isinstance(patrol, dict) else None
            if (
                isinstance(report, dict)
                and origin.get("source_contract")
                and origin["source_contract"] == report.get("source_contract")
            ):
                snapshots = row.get("actors", {})
    result = {}
    for identifier in news_people(fact):
        if identifier not in cats:
            continue
        saved = snapshots.get(identifier, {}) if isinstance(snapshots, dict) else {}
        name = saved.get("name") if isinstance(saved, dict) else None
        result[identifier] = name if isinstance(name, str) and name else str(cats[identifier].name)
    return result


def apply_memory_effects(relation, effects):
    actual = {}
    for field, amount in effects.items():
        before = getattr(relation, field)
        tiers = getattr(relation, "no_longer_neutral", ())
        if field in tiers:
            tiers.remove(field)
        setattr(relation, field, before + amount)
        actual[field] = getattr(relation, field) - before
    return actual


def _commit(owner, game, proposal, choice):
    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    current = propose(owner, game, opportunity=proposal.get("opportunity"))
    require(
        not current["completed"],
        "You have already spent your nursery moment this week.",
    )
    require(
        current == proposal,
        "The company or the week changed. Reopen the nursery moment.",
    )
    actor = game.clan.your_cat
    other = owner.all_cats.get(current["partner"])
    company = [
        owner.all_cats[i]
        for i in current.get("company", ([other.ID] if other is not None else []))
    ]
    require(
        type(choice) is int and 0 <= choice < len(current["choices"]),
        "Choose one of the nursery moments shown.",
    )
    selected = current["choices"][choice]
    from .leadership_journey import savepoint
    from .life_events import brook_record_life
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import Switch, switch_set_value

    with savepoint(owner, game, random):
        from . import childhood_context
        from .relationship_options import remember_conversation

        conversation = childhood_context.heard(current, choice, owner, game)
        people = [actor, *company]
        reminder, reaction = childhood_context.remember(current, people, owner, game)
        # The choice replaces the invitation. Keep the question with the
        # answer so the exchange still makes sense in a later moon recap.
        text = selected["text"]
        if (current["opportunity"] == "ordinary" or current["opportunity"].startswith("parent:")
                or current["scene"] in ("patrol_trail", "returned_hunters")):
            text = current["opening"] + " " + text
        if reminder:
            text += "\n\n" + reminder
        changes = {}
        for companion in company:
            remember_conversation(actor, companion, player=actor)
            for one, two in ((actor, companion), (companion, actor)):
                require(one is not two, "Choose another cat for shared company.")
                relation = one.relationships.get(two.ID) or one.create_one_relationship(
                    two
                )
                effects = stories.EFFECTS[selected["style"]]
                if one is companion:
                    if selected["style"] in ("parent_rebuff", "parent_wary"):
                        effects = {}
                    elif current["age"] < 4:
                        effects = dict(like=1, comfort=1)
                actual = apply_memory_effects(relation, effects)
                if one is actor and len(company) > 1:
                    changes.setdefault(one.ID, {})[two.ID] = actual
                else:
                    changes[one.ID] = actual
                relation.log.append(
                    selected["text"]
                    if one is actor
                    else f"{actor.name} and {companion.name}: {current['title']}."
                )
        row = dict(
            tick=current["tick"],
            age=current["age"],
            group=current["group"],
            scene=current["scene"],
            title=current["title"],
            partner=current["partner"],
            partner_name=current["partner_name"],
            choice=selected["label"],
            style=selected["style"],
            text=text,
            changes=changes,
            opportunity=current["opportunity"],
        )
        row["company_names"] = {cat.ID: str(cat.name) for cat in company}
        if "company" in current:
            row["company"] = list(current["company"])
        if "source" in current:
            row["source"] = deepcopy(current["source"])
        if conversation is not None:
            row["conversation"] = conversation
            fact = current["source"]["proof"]["fact"]
            row["news_names"] = news_names(fact, owner.all_cats, game.clan)
        if reaction is not None:
            row["remembrance"] = reaction
        if "continuation_of" in current:
            row["continuation_of"] = deepcopy(current["continuation_of"])
        beginning = history_beginning(actor)
        beginning.setdefault(KEY, dict(schema=1, moments=[]))["moments"].append(row)
        participants = people
        ids = [cat.ID for cat in participants]
        home = groups(game.clan).get(current["group"])
        place = (
            str(getattr(home, "displayname", getattr(home, "name", ""))).removesuffix(
                "Clan"
            )
            + "Clan"
            if home is not None
            else {"kittypet": "Twoleg home", "loner": "Loner shelter",
                  "rogue": "Rogue shelter"}.get(rank(actor), "Outside the Clans")
        )
        brook_record_life(
            participants,
            game.clan.age,
            place,
            "Childhood memory",
            text,
            dict(
                ww_tick=current["tick"],
                private=True,
                clan_group=current["group"],
                childhood_scene=current["scene"],
                childhood_choice=selected["label"],
                relationship_changes=changes,
                **(
                    {"continuation_of": deepcopy(current["continuation_of"])}
                    if "continuation_of" in current
                    else {}
                ),
            ),
            key=f"childhood|{actor.ID}|{current['tick']}",
            recipients=ids,
            observers=ids,
        )
        game.cur_events_list[:] = [
            event
            for event in game.cur_events_list
            if not offered(event, actor.ID, current["tick"])
        ]
        involved = list(ids)
        if current["scene"] == "returned_hunters" and choice == 1:
            involved.extend(current["source"]["proof"]["catch"]["cats"])
        if conversation is not None:
            involved.extend(news_people(fact))
        if reaction is not None and reaction.get("cause") in owner.all_cats:
            involved.append(reaction["cause"])
        event = Single_Event(
            escape(text),
            ["misc", "relation"] if other else ["misc"],
            list(dict.fromkeys(involved)),
        )
        event._ww_event_unknown_fields = {
            KEY: dict(
                actor=actor.ID,
                tick=current["tick"],
                scene=current["scene"],
                source=current.get("source", {}).get("seal"),
                participants=ids,
                learned=conversation["uid"] if conversation is not None else None,
            )
        }
        game.cur_events_list.insert(0, event)
        switch_set_value(Switch.saved_clan, False)
    return deepcopy(row)


def offered(event, actor, now):
    fields = getattr(event, "_ww_event_unknown_fields", None)
    row = fields.get(KEY) if isinstance(fields, dict) else None
    return (
        isinstance(row, dict)
        and row.get("actor") == actor
        and row.get("tick") == now
        and row.get("opportunity") is True
    )


def past_event(event, actor, when):
    from .camp_social_invites import REPLY_HINT
    from .event_records import current_prompt

    if prompt := current_prompt(event, actor, when):
        story = copy(event)
        story.text = escape(prompt["recap"])
        story._ww_event_unknown_fields = dict(event._ww_event_unknown_fields)
        del story._ww_event_unknown_fields["ww_weekly_prompt"]
        return story
    if isinstance(getattr(event, 'text', None), str) and event.text.endswith((REPLY_HINT, SECRET_HINT)):
        story = copy(event)
        story.text = event.text.removesuffix(REPLY_HINT).removesuffix(SECRET_HINT)
        return story
    if not offered(event, actor, when) or not isinstance(event.text, str):
        return event
    # The moment has passed. Keep its story without offering an expired choice.
    story = copy(event)
    story.text = event.text.removesuffix(INVITATION).removesuffix(OUTSIDE_INVITATION).removesuffix(_OLD_INVITATION)
    return story


def offer(owner, game):

    actor = game.clan.your_cat
    if not young(actor) or not present(actor, owner, game):
        return

    proposal = ordinary(owner, game)
    if proposal["completed"] or any(
        offered(event, actor.ID, proposal["tick"]) for event in game.cur_events_list
    ):
        return
    from scripts.event_class import Single_Event

    text = proposal["opening"]
    text += OUTSIDE_INVITATION if outside(actor) else INVITATION
    event = Single_Event(
        escape(text),
        ["misc"],
        [actor.ID] + ([proposal["partner"]] if proposal["partner"] else []),
    )
    event._ww_event_unknown_fields = {
        KEY: dict(actor=actor.ID, tick=proposal["tick"], opportunity=True)
    }
    game.cur_events_list.insert(0, event)
