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
        if session["phase"] != "talking":
            return f"{kit.name} and {parent.name} save their visit for later."
        return f"{parent.name} makes a little hollow in the moss beside {kit.name}."
    if stage == "welcome":
        return f'“There you are, {kit.name}.” {parent.name} purrs. “I saved you a spot.”'
    if stage == "feelings":
        if kit.moons < 2:
            return f"{parent.name} answers each little squeak from {kit.name} with a soft trill."
        child = getattr(kit, "relationships", {}).get(parent.ID)
        carer = getattr(parent, "relationships", {}).get(kit.ID)
        if child and carer and kit.moons >= 3:
            if min(child.trust, child.comfort) < 0:
                answer = ("“I’ll sit over here. You can tell me when you’re ready.”"
                          if carer.trust >= 10 else "“Fine. I’ll leave you alone.”")
                return f'{kit.name} pulls away. “You’ll just get cross with me.” {parent.name} stops. {answer}'
            if min(carer.like, carer.comfort) < 0:
                return (f'“Will you stay till I fall asleep?” {kit.name} asks. '
                        f'{parent.name} looks towards the entrance. “For a little while.”')
            if child.trust >= 20:
                answer = ("“I’ll come and say goodbye first. Even if you’re asleep.”"
                          if carer.comfort >= 15 else "“I can try. Sometimes they call us out early.”")
                return (f'{kit.name} hooks a paw over {parent.name}’s tail. '
                        f'“What if I wake up and you’re gone?” {answer}')
        return (
            f"{kit.name} starts over twice. Each time, {parent.name} waits. "
            "“It’s all right. I’ve got time.”"
        )
    if stage == "origins":
        from .parentage_visibility import public_blood

        if kit.moons >= 3 and not any(public_blood(kit)):
            edge = kit.relationships.get(parent.ID)
            if edge and edge.trust < 0:
                return (f'“You know who they were, don’t you?” {kit.name} snaps. '
                        f'{parent.name} draws a breath. “What makes you think that?”')
            return (f'“When the others talk about who they look like, I never know what to say.” '
                    f'{kit.name} glances up at {parent.name}. “Do you think I look like anyone?”')
        return f'“What would you like to know, {kit.name}?” {parent.name} asks. “We can start there.”'
    if stage == "close" and kit.moons < 2:
        return f"{parent.name} falls quiet as {kit.name} settles into the moss."
    return text


def label(command, text, kit, player):
    if kit.moons < 2:
        if command == "welcome":
            return (
                "Listen to a familiar voice"
                if player is kit
                else "Purr to them"
            )
        if command == "feelings":
            return (
                "Seek quiet company"
                if player is kit
                else "Listen to the kit"
            )
    return text


def introduction(host, game, one, two):
    if young(host, game, one, two):
        return (
            "Spend a little time together in the nursery. As kits grow, they can try out names for their parents "
            "and ask about their past. This uses your invitation for the week and leaves your family tree as it is."
        )
    return (
        "Talk about what to call each other, ask about the past, or make a nest together with one bundle of moss. "
        "You can plan an introduction for the next Gathering you both attend. "
        "Either of you can say no. Your family tree stays the same."
    )
