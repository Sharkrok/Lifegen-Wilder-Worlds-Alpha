ENABLED = "easier relationships"
MULTIPLIER = "easier relationships multiplier"
STRENGTHS = (2, 3, 5)


def changed():
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def register(display):
    display["clan"]["relation"].setdefault(ENABLED, False)
    import i18n

    for key, value in {
        ENABLED: "Easier relationships",
        ENABLED
        + "_tooltip": "Choose 2x, 3x or 5x positive relationship gains using the slider. Negative losses are unchanged. Existing relationships are preserved.",
        "easier_relationships_multiplier": "%{multiplier}×",
    }.items():
        i18n.add_translation("settings." + key, value, locale="en")


def defaults(settings):
    settings.setdefault("ww cat names", {})
    settings.setdefault(ENABLED, False)
    settings.setdefault(MULTIPLIER, 2)


def validate(settings):
    defaults(settings)
    if type(settings[MULTIPLIER]) is not int or settings[MULTIPLIER] not in STRENGTHS:
        settings[MULTIPLIER] = 2


def outsider_history(cat):
    status = getattr(cat, "status", None)
    history = getattr(status, "group_history", None) or ()
    if history and isinstance(history[0], dict):
        return str(history[0].get("rank")) in ("rogue", "loner", "kittypet")
    return bool(getattr(status, "is_outsider", False)
                or str(getattr(cat, "backstory", "")).startswith(("rogue", "loner", "kittypet")))


def can_share_effect(first, second, player, participants):
    if first is second:
        return False
    return (participants is not None and any(cat is first for cat in participants)
            and any(cat is second for cat in participants))


def remember_conversation(first, second, *, player=None):
    from .services import history_beginning

    for cat, other in ((first, second), (second, first)):
        if cat.dead or cat.ID == other.ID or cat.moons < 0:
            continue
        if cat.moons < 6:
            key = "ww_kit_contacts"
        elif cat is player:
            key = "ww_player_contacts"
        elif outsider_history(cat):
            key = "ww_outsider_contacts"
        else:
            key = "ww_social_contacts"
        contacts = history_beginning(cat).setdefault(key, [])
        if other.ID not in contacts:
            contacts.append(other.ID)


def remember_patrol(player, party):
    from itertools import combinations

    for first, second in combinations([cat for cat in party if cat is not None], 2):
        remember_conversation(first, second, player=player)


def contact_ids(cat, *, personal):
    from .affectionate_gifts import public_parents

    history = cat.history.beginning or {}
    parents = public_parents(cat)
    known = parents.union(history.get("ww_kit_contacts", ()))
    if personal:
        from .parentage_visibility import display_blood

        known.update(display_blood(cat, cat))
    for field in ("ww_social_contacts", "ww_player_contacts", "ww_outsider_contacts"):
        known.update(history.get(field) or ())
    for field in ("mate", "previous_mates", "apprentice", "former_apprentices", "former_mentor"):
        known.update(getattr(cat, field, None) or ())
    known.add(getattr(cat, "mentor", None))
    for talk in history.get("ww_social_conversations", {}).get("talks", ()):
        if isinstance(talk, dict) and talk.get("listener") == cat.ID:
            known.add(talk.get("speaker"))
    for key in ("ww_initial_family", "ww_found_parentage", "ww_litter_news"):
        family = history.get(key) or {}
        members = family.get("members", ())
        if cat.ID in members:
            known.update(members)
            known.update(family.get("adopters", ()))
    for week in history.get("ww_dependent_kit_care", {}).get("weeks", ()):
        known.add(week.get("carer"))
    for moment in history.get("ww_childhood_moments", {}).get("moments", ()):
        known.add(moment.get("partner"))
        known.update(moment.get("company", ()))
    return known


