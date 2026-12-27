from copy import deepcopy
import random

from .hearing_jurisdiction import current_group, member
from .services import history_beginning, physically_in_camp
from .young_parenthood import tick, adjust, record

KEY = "ww_partner_kits"


def state(cat):
    value = history_beginning(cat).setdefault(KEY, {})
    value.setdefault("attempts", {})
    return value


def direct(first, second):
    return second.ID in first.mate and first.ID in second.mate


def living_mates(cat):
    from scripts.cat.cats import Cat

    return [
        mate
        for identifier in cat.mate
        if (mate := Cat.all_cats.get(identifier)) is not None
        and not mate.dead
        and not mate.faded
        and cat.ID in mate.mate
    ]


def affair(first, second):
    if direct(first, second):
        return False
    return any(
        mate is not partner
        for cat, partner in ((first, second), (second, first))
        for mate in living_mates(cat)
    )


def established(first, second):
    for cat, partner in ((first, second), (second, first)):
        if partner.ID in (cat.history.beginning or {}).get("brook_affair_partners", {}):
            return True
        rel = cat.relationships.get(partner.ID)
        if any(
            " shared a secret meeting with " + str(partner.name) + "." in str(line)
            for line in getattr(rel, "log", ())
        ):
            return True
    return False


def active_intent(game):
    actor = game.clan.your_cat
    intent = (actor.history.beginning or {}).get(KEY, {}).get("intent")
    if (not isinstance(intent, dict) or intent.get("resolved")
            or type(intent.get("created_tick")) is not int
            or type(intent.get("due_tick")) is not int
            or not intent["created_tick"] <= tick(game) <= intent["due_tick"]):
        return None
    from scripts.cat.cats import Cat

    partner = Cat.all_cats.get(intent.get("partner"))
    group = current_group(actor, game.clan)
    if (
        group is None or group != intent.get("group")
        or not partner
        or not direct(actor, partner)
        or current_group(partner, game.clan) != group
    ):
        return None
    return intent, partner


def refresh_intent(game):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    current = active_intent(game)
    # The switch belongs to the running game. A plan belongs to this player and save.
    switch_set_value(Switch.have_kits, current is not None)
    if current is None:
        intent = (game.clan.your_cat.history.beginning or {}).get(KEY, {}).get("intent")
        if isinstance(intent, dict) and intent:
            intent["resolved"] = True


def cross_request(first, second, game, *, commit=False):
    from .services import optional_callback
    callback = optional_callback(game, "native.social.family.request")
    return callback(first, second, game, commit=commit) if callback else None


def invitation_block(game, cat, group):
    you = cat is game.clan.your_cat
    if not member(cat, group):
        return "You need to be in the same Clan to ask here."
    if cat.status.is_lost(group) or not physically_in_camp(game, cat):
        return "Return to camp first." if you else f"Wait for {cat.name} to return to camp."
    if cat.status.is_shunned(group):
        return "You’re being shunned." if you else f"The Clan is shunning {cat.name}."
    from .medical_care import contagious
    if contagious(cat):
        return "You’re in isolation." if you else f"{cat.name} is in isolation."
    if cat.not_working():
        if cat.illnesses or cat.injuries:
            return "You need time to recover." if you else f"{cat.name} needs time to recover."
        return "You can’t resume your duties yet." if you else f"{cat.name} can’t resume normal duties yet."
    return ""


