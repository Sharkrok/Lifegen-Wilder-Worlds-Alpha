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


def present(cat, owner, game, *, physical=None):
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
    if physical is not None:
        return bool(physical(cat))
    provider = optional_callback(game, "native.camp.physical-presence")
    if provider is not None:
        return bool(provider()(cat))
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
        return "You’re still contagious. Friends can call over to you, but sharing a nest or a meal will have to wait."
    if access["reason"] == "undisturbed_rest":
        return "A quick hello from a few tail-lengths away is plenty for now. You need your sleep."
    if access["reason"] == "no_healer_available":
        return "There’s no medicine cat here to ask, so visitors will have to keep their distance."
    if access["reason"] == "healer_permission":
        return f'{doctor.name} tells you, “Just a short visit. Say when you’ve had enough.”'
    return "A little quiet company is fine, if you feel up to it."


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
    from .read_queries import scope

    with scope(game):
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
                f"“Awake?” {visitor.name} calls softly from a few tail-lengths away. "
                + visitor_guidance(access, doctor)
            )
        elif access["reason"] == "healer_permission":
            opening = (
                f'{visitor.name} peeks in. “I’ve got a little time. Want some company?”'
                if visitor is doctor
                else f'{visitor.name} waits for a nod from {doctor.name}. '
                + visitor_guidance(access, doctor)
            )
        else:
            opening = (
                f'{visitor.name} peers over the edge of your nest. “Is there room for me in there?”',
                f'“Psst. Are you awake?” {visitor.name} waits for a flick of your ear.',
                f'{visitor.name} pauses beside you. “Feel like talking, or should I come back later?”',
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

        chosen = max(active, key=lambda row: {"minor": 0, "major": 1, "severe": 2}.get(row["severity"], 1))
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
        concern = {
            "grief stricken": "how you’ve been coping with the loss",
            "recovering from birth": "how you’re doing after giving birth",
            "malnourished": "how much you’ve been eating",
            "starving": "how much you’ve been eating",
        }.get(chosen["name"], "your " + chosen["name"])
        opening = (
            f"From your nest you can hear {doctor.name} talking to {colleague.name} "
            f"about {concern}. They’re close enough to hear you if you speak up."
            if overhear
            else f'{doctor.name} comes to check on {concern}. “How are you feeling today?”'
        )
        choices = [
            dict(id="listen", label="Listen quietly"),
            dict(id="ask", label="What should I watch for?"),
            dict(id="visitors", label="Can my friends visit?"),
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
                title="Back on your paws",
                partner=doctor.ID,
                opening=(
                    f"You’ve healed well after your {episode['source']['name']}. {doctor.name} nods toward the clearing. "
                    "“Want to walk a little way with me? Just to see how steady you feel.”"
                ),
                choices=choices,
                facts=dict(episode=episode),
            )
        )
    return rows