def is_family_contact(cat, other, *, personal):
    from .affectionate_gifts import public_parents

    older = cat.moons >= 6 and (personal or outsider_history(cat))
    family = public_parents(other)
    return (older and cat.ID in family) or (
        same_litter(cat, other) and bool(public_parents(cat).intersection(family))
    )


def same_litter(first, second):
    return (first.moons == second.moons and first.status.group_ID is not None
            and first.status.group_ID == second.status.group_ID)


def starting_family(cat, other, known=None):
    from .affectionate_gifts import public_parents

    if known is None:
        known = public_parents(cat)
    siblings = bool(known and same_litter(cat, other) and known.intersection(public_parents(other)))
    return other.ID in known, siblings


def visible_relations(cat, relations, *, player=None):
    from .relationship_accounts import shared_history

    personal = cat is player
    if not personal and (cat.dead or cat.moons >= 6 and not outsider_history(cat)):
        return relations
    if cat.moons < 0:
        return []
    known = contact_ids(cat, personal=personal)
    history = cat.history.beginning or {}

    def familiar(relation):
        other = relation.cat_to
        if other.ID == cat.ID:
            return False
        if other.ID in known:
            return True
        if cat.moons > 0 or "ww_weekly_player_birth" not in history:
            reverse = other.relationships.get(cat.ID)
            if shared_history(cat, other, relation, reverse):
                return True
        return is_family_contact(cat, other, personal=personal)

    return [relation for relation in relations if familiar(relation)]


SCORE_FIELDS = ("like", "respect", "trust", "comfort", "romance")
CONTACT_START = "ww_player_contact_baseline"


def shared_patrols(player, journal):
    known = set()
    for event in getattr(journal, "records", {}).values():
        if not isinstance(event, dict) or "patrol_result" not in event.get("types", ()):
            continue
        patrol = event.get("patrol")
        cats = event.get("cats", ())
        if isinstance(patrol, dict) and patrol.get("path") in ("proceed", "antag") and player.ID in cats:
            known.update(cats)
    known.discard(player.ID)
    return known


def initialize_contacts(player, registry, journal):

    from copy import deepcopy
    from .relationship_accounts import shared_history
    from .services import history_beginning

    if (player is None or registry.get(player.ID) is not player or player.dead
            or journal is None or getattr(journal, "error", None)):
        return
    history = history_beginning(player)
    if CONTACT_START in history:
        return
    known = contact_ids(player, personal=True)
    patrols = shared_patrols(player, journal)
    known.update(patrols)
    newborn = player.moons == 0 and "ww_weekly_player_birth" in history
    pending = []
    backup = {}
    for other in registry.values():
        if other is player or other.ID in known or getattr(other, "faded", False):
            continue
        forward = player.relationships.get(other.ID)
        reverse = other.relationships.get(player.ID)
        if forward is None and reverse is None:
            continue
        if (is_family_contact(player, other, personal=True)
                or any(getattr(edge, "mate", False) for edge in (forward, reverse))
                or (not newborn and shared_history(player, other, forward, reverse))
                or player.ID in (getattr(other, "mate", None) or ())):
            continue
        for direction, edge in (("outgoing", forward), ("incoming", reverse)):
            if edge is None:
                continue
            scores = {field: getattr(edge, field, 0) for field in SCORE_FIELDS}
            tiers = list(getattr(edge, "no_longer_neutral", ()))
            progress = getattr(edge, "_ww_weekly_social", None)
            log = list(getattr(edge, "log", ()))
            if not any(scores.values()) and not tiers and not progress and not log:
                continue
            backup.setdefault(other.ID, {})[direction] = dict(
                scores=scores, tiers=tiers, weekly=deepcopy(progress), log=log)
            pending.append(edge)
    for edge in pending:
        retire(edge, clear_log=newborn)
    if patrols:
        contacts = history.setdefault("ww_player_contacts", [])
        contacts.extend(sorted(patrols.difference(contacts)))
    history[CONTACT_START] = dict(player=player.ID, prior=backup)