def reason(first, second, game, pregnancy, settings):
    if (
        first is None
        or second is None
        or first is second
        or min(first.moons, second.moons) < 14
    ):
        return "Both cats must be at least fourteen moons old."
    invitation = cross_request(first, second, game)
    value = (first.history.beginning or {}).get(KEY, {})
    receipt = value.get("attempts", {}).get(second.ID, {})
    old = value.get("intent")
    if receipt.get("tick") == tick(game) or (
            isinstance(old, dict) and old.get("created_tick") == tick(game)
            and old.get("partner") == second.ID):
        return f"You’ve already asked {second.name} about kits this week."
    if invitation is not None:
        return invitation
    group = current_group(first, game.clan)
    for cat in (first, second):
        if blocked := invitation_block(game, cat, group):
            return blocked
    if not (
        first.is_dateable(second, age_restriction=False)
        and second.is_dateable(first, age_restriction=False)
    ):
        return "These cats cannot pursue this relationship."
    if any(cat.ID in game.clan.pregnancy_data for cat in (first, second)):
        return "One of these cats is already expecting kits."
    if direct(first, second):
        single, allow_affair = settings("single parentage"), settings("affair")
    else:
        if affair(first, second) and not settings("affair"):
            return "Affairs are disabled in this Clan’s settings."
        if first.gender == second.gender and not settings("same sex birth"):
            return "This pair cannot have biological kits with the current settings."
        for cat, partner in ((first, second), (second, first)):
            tier = getattr(cat.relationships.get(partner.ID), "romance_tier", None)
            if str(getattr(tier, "name", tier)).upper() not in (
                "FANCIES",
                "ADORES",
                "LOVES",
            ):
                return "Both cats need a stronger romantic bond."
        if any(mate is not first for mate in living_mates(second)) and not established(
            first, second
        ):
            return "This cat has not agreed to an affair with you."
        single, allow_affair = False, True
    for cat in (first, second):
        if getattr(cat, "no_kits", False):
            return f"Kits are turned off for {cat.name}. Check Cat Settings on that profile."
        if getattr(cat, "birth_cooldown", 0) > 0 or "recovering from birth" in getattr(cat, "injuries", {}):
            return f"{cat.name} needs more time to recover after having kits."
    if not pregnancy.check_if_can_have_kits(first, single, True, allow_affair):
        return "You cannot try for kits at the moment."
    allowed, adopted = pregnancy.check_second_parent(
        first,
        second,
        single,
        True,
        allow_affair,
        settings("same sex birth"),
        settings("same sex adoption") if direct(first, second) else False,
    )
    if not allowed and first.gender == second.gender and not settings("same sex birth") and not settings("same sex adoption"):
        return "Check your Clan’s settings for same-sex birth or adoption."
    return "" if allowed else "This pair cannot try for kits at the moment."


def acceptance(second, first):
    rel = second.relationships.get(first.ID)
    bond = (
        sum(
            max(0, getattr(rel, key, 0))
            for key in ("romance", "like", "trust", "comfort")
        )
        / 4
    )
    trait = str(second.personality.trait).lower()
    chance = max(0.20, min(0.96, 0.30 + bond * 0.006))
    if trait in ("nervous", "insecure", "reserved", "careful"):
        chance -= 0.08
    if affair(first, second) and trait in (
        "loyal",
        "responsible",
        "righteous",
        "strict",
    ):
        chance -= 0.15
    if trait in ("strict", "righteous", "responsible", "loyal"):
        from .family_reputation import reputation

        history = reputation(first)
        if history["partners"] > 1:
            chance = max(.05, chance - min(.18, .03 * history["score"]))
    return chance, bond, trait


def refusal(first, second, bond, trait, severe):
    if severe:
        reply = "“You cannot assume I want this!” The refusal turns into a sharp argument before they part to cool down."
    elif affair(first, second) and trait in (
        "loyal",
        "responsible",
        "righteous",
        "strict",
    ):
        reply = "“I care about you, but I cannot ignore who this could hurt.” They refuse the secret meeting."
    elif trait in ("nervous", "insecure", "reserved", "careful"):
        reply = "“I am not ready. Please give me some time.” They draw back, uneasy about the suggestion."
    elif bond >= 65:
        reply = "“I care about you, but not tonight.” They gently decline and ask for understanding."
    elif trait in ("bloodthirsty", "obnoxious", "abrasive", "vengeful", "strict"):
        reply = "“Do not rush me into this.” Their answer is curt, leaving an awkward silence."
    else:
        reply = "“I like spending time with you, but I am not comfortable with that yet.” They decline the invitation."
    return f"{second.name} refuses {first.name}’s invitation. " + reply


def plan_invitation(first, second, game):
    from . import weekly_litters

    weekly_litters.add(first, second, game, "invitation")
    return dict(planned_week=tick(game))


def note_affair(game, first, second, discovered):

    from .clan_relations import groups

    resident = groups(game.clan).get(current_group(first, game.clan))
    for cat, partner in ((first, second), (second, first)):
        history_beginning(cat).setdefault("brook_affair_partners", {})[partner.ID] = (
            dict(tick=tick(game), discovered=discovered)
        )
    record(
        [first, second],
        game,
        "Affair meeting",
        f"{first.name} shared a secret meeting with {second.name}.",
        dict(discovered=discovered),
        f"affair:{first.ID}:{second.ID}:{tick(game)}",
        private=True,
        clan_name=resident.name if resident is not None else game.clan.name,
    )


