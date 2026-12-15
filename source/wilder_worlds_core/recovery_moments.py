from copy import deepcopy
from hashlib import sha256
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from .services import history_beginning, optional_callback, rank
from .hearing_jurisdiction import current_group, member

KEY = "ww_recovery_moments"
KINDS = ("visit", "care", "return", "rest")


class RecoveryError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise RecoveryError(message)


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def conditions(actor):
    result = []
    for kind, rows in (("illness", actor.illnesses), ("injury", actor.injuries)):
        for name, row in sorted(rows.items()):
            if name == "pregnant":
                continue
            meta = row.get("ww_weekly_recovery", {}).get("recovery", {})
            result.append(
                dict(
                    kind=kind,
                    name=name,
                    severity=row["severity"],
                    onset=meta.get("onset"),
                )
            )
    return result


def present(cat, owner, game):
    if (
        cat is None
        or owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or cat.faded
        or not cat.in_camp
        or cat.moons < 0
    ):
        return False
    group = current_group(cat, game.clan)
    if group is None or cat.status.is_lost(group) or cat.status.is_exiled(group):
        return False
    physical = optional_callback(game, "native.camp.physical-presence")
    if physical is not None:
        return bool(physical()(cat))
    away = optional_callback(game, "native.camp.away_on_journey")
    return not (away and away(cat))


def eligible(owner, game):
    actor = game.clan.your_cat
    from .recovery_history import recent

    return present(actor, owner, game) and bool(
        conditions(actor) or actor.moons >= 1 and recent(actor, game)
    )


def read(actor):
    from .recovery_dialogue import validate as validate_dialogue

    value = (actor.history.beginning or {}).get(KEY, dict(schema=1, moments=[]))
    require(
        isinstance(value, dict)
        and value.get("schema") == 1
        and isinstance(value.get("moments"), list),
        "Your recovery memories need review. Their original data has been preserved.",
    )
    seen = set()
    previous = -1
    for row in value["moments"]:
        require(
            isinstance(row, dict)
            and type(row.get("tick")) is int
            and row["tick"] >= previous
            and row.get("kind") in KINDS
            and (row["tick"], row["kind"]) not in seen
            and isinstance(row.get("title"), str)
            and isinstance(row.get("text"), str)
            and isinstance(row.get("choice"), str)
            and isinstance(row.get("participants"), list)
            and all(isinstance(i, str) for i in row["participants"])
            and isinstance(row.get("changes"), dict)
            and isinstance(row.get("facts"), dict),
            "A recovery memory needs review. Its original record has been preserved.",
        )
        seen.add((row["tick"], row["kind"]))
        previous = row["tick"]
        validate_dialogue(row)
        if row["kind"] == "rest":
            from .patient_rest import valid_memory

            require(
                valid_memory(row, actor),
                "Your chosen rest time lost its recovery record. Its original history has been preserved.",
            )
    return deepcopy(value)


def contagious(actor):

    from scripts.cat.constants import ILLNESSES

    return any(
        row.get("infectiousness", ILLNESSES.get(name, {}).get("infectiousness", 0)) > 0
        for name, row in actor.illnesses.items()
    )


def friend(actor, other):
    if actor is other:
        return False
    from .close_gifts import known_family

    a, b = actor.relationships.get(other.ID), other.relationships.get(actor.ID)
    if a is None or b is None:
        return False
    if min(a.like, b.like, a.trust, b.trust) < 0:
        return False
    if known_family(actor, other):
        return min(a.like, b.like) >= 10 and min(a.comfort, b.comfort) >= 10
    if other.ID in actor.mate and actor.ID in other.mate:
        return min(a.like, b.like) >= 20 and min(a.trust, b.trust) >= 10
    return min(a.like, b.like) >= 40 and min(a.trust, b.trust) >= 20


def available(cat, actor, owner, game):
    if (
        not present(cat, owner, game)
        or cat is actor
        or not member(cat, current_group(actor, game.clan))
        or cat.not_working()
        or contagious(cat)
    ):
        return False
    if cat.status.is_shunned(cat.status.group_ID):
        return False
    return True


