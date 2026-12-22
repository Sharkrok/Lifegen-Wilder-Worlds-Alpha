from random import Random

from dialogue.voices import voice
from . import clan_relations, clan_wars, social_news as news
from .hearing_jurisdiction import current_group, official
from .services import history_beginning, rank


KEY = "ww_war_conversations"
STATE = "war_camp"
POLICIES = {
    "guard": "We should protect our territory.",
    "claim": "We should stand firm and press our claim.",
    "talk": "We should try to find peace.",
}
OPINIONS = {
    "guard": ("I'd keep our patrols close to the border markers until we know where things stand.",
              "We can defend the Clan without going out of our way to fight.",
              "I want us watching the paths back to camp. We need to know if anyone crosses into our territory."),
    "claim": ("They need to know we won't give up our hunting grounds without a fight.",
              "If we let the scent markers fade, we may lose ground we depend on.",
              "We should reinforce our claim while we still have the strength to defend it."),
    "talk": ("I'd rather settle this while there's still a chance to speak to their leader.",
             "We still have to live beside them once this war ends. We should try to work something out.",
             "I'd like to find out what would make both Clans willing to stop fighting."),
}


def clan_name(world, group):
    return str(clan_relations.groups(world)[group].name).removesuffix("Clan") + "Clan"


def policy(cat, owner, world, group, opponent):
    traits = voice(cat.personality.trait)
    gentle = traits & {"compassionate", "wise", "gentle", "shy"}
    combative = traits & {"bloodthirsty", "dark_minded", "bold", "abrasive", "proud"}
    aggression = getattr(cat.personality, "aggression", 8)
    friends = any(bond.like >= 40 and bond.trust >= 20
                  and (other := owner.all_cats.get(ident)) is not None
                  and current_group(other, world) == opponent
                  for ident, bond in cat.relationships.items())
    duration = clan_wars.duration(world, group) or 0
    if (rank(cat) in ("medicine cat", "mediator", "elder") and aggression < 12) or friends or (gentle and duration >= 1):
        return "talk"
    if combative and aggression >= 10 and duration < 5:
        return "claim"
    if duration >= 4 and aggression < 10:
        return "talk"
    return "guard"


def opinion(cat, plan, now):
    if plan == "talk" and rank(cat) == "medicine cat" and now % 2 == 0:
        return "I need to be able to care for the Clan's sick cats as well as its warriors. A quieter border would help."
    return OPINIONS[plan][(now + sum(map(ord, str(cat.ID)))) % len(OPINIONS[plan])]


def orders_enabled(game):
    return "echoes-of-the-clans" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())


def choices(owner, game, speaker, group, opponent):
    if not orders_enabled(game):
        return ()
    from expansions.echoes_of_the_clans.border_orders import council_options

    return council_options(owner, game, speaker, group, opponent)


def announce_order(owner, game, leader, group, opponent, plan):
    from expansions.echoes_of_the_clans.border_orders import council_order
    from scripts.event_class import Single_Event
    from .event_records import clan_announcement, clan_notice

    if not council_order(owner, game, leader, group, opponent, plan):
        return False
    rival = clan_name(game.clan, opponent)
    orders = {
        "guard": f"{leader.name} announces that the patrols will stand guard along the {rival} border.",
        "claim": f"{leader.name} announces that the Clan will reinforce its claim along the {rival} border.",
        "talk": f"{leader.name} announces plans to seek peace with {rival} at the border.",
    }
    event = Single_Event(orders[plan], ["other_clans"], [leader.ID])
    clan_announcement(event, game, group)
    game.cur_events_list.append(clan_notice(event, game, group))
    return True


def book(player):
    value = (player.history.beginning or {}).get(KEY, {})
    return value if isinstance(value, dict) else None


def offer(speaker, player, owner, game):
    from .camp_life import available

    if min(speaker.moons, player.moons) < 6 or not news.eligible(speaker, player, owner, game):
        return None
    world = game.clan
    group = current_group(player, world)
    if group is None or not all(available(cat, owner, game, group) for cat in (speaker, player)):
        return None
    records = book(player)
    if records is None:
        return None
    now = news.tick(game)
    previous = records.get(speaker.ID)
    if previous is not None and (not isinstance(previous, dict) or type(previous.get("tick")) is not int):
        return None
    war = clan_wars.active(world, group)
    if war is None:
        if (previous and previous.get("group") == group and previous.get("opponent") in clan_relations.groups(world)
                and previous.get("phase") == "war" and 0 <= now - previous["tick"] <= 12):
            return dict(tick=now, group=group, opponent=previous["opponent"], phase="peace", speaker=speaker.ID)
        return None
    if (previous and previous.get("group") == group and previous.get("opponent") == war.opponent
            and previous.get("phase") == "war" and now - previous["tick"] < 2):
        return None
    return dict(tick=now, group=group, opponent=war.opponent, phase="war", speaker=speaker.ID,
                policy=policy(speaker, owner, world, group, war.opponent),
                orders=list(choices(owner, game, speaker, group, war.opponent)))


