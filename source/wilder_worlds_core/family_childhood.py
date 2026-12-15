from .services import optional_callback


def young(host, game, one, two):
    relation = host.relation(game, one, two)
    return (
        relation is not None
        and relation["kind"] == "parent"
        and relation["actor"] == one.ID
        and relation["target"] == two.ID
        and one.moons >= 12
        and 1 <= two.moons < 6
    )


def commands(kit):
    choices = {"welcome", "feelings", "close"}
    if kit.moons >= 2:
        choices.update(("offer_name", "try_name", "quiet_family"))
    if kit.moons >= 3:
        choices.update(("origins", "mother", "unknown_history"))
    return choices


def participants(host, game, one, two):
    import i18n
    from scripts.cat.cats import Cat
    from .hearing_jurisdiction import current_group, member, shunned
    from .recovery_moments import contagious

    if not young(host, game, one, two) or game.clan.your_cat not in (one, two):
        return "Choose a kit aged one to five moons and their recorded adult adoptive parent."
    if (
        getattr(game, "_ww_weekly_turn_processing", False)
        or host.meeting(game)
        or getattr(game, "_echoes_profile_context", None) is not None
    ):
        return "Have this short family conversation back in camp, after other business finishes."
    saved = host.social.state(game)
    if (
        i18n.config.get("locale") != "en"
        or saved.clan != str(game.clan.name)
        or saved.error
        or saved.save_error
    ):
        return "The English Clan journal must be available."
    group = current_group(game.clan.your_cat, game.clan)
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    runtime = game._wilder_worlds_runtime
    duty = (
        runtime.get("the-warriors-path.duty-active")
        if "the-warriors-path.duty-active" in runtime.capabilities
        else None
    )
    for cat in (one, two):
        if (
            Cat.all_cats.get(cat.ID) is not cat
            or not member(cat, group)
            or not cat.in_camp
            or cat.status.is_lost(group)
            or cat.status.is_exiled(group)
            or shunned(cat, group)
            or host.social.away(game, cat)
            or physical is not None
            and not physical(cat)
        ):
            return "Both family members need to be here in camp."
        if duty is not None and duty(cat, game):
            return "Wait until both family members are free from their assigned duties."
        if contagious(cat):
            return (
                "Leave close nursery company until the contagious illness has passed."
            )
    if any(
        partner.ID not in cat.relationships for cat, partner in ((one, two), (two, one))
    ):
        return "The family relationship records need review."
    return ""


def reason(host, game):
    last = host.social.ledger(game)["last"].get(game.clan.your_cat.ID)
    now = list(host.social.clock(game))
    if last is not None and (last[0] != now[0] or last[1] >= now[1]):
        return "This week’s invitation to spend time has already been used."
    return ""


def render(stage, parent, kit, text, session):
    if stage == "opening":
        return (
            f"{parent.name} settles nearby so {kit.name} can have some quiet family company."
            if session["phase"] == "talking"
            else f"{parent.name} and {kit.name} leave the visit for another time."
        )
    if stage == "welcome":
        return f"{parent.name} speaks gently to {kit.name}, reassuring the kit that there is a place for them in the family."
    if stage == "feelings":
        return (
            f"{parent.name} watches for {kit.name}’s small sounds and movements, leaving the kit room to seek company or rest."
            if kit.moons < 2
            else f"{parent.name} listens while {kit.name} tries to explain how they feel. There is no need to find all the words at once."
        )
    if stage == "close" and kit.moons < 2:
        return f"{parent.name} gives {kit.name} room to settle quietly."
    return text


def label(command, text, kit, player):
    if kit.moons < 2:
        if command == "welcome":
            return (
                "Listen to a familiar voice"
                if player is kit
                else "Offer gentle reassurance"
            )
        if command == "feelings":
            return (
                "Seek quiet company"
                if player is kit
                else "Notice the kit’s sounds and movements"
            )
    return text


def introduction(host, game, one, two):
    if young(host, game, one, two):
        return (
            "Spend a little quiet time with your adoptive family. Older kits can choose a family word or ask questions. "
            "Either cat can leave a subject for later. These choices keep the same family tree and use this week’s social invitation."
        )
    return (
        "Talk about the words you use for family. Neither cat has to choose a new name, share private memories or settle beside the other. "
        "A nest uses one gathered moss bundle. Introductions happen at a later Gathering only when both cats attend. "
        "These choices do not change the family tree. Use Save Game afterward to keep the outcome."
    )