def flower(visitor, actor):
    from .accessory_milestones import FLOWERS, supported

    pool = FLOWERS & supported()
    return next(
        (
            item
            for item in sorted(set(visitor.pelt.inventory) & pool)
            if item not in visitor.pelt.accessory
            and item not in actor.pelt.inventory
            and item not in actor.pelt.accessory
        ),
        None,
    )


def meal(owner, game, actor):
    from .medical_care import patient_scope

    with patient_scope(owner, game, actor):
        pile = game.clan.freshkill_pile
        nutrition = pile.nutrition_info.get(actor.ID) if pile is not None else None
        return bool(
            pile is not None
            and pile.total_amount > 0
            and nutrition is not None
            and nutrition.current_score < nutrition.max_score
        )


def care_facts(doctor, actor, owner, game, condition):
    from .medicine_knowledge import known, RECIPES
    from .medical_care import patient_scope, available_herbs

    name = condition["name"]
    recipe = RECIPES.get(name)
    knows = bool(recipe and "remedy:" + name in known(doctor))
    with patient_scope(owner, game, actor):
        stock = (
            available_herbs(game, actor)
            if game.clan.herb_supply is not None
            and getattr(game.clan, "game_mode", "expanded") != "classic"
            else None
        )
    return dict(
        condition=deepcopy(condition),
        doctor=doctor.ID,
        remedy=recipe["name"] if knows else None,
        ingredients={herb: stock.get(herb, 0) for herb in recipe["ingredients"]}
        if knows and stock is not None
        else None,
    )


def visitor_access(actor, doctor, active):
    from .medical_care import patient_tab

    infectious = contagious(actor)
    severe = any(condition["severity"] == "severe" for condition in active)
    in_den = patient_tab(actor) == "in_den"
    reason = (
        "contagious"
        if infectious
        else "undisturbed_rest"
        if severe
        else "healer_permission"
        if in_den and doctor is not None
        else "no_healer_available"
        if in_den
        else "quiet_company"
    )
    return dict(
        access="outside"
        if infectious or severe or in_den and doctor is None
        else "quiet",
        reason=reason,
        doctor=doctor.ID if reason == "healer_permission" else None,
    )


def visitor_guidance(access, doctor):
    if access["reason"] == "contagious":
        return "Close visits and shared prey must wait while your illness is contagious. A friend can speak from a distance if you feel up to listening."
    if access["reason"] == "undisturbed_rest":
        return "Your current condition needs undisturbed rest. A short greeting from a distance is enough; your friends can leave you to sleep whenever you need."
    if access["reason"] == "no_healer_available":
        return "No working medicine cat is available to check a close visit right now. Your friend can speak from a distance instead."
    if access["reason"] == "healer_permission":
        return f"{doctor.name} says a short, quiet visit is all right if you want company. You can ask your visitor to leave whenever you need rest."
    return "Quiet company is available if you want it. You can ask for rest instead."