def conversation(speaker, player, owner, game, ticket):
    from .social_news_ui import META, choice

    if not ticket or ticket != offer(speaker, player, owner, game):
        return {META: {}, "intro": ["Let's talk another time."]}
    rival = clan_name(game.clan, ticket["opponent"])
    block = {META: {"war_council": ticket}, "leave": ["[You leave the subject there.]"]}
    if ticket["phase"] == "peace":
        block["intro"] = [f"It feels different in camp now that the war with {rival} is over. What do you think will happen next?"]
        block["intro_choices"] = {"rebuild": choice("I hope we can rebuild trust.", "rebuild"),
                                  "watch": choice("We still need to be careful.", "watch"),
                                  "leave": choice("Leave it for now.", "leave")}
        block.update(rebuild=["I hope so too."], watch=["You're right. It will take time."])
        return block
    block["intro"] = [f"About the war with {rival}… {opinion(speaker, ticket['policy'], ticket['tick'])}"]
    block["intro_choices"] = {plan: choice(words, plan) for plan, words in POLICIES.items()}
    block["intro_choices"]["leave"] = choice("I'd rather leave it there.", "leave")
    for plan in POLICIES:
        block[plan] = ["I'll think about what you said."]
    return block


def discuss(speaker, player, owner, game, ticket, answer):
    from .leadership_journey import savepoint
    from .life_events import brook_record_life
    from .neighbor_life import Native
    from integration.quarter_moon.rewards import apply

    if not ticket or getattr(game, "_ww_weekly_turn_processing", False) or ticket != offer(speaker, player, owner, game):
        return "Let's talk another time."
    world, now = game.clan, ticket["tick"]
    group, rival = ticket["group"], ticket["opponent"]
    other = clan_name(world, rival)
    rng = Random(now)
    peace = ticket["phase"] == "peace"
    if answer not in (("rebuild", "watch") if peace else POLICIES):
        return "Let's talk another time."
    with savepoint(owner, game, rng, participants=(speaker, player), history_participants=(speaker, player),
                   journal_readonly=("records", "snapshot", "backup")):
        bond = Native(game).relation(speaker, player)
        agrees = peace or answer == ticket["policy"]
        if agrees:
            apply(game, bond, "trust", 4)
        elif {answer, ticket["policy"]} == {"claim", "talk"}:
            apply(game, bond, "respect", -4)
        adopted = False
        if not peace and answer in ticket["orders"] and (agrees or bond.trust >= 40 and bond.respect >= 25 and answer != "claim"):
            adopted = announce_order(owner, game, speaker, group, rival, answer)
        row = dict(ticket, answer=answer, adopted=adopted)
        history_beginning(player).setdefault(KEY, {})[speaker.ID] = row
        subject = "the end of the war" if peace else "what the Clan should do during the war"
        text = f"{player.name} and {speaker.name} discussed {subject} with {other}."
        if not peace:
            text = f"{speaker.name} spoke with {player.name} about the war with {other}. {player.name} {'agreed' if agrees else 'suggested a different approach'}."
        if adopted:
            text += f" {speaker.name} agreed to put the proposal into effect."
        bond.log.append(text)
        brook_record_life([player, speaker], world.age, world.name, "Wartime conversation", text,
                          dict(ww_tick=now, opponent=rival, answer=answer, adopted=adopted),
                          f"war-talk:{player.ID}:{speaker.ID}:{rival}:{now}", observers=[player.ID, speaker.ID])
    if peace:
        return "I hope so too. I'd like to see a quiet border again." if answer == "rebuild" else "You're right. It will take time before things feel normal again."
    if adopted:
        return {"guard": "Very well. I'll give the patrols orders to stand guard.",
                "claim": "I'll have the disputed border reinforced.",
                "talk": "Then let's see if they'll speak with us. I'll arrange talks at the border."}[answer]
    if agrees:
        return "I'm glad someone else feels that way."
    return "I can see what you mean, but I still believe we should take a different approach."


