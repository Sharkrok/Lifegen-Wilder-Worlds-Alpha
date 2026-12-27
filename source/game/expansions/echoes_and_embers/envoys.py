"""Private expeditions, separated accounts and border messages."""
from wilder_worlds_core import clan_relations, clan_wars, warrior_code as code
from wilder_worlds_core.hearing_jurisdiction import current_group, member, official
from wilder_worlds_core.patrol_authority import tick
from . import clan_raids as raids, intrigue_state as state, stolen_kits

COVERS = {
    "trail": ("Abandoned trail", "There was a cold nest beside the Thunderpath. We waited until dark. No one came back."),
    "flood": ("Washed-out nest", "The bank had given way. All that was left of the nest was a scrap of moss caught in the reeds."),
    "loner": ("A loner’s plea", "A loner brought us these little ones. She could hardly feed herself. I gave my word we’d take them in."),
}


def _list(words):
    return ", ".join(words[:-1]) + " and " + words[-1] if len(words) > 1 else words[0]


def names(cats, *, player=None):
    return _list(["You" if c is player else str(c.name) for c in cats])


def missing_names(kits):
    """Searchers only know the name the kit went by at home."""
    known = []
    for kit in kits:
        prior = stolen_kits.origin(kit).get("missing_name")
        if isinstance(prior, str) and prior.strip():
            known.append(prior)
        elif kit.moons < 6 and str(kit.status.rank) in ("kitten", "newborn"):
            # Earlier saves didn't record the nursery name.
            known.append(str(kit.name))
    if not known:
        return "the missing kit" if len(kits) == 1 else "the missing kits"
    if len(known) < len(kits):
        known.append("another kit" if len(kits) == len(known) + 1 else "the other kits")
    return _list(known)


def parent(leader, kit):
    return leader is not None and leader.ID in (
        getattr(kit, "parent1", None), getattr(kit, "parent2", None),
        *(getattr(kit, "adoptive_parents", None) or ()))


def enemy(game, group, target):
    return clan_relations.score(game.clan, group, target) < 7 or clan_wars.at_war_with(game.clan, group, target)


def accomplices(leader, group, owner, game):
    # A loyal friend may follow a bad order. A conscientious friend can refuse.
    orders = code.keeps(game.clan, "orders")
    protect = code.keeps(game.clan, "kits")
    return [cat for cat in raids.allies(leader, group, owner, game)
            if raids.evil(cat) or not protect and orders
            or cat.personality.lawfulness <= (8 if orders else 4)]


def can_plot(leader, group, target, book, owner, game):
    return (leader is not None and raids.evil(leader) and raids.working(leader, group, game)
            and group != target and enemy(game, group, target)
            and game.clan.age - book["last_raid"].get(group, -100) >= 6
            and book.get("pending_raid", {}).get("clan_group") != group
            and bool(raids.kits(owner, target)) and bool(raids.roster(owner, game, target))
            and len(accomplices(leader, group, owner, game)) >= 2)


def plot(leader, group, target, party, cover, book, owner, game, rng):
    if (cover not in COVERS or not can_plot(leader, group, target, book, owner, game)
            or len(party) != 2 or party[0] is party[1]
            or any(c not in accomplices(leader, group, owner, game) for c in party)):
        raise ValueError("You need two willing allies, an enemy Clan and a chance to reach its nursery.")
    request = raids.plan(leader, group, target, "kits", owner, game, rng,
                         patrol=[leader, *party])
    request["cover"] = cover
    return request


def hidden(info):
    return bool(info and info.get("cover") and not info.get("exposed") and not info["recovered"])


def missing(owner, group):
    return [cat for cat in owner.all_cats_list
            if hidden(info := stolen_kits.origin(cat)) and info["origin_group"] == group
            and member(cat, info["captor_group"])]


def conceal(book, details, party, chosen, owner, game, rng):
    from scripts.event_class import Single_Event

    group, target = details["clan_group"], details["opponent_group"]
    cover = COVERS[details["cover"]][1]
    if len(chosen) == 1:
        cover = cover.replace("these little ones", "this little one")
    fear = rng.choice(("fox", "badger", "", ""))
    for kit in chosen:
        info = stolen_kits.mark(kit, target, group, party, owner, game, cover=cover)
        info.update(fear=fear, tick=tick(game))
        stolen_kits.move(kit, group, owner, game)
    details["public"] = False
    book["last_raid"][group] = game.clan.age
    actor = game.clan.your_cat
    viewer = current_group(actor, game.clan)
    listed = names(chosen)
    ids = [cat.ID for cat in chosen]
    if actor in party:
        ids += details["patrol_ids"]
        text = (f"You and {names(party[1:])} bring {listed} back from {state.label(game, target)} "
                f"unseen. At the nursery you tell the others, “{cover}” Only the three of you know the truth.")
    elif actor in chosen:
        text = "You wake in a strange nest. The moss smells wrong. Someone is telling the cats outside how you came here."
    elif viewer == group:
        ids.append(party[0].ID)
        text = f"{party[0].name} brings {listed} to the nursery. “{cover}”"
    elif viewer == target:
        ids = []
        text = (f"The nursery is in an uproar. No one can find {listed}. " +
                (f"Someone thinks a {fear} got through the camp wall. No one saw it happen."
                 if fear else "The searchers have lost the scent just outside camp."))
    else:
        return details
    event = Single_Event(text, ["other_clans", "relation"], ids)
    event._brook_private_news = True
    game.cur_events_list.append(event)
    return details