def proposals(owner, game):
    actor = game.clan.your_cat
    now = tick(game)
    memories = read(actor)["moments"]
    if not present(actor, owner, game):
        return []
    require(
        not memories or memories[-1]["tick"] <= now,
        "Your recovery memories are ahead of this week. Reload your last save.",
    )
    completed = {row["kind"]: row for row in memories if row["tick"] == now}
    if not eligible(owner, game):
        return [
            dict(kind=kind, completed=True, memory=row)
            for kind, row in completed.items()
            if row.get("dialogue", {}).get("state") == "awaiting_reply"
        ]
    local = [
        cat for cat in owner.all_cats.values() if available(cat, actor, owner, game)
    ]
    friends = [cat for cat in local if friend(actor, cat)]

    def bond(cat):
        a, b = actor.relationships[cat.ID], cat.relationships[actor.ID]
        return (-(a.like + b.like + a.comfort + b.comfort), cat.ID)

    visitor = min(friends, key=bond, default=None)
    rows = []
    active = conditions(actor)
    doctors = [cat for cat in local if rank(cat) == "medicine cat"]
    doctor = min(doctors, key=lambda cat: (-cat.moons, cat.ID), default=None)
    news_cache = {}

    def camp_news(speaker):
        if speaker.ID not in news_cache:
            from .social_news import options as news_options

            news_cache[speaker.ID] = news_options(speaker, actor, owner, game).get(
                "news"
            )
        return deepcopy(news_cache[speaker.ID])

    access = visitor_access(actor, doctor, active)
    signature = dict(
        actor=actor.ID,
        tick=now,
        group=current_group(actor, game.clan),
        conditions=active,
    )
    if "rest" in completed:
        rows.append(dict(kind="rest", completed=True, memory=completed["rest"]))
    else:
        from .patient_rest import proposal as rest_proposal

        rest = rest_proposal(owner, game, signature)
        if rest is not None:
            rows.append(rest)
    if "visit" in completed:
        rows.append(dict(kind="visit", completed=True, memory=completed["visit"]))
    elif visitor is not None and active:
        infectious = contagious(actor)
        close = access["access"] == "quiet"
        gift = flower(visitor, actor) if close else None
        feeding = close and actor.moons >= 1 and meal(owner, game, actor)
        variant = (
            int(sha256(f"{actor.ID}|{visitor.ID}|{now}".encode()).hexdigest()[:8], 16)
            % 3
        )
        if not close:
            opening = (
                f"{visitor.name} waits a little way from your resting place and asks if you feel up to talking. "
                + visitor_guidance(access, doctor)
            )
        elif access["reason"] == "healer_permission":
            opening = (
                f"{visitor.name} checks whether you feel up to some company. "
                if visitor is doctor
                else f"{visitor.name} checks with {doctor.name} before approaching your nest. "
            ) + visitor_guidance(access, doctor)
        else:
            opening = (
                f"{visitor.name} pauses beside your nest and asks whether you would like some company.",
                f"{visitor.name} slows on seeing you resting. There is time for a quiet visit, if you want one.",
                f"{visitor.name} comes to check on you. You can invite them to stay or ask for some quiet.",
            )[variant]
        choices = [
            dict(id="company", label="Let them keep you company"),
            dict(id="rest", label="Ask for a quiet rest"),
        ]
        if gift:
            choices.insert(1, dict(id="flower", label="Accept their " + gift.lower()))
        if feeding:
            choices.insert(1, dict(id="meal", label="Accept help with your meal"))
        news = camp_news(visitor)
        if news:
            choices.insert(1, dict(id="news", label="Ask what has been happening"))
        rows.append(
            dict(
                **signature,
                kind="visit",
                completed=False,
                title="A familiar visitor",
                partner=visitor.ID,
                opening=opening,
                choices=choices,
                facts=dict(
                    contagious=infectious,
                    flower=gift,
                    meal=feeding,
                    variant=variant,
                    news=news,
                    visitation=access,
                ),
            )
        )
    if "care" in completed:
        rows.append(dict(kind="care", completed=True, memory=completed["care"]))
    elif doctor is not None and active:
        from .medical_care import patient_tab
        from .medicine_knowledge import known

        chosen = next((row for row in active if row["severity"] != "minor"), active[0])
        colleague = next(
            (
                cat
                for cat in sorted(local, key=lambda cat: cat.ID)
                if cat is not doctor
                and rank(cat) in ("medicine cat", "medicine cat apprentice")
                and (
                    rank(cat) == "medicine cat"
                    or chosen["kind"] == "illness"
                    and "illness:" + chosen["name"] in known(cat)
                )
            ),
            None,
        )
        overhear = (
            actor.moons >= 1
            and patient_tab(actor) == "in_den"
            and colleague is not None
        )
        facts = care_facts(doctor, actor, owner, game, chosen)
        facts.update(colleague=colleague.ID if overhear else None, visitation=access)
        news = camp_news(doctor)
        if news:
            facts["news"] = news
        opening = (
            f"From your nest in the medicine den, you can hear {doctor.name} and {colleague.name} "
            f"discussing your {chosen['name']}. You can listen or ask them about your care."
            if overhear
            else f"{doctor.name} has a moment to check on your {chosen['name']}. You can ask about your care, or keep resting."
        )
        choices = [
            dict(id="listen", label="Listen quietly"),
            dict(id="ask", label="Ask what they are watching for"),
            dict(id="visitors", label="Ask whether visitors can come in"),
            dict(id="rest", label="Let them know you need sleep"),
        ]
        if news:
            choices.insert(
                3, dict(id="news", label="Ask what you have missed around camp")
            )
        rows.append(
            dict(
                **signature,
                kind="care",
                completed=False,
                title="Within earshot" if overhear else "A healer’s check-in",
                partner=doctor.ID,
                opening=opening,
                choices=choices,
                facts=facts,
            )
        )
    from .recovery_history import recent, clearance

    episode = recent(actor, game)
    checked = clearance(actor, game, episode) if episode is not None else None
    if "return" in completed:
        rows.append(dict(kind="return", completed=True, memory=completed["return"]))
    elif (
        not active
        and actor.moons >= 1
        and doctor is not None
        and episode is not None
        and not (checked and checked["source"]["approved"])
    ):
        choices = [
            dict(id="walk", label="Try a short, gentle walk"),
            dict(id="rest", label="Discuss this another time"),
        ]
        runtime = getattr(game, "_wilder_worlds_runtime", None)
        assessments = (
            runtime is not None
            and "the-warriors-path.assessment" in runtime.capabilities
        )
        if assessments and rank(actor) == "apprentice" and actor.moons >= 10:
            choices.insert(
                1, dict(id="postpone", label="Ask for more time before assessment")
            )
        rows.append(
            dict(
                **signature,
                kind="return",
                completed=False,
                title="Returning to your duties",
                partner=doctor.ID,
                opening=f"Your {episode['source']['name']} has finished healing. {doctor.name} can check how comfortable a short, level-ground walk feels before you return to demanding duties. The check covers easy movement and balance.",
                choices=choices,
                facts=dict(episode=episode),
            )
        )
    return rows