def advance(world, now, owner, game, native):
    from .camp_life import available, WITNESSES
    from .life_events import brook_record_life
    from scripts.event_class import Single_Event
    from integration.quarter_moon.rewards import apply

    clan, player = game.clan, game.clan.your_cat
    group = current_group(player, clan)
    war = clan_wars.active(clan, group)
    prior = world.get(STATE)
    if prior is not None and (not isinstance(prior, dict) or type(prior.get("tick")) is not int
                              or not isinstance(prior.get("opponent"), str) or not isinstance(prior.get("actors"), list)):
        world.pop(STATE, None)
        prior = None
    if group is None or not war and not prior:
        return
    if prior and (prior.get("group") != group or war and prior.get("opponent") != war.opponent):
        prior = None
        world.pop(STATE, None)
    if not war and not prior:
        return
    opponent = war.opponent if war else prior["opponent"]
    if opponent not in clan_relations.groups(clan):
        world.pop(STATE, None)
        return
    rng = Random(f"{world['save_id']}:war-camp:{group}:{now}")
    leader = official(owner, clan, group, "leader")
    if war and now % 4 >= 2 and leader is not player and available(leader, owner, game, group):
        options = choices(owner, game, leader, group, opponent)
        if options:
            preferred = policy(leader, owner, clan, group, opponent)
            announce_order(owner, game, leader, group, opponent, preferred if preferred in options else options[0])
    if prior and now - prior["tick"] < 2:
        return
    if not war and prior.get("stage") == "peace":
        world.pop(STATE, None)
        return
    roster = [cat for cat in owner.all_cats.values() if cat is not player and cat.moons >= 6 and available(cat, owner, game, group)]
    if len(roster) < 2:
        return
    actors = [owner.all_cats.get(ident) for ident in prior.get("actors", ())] if prior else []
    rounds = prior.get("round", 1) if prior else 0
    continuing = (len(actors) == 2 and all(cat in roster for cat in actors) and prior.get("stage") == "war"
                  and (not war or rounds < 3))
    if not continuing:
        if not war:
            world.pop(STATE, None)
            return
        first = leader if leader in roster else rng.choice(roster)
        preferred = policy(first, owner, clan, group, opponent)
        others = [cat for cat in roster if cat is not first]
        disagreement = [cat for cat in others if policy(cat, owner, clan, group, opponent) != preferred]
        options = disagreement or others
        fresh = [cat for cat in options if cat not in actors]
        actors = [first, rng.choice(fresh or options)]
    first, second = actors
    policies = [policy(cat, owner, clan, group, opponent) for cat in actors]
    name = clan_name(clan, opponent)
    private = (war and min(first.moons, second.moons) >= 12
               and "interwoven-fates" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
               and rng.random() < .35)
    if private:
        from expansions.interwoven_fates.private_sightings import record_war_meeting

        ambitious = {"dark_minded", "bloodthirsty", "proud", "bold", "abrasive"}
        if rng.random() < .25:
            plotters = [cat for cat in roster if cat is not leader and cat.moons >= 12
                        and voice(cat.personality.trait) & ambitious and policy(cat, owner, clan, group, opponent) == "claim"]
            pairs = [(cat, other) for index, cat in enumerate(plotters) for other in plotters[index + 1:]
                     if all((bond := one.relationships.get(two.ID)) is not None and bond.trust >= 15
                            for one, two in ((cat, other), (other, cat)))]
            if pairs:
                first, second = rng.choice(pairs)
                actors, policies, continuing = [first, second], ["claim", "claim"], False
        plotting = (leader not in actors and policies == ["claim", "claim"]
                    and all(voice(cat.personality.trait) & ambitious for cat in actors))
        words = ("We should press our claim before the leader has a chance to tell us to wait."
                 if plotting else opinion(first, policies[0], now))
        text = f"{first.name} and {second.name} find a quiet spot near the border to discuss the war with {name}. {first.name} says, ‘{words}’ {second.name} replies, ‘{opinion(second, policies[1], now)}’"
        record_war_meeting(game, actors, opponent, words, "plot" if plotting else "planning", rng.choice(("daytime", "dusk", "night")))
    elif not war:
        text = f"{first.name} and {second.name} talk in the clearing about the end of the war with {name}. Both wonder what life along the border will be like now."
    elif continuing:
        tone = {"rel_up": "tensions seem to be easing", "rel_down": "the conflict is becoming more bitter", "neutral": "there has been little change"}[war.trend]
        text = f"{first.name} and {second.name} return to their discussion about {name}. {first.name} feels {tone}; {second.name} answers, ‘{opinion(second, policies[1], now)}’"
    else:
        text = f"{first.name} brings up the war with {name} while speaking with {second.name}. ‘{opinion(first, policies[0], now)}’ {second.name} replies, ‘{opinion(second, policies[1], now)}’"
    for source, target in ((first, second), (second, first)):
        relation = native.relation(source, target)
        if policies[0] == policies[1] or not war:
            apply(game, relation, "trust", 2)
        elif {policies[0], policies[1]} == {"claim", "talk"}:
            apply(game, relation, "respect", -2)
        relation.log.append(text)
    witnesses = actors + ([player] if not private and player.moons >= 6 and available(player, owner, game, group) and rng.random() < .75 else [])
    audience = [cat.ID for cat in witnesses]
    brook_record_life(witnesses, clan.age, clan.name, "Wartime camp debate", text,
                      dict(ww_tick=now, opponent=opponent, actors=[first.ID, second.ID], **({"private": True} if private else {})),
                      f"war-camp:{world['save_id']}:{group}:{now}", observers=audience)
    if player in witnesses:
        event = Single_Event(text, ["other_clans", "relation"], audience)
        event._ww_event_unknown_fields = {WITNESSES: dict(actors=[first.ID, second.ID], witnesses=audience)}
        game.cur_events_list.append(event)
    world[STATE] = dict(group=group, opponent=opponent, actors=[first.ID, second.ID], tick=now,
                       stage="war" if war else "peace", round=rounds + 1 if continuing else 1)