def response(proposal, choice, actor, other, *, owner=None, game=None):
    if proposal["kind"] == "rest":
        return "You knead the moss until it’s just right, tuck your nose under your tail and let the sounds of camp fade."
    if proposal["kind"] in ("visit", "care") and choice == "news":
        fact = proposal["facts"]["news"]
        from .death_words import account

        statement = fact["statement"]
        if exchange := account(fact, other, actor, owner):
            statement = exchange["intro"]
        elif fact.get("kind") == "ceremony" and fact.get("firsthand"):
            from .social_news_ui import ceremony_opening

            statement = ceremony_opening(fact, other, actor, owner, game)
        elif fact.get("announcement") and fact.get("firsthand"):
            if other.ID == fact["announcer"]:
                statement = f'I told the Clans at the Gathering. {fact["announcement"]}'
            else:
                statement = (
                    f'Here’s what {fact["announced_by"]} said at the Gathering. '
                    f'‘{fact["announcement"]}’'
                )
        if proposal["facts"]["visitation"]["access"] == "outside":
            return f'{other.name} stays a few tail-lengths away. “{statement}”'
        return f'{other.name} settles beside your nest. “{statement}”'
    if proposal["kind"] == "return":
        if choice == "rest":
            return f'“Another time?” you ask. {other.name} nods. “There’s no hurry.”'
        if choice == "postpone":
            return (
                f'“I don’t feel ready for my assessment,” you tell {other.name}. '
                '“Then we’ll wait until next week. You won’t have to repeat the training you’ve done.”'
            )
        return (
            f'You walk a little way with {other.name}, turn and come back. '
            '“Steady both ways. You can try some gentle practice on flat ground. '
            'Let’s leave climbing, swimming and anything strenuous for another day.”'
        )
    if proposal["kind"] == "visit":
        if choice == "rest":
            return f'“I’m so tired,” you murmur. “Then sleep,” {other.name} says softly, slipping away.'
        if choice == "flower":
            gift = proposal["facts"]["flower"].lower()
            return (
                f'{other.name} sets the {gift} beside your nest. “Thought this might cheer you up.” '
                f'You reach out to touch it with your nose. Added to your inventory — {gift}.'
            )
        if choice == "meal":
            return f'{other.name} brings you something from the fresh-kill pile. “Take your time. I’ll stay while you eat.”'
        if proposal["facts"]["visitation"]["access"] == "outside":
            return (
                f'{other.name} stays back. “I’ll talk quietly. Flick your tail if you can’t hear me.” '
                'You trade stories until your eyes start to close.'
            )
        close = other.relationships[actor.ID].trust >= 40
        if close:
            return (
                f'“Stay a little longer?” you ask. {other.name} settles against you. “I was hoping you’d ask.”',
                f'“I miss you,” you admit. {other.name} rests their chin on the edge of your nest. “I miss you too.”',
                f'You open your mouth to apologize for yawning. {other.name} nudges you. “Go ahead and sleep. I’ll stay.”',
            )[proposal["facts"]["variant"]]
        return (
            f'You shuffle over to make room. {other.name} settles beside you with a pleased little sigh.',
            f'“The days are so long in here,” you sigh. {other.name} grins. “Want to hear something funny, then?”',
            f'{other.name} gets halfway through a story before you yawn. “I’ll save the good part for later.”',
        )[proposal["facts"]["variant"]]
    if choice == "rest":
        return f'You let out a long yawn. {other.name} lowers their voice. “I’ll check on you later. Sleep well.”'
    facts = proposal["facts"]
    condition = facts["condition"]
    if choice == "visitors":
        guidance = visitor_guidance(facts["visitation"], other)
        if facts["visitation"]["reason"] != "healer_permission":
            guidance = f'{other.name} answers, “{guidance}”'
        return f'“Can my friends visit?” you ask. {guidance}'
    name = condition["name"]
    advice = {
        "minor": "Get some rest. I’ll come back to see how you’re doing.",
        "major": "I’ll need to look in on you again. Give yourself time to heal.",
        "severe": "I’ll keep a close watch on you. Save your strength for now.",
    }.get(condition["severity"], "I’ll look in on you again later.")
    if name.endswith("cough"):
        advice = "If the coughing keeps you awake tonight, call for me. Even if I’m asleep."
    elif name in ("broken bone", "broken back", "broken jaw", "broken leg"):
        advice = "If the ache gets sharper when you shift in your nest, tell me where it hurts."
    elif name in ("claw-wound", "bite-wound", "cat bite", "dog bite", "fox bite"):
        advice = "Let me know if the wound starts to sting more, or if you feel hot under your pelt."
    elif name in ("starving", "malnourished"):
        advice = "Tell me if you feel too weak to eat. I can stay with you while you try."
    elif name == "grief stricken":
        advice = "If you can’t sleep tonight, call for me. We don’t have to talk."
    elif name == "recovering from birth":
        advice = "If you’re too sore to get comfortable, call me over. Let someone fuss over you for a change."
    elif choice == "ask":
        advice = "If you feel any worse, call for me straight away. " + advice

    follow_up = ""
    if facts["remedy"]:
        remedy = facts["remedy"].lower()
        stock = facts["ingredients"]
        if stock is None:
            follow_up = f' {other.name} explains what the {remedy} is for.'
        else:
            missing = [herb.replace("_", " ") for herb, count in stock.items() if count < 1]
            if missing:
                from .litter_news import joined_names

                advice += f" I’d like to make the {remedy}, but we’re short of {joined_names(missing)}."
            else:
                advice += f" We’ve got everything we need for the {remedy}."

    if choice == "ask":
        lead = f'“What should I watch for?” you ask {other.name}.'
    elif facts.get("colleague"):
        lead = f'You listen until {other.name} turns back to you.'
    else:
        lead = f'You listen as {other.name} goes on.'
    return f'{lead} “{advice}”{follow_up}'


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
        text = response(current, choice, actor, other, owner=owner, game=game)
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
