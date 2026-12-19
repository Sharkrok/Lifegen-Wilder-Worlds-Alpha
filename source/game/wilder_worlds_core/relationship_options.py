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


def can_share_effect(first, second, player, participants):
    if participants is None:
        return True
    if first is player or second is player or first.moons <= 0 or second.moons <= 0:
        return first in participants and second in participants
    return True


def remember_conversation(first, second):
    from .services import history_beginning

    for kit, other in ((first, second), (second, first)):
        if not kit.dead and 0 <= kit.moons < 6 and kit.ID != other.ID:
            contacts = history_beginning(kit).setdefault("ww_kit_contacts", [])
            if other.ID not in contacts:
                contacts.append(other.ID)


def visible_relations(cat, relations):
    if cat.dead or cat.moons >= 6:
        return relations
    if cat.moons < 0:
        return []

    from .affectionate_gifts import public_parents

    history = cat.history.beginning or {}
    parents = public_parents(cat)
    known = parents.union(history.get("ww_kit_contacts", ()))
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

    def familiar(relation):
        other = relation.cat_to
        if other.ID == cat.ID:
            return False
        if other.ID in known:
            return True
        if cat.moons > 0 or "ww_weekly_player_birth" not in history:
            reverse = other.relationships.get(cat.ID)
            if relation.log or (reverse and reverse.log):
                return True
        return (
            other.moons == cat.moons
            and other.status.group_ID == cat.status.group_ID
            and bool(parents.intersection(public_parents(other)))
        )

    return [relation for relation in relations if familiar(relation)]