def household_replies(first, second, game):
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from .clan_relations import groups
    from .event_records import clan_notice
    from .social_residence import home_mate_reactions

    reactions = {}
    notices = []
    betrayed = []
    group = current_group(first, game.clan)
    resident = groups(game.clan).get(group)
    for participants, text, details in home_mate_reactions(
        first, second, Cat.all_cats, game, reactions, promised=False
    ):
        mate, partner, other = participants
        if details["reaction"] == "breakup":
            mate.get_ill("heartbroken")
        betrayed.append(mate.ID)
        record(
            participants, game, "Affair discovered", text, details,
            f"affair-discovery:{partner.ID}:{other.ID}:{mate.ID}:{tick(game)}",
            private=True, clan_name=resident.name if resident else game.clan.name,
        )
        notice = Single_Event(text, ["relation", "misc"], [cat.ID for cat in participants])
        notices.append(clan_notice(notice, game, group))
    return notices, dict(
        discovered=True,
        betrayed=list(dict.fromkeys(betrayed)),
        breakup=any(row["reaction"] == "breakup" for row in reactions.values()),
        reactions=reactions,
    )


def native_affair_result(game, second, success):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    note_affair(game, game.clan.your_cat, second, not success)
    if not success:
        notices, _ = household_replies(game.clan.your_cat, second, game)
        game.cur_events_list[1:1] = notices
    switch_set_value(Switch.saved_clan, False)


def local_affair(first, second, game, pregnancy, rng):

    from scripts.screens.AffairScreen import AffairScreen

    action = AffairScreen.__new__(AffairScreen)
    success = action.is_success(second)
    game.clan.affair = True
    for cat, partner in ((first, second), (second, first)):
        adjust(
            cat,
            partner,
            dict(like=3, romance=3, comfort=2),
            f"{first.name} and {second.name} share a private meeting.",
        )
    note_affair(game, first, second, not success)
    if success:
        result = plan_invitation(first, second, game)
        return (
            f"You and {second.name} slip back into camp separately. No one seems to have missed you.",
            result,
        )
    return discovery_text(second), dict(discovered=True)


def discovery_text(second):
    from dialogue.voices import temperament

    if getattr(second, "personality", None) is not None and random.random() < .6:
        name = second.name
        return {
            "quiet": f"{name} stops just inside the entrance. Someone is telling the story of your meeting, right down to the place you hid. “How long were they there?”",
            "blunt": f"“Ask me to my face,” {name} snaps. The whispering stops. Every head in the clearing turns toward you.",
            "wry": f"“We should have taken the long way home,” {name} mutters. Two cats by the fresh-kill pile are already trading knowing looks.",
        }.get(temperament(second), f"Your scent is still on {name}’s cheek. A Clanmate leans close, draws back, and looks straight at you.")
    return random.choice((
        f"You slip back into camp a few tail-lengths behind {second.name}. "
        "Too late. The whispers have already started.",
        f"By the time you get back, half the camp knows who you were with. "
        f"{second.name} catches your eye across the clearing.",
        f"You and {second.name} come through the entrance together. "
        "A voice behind you murmurs, “See? I told you.”",
        f"You return separately, but a Clanmate who saw you together is waiting. {second.name} stops when they hear the first question.",
        f"The conversation near the fresh-kill pile ends abruptly as {second.name} approaches. You realize that neither of you has managed to keep the meeting quiet.",
        f"A Clanmate asks about the path you took. {second.name} hesitates just long enough for you both to know the secret is out.",
    ))


