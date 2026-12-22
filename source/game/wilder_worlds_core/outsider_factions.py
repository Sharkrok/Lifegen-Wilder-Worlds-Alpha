from copy import deepcopy
from itertools import combinations
from random import Random

from integration.quarter_moon.clock import Calendar
from . import outsider_regions
from .services import history_beginning


KEY = "ww_outsider_factions"
GRUDGES = "ww_city_grudges"
ACTIONS = {
    "meet_faction": "Meet their cats",
    "join_faction": "Ask to join",
    "leave_faction": "Leave group",
    "raid_faction": "Skirmish",
    "peace_faction": "Offer truce",
    "confront_faction": "Confront",
    "revenge_faction": "Revenge",
    "forgive_faction": "Forgive",
}
CITY_GROUPS = (
    ("old_quarter", ("Ironwhiskers", "The Gutter Court", "Stoneclaws"), "territorial",
     ("city_alleyway", "city_market", "city_restaurant", "city_warehouse"), 6),
    ("railway", ("The Railwalkers", "Ash Tails", "The Lanterns"), "wary",
     ("city_railway", "city_mall", "city_rooftops"), 4),
)


def groups(world):
    return getattr(world, KEY, {})


def faction_for(world, cat):
    place = outsider_regions.location(cat)
    if place is None:
        return None
    return next((row for row in groups(world).values()
                 if cat.ID in row["members"] and place[0] == row["region"]), None)


def claim(world, site):
    return next((row for row in groups(world).values()
                 if site in row["claims"] and row["members"]), None)


def rivalry(first, second, *, create=False):
    if first is None or second is None or first is second:
        return None
    first, second = sorted((first, second), key=lambda row: row["id"])
    default = dict(tension=25, war=False, contests={}, last_battle=-4, truce_until=0, war_since=None)
    if create:
        return first.setdefault("rivalries", {}).setdefault(second["id"], default)
    return first.get("rivalries", {}).get(second["id"], default)


def pressure(first, second, site):
    state = rivalry(first, second)
    if state is None:
        return 0
    contest = state["contests"].get(site, {})
    return contest.get("progress", 0) if contest.get("attacker") == first["id"] else 0


def fighters(world, row, owner):
    return [cat for key in row["members"]
            if (cat := owner.all_cats.get(key)) is not None
            and faction_for(world, cat) is row and cat.moons >= 12
            and cat.in_camp and not cat.not_working()]


def grievance(actor, row):
    if actor is None or row is None:
        return None
    records = (actor.history.beginning or {}).get(GRUDGES, {})
    return next((record for key, record in reversed(tuple(records.items()))
                 if key in row["members"] and record["stage"] in ("fresh", "confronted")), None)


def remember_grievance(cat, injured, aggressor, injury, tick):
    history_beginning(cat).setdefault(GRUDGES, {})[aggressor.ID] = dict(
        target=aggressor.ID, victim=injured.ID, victim_name=str(injured.name),
        injury=injury, tick=tick, stage="fresh")


def record_fight(game, actor, witness, injured, injury, tick):
    aggressor = witness if injured is actor else actor
    remember_grievance(injured, injured, aggressor, injury, tick)
    player = game.clan.your_cat
    if player is None or player is injured or player is aggressor:
        return
    belonging = faction_for(game.clan, player)
    if belonging is None or belonging is not faction_for(game.clan, injured):
        return
    relation = player.relationships.get(injured.ID)
    family = (injured.ID in player.mate or injured.ID in player.get_parents()
              or player.ID in injured.get_parents())
    if family or (relation is not None and relation.like >= 45):
        remember_grievance(player, injured, aggressor, injury, tick)
        return True
    return False


def combat_injury(first, second, rng, advantage=0):
    chance = .50 + (first.experience - second.experience) / 240 + advantage
    loser = second if rng.random() < max(.20, min(.80, chance)) else first
    wounds = ("claw-wound", "bite-wound", "bruises")
    injury = rng.choice(tuple(wound for wound in wounds if wound not in loser.injuries) or wounds)
    loser.get_injured(injury, event_triggered=True, allow_additional=False)
    return loser, injury


