from .clan_relations import groups
from .hearing_jurisdiction import member, official
from .services import history_beginning, optional_callback, rank


KEY = "ww_outsider_reputation"
ACTIONS = {
    "greet_clan": "Greet the patrol",
    "offer_prey": "Share prey",
    "assist_clan": "Offer help",
    "trespass": "Trespass",
    "request_join": "Ask to join",
}


def read(cat):
    value = (cat.history.beginning or {}).get(KEY, {"schema": 1, "encounters": {}})
    if not isinstance(value, dict) or type(value.get("schema")) is not int or value["schema"] != 1 or not isinstance(value.get("encounters"), dict):
        raise ValueError("The saved outsider reputation needs review.")
    for key, row in value["encounters"].items():
        if (not isinstance(row, dict) or row.get("id") != key
                or row.get("action") not in (*ACTIONS, "local_company", "clan_invitation",
                                             "meet_faction", "join_faction", "leave_faction",
                                             "raid_faction", "peace_faction", "confront_faction",
                                             "revenge_faction", "forgive_faction")
                or "group" not in row or row["group"] is not None and not isinstance(row["group"], str)
                or not isinstance(row.get("witness"), str) or type(row.get("tick")) is not int
                or any(type(row.get(field)) is not int for field in ("reputation", "trust"))
                or row.get("decision") not in (None, "approved", "observed", "trusted_outsider", "declined")
                or any(type(row[field]) is not int or row[field] < 0
                       for field in ("joined_tick", "observation_until") if field in row)):
            raise ValueError("A saved outsider encounter needs review.")
    return value


def score(cat, group=None):
    rows = read(cat)["encounters"].values()
    if group is None:
        return max(-100, min(100, sum(row["reputation"] for row in rows)))
    return max(-100, min(100, sum(row["trust"] for row in rows if row["group"] == group)))


def label(cat):
    value = score(cat)
    if value >= 30:
        return "Hero"
    if value >= 8:
        return "Friendly"
    if value <= -30:
        return "Villain"
    if value <= -8:
        return "Aggressive"
    return "Neutral"


def trust_label(cat, group):
    value = score(cat, group)
    return "Trusted" if value >= 20 else "Welcomed" if value >= 8 else "Distrusted" if value <= -8 else "Uncertain"


def append(cat, row):
    before = read(cat)
    if row["id"] in before["encounters"]:
        return False
    history_beginning(cat)[KEY] = {"schema": 1, "encounters": {**before["encounters"], row["id"]: row}}
    return True


def records(cat, group):
    return [row for row in read(cat)["encounters"].values() if row["group"] == group]


def contact(actor, group, action, owner, game):
    if (group not in groups(game.clan) or not actor.status.is_outsider or actor.dead
            or actor.moons < 6 or not actor.status.is_near(group) or actor.status.is_exiled(group)):
        return None
    away = optional_callback(game, "native.camp.away_on_journey")
    candidates = [cat for cat in owner.all_cats.values()
                  if member(cat, group) and cat.moons >= 12 and cat.in_camp
                  and cat is not game.clan.your_cat
                  and not getattr(cat, "example", False) and not (away and away(cat))]
    if action == "request_join":
        leader = official(owner, game.clan, group, "leader")
        return leader if leader in candidates and not leader.not_working() else None
    if action == "assist_clan":
        candidates = [cat for cat in candidates if cat.injuries and not cat.not_working()]
    else:
        candidates = [cat for cat in candidates if not cat.not_working() and rank(cat) in (
            "warrior", "deputy", "leader", "medicine cat", "mediator")]
    seen = {row["witness"] for row in records(actor, group)}
    return min(candidates, key=lambda cat: (cat.ID not in seen, str(cat.ID)), default=None)


def relate(first, second, changes, *, player):
    from .relationship_options import remember_conversation
    from .childhood import apply_memory_effects

    remember_conversation(first, second, player=player)
    for one, other in ((first, second), (second, first)):
        relation = one.relationships.get(other.ID) or one.create_one_relationship(other)
        apply_memory_effects(relation, changes)


def application_error(actor, group, tick):
    previous = [row for row in records(actor, group) if row["action"] == "request_join"]
    if previous and previous[-1]["tick"] // 4 == tick // 4:
        return "You have already asked this Clan about joining this moon."
    return ""


def approval(actor, group):
    applications = [row for row in records(actor, group) if row["action"] in ("request_join", "clan_invitation")]
    if applications:
        row = applications[-1]
        if row["decision"] in ("approved", "observed") and "joined_tick" not in row:
            return row
    return None


def observation(cat, moon):
    return next((row["observation_until"] - moon for row in reversed(list(read(cat)["encounters"].values()))
                 if row.get("group") == cat.status.group_ID and row.get("observation_until", 0) > moon), 0)


def transfer_prey(game, group):
    from .residence_resources import resource_scope

    pile = game.clan.freshkill_pile
    if pile is None or sum(pile.active_pile.values()) < 1:
        raise ValueError("You need prey in your own food supply to share it.")
    pile.remove_freshkill(1)
    context = dict(category="clangen") if group == "1" else dict(
        category="lifegen", residence=dict(kind="foreign", group=group, group_type="other_clan"))
    with resource_scope(game, context):
        pile.add_freshkill(1, apply_outsider_yield=False)