def attempt(
    first, second, game, pregnancy, settings, *, rng=random, native_affair=None
):
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import Switch, switch_set_value

    blocked = reason(first, second, game, pregnancy, settings)
    if blocked:
        raise ValueError(blocked)
    if cross_request(first, second, game, commit=True) is not None:
        state(first)["attempts"][second.ID] = dict(tick=tick(game), outcome="queued")
        switch_set_value(Switch.saved_clan, False)
        return dict(outcome="queued", text=f"Next time you see {second.name}, you can ask about having kits together.")
    value = state(first)
    if direct(first, second):
        from . import weekly_litters

        weekly_litters.add(first, second, game, "mate")
        value["attempts"][second.ID] = dict(tick=tick(game), outcome="planned")
        old = value.get("intent")
        if isinstance(old, dict) and old.get("partner") == second.ID:
            old["resolved"] = True
        switch_set_value(Switch.saved_clan, False)
        return dict(outcome="planned",
                    text=f"You and {second.name} agree to try for kits this week.")
    from . import affair_replies

    speech_context = affair_replies.context(first, second, game)
    chance, bond, trait = acceptance(second, first)
    receipt = dict(tick=tick(game), target=second.ID, acceptance_chance=chance)
    value["attempts"][second.ID] = receipt
    if rng.randint(1, 100) > round(chance * 100):
        severe = rng.randint(1, 100) <= (
            6 if trait in ("bloodthirsty", "obnoxious", "abrasive", "vengeful") else 2
        )
        text = refusal(first, second, bond, trait, severe)
        text, dialogue_id = affair_replies.invitation(
            first, second, game, speech_context, text, accepted=False, severe=severe
        )
        if dialogue_id is not None:
            receipt["dialogue_id"] = dialogue_id
        changes = adjust(
            second,
            first,
            dict(trust=-3, comfort=-4) if severe else dict(comfort=-1),
            text,
        )
        receipt.update(outcome="refused", severe=severe, changes=changes)
        game.cur_events_list.append(
            Single_Event(text, ["relation"], [first.ID, second.ID])
        )
    elif affair(first, second):
        if living_mates(first) and current_group(first, game.clan) == "1":
            before = {id(e) for e in game.cur_events_list}
            native_affair(second)
            lines = [str(e.text) for e in game.cur_events_list if id(e) not in before]
            text = (
                "\n\n".join(lines)
                or f"{first.name} and {second.name} share a private meeting."
            )
            receipt.update(outcome="accepted_affair")
        else:
            text, result = local_affair(first, second, game, pregnancy, rng)
            text, dialogue_id = affair_replies.invitation(
                first, second, game, speech_context, text, accepted=True
            )
            if dialogue_id is not None:
                receipt["dialogue_id"] = dialogue_id
            receipt.update(outcome="accepted_affair", **result)
            from .event_records import clan_notice

            notice = Single_Event(text, ["relation"], [first.ID, second.ID])
            game.cur_events_list.append(clan_notice(notice, game))
            if result.get("discovered"):
                notices, details = household_replies(first, second, game)
                game.cur_events_list.extend(notices)
                receipt.update(details)
                text = "\n\n".join([text, *(event.text for event in notices)])
    else:
        from dialogue.voices import private_farewell

        text = f"{second.name} accepts your invitation. You agree to try for kits."
        text += " " + private_farewell(first, second, "agreed",
                                      f"{game.clan.name}:{tick(game)}:{first.ID}:{second.ID}")
        changes = {
            cat.ID: adjust(cat, partner, dict(like=2, romance=3, comfort=2), text)
            for cat, partner in ((first, second), (second, first))
        }
        receipt.update(
            outcome="accepted",
            changes=changes,
            **plan_invitation(first, second, game),
        )
        game.cur_events_list.append(
            Single_Event(text, ["relation"], [first.ID, second.ID])
        )
    receipt["text"] = text
    record(
        [first, second],
        game,
        "Partner invitation",
        text,
        deepcopy(receipt),
        f"partner-invitation:{first.ID}:{second.ID}:{tick(game)}",
        private=True,
    )
    switch_set_value(Switch.saved_clan, False)
    return deepcopy(receipt)


def preferred_parent(cat, game):
    current = active_intent(game)
    return current[1] if current and cat is game.clan.your_cat else None


def fertility_chance(native, first, second, is_affair, clan, game):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    from . import weekly_litters

    pending = weekly_litters.participating(game, first, second)
    refresh_intent(game)
    old = switch_get_value(Switch.have_kits)
    current = active_intent(game)
    if current:
        planned = {game.clan.your_cat.ID, current[1].ID}
        pair = {cat.ID for cat in (first, second) if cat is not None}
        switch_set_value(Switch.have_kits, pair == planned)
    if pending is not None:
        switch_set_value(Switch.have_kits, pending == "mate")
    try:
        inverse = native(first, second, is_affair, clan)
        weekly_litters.monthly_pair(game, first, second, inverse)
        return inverse
    finally:
        switch_set_value(Switch.have_kits, old)


def after_turn(game):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    actor = game.clan.your_cat
    intent = (actor.history.beginning or {}).get(KEY, {}).get("intent")
    if (
        isinstance(intent, dict) and intent
        and not intent.get("resolved")
        and (active_intent(game) is None or tick(game) >= intent["due_tick"])
    ):
        intent["resolved"] = True
        switch_set_value(Switch.have_kits, False)