def skirmish(attacker, defender, site, actor, witness, tick, rng):
    state = rivalry(attacker, defender, create=True)
    if not state["war"]:
        state["war_since"] = tick
    state["war"] = True
    state["tension"] = min(100, state["tension"] + 12)
    state["last_battle"] = tick
    advantage = (len(attacker["members"]) - len(defender["members"])) * .035
    loser, injury = combat_injury(actor, witness, rng, advantage)
    won = loser is witness
    current = pressure(attacker, defender, site["id"])
    progress = min(100, current + rng.randint(25, 40)) if won else max(0, current - 15)
    if progress == 100:
        defender["claims"].remove(site["id"])
        attacker["claims"].append(site["id"])
        state["contests"].pop(site["id"], None)
        text = f"{actor.name} drives {witness.name} out of {site['name']}. {attacker['name']} now controls the district."
        if not defender["claims"]:
            defender["members"].clear()
            defender["leader"] = None
            state.update(war=False, contests={}, war_since=None)
            text += f" With their last refuge gone, the remaining cats of {defender['name']} scatter."
    else:
        state["contests"][site["id"]] = dict(attacker=attacker["id"], progress=progress)
        if won:
            text = f"{actor.name} forces {witness.name} back through {site['name']}. {attacker['name']} is gaining ground ({progress}%)."
        else:
            text = f"{witness.name} drives {actor.name} back from {site['name']}. {defender['name']} holds its ground."
    return text, loser, injury


def contact(actor, row, owner, game, action):
    if row is None or outsider_regions.location(actor) is None:
        return None
    if outsider_regions.location(actor)[0] != row["region"]:
        return None
    candidates = [cat for cat in fighters(game.clan, row, owner) if cat is not actor]
    if action in ("confront_faction", "revenge_faction", "forgive_faction"):
        record = grievance(actor, row)
        return next((cat for cat in candidates if record and cat.ID == record["target"]), None)
    if action not in ("meet_faction", "raid_faction"):
        leader = owner.all_cats.get(row["leader"])
        if leader in candidates:
            return leader
        if action == "peace_faction":
            return max(candidates, key=lambda cat: cat.experience, default=None)
        return None
    from .outsider_reputation import records

    encounters = records(actor, "faction:" + row["id"])
    return min(candidates, key=lambda cat: (
        sum(record["witness"] == cat.ID for record in encounters),
        -getattr(cat.relationships.get(actor.ID), "trust", 0), cat.ID), default=None)