NPC_START = "ww_contact_baseline"


def recorded_meetings(journal, clan):
    from itertools import combinations

    for event in getattr(journal, "records", {}).values():
        if not isinstance(event, dict) or "patrol_result" not in event.get("types", ()):
            continue
        patrol = event.get("patrol")
        if isinstance(patrol, dict) and patrol.get("path") in ("proceed", "antag"):
            yield from combinations(event.get("cats", ()), 2)
    expeditions = getattr(clan, "ww_clan_expeditions", None) or {}
    local = getattr(clan, "_ww_neighbor_life", None) or {}
    for bond in local.get("bonds", {}).values():
        if bond.get("meetings", 0) > 0 and len(bond.get("cats", ())) == 2:
            yield tuple(bond["cats"])
    world = expeditions.get("store", {}).get("neighbor_life", {})
    for bond in world.get("bonds", {}).values():
        if bond.get("meetings", 0) > 0 and len(bond.get("cats", ())) == 2:
            yield tuple(bond["cats"])
    for event in world.get("events", ()):
        if event.get("kind") in ("battle", "border_feud") and len(event["cats"]) == 2:
            yield tuple(event["cats"])


def established(first, second, contacts, parents):
    from .relationship_accounts import shared_history

    if second.ID in contacts[first.ID] or first.ID in contacts[second.ID]:
        return True
    if same_litter(first, second) and parents[first.ID].intersection(parents[second.ID]):
        return True
    edges = first.relationships.get(second.ID), second.relationships.get(first.ID)
    return any(getattr(edge, "mate", False) for edge in edges) or shared_history(first, second, *edges)


def have_met(first, second):
    from .affectionate_gifts import public_parents

    pair = (first, second)
    return established(first, second,
                       {cat.ID: contact_ids(cat, personal=False) for cat in pair},
                       {cat.ID: public_parents(cat) for cat in pair})


def retire(edge, *, clear_log=False):
    if clear_log:
        edge.log = []
    edge.no_longer_neutral = []
    edge._ww_weekly_social = None
    for field in SCORE_FIELDS:
        setattr(edge, "_" + field, 0)


def initialize_population(clan, registry, journal):

    from copy import deepcopy
    from .affectionate_gifts import public_parents
    from .services import history_beginning

    if journal is None or getattr(journal, "error", None):
        return
    player = getattr(clan, "your_cat", None)
    cats = {cat.ID: cat for cat in registry.values() if not getattr(cat, "faded", False)}
    if any(NPC_START in (cat.history.beginning or {}) for cat in cats.values()):
        return
    contacts = {key: contact_ids(cat, personal=cat is player) for key, cat in cats.items()}
    parents = {key: public_parents(cat) for key, cat in cats.items()}
    encounters = set()
    for a, b in recorded_meetings(journal, clan):
        if a in cats and b in cats and a != b:
            encounters.add((a, b))
            contacts[a].add(b)
            contacts[b].add(a)
    pending = []
    saved = {key: {} for key in cats}
    for key, first in cats.items():
        if first is player:
            continue
        for other, edge in first.relationships.items():
            second = cats.get(other)
            if second is None or second is player or second is first:
                continue
            if established(first, second, contacts, parents):
                continue
            scores = [getattr(edge, f, 0) for f in SCORE_FIELDS]
            tiers = list(getattr(edge, "no_longer_neutral", ()))
            progress = getattr(edge, "_ww_weekly_social", None)
            if any(scores) or tiers or progress:
                saved[key][other] = [scores, tiers, deepcopy(progress)]
                pending.append(edge)
    for a, b in sorted(encounters):
        remember_conversation(cats[a], cats[b], player=player)
    initialize_contacts(player, registry, journal)
    for edge in pending:
        retire(edge)
    for key, cat in cats.items():
        history = history_beginning(cat)
        history[NPC_START] = dict(prior=saved[key])