def announcement(owner, game, group, kits):
    leader = official(owner, game.clan, group, "leader")
    listed = missing_names(kits)
    info = stolen_kits.origin(kits[0])
    caller = str(leader.name) if leader else "Our leader"
    if any(parent(leader, k) for k in kits):
        prelude = (f"One of the missing kits is {caller}’s own. " if len(kits) > 1 else
                   f"{caller} is searching for their own kit. " if listed == "the missing kit" else
                   f"{listed} is {caller}’s own kit. ")
    else:
        prelude = ""
    if info["fear"]:
        return (prelude + f"“We fear a {info['fear']} took {listed} from our nursery.” "
                "The speaker stops for breath. “There’s still a nest waiting. If you find so much as a scrap of fur, send word.”")
    return prelude + (f"“Has any patrol seen {listed}? We’ve searched every hollow since the nursery went quiet. "
                      "Please, check the places a frightened kit could hide.”" if info["tick"] % 2 else
                      f"“We’re looking for {listed}. Listen when you pass a patch of brambles. A kit can cry itself hoarse.”")


def news(owner, game, facts, announced):
    cases = {}
    for kit in owner.all_cats_list:
        info = stolen_kits.origin(kit)
        if not hidden(info) or not member(kit, info["captor_group"]):
            continue
        group = info["origin_group"]
        key = f"missing|{group}|{info['captor_group']}|{info['theft_moon']}"
        if key not in announced and group in clan_relations.groups(game.clan):
            cases.setdefault((group, key), []).append(kit)
    for (group, key), kits in cases.items():
        # A profile link to the missing kit would reveal its new Clan.
        facts.append(dict(group=group, key=key, text=announcement(owner, game, group, kits),
                          ids=[], moon=game.clan.age))
        announced.append(key)


def discover(kit, rescuers, owner, game):
    info = stolen_kits.origin(kit)
    if not hidden(info) or not member(kit, info["captor_group"]):
        return
    group, target = info["captor_group"], info["origin_group"]
    abductors = info["abductor_ids"]
    culprits = [owner.all_cats[i] for i in abductors if i in owner.all_cats]
    party_names = names(culprits) if culprits else f"a patrol from {info['captor_name']}"
    found, taken, changed = [], [], []
    for other in missing(owner, target):
        row = stolen_kits.origin(other)
        if (row["captor_group"], row["abductor_ids"], row["tick"]) == (group, abductors, info["tick"]):
            found.append(other)
            known = row.get("missing_name")
            if not isinstance(known, str) or not known.strip():
                known = str(other.name)
            taken.append(known)
            if known != str(other.name):
                changed.append(f"{known} is called {other.name} here.")
            row["exposed"] = True
    if not found:
        return
    text = (f"Following a familiar cry, {names(rescuers)} finally trace the scent to {info['captor_name']}. "
            f"Cornered by the search party, a shaken guard reveals that {party_names} took "
            f"{_list(taken)} from {info['origin_name']}.")
    if changed:
        text += " " + " ".join(changed)
    clan_relations.change(game, group, target, -30)
    for cat in culprits:
        record = code.incident(cat, group, "kits", text, game, rescuers, public=True)
        if record:
            for witness in owner.all_cats_list:
                if (member(witness, group) and witness not in culprits and witness.moons >= 6
                        and not raids.evil(witness)):
                    bond = witness.relationships.get(cat.ID) or witness.create_one_relationship(cat)
                    bond.trust = max(-100, bond.trust - (30 if cat.ID == abductors[0] else 15))
                    bond.respect = max(-100, bond.respect - 15)
                    bond.log.append(text)
    state.emit(owner, game, [*found, *rescuers, *culprits], "kit_theft_exposed", text,
               dict(clan_group=group, opponent_group=target, public=True))


def purposes(owner, game, group, target):
    options = {}
    lost = missing(owner, group)
    if lost:
        options["search"] = "Find " + missing_names(lost)
    if clan_relations.score(game.clan, group, target) <= 12 or enemy(game, group, target):
        options["peace"] = "Seek a truce"
    sick = [cat for cat in owner.all_cats_list if member(cat, group)
            and any("cough" in k for k in (getattr(cat, "illnesses", None) or {}))]
    if sick:
        options["aid"] = "Ask for sickroom supplies"
    return options