def interact(actor, witness, row, action, tick, token, game, rng, site=None):
    from . import outsider_reputation as reputation

    group = "faction:" + row["id"]
    score = reputation.score(actor, group)
    belonging = faction_for(game.clan, actor)
    trust = 0
    if action in ("confront_faction", "revenge_faction", "forgive_faction"):
        record = grievance(actor, row)
        if record is None or record["target"] != witness.ID:
            raise ValueError("The cat you have a grudge against is unavailable.")
        victim = str(actor.name) if record["victim"] == actor.ID else record["victim_name"]
        reason = record["injury"].replace("-", " ")
        if action == "forgive_faction":
            record["stage"] = "resolved"
            trust = 3
            text = f"{actor.name} tells {witness.name} they are ready to put the fight behind them."
        elif action == "confront_faction" and record["stage"] == "fresh":
            relation = witness.relationships.get(actor.ID)
            chance = .45 + (score + getattr(relation, "trust", 0)) / 250
            if str(witness.personality.trait) in ("cold", "vengeful", "bloodthirsty"):
                chance -= .18
            if rng.random() < max(.10, min(.85, chance)):
                record["stage"] = "resolved"
                trust = 4
                text = f"{witness.name} admits they went too far in the fight and apologizes for the {reason} they inflicted on {victim}."
            else:
                record["stage"] = "confronted"
                trust = -4
                text = f"{witness.name} refuses to apologize for the {reason} they inflicted on {victim}. The encounter leaves {actor.name} angry."
        elif action == "revenge_faction" and record["stage"] == "confronted":
            record["stage"] = "resolved"
            loser, injury = combat_injury(actor, witness, rng)
            record_fight(game, actor, witness, loser, injury, tick)
            # A retaliation closes this grievance even if a new fight leaves more hurt.
            if loser is actor:
                history_beginning(actor)[GRUDGES][witness.ID]["stage"] = "resolved"
            trust = -15
            text = f"{actor.name} challenges {witness.name} over the old fight. {loser.name} suffers a {injury.replace('-', ' ')} before they separate."
            if state := rivalry(belonging, row, create=True):
                state["tension"] = min(100, state["tension"] + 25)
                if tick < state["truce_until"]:
                    state.update(war=True, tension=60, truce_until=0, war_since=tick)
                    text += f" The fight breaks the truce between {belonging['name']} and {row['name']}."
                elif state["tension"] >= 55 and not state["war"]:
                    state.update(war=True, war_since=tick)
                    text += f" Tensions between {belonging['name']} and {row['name']} spill into open fighting."
        else:
            raise ValueError("That grievance has already been resolved.")
    elif action in ("raid_faction", "peace_faction"):
        state = rivalry(belonging, row, create=True)
        if state is None or site is None or site["id"] not in row["claims"]:
            raise ValueError("Choose territory held by another group.")
        if action == "raid_faction":
            if tick < state["truce_until"]:
                raise ValueError("Both groups have agreed to a truce.")
            if state["last_battle"] == tick:
                raise ValueError("Your group has already fought this week.")
            text, loser, injury = skirmish(belonging, row, site, actor, witness, tick, rng)
            text += f" {loser.name} suffers a {injury.replace('-', ' ')}."
            record_fight(game, actor, witness, loser, injury, tick)
            trust = -10
        else:
            if not state["war"]:
                raise ValueError("Your groups are already at peace.")
            if score >= 12 or state["tension"] <= 50 or rng.random() < .25:
                state.update(war=False, tension=25, contests={}, truce_until=tick + 12, war_since=None)
                text = f"After speaking with {witness.name}, {actor.name} receives word that the leader of {row['name']} accepts the truce. Fighting will cease for three moons."
                trust = 6
            else:
                state["tension"] = max(25, state["tension"] - 8)
                text = f"{witness.name} refuses to end the fighting with {belonging['name']}."
                trust = 2
    elif action == "join_faction":
        if belonging is row:
            raise ValueError("You already belong to this group.")
        if belonging is not None:
            raise ValueError("Leave your current group before joining another.")
        if score >= (18 if row["temperament"] == "territorial" else 12):
            row["members"].append(actor.ID)
            trust = 4
            text = f"{witness.name} welcomes {actor.name} into {row['name']}. Their territory is yours to share."
        else:
            text = f"{witness.name} asks {actor.name} to spend more time with {row['name']} before joining."
    elif action == "leave_faction":
        if belonging is not row:
            raise ValueError("You do not belong to this group.")
        row["members"].remove(actor.ID)
        trust = -3
        text = f"{actor.name} tells {witness.name} they are leaving {row['name']}."
    elif belonging is row or rng.random() < max(.25, min(.95, .72 + score / 100)):
        trust = 5
        text = rng.choice((
            f"{witness.name} tells {actor.name} which alleys to avoid after dark. They share a quiet moment before parting.",
            f"{actor.name} listens as {witness.name} describes how {row['name']} came to live here.",
            f"{witness.name} takes {actor.name} along a familiar path between the buildings, pointing out the group's scent marks.",
            f"{actor.name} and {witness.name} talk about the best places to hunt in the City.",
        ))
    else:
        text = rng.choice((
            f"{witness.name} watches {actor.name} from a distance and gives little away about {row['name']}.",
            f"{witness.name} asks what {actor.name} wants, then retreats between the buildings before the conversation can go much further.",
            f"{actor.name} tries to start a conversation, but {witness.name} keeps glancing toward the group's territory and soon leaves.",
        ))
    reputation.relate(actor, witness, {"trust": trust, "like": trust}, player=game.clan.your_cat)
    record = dict(id=token, action=action, group=group, witness=witness.ID,
                  tick=tick, reputation=0, trust=trust, decision=None)
    if not reputation.append(actor, record):
        raise ValueError("This encounter was already recorded.")
    return record, text


def save(world, data):
    if hasattr(world, KEY):
        data[KEY] = deepcopy(groups(world))


def restore(world, data):
    if KEY in data:
        setattr(world, KEY, deepcopy(data[KEY]))


def city_pelt(cat, rng):
    from scripts.cat.pelts import Pelt

    for _ in range(8):
        pelt = cat.pelt
        common = (pelt.colour in Pelt.ginger_colours or pelt.colour in Pelt.black_colours
                  or pelt.name in Pelt.tabbies or pelt.white_patches)
        if common or rng.random() < .15:
            break
        cat.pelt = Pelt.generate_new_pelt(cat.gender, age=str(cat.age))
    if cat.pelt.length != "short" and rng.random() < .8:
        cat.pelt.length = "short"
        cat.pelt.init_sprite()


def create_member(owner, game, row, rng):
    from scripts.cat.enums import CatGroup, CatRank, CatSocial
    from scripts.events_module.consequences import create_new_cat

    cat = create_new_cat(owner, original_social=CatSocial.ROGUE, rank=CatRank.ROGUE,
                         outside=True, moons=rng.randint(12, 95),
                         _ww_known_encounter=False)[0]
    cat.status.add_to_group(CatGroup.ROGUE_GROUP_ID)
    city_pelt(cat, rng)
    site = row["claims"][0]
    from expansions.beyond_the_borders.residence_maps import OUTSIDE_REGIONS

    name = next(location[1] for region, _, locations in OUTSIDE_REGIONS
                if region == "City" for location in locations if location[0] == site)
    history_beginning(cat)[outsider_regions.KEY] = dict(
        schema=1, group=cat.status.group_ID, group_type=str(cat.status.group),
        region="City", site=site, name=name, moon=game.clan.age,
    )
    return cat