def response(proposal, choice, actor, other):
    if proposal["kind"] == "rest":
        return "You leave other company for later and settle into your bedding. This time is set aside for rest. Healing will be checked when the week advances; serious conditions may still need continued care."
    if proposal["kind"] in ("visit", "care") and choice == "news":
        distance = (
            " Speaking from a distance,"
            if proposal["facts"]["visitation"]["access"] == "outside"
            else ""
        )
        return (
            f"You ask {other.name} what has been happening while you rest."
            + distance
            + f" {other.name} tells you: “"
            + proposal["facts"]["news"]["statement"]
            + "”"
        )
    if proposal["kind"] == "return":
        if choice == "rest":
            return f"You tell {other.name} that you would rather discuss returning to your duties another time. They leave you to settle at your own pace."
        if choice == "postpone":
            return f"You tell {other.name} that you would prefer more time before a final assessment. They agree to let the assessment wait until next week and keep your completed training on record."
        return (
            f"{other.name} watches you walk a short, level stretch beside the medicine den, turn and settle your weight without rushing. "
            "You discuss the movements together. With your injury healed and no active condition requiring rest, the check supports gentle ground-level practice. "
            "A mentor should still adapt the next lesson to what you can do; climbing, swimming and strenuous exercise were not tested."
        )
    if proposal["kind"] == "visit":
        if choice == "rest":
            return f"You let {other.name} know that you need some quiet. They wish you an easier rest and leave you to sleep."
        if choice == "flower":
            return (
                f"{other.name} sets {proposal['facts']['flower'].lower()} beside your nest. "
                f"You thank them for thinking of you. Added to {actor.name}’s inventory: {proposal['facts']['flower'].lower()}."
            )
        if choice == "meal":
            return f"{other.name} brings prey from your Clan’s own stores and waits while you eat what you can. You are grateful for the company as well as the meal."
        if proposal["facts"]["visitation"]["access"] == "outside":
            return f"{other.name} stays back while you talk. Neither of you shares prey or bedding; a familiar voice is company enough for now."
        variant = proposal["facts"]["variant"]
        return (
            f"You make room for {other.name} to settle nearby. You talk for a while, with no need to pretend you have the energy for anything more.",
            f"{other.name} listens as you admit how slowly the time seems to pass. They stay beside you until your answers grow sleepy.",
            f"You ask {other.name} to stay a little longer. Their familiar presence makes the sounds of camp feel less distant.",
        )[variant]
    if choice == "rest":
        return f"You let {other.name} know that you need sleep. They lower their voice and leave you to rest; there is no need to turn every check-in into a conversation."
    facts = proposal["facts"]
    condition = facts["condition"]
    if choice == "visitors":
        return (
            f"You ask {other.name} whether friends can visit while you recover. "
            + visitor_guidance(facts["visitation"], other)
        )
    attention = {
        "minor": "rest and another check",
        "major": "continued care",
        "severe": "close care",
    }[condition["severity"]]
    text = (
        f"{other.name} explains that your {condition['name']} still needs {attention}. "
    )
    text += (
        "You ask what would concern them. They tell you to call them if you feel worse, rather than trying to return to your duties too soon. "
        if choice == "ask"
        else "You listen while they review your need for rest and another check if your condition changes. "
    )
    if facts["remedy"]:
        if facts["ingredients"] is None:
            text += f"They discuss {facts['remedy'].lower()}. "
        else:
            missing = [
                herb for herb, count in facts["ingredients"].items() if count < 1
            ]
            text += (
                f"They discuss {facts['remedy'].lower()}, but point out that the clinic is short of "
                + ", ".join(missing)
                + ". "
                if missing
                else f"They discuss {facts['remedy'].lower()}; its ingredients are currently in this clinic’s stores. "
            )
    text += "You settle back into your nest with a better sense of what the healer is watching for."
    return text