def party_for(owner, game, group, lead):
    leader = official(owner, game.clan, group, "leader")
    ready = [cat for cat in raids.roster(owner, game, group)
             if cat is not leader and cat is not game.clan.your_cat]
    ready.sort(key=lambda c: (str(c.status.rank) == "deputy", c.experience), reverse=True)
    if lead:
        return [leader, *ready[:2]] if ready and leader and raids.working(leader, group, game) else []
    return ready[:3] if len(ready) >= 2 else []


def dispatch(book, owner, game, group, target, purpose, lead, rng):
    leader = official(owner, game.clan, group, "leader")
    receiver = official(owner, game.clan, target, "leader")
    crew = party_for(owner, game, group, lead)
    recent = book.setdefault("envoys", {})
    now = tick(game)
    if (group == target or not leader or not receiver or not crew
            or purpose not in purposes(owner, game, group, target)
            or recent.get(group, -1) >= now):
        raise ValueError("The message, destination or escort has changed. Review the patrol.")
    sender = crew[0]
    greeting = rng.choice(("“We’ve come in peace.”", "“Will you hear us out?”",
                           "“Let us speak to your leader. We’ll wait here.”"))
    text = (f"{names(crew)} stop at the {state.label(game, target)} border. "
            f"{sender.name} steps forward. {greeting} At last {receiver.name} comes to the scent line. ")
    if purpose == "search":
        lost = missing(owner, group)
        listed = missing_names(lost)
        own = [cat for cat in lost if parent(leader, cat)]
        text += f"{sender.name} asks, "
        if lead and own:
            plea = "One of them is my own kit." if len(own) < len(lost) else (
                "That’s my kit." if len(own) == 1 else "Those are my kits.")
            text += f"“Have you seen {listed}? {plea} I’ve been searching since dawn.” "
        else:
            text += f"“Have you seen {listed}? We lost the scent just outside camp. Will you ask your patrols to keep watch?” "
        aware = any(receiver.ID in stolen_kits.origin(k)["abductor_ids"] for k in lost)
        if aware:
            text += f"{receiver.name} answers without hesitation. “Our last patrol saw no kits. Have you tried the hollows beyond your camp?”"
        else:
            text += f"{receiver.name} nods. “We’ll check the hollow trees. If we hear anything, you’ll know before nightfall.”"
        for kit in lost:
            row = stolen_kits.origin(kit)
            row.setdefault("asked", {})[target] = now
            if target == row["captor_group"]:
                row["next_attempt"] = min(row.get("next_attempt", row["theft_moon"] + 3), game.clan.age + 1)
    elif purpose == "peace":
        text += f"{sender.name} makes an offer. "
        text += "“Let our patrols meet at sunrise, claws sheathed. We can settle the boundary together.” "
        if rng.random() < (.72 if code.keeps(game.clan, "truce") else .42):
            text += f"{receiver.name} agrees to talks. “Bring your deputy. I’ll bring mine.”"
            clan_relations.change(game, group, target, 3)
        else:
            text += f"{receiver.name} lashes a tail. “Tell that to the last patrol you sent over our border.”"
    else:
        text += f"{sender.name} explains, "
        text += "“We’ve got coughing in the dens. Can you spare dry bedding? We won’t come any closer.” "
        helpers = party_for(owner, game, target, False)
        if len(helpers) >= 2:
            text += code.encounter(owner, game, target, *helpers[:2], "aid", rng,
                                   state.label(game, group), neighbor=group)
        else:
            text += f"“There’s no one to spare,” {receiver.name} replies."
    recent[group] = now
    report = text
    if sender is game.clan.your_cat:
        report = (text.replace(names(crew), names(crew, player=sender), 1)
                  .replace(f"{sender.name} steps forward.", "You step forward.", 1)
                  .replace(f"{sender.name} asks, ", "You ask, ", 1)
                  .replace(f"{sender.name} makes an offer.", "You make an offer.", 1)
                  .replace(f"{sender.name} explains, ", "You explain, ", 1))
    state.emit(owner, game, [*crew, receiver], "border_envoy", text,
               dict(clan_group=group, opponent_group=target, public=True, purpose=purpose,
                    patrol_ids=[cat.ID for cat in crew]), player_text=report)
    return report


def send_messages(book, owner, game, rng):
    for group in clan_relations.groups(game.clan):
        leader = official(owner, game.clan, group, "leader")
        if leader is None or leader is game.clan.your_cat:
            continue
        lost = missing(owner, group)
        if not lost and rng.random() >= .08:
            continue
        own = any(parent(leader, kit) for kit in lost)
        lead = (own or rng.random() < .25) and bool(party_for(owner, game, group, True))
        if not party_for(owner, game, group, lead):
            continue
        destinations = [i for i in clan_relations.groups(game.clan)
                        if i != group and official(owner, game.clan, i, "leader") is not None]
        rng.shuffle(destinations)
        for target in destinations:
            if lost and all(target in stolen_kits.origin(k).get("asked", {}) for k in lost):
                continue
            options = purposes(owner, game, group, target)
            if not options or book.get("envoys", {}).get(group) == tick(game):
                continue
            dispatch(book, owner, game, group, target, next(iter(options)), lead, rng)
            break