def ensure(owner, game):
    world = game.clan
    if hasattr(world, KEY):
        return
    rng = Random(f"{world.name}|city-factions")
    factions = {}
    for identifier, names, temperament, claims, size in CITY_GROUPS:
        row = dict(id=identifier, name=rng.choice(names), region="City",
                   temperament=temperament, leader=None, members=[], claims=list(claims))
        for _ in range(size):
            cat = create_member(owner, game, row, rng)
            row["members"].append(cat.ID)
        row["leader"] = max(row["members"], key=lambda key: owner.all_cats[key].moons)
        factions[identifier] = row
    setattr(world, KEY, factions)


def advance(owner, game):
    clock = Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
    if clock.week != 0:
        return
    ensure(owner, game)
    for row in groups(game.clan).values():
        row["members"] = [key for key in row["members"]
                          if (cat := owner.all_cats.get(key)) is not None
                          and faction_for(game.clan, cat) is row]
        if row["leader"] not in row["members"]:
            row["leader"] = max(row["members"], key=lambda key: owner.all_cats[key].moons,
                                default=None)
    from expansions.beyond_the_borders.residence_maps import OUTSIDE_REGIONS
    from scripts.event_class import Single_Event
    from .outsider_reputation import relate

    player = game.clan.your_cat
    place = outsider_regions.location(player)
    local = place is not None and place[0] == "City"
    sites = {site[0]: site[1] for region, _, locations in OUTSIDE_REGIONS
             if region == "City" for site in locations}
    rng = Random(f"{game.clan.name}|city-conflicts|{clock.moon}")
    for first, second in combinations(groups(game.clan).values(), 2):
        state = rivalry(first, second, create=True)
        if not first["claims"] or not second["claims"] or not first["members"] or not second["members"]:
            state.update(war=False, contests={}, war_since=None)
            continue
        if clock.tick < state["truce_until"]:
            continue
        if not state["war"]:
            state["tension"] = max(0, min(100, state["tension"] + rng.randint(-4, 14)))
            if state["tension"] < 55:
                continue
            state["war"] = True
            state["war_since"] = clock.tick
            if local:
                game.cur_events_list.append(Single_Event(
                    f"You hear that {first['name']} and {second['name']} are fighting over hunting grounds.",
                    ["misc"], [player.ID]))
            continue
        if clock.tick - (state.get("war_since") or 0) >= 12 and rng.random() < .24:
            state.update(war=False, tension=25, contests={}, truce_until=clock.tick + 12, war_since=None)
            if local:
                game.cur_events_list.append(Single_Event(
                    f"Rumours reach you that {first['name']} and {second['name']} have agreed to a truce.",
                    ["misc"], [player.ID]))
            continue
        if state["last_battle"] >= clock.tick - 3 or rng.random() >= .65:
            continue
        attacker, defender = rng.sample([first, second], 2)
        attackers = [cat for cat in fighters(game.clan, attacker, owner) if cat is not player]
        defenders = [cat for cat in fighters(game.clan, defender, owner) if cat is not player]
        if not attackers or not defenders:
            continue
        actor = rng.choice(attackers)
        witness = min(defenders, key=lambda cat: getattr(actor.relationships.get(cat.ID), "trust", 0))
        site = max(defender["claims"], key=lambda key: pressure(attacker, defender, key))
        text, loser, injury = skirmish(attacker, defender, dict(id=site, name=sites[site]),
                                      actor, witness, clock.tick, rng)
        personal = record_fight(game, actor, witness, loser, injury, clock.tick)
        relate(actor, witness, {"trust": -12, "like": -10}, player=player)
        if local:
            belonging = faction_for(game.clan, player)
            if belonging is not None and belonging is faction_for(game.clan, loser):
                text += f" Back at your group's shelter, you see that {loser.name} has a {injury.replace('-', ' ')}."
            if personal:
                aggressor = witness if loser is actor else actor
                text += f" You can't help thinking about what {aggressor.name} did to {loser.name}."
            game.cur_events_list.append(Single_Event(
                "Word spreads through the City. " + text, ["misc", "relation"],
                [player.ID, actor.ID, witness.ID]))