def encounter(actor, witness, group, action, tick, key, game, rng):
    clan = groups(game.clan)[group]
    name = str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan") + "Clan"
    reputation, trust, decision = 0, 0, None
    relationship = witness.relationships.get(actor.ID)
    bond = relationship.trust if relationship else 0
    trait = str(getattr(witness.personality, "trait", "")).lower()
    guarded = trait in ("cold", "vengeful", "bloodthirsty", "strict", "suspicious")
    willing = rng.random() < max(.15, min(.95, .70 + (score(actor) + score(actor, group) + bond) / 250 - (.15 if guarded else 0)))
    if action == "trespass":
        reputation, trust = -8, -12
        relate(actor, witness, {"like": -4, "trust": -8}, player=game.clan.your_cat)
        text = f"{witness.name} catches {actor.name} crossing the {name} scent line and drives them back. The patrol will remember this."
    elif action == "request_join":
        needed = 24 if guarded else 16
        if score(actor, group) >= needed and bond >= 0:
            decision = "observed" if score(actor) <= -8 else "approved"
            text = (f"{witness.name} agrees to let {actor.name} join {name}, but insists they be watched for a time."
                    if decision == "observed" else f"{witness.name} agrees that {actor.name} has earned a place in {name}.")
        elif score(actor) >= 20:
            decision = "trusted_outsider"
            text = f"{witness.name} welcomes {actor.name} as a trusted visitor but asks them to build more ties with {name} before joining."
        else:
            decision = "declined"
            text = f"{witness.name} tells {actor.name} that {name} needs more time to know them before accepting them."
        relate(actor, witness, {"trust": 2}, player=game.clan.your_cat)
    elif willing:
        if action == "offer_prey":
            reputation, trust = 5, 8
            transfer_prey(game, group)
            text = f"{actor.name} offers fresh prey at the {name} border. {witness.name} accepts it for the Clan and thanks them."
        elif action == "assist_clan":
            reputation, trust = 5, 9
            text = f"{actor.name} supports {witness.name}'s injured footing along the boundary until they can return to {name} safely."
        else:
            reputation, trust = 1, 4
            text = f"{actor.name} and {witness.name} exchange a friendly greeting across the {name} scent line."
        relate(actor, witness, {"like": 4, "trust": trust}, player=game.clan.your_cat)
    else:
        text = f"{witness.name} keeps their distance and asks {actor.name} to leave the {name} border for now."
        relate(actor, witness, {"trust": 1}, player=game.clan.your_cat)
    row = dict(id=key, action=action, group=group, witness=witness.ID, tick=tick,
               reputation=reputation, trust=trust, decision=decision)
    if not append(actor, row):
        raise ValueError("This encounter was already recorded.")
    return row, text


def join(actor, group, owner, game, period):
    from copy import deepcopy
    import random
    from integration.quarter_moon.clock import Calendar
    from expansions.beyond_the_borders.territory_surveys import permission
    from .transfer_transaction import moving
    from . import relationship_options
    from .outsider_regions import same_region
    from scripts.event_class import Single_Event

    row = approval(actor, group)
    leader = official(owner, game.clan, group, "leader")
    if (actor is not game.clan.your_cat or not actor.status.is_outsider or actor.dead
            or row is None or leader is None or leader.ID != row["witness"]
            or actor.status.is_exiled(group) or not actor.status.is_near(group)):
        raise ValueError("The Clan's invitation is no longer current. Speak to its leader again.")
    if leader.not_working() or actor.not_working() or not actor.in_camp:
        raise ValueError("Wait until you and the receiving leader are available.")
    if reason := permission(owner, game, actor, period):
        raise ValueError(reason)
    clock = Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
    if actor.ID in getattr(game, "patrolled", ()):
        check = optional_callback(game, "weekly.activity.field-spent")
        if check is None or check(actor, period):
            raise ValueError("Choose a free time to move to the Clan.")
    followers = [cat for cat in owner.all_cats.values() if not cat.dead and cat.moons < 6
                 and actor.ID in (*cat.get_parents(), *getattr(cat, "adoptive_parents", ()))
                 and cat.status.group_ID == actor.status.group_ID and same_region(cat, actor)
                 and not cat.status.is_exiled(group)]
    travellers = [actor, *followers]
    clan = groups(game.clan)[group]
    label = str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan") + "Clan"
    book = getattr(game.clan, "_ww_journal", None)
    journal_before = (deepcopy(book.extra), book.dirty) if book is not None else None
    patrolled = list(game.patrolled)
    try:
        with moving(game, owner, rng=random):
            old_name = str(actor.name)
            text = f"{leader.name} welcomes {old_name} into {label}."
            if followers:
                text += " The dependent kits travel with them to their new home."
            event_key = "outsider-join|" + str(clock.tick) + "|" + actor.ID
            record = optional_callback(game, "weekly.territory.record")
            if record is not None:
                record(actor, dict(actor=actor.ID, period=period, moon=clock.moon,
                                   week=clock.week, action="join_clan", site="contact_" + group,
                                   site_name=label + " border"), event_key, text)
            for cat in travellers:
                cat.status.add_to_group(group, age=cat.age)
                if cat.status.group_ID != group or cat.status.is_outsider:
                    raise ValueError("The move did not reach the receiving Clan.")
                cat.clan = str(clan.name)
                cat.in_camp = True
                cat.specsuffix_hidden = False
                cat.name.specsuffix_hidden = False
                cat.name.status = cat.status.rank
                if not cat.name.suffix:
                    cat.name.give_suffix(cat.pelt.name, getattr(clan, "biome", game.clan.biome), cat.pelt.tortie_pattern)
                game.clan.add_cat(cat)
                if group == "1":
                    owner.outside_cats.pop(cat.ID, None)
                else:
                    owner.outside_cats[cat.ID] = cat
                cat.update_mentor()
                relationship_options.retire_unmet_arrival(cat, owner.all_cats, actor)
            saved = deepcopy(read(actor))
            application = saved["encounters"][row["id"]]
            application["joined_tick"] = clock.tick
            if row["decision"] == "observed":
                application["observation_until"] = clock.moon + 3
                text += f" {leader.name} asks the Clan to keep a watchful eye on the newcomer for three moons."
            history_beginning(actor)[KEY] = saved
            if str(actor.name) != old_name:
                text += f" {actor.name} receives a Clan name."
            game.cur_events_list.append(Single_Event(text, ["birth_death", "ceremony"], [leader.ID, *(cat.ID for cat in travellers)]))
            if actor.ID not in game.patrolled:
                game.patrolled.append(actor.ID)
            from .residence_resources import refresh_food

            refresh_food(game)
            relationship_options.changed()
    except BaseException:
        if journal_before is not None:
            book.extra, book.dirty = journal_before
        game.patrolled[:] = patrolled
        raise
    return text