def commit(owner, game, proposal, choice):
    from integration.quarter_moon.acute_boundary import world_lock
    from .medicine_knowledge import transaction
    from .medical_care import patient_scope
    from .personal_knowledge import learn
    from .life_events import brook_record_life
    from scripts.event_class import Single_Event

    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        current = next(
            (row for row in proposals(owner, game) if row["kind"] == proposal["kind"]),
            None,
        )
        require(
            current == proposal and not current["completed"],
            "Your condition or company changed. Reopen your recovery time.",
        )
        require(
            choice in {row["id"] for row in current["choices"]},
            "Choose one of the responses shown.",
        )
        actor = game.clan.your_cat
        other = owner.all_cats[current["partner"]]
        text = response(current, choice, actor, other)
        effects = {}
        extra = {}
        if current["kind"] == "return" and choice != "rest":
            from .recovery_history import record_check

            require(
                not conditions(actor) and not actor.not_working(),
                "An active condition needs care before a return-to-duty check. Reopen your recovery time.",
            )
            require(
                record_check(
                    actor, other, game, current["facts"]["episode"], choice == "walk"
                ),
                "The recovery check could not be recorded. Its original history has been preserved.",
            )
            extra["return_to_duty"] = choice == "walk"
        if current["kind"] == "visit" and choice == "flower":
            item = current["facts"]["flower"]
            other.pelt.inventory.remove(item)
            actor.pelt.inventory.append(item)
            extra["item"] = item
        elif current["kind"] == "visit" and choice == "meal":
            with patient_scope(owner, game, actor):
                pile = game.clan.freshkill_pile
                nutrition = pile.nutrition_info[actor.ID]
                before = nutrition.current_score
                food = pile.total_amount
                already = list(pile.already_fed)
                try:
                    pile.already_fed[:] = [cat for cat in already if cat is not actor]
                    pile.feed_cats([actor], is_manual_feeding=True)
                finally:
                    pile.already_fed[:] = already + (
                        [] if actor in already else [actor]
                    )
                require(
                    nutrition.current_score > before and pile.total_amount < food,
                    "There is no suitable prey available for this meal now.",
                )
                extra["nutrition"] = nutrition.current_score - before
                extra["prey_used"] = food - pile.total_amount
        elif current["kind"] in ("visit", "care") and choice == "news":
            from .recovery_dialogue import begin as begin_dialogue

            extra["dialogue"] = begin_dialogue(current, actor, other, owner, game)
            extra["heard_news"] = current["facts"]["news"]["uid"]
        if current["kind"] != "rest" and choice not in ("rest", "news"):
            from .leadership_journey import change

            delta = (
                (("like", 2), ("comfort", 3))
                if current["kind"] == "visit"
                else (("trust", 2), ("respect", 1))
            )
            effects[actor.ID] = change(actor, other, delta, text)
            effects[other.ID] = change(other, actor, (("like", 1), ("trust", 1)), text)
        if current["kind"] == "care" and choice not in ("rest", "visitors", "news"):
            facts = deepcopy(current["facts"])
            facts.pop("news", None)
            condition = facts["condition"]
            source = f"recovery-care|{actor.ID}|{current['tick']}"
            require(
                learn(
                    actor,
                    ["care-observation:" + condition["kind"] + ":" + condition["name"]],
                    game.clan.age,
                    source,
                    dict(
                        method="personally heard bedside discussion",
                        tick=current["tick"],
                        **deepcopy(facts),
                    ),
                    preserve_history=True,
                ),
                "Your personal care notes could not be recorded. Their original data has been preserved.",
            )
        if current["kind"] == "rest":
            from .patient_rest import complete as complete_rest

            extra["patient_rest"] = complete_rest(owner, game, current, text)
        participants = list(dict.fromkeys([actor.ID, other.ID]))
        if (
            current["kind"] == "care"
            and current["facts"]["colleague"]
            and choice not in ("rest", "news")
        ):
            participants.append(current["facts"]["colleague"])
        permission = current["facts"].get("visitation", {}).get("doctor")
        if current["kind"] == "visit" and permission and permission not in participants:
            participants.append(permission)
        retained_facts = deepcopy(current["facts"])
        if choice != "news":
            retained_facts.pop("news", None)
        if current["kind"] == "care" and choice in ("rest", "visitors", "news"):
            for key in ("remedy", "ingredients"):
                retained_facts.pop(key, None)
        if current["kind"] == "care" and choice == "news":
            retained_facts["colleague"] = None
        row = dict(
            kind=current["kind"],
            tick=current["tick"],
            title="News from " + str(other.name)
            if choice == "news"
            else current["title"],
            choice=next(c["label"] for c in current["choices"] if c["id"] == choice),
            text=text,
            participants=participants,
            group=current["group"],
            conditions=deepcopy(current["conditions"]),
            facts=retained_facts,
            changes=effects,
            **extra,
        )
        history_beginning(actor).setdefault(KEY, dict(schema=1, moments=[]))[
            "moments"
        ].append(row)
        brook_record_life(
            [owner.all_cats[i] for i in participants],
            game.clan.age,
            "Medicine den"
            if current["kind"] == "return"
            or current["kind"] == "care"
            and current["facts"]["colleague"]
            else "Your resting place",
            "Recovery moment",
            text,
            dict(
                private=True,
                ww_tick=current["tick"],
                recovery_moment=current["kind"],
                relationship_changes=effects,
                **{key: value for key, value in extra.items() if key != "dialogue"},
            ),
            key=f"recovery-moment|{actor.ID}|{current['tick']}|{current['kind']}",
            recipients=[actor.ID],
            observers=[actor.ID],
        )
        game.cur_events_list.append(
            Single_Event(
                escape(text),
                ["health", "relation"] if effects else ["health"],
                participants,
            )
        )
        return deepcopy(row)
