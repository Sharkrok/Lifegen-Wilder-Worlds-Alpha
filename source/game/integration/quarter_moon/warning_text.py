KEYS = (
    "defaults.warn_no_deputy",
    "defaults.warn_low_medcats",
    "defaults.warn_low_freshkill",
    "defaults.warn_no_medcats",
)
RESOURCE_KEYS = frozenset(KEYS) - {"defaults.warn_no_deputy"}


def current_clan(game):
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from wilder_worlds_core.clan_relations import groups

    group = current_group(getattr(game.clan, "your_cat", None), game.clan)
    return groups(game.clan).get(group) if group is not None else None


def medical_capacity(game, owner, amount_per_med):

    if current_clan(game) is None:
        return True
    from wilder_worlds_core.residence_herbs import clan_meds_cover

    return clan_meds_cover(game, owner, amount_per_med)


def has_medic(game, owner):
    if current_clan(game) is None:
        return True
    from wilder_worlds_core.residence_herbs import current_clinic

    return any(
        cat.status.rank.is_any_medicine_rank() for cat in current_clinic(game, owner)
    )


def food_sufficient(game):
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from wilder_worlds_core.residence_resources import resource_scope

    group = current_group(getattr(game.clan, "your_cat", None), game.clan)
    pile = game.clan.freshkill_pile
    if group is None or pile is None:
        return True
    context = (
        dict(category="clangen")
        if group == "1"
        else dict(
            category="lifegen",
            residence=dict(kind="foreign", group=group, group_type="other_clan"),
        )
    )
    with resource_scope(game, context):
        return pile.clan_has_enough_food()


def repair(game):
    import i18n
    from scripts.cat.cats import Cat
    from scripts.events_module.text_adjust import event_text_adjust, _replace_clan_name

    clan = current_clan(game)
    replacements, codes = {}, {}
    for key in (*KEYS, "defaults.warn_no_leader"):
        translated = i18n.t(key)
        if translated == key:
            continue
        if key in RESOURCE_KEYS and clan is not None:
            name = getattr(clan, "displayname", clan.name)
            rendered = _replace_clan_name(
                translated, "c_n", i18n.t("general.clan", name=str(name))
            )
        else:
            rendered = event_text_adjust(Cat, translated, clan=game.clan)
        replacements[key] = rendered
        replacements[translated] = rendered
        codes[rendered] = key
    for event in game.cur_events_list:
        if not isinstance(event.text, str):
            continue
        event.text = replacements.get(event.text, event.text)
        if event.text in codes and not getattr(event, "cats_involved", ()):
            fields = dict(getattr(event, "_ww_event_unknown_fields", None) or {})
            fields["ww_clan_warning"] = codes[event.text]
            event._ww_event_unknown_fields = fields
    food = getattr(game, "freshkill_event_list", None)
    if food is not None:
        food[:] = [replacements.get(text, text) for text in food]