def advance(owner, game):
    from random import Random
    from integration.quarter_moon.clock import Calendar
    from .native_action_transaction import atomic
    from .hearing_jurisdiction import current_group
    from scripts.event_class import Single_Event

    clock = Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
    if clock.week != 0:
        return
    player = game.clan.your_cat
    if not player.dead and player.status.is_outsider and player.moons >= 6:
        from .services import skill_paths

        for group, clan in groups(game.clan).items():
            if score(player, group) < 24 or score(player) < 8 or approval(player, group):
                continue
            prior = [row for row in records(player, group) if row["action"] in ("request_join", "clan_invitation")]
            if prior and clock.tick - prior[-1]["tick"] < 8:
                continue
            leader = contact(player, group, "request_join", owner, game)
            chance = .35 + (.15 if skill_paths(player) & {"HUNTER", "HEALER"} and player.experience >= 50 else 0)
            rng = Random(f"{game.clan.name}|outsider-invitation|{clock.moon}|{player.ID}|{group}")
            if leader is None or rng.random() >= chance:
                continue
            identifier = f"clan-invitation|{clock.tick}|{group}|{player.ID}"
            row = dict(id=identifier, action="clan_invitation", group=group, witness=leader.ID,
                       tick=clock.tick, reputation=0, trust=0, decision="approved")
            if append(player, row):
                name = str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan") + "Clan"
                text = f"{leader.name} has heard about your help at the border. The leader offers you a place in {name} if you wish to join. You can accept at the border."
                game.cur_events_list.append(Single_Event(text, ["other_clans", "relation"], [leader.ID, player.ID]))
                break
    outsiders = [cat for cat in owner.all_cats.values() if cat is not player and not cat.dead
                 and not getattr(cat, "faded", False) and not getattr(cat, "example", False)
                 and cat.status.is_outsider and cat.moons >= 12 and cat.in_camp and not cat.not_working()]
    used = set()
    for group in groups(game.clan):
        rng = Random(f"{game.clan.name}|outsider-contact|{clock.moon}|{group}")
        pool = [cat for cat in outsiders if cat.ID not in used and cat.status.is_near(group)
                and not cat.status.is_exiled(group)]
        if not pool or rng.random() > .6:
            continue
        actor = rng.choice(sorted(pool, key=lambda cat: cat.ID))
        key = f"npc-border|{clock.tick}|{group}|{actor.ID}"
        if key in read(actor)["encounters"]:
            continue
        aggressive = getattr(actor.personality, "aggression", 8) >= 12
        action = "trespass" if aggressive and rng.random() < .4 else "greet_clan"
        if action == "greet_clan" and getattr(actor.personality, "sociability", 8) >= 10:
            if contact(actor, group, "assist_clan", owner, game) is not None:
                action = "assist_clan"
        witness = contact(actor, group, action, owner, game)
        if witness is None:
            continue
        used.add(actor.ID)
        with atomic(game, [actor, witness], rng=rng):
            _, text = encounter(actor, witness, group, action, clock.tick, key, game, rng)
            if current_group(player, game.clan) == group:
                account = f"{witness.name} returns from the border with news. {text}"
                game.cur_events_list.append(Single_Event(account, ["other_clans", "misc"], [witness.ID, actor.ID]))
