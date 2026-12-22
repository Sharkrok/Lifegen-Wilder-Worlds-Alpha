from copy import deepcopy

from . import social_news as news
from .affectionate_gifts import public_parents
from .clan_relations import groups
from .hearing_jurisdiction import current_group, official
from .recovery_moments import present
from .services import history_beginning, rank

KEY = "ww_arrival_accounts"
SOURCE = "arrival_account"
MAX_AGE = 12


def book(cat):
    beginning = news.history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, accounts=[], talks=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("accounts"), list)
        or not isinstance(value.get("talks"), list)
    ):
        return None
    return value


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row) != {"id", "source"}
        or not isinstance(row["source"], dict)
    ):
        return False
    source = row["source"]
    if (
        set(source)
        != {
            "schema",
            "kind",
            "world",
            "tick",
            "moon",
            "group",
            "clan_name",
            "members",
            "carers",
            "parents",
            "names",
            "arrival_origin",
            "origin_name",
            "unexplained",
            "reception",
            "witnesses",
            "scene",
        }
        or type(source["schema"]) is not int
        or source["schema"] != 1
        or source["kind"] not in ("arrival", "adoption")
        or type(source["tick"]) is not int
        or source["tick"] < 0
        or type(source["moon"]) is not int
        or source["moon"] != source["tick"] // 4
        or any(
            not isinstance(source[key], str) or not source[key]
            for key in ("world", "group", "clan_name")
        )
        or type(source["unexplained"]) is not bool
        or source["reception"] not in ("welcoming", "wary", "hostile", "quiet")
        or not isinstance(source["names"], dict)
    ):
        return False
    for key in ("members", "carers", "parents", "witnesses"):
        value = source[key]
        if (
            not isinstance(value, list)
            or any(not isinstance(i, str) or not i for i in value)
            or len(value) != len(set(value))
        ):
            return False
    if (
        not source["members"]
        or not source["carers"]
        or not source["witnesses"]
        or set(source["members"]) & set(source["carers"])
        or set(source["members"]) & set(source["witnesses"])
        or not set(source["carers"]) <= set(source["witnesses"])
    ):
        return False
    scene = source["scene"]
    if scene is not None:
        if (
            not isinstance(scene, dict)
            or set(scene) != {"kind", "event", "site", "participants", "leader"}
            or scene["kind"] != "patrol"
            or not isinstance(scene["event"], str)
            or not scene["event"]
            or scene["site"] is not None
            and (not isinstance(scene["site"], str) or not scene["site"])
            or not isinstance(scene["participants"], list)
            or not scene["participants"]
            or any(not isinstance(i, str) or not i for i in scene["participants"])
            or len(scene["participants"]) != len(set(scene["participants"]))
            or scene["leader"] not in scene["participants"]
            or not set(scene["participants"]) <= set(source["witnesses"])
        ):
            return False
    actors = set(
        source["members"] + source["carers"] + source["parents"] + source["witnesses"]
    )
    if set(source["names"]) != actors or any(
        not isinstance(value, str) or not value for value in source["names"].values()
    ):
        return False
    origin = source["arrival_origin"]
    if (origin is None) != (source["origin_name"] is None):
        return False
    if origin is not None and (
        not isinstance(origin, str)
        or not origin
        or not isinstance(source["origin_name"], str)
        or not source["origin_name"]
    ):
        return False
    return row["id"] == news.seal(source)


def patrol_scene(patrol, owner, game, group):
    if patrol is None:
        return None
    people = getattr(patrol, "patrol_cats", ())
    leader = getattr(patrol, "patrol_leader", None)
    event = getattr(patrol, "patrol_event", None)
    if (
        not people
        or leader not in people
        or not isinstance(getattr(event, "patrol_id", None), str)
        or any(
            owner.all_cats.get(cat.ID) is not cat
            or cat.dead
            or cat.faded
            or current_group(cat, game.clan) != group
            for cat in people
        )
    ):
        return None
    route = getattr(patrol, "_ww_territory_route", None)
    site = (route.get("site") or {}).get("name") if isinstance(route, dict) else None
    if not isinstance(site, str) or not site.strip():
        site = None
    return dict(
        kind="patrol",
        event=event.patrol_id,
        site=site,
        participants=list(dict.fromkeys(cat.ID for cat in people)),
        leader=leader.ID,
    )


def capture(kits, carers, info, outcome, mood, owner, game, group, *, patrol=None):

    if SOURCE in info:
        return
    if not kits or not carers or info.get("kind") not in ("arrival", "adoption"):
        return
    if (
        info.get("moon") != game.clan.age
        or set(info.get("members", ())) != {cat.ID for cat in kits}
        or not {cat.ID for cat in carers} <= set(info.get("carers", ()))
    ):
        return
    if group is None:
        group = current_group(carers[0], game.clan)
    clans = groups(game.clan)
    if group not in clans or any(
        current_group(cat, game.clan) != group for cat in [*kits, *carers]
    ):
        return
    scene = patrol_scene(patrol, owner, game, group)
    party = scene["participants"] if scene else []
    if any(not present(cat, owner, game) and cat.ID not in party for cat in carers):
        return

    known = set().union(*(public_parents(kit) for kit in kits))
    parents = [
        i
        for i in dict.fromkeys(info.get("parents", ()))
        if i in known and i in owner.all_cats
    ]
    witnesses = list(
        dict.fromkeys(
            [
                *(cat.ID for cat in carers),
                *party,
                *(
                    i
                    for i in outcome["involved"]
                    if i in owner.all_cats
                    and i not in info["members"]
                    and present(owner.all_cats[i], owner, game)
                ),
            ]
        )
    )
    actors = list(
        dict.fromkeys(
            [*info["members"], *(cat.ID for cat in carers), *parents, *witnesses]
        )
    )
    if any(i not in owner.all_cats or owner.all_cats[i].faded for i in actors):
        return
    origin = info.get("arrival_origin")
    if origin not in clans:
        origin = None
    clan_name = lambda clan: (
        str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan")
        + "Clan"
    )
    source = dict(
        schema=1,
        kind=info["kind"],
        world=str(game.clan.name),
        tick=news.tick(game),
        moon=game.clan.age,
        group=group,
        clan_name=clan_name(clans[group]),
        members=list(info["members"]),
        carers=[cat.ID for cat in carers],
        parents=parents,
        names={i: str(owner.all_cats[i].name) for i in actors},
        arrival_origin=origin,
        origin_name=clan_name(clans[origin]) if origin else None,
        unexplained=bool(info.get("unexplained")),
        reception=mood,
        witnesses=witnesses,
        scene=scene,
    )
    row = dict(id=news.seal(source), source=source)
    if not valid(row):
        return

    books = {i: book(owner.all_cats[i]) for i in witnesses}
    if any(
        value is None or any(not valid(old) for old in value["accounts"])
        for value in books.values()
    ):
        return
    for identifier, value in books.items():
        updated = deepcopy(value)
        if not any(old["id"] == row["id"] for old in updated["accounts"]):
            updated["accounts"].append(deepcopy(row))
        history_beginning(owner.all_cats[identifier])[KEY] = updated
    for kit in kits:
        history_beginning(kit)["ww_litter_news"][SOURCE] = deepcopy(row)


def recent(cat, owner, game):
    value = book(cat)
    if value is None:
        return []
    now = news.tick(game)
    return [
        row
        for row in value["accounts"]
        if valid(row)
        and row["source"]["world"] == str(game.clan.name)
        and cat.ID in row["source"]["witnesses"]
        and 0 <= now - row["source"]["tick"] <= MAX_AGE
        and all(
            i in owner.all_cats and not owner.all_cats[i].faded
            for i in row["source"]["names"]
        )
    ]


def names(source, key):
    from .litter_news import joined_names

    return joined_names([source["names"][i] for i in source[key]])


def patrol_place(scene):
    site = scene["site"]
    if not site:
        return ""
    if site.startswith("The "):
        site = "the " + site[4:]
    return " near " + site


def _spoken_account(source, reporter, listener):
    from .litter_news import joined_names

    def who(people, *, subject=True):
        names = [source["names"][cat] for cat in people if cat not in (reporter, listener)]
        if listener in people:
            names.insert(0, "you")
        if reporter in people:
            names.append("I" if subject else "me")
        return joined_names(names)

    def start(words):
        return words[:1].upper() + words[1:]

    kits = source["members"]
    child = listener in kits
    young = who(kits)
    carers = who(source["carers"])
    scene = source["scene"]
    lines = []
    if scene:
        place = patrol_place(scene)
        leader = start(who([scene["leader"]]))
        if reporter in scene["participants"] and reporter != scene["leader"]:
            lines.append(f"I was on the patrol{place} that day. {leader} led us.")
        else:
            lines.append(f"{leader} led the patrol{place} that day.")
    if source["origin_name"]:
        lines.append(f"{start(young)} came from {source['origin_name']}.")
        young = "you" if child else "them"
        if child and len(kits) > 1:
            young = "you both" if len(kits) == 2 else "all of you"
    same_cat = scene and source["carers"] == [scene["leader"]] and not source["origin_name"]
    if same_cat and scene["leader"] not in (reporter, listener) and reporter not in scene["participants"]:
        carers = "they"
    if source["kind"] == "adoption":
        lines.append(f"{start(carers)} adopted {young}.")
    else:
        lines.append(f"{start(carers)} helped {young} settle into the nursery.")

    parents = source["parents"]
    if source["kind"] == "arrival" and len(parents) == 1 and parents == source["carers"]:
        possessive = "my" if reporter in parents else "your" if listener in parents else "their"
        subject = "you were" if child else "they were"
        if possessive == "their" and not child:
            possessive = source["names"][parents[0]] + "’s"
        noun = "kit" if len(kits) == 1 else "kits"
        lines.append(f"The Clan knew {subject} {possessive} {noun} from the start.")
    elif parents and (source["kind"] == "arrival" or set(parents) != set(source["carers"])):
        # Speak only about the family the Clan knew at the time.
        if child:
            family = "your"
        elif len(kits) == 1:
            family = source["names"][kits[0]] + "’s"
        else:
            family = "the kits’"
        role = "parent" if len(parents) == 1 else "parents"
        lines.append(f"Back then, the Clan knew {who(parents, subject=False)} as {family} {role}.")

    reaction = {
        "welcoming": "Half the Clan wanted to lend a paw.",
        "wary": "The questions came one after another.",
        "hostile": "Some cats made quite a fuss about it.",
        "quiet": "",
    }[source["reception"]]
    if reaction:
        lines.append(reaction)
    return " ".join(lines)


def account_text(source, reporter=None, listener=None):
    # Stored news uses the original wording when verifying past conversations.
    if listener is not None:
        return _spoken_account(source, reporter, listener)

    from .litter_news import joined_names

    def who(people):
        others = [source["names"][cat] for cat in people if cat != reporter]
        if reporter in people:
            others.append("I")
        return joined_names(others)

    young = who(source["members"])
    carers = who(source["carers"])
    if carers == "you":
        carers = "You"
    if source["kind"] == "adoption":
        text = f"{carers} adopted {young}."
    else:
        text = f"{carers} helped {young} settle into the nursery."
    if source["origin_name"]:
        start = "You" if young == "you" else young
        text += f" {start} came from {source['origin_name']}."
    scene = source["scene"]
    if scene:
        leader = "You" if scene["leader"] == listener else who([scene["leader"]])
        place = " near " + scene["site"] if scene["site"] else ""
        if reporter in scene["participants"] and reporter != scene["leader"]:
            text += f" I was on the patrol{place}. {leader} led us."
        else:
            text += f" {leader} led the patrol{place}."
    parents = source["parents"]
    if parents and (source["kind"] == "arrival" or set(parents) != set(source["carers"])):
        # These are the parents named at the time. A parent can be adoptive.
        if len(parents) == 1:
            parent = who(parents)
            if parent == "I":
                text += " I was the only one they named as a parent that day."
            elif parent == "you":
                text += " You were the only one named as a parent that day."
            else:
                text += f" Only one parent was named that day, {parent}."
        else:
            text += f" {who(parents)} were named as parents that day."
    text += {
        "welcoming": " A few cats offered to help right away.",
        "wary": " There were a lot of questions that day.",
        "hostile": " A few cats put up quite a fuss.",
        "quiet": "",
    }[source["reception"]]
    return text


def fact(row, speaker):
    source = row["source"]
    scene = source["scene"]
    return dict(
        schema=1,
        uid=row["id"],
        origin=deepcopy(source),
        world=source["world"],
        kind="announcement",
        private=False,
        tick=source["tick"],
        actors=list(source["names"]),
        title=names(source, "members") + "’s arrival",
        statement=account_text(source, speaker.ID),
        source_text=(
            "I was on that patrol."
            if scene and speaker.ID in scene["participants"]
            else "I was there when they arrived."
        ),
        chain=[],
        firsthand=True,
        topic="arrival",
        witnesses=list(source["witnesses"]),
    )


def shared_account(listener, row, owner, when, *, reporter=None):
    # When the player explains an arrival to an officer, both cats keep
    # the conversation even though only the player has a news inbox.
    for receipt in (book(listener) or {}).get("talks", ()):
        if not valid_talk(receipt):
            continue
        source = receipt["source"]
        if source["recipient"] != listener.ID or source["account"] != row or source["tick"] > when:
            continue
        cat = owner.all_cats.get(source["reporter"])
        if cat is None or cat.faded or (reporter is not None and reporter is not cat):
            continue
        if receipt in (book(cat) or {}).get("talks", ()):
            return True
    return False


def retell(item, source, speaker, owner, game):
    from .camp_news import heard_chain

    chain = item["chain"]
    original = owner.all_cats[chain[0]]
    row = dict(id=item["uid"], source=item["origin"])
    if row not in recent(original, owner, game):
        return False
    account = row["source"]
    witnesses = account["witnesses"]
    if (
        item["kind"] != "announcement" or item.get("topic") != "arrival"
        or item["tick"] != account["tick"] or item.get("witnesses") != witnesses
        or set(item["actors"]) != set(account["names"])
        or any(cat in witnesses for cat in [*chain[1:], speaker.ID])
        or not heard_chain(item, source, speaker, owner)
    ):
        return False
    item["statement"] = account_text(account)
    teller = owner.all_cats[chain[-1]]
    item["source_text"] = (
        f"{teller.name} told me. They were there."
        if len(chain) == 1 else f"{teller.name} heard it from {original.name}."
        if len(chain) == 2 else f"{teller.name} told me. It came from {original.name}."
    )
    return True


def facts(speaker, owner, game):
    result = {row["id"]: fact(row, speaker) for row in recent(speaker, owner, game)}
    value = book(speaker)
    for receipt in (value or {}).get("talks", ()):
        if not valid_talk(receipt) or receipt["source"]["recipient"] != speaker.ID:
            continue
        source = receipt["source"]
        row = source["account"]
        account = row["source"]
        reporter = owner.all_cats.get(source["reporter"])
        if (
            reporter is None
            or reporter.faded
            or receipt not in (book(reporter) or {}).get("talks", ())
            or row not in recent(reporter, owner, game)
            or account["world"] != str(game.clan.name)
            or not account["tick"] <= source["tick"] <= news.tick(game)
            or not 0 <= news.tick(game) - account["tick"] <= MAX_AGE
        ):
            continue
        item = fact(row, reporter)
        item.update(
            firsthand=False,
            chain=[reporter.ID],
            statement=account_text(account),
            source_text=f"{reporter.name} told me. They were there.",
        )
        if news.valid(item, game, owner):
            result.setdefault(row["id"], item)
    return list(result.values())


def valid_talk(row):
    if (
        not isinstance(row, dict)
        or set(row) != {"id", "source"}
        or not isinstance(row["source"], dict)
    ):
        return False
    source = row["source"]
    if (
        set(source)
        != {
            "account",
            "speaker",
            "listener",
            "reporter",
            "recipient",
            "tick",
            "choice",
            "text",
        }
        or not valid(source["account"])
        or source["choice"] not in ("account", "care", "private")
        or type(source["tick"]) is not int
        or source["tick"] < source["account"]["source"]["tick"]
        or any(
            not isinstance(source[key], str) or not source[key]
            for key in ("speaker", "listener", "text")
        )
        or source["speaker"] == source["listener"]
    ):
        return False
    if source["choice"] == "account":
        if (
            any(
                not isinstance(source[key], str) or not source[key]
                for key in ("reporter", "recipient")
            )
            or {source["reporter"], source["recipient"]}
            != {source["speaker"], source["listener"]}
            or source["reporter"] not in source["account"]["source"]["carers"]
        ):
            return False
    elif source["reporter"] is not None or source["recipient"] is not None:
        return False
    return row["id"] == news.seal(source)


def close(speaker, player):
    from .close_gifts import known_family

    edge = speaker.relationships.get(player.ID)
    return (
        player.ID in speaker.mate
        or known_family(speaker, player)
        or edge is not None
        and edge.trust >= 40
        and edge.like >= 20
    )


def authority(cat, owner, game, group):
    return any(
        rank(cat) == role and official(owner, game.clan, group, role) is cat
        for role in ("leader", "deputy")
    )


def used_choices(speaker, player, identifier):
    used = set()
    for cat in (speaker, player):
        value = book(cat)
        if value is None or any(not valid_talk(row) for row in value["talks"]):
            return None
        used.update(
            row["source"]["choice"]
            for row in value["talks"]
            if row["source"]["account"]["id"] == identifier
            and {row["source"]["speaker"], row["source"]["listener"]}
            == {speaker.ID, player.ID}
        )
    return used


def ticket(speaker, player, row, owner, game):
    used = (
        used_choices(speaker, player, row.get("id")) if isinstance(row, dict) else None
    )
    if (
        not valid(row)
        or not news.eligible(speaker, player, owner, game)
        or not all(present(cat, owner, game) for cat in (speaker, player))
        or used is None
    ):
        return None
    source = row["source"]
    group = source["group"]
    if any(current_group(cat, game.clan) != group for cat in (speaker, player)):
        return None
    if speaker.ID in source["carers"] and row in recent(speaker, owner, game):
        mode = "ask"
    elif (
        player.ID in source["carers"]
        and row in recent(player, owner, game)
        and (authority(speaker, owner, game, group) or close(speaker, player))
    ):
        mode = "answer"
    else:
        return None
    # A witness can still offer to help. Asking them to learn the same
    # news again would fail when the conversation tries to record it.
    listener = player if mode == "ask" else speaker
    if (
        listener.ID in source["witnesses"] or news.knows(listener, row["id"])
        or shared_account(listener, row, owner, news.tick(game))
    ):
        used.add("account")
    if used == {"account", "care", "private"}:
        return None
    young = "the new kit" if len(source["members"]) == 1 else "the new kits"
    label = f"Ask about {young}." if mode == "ask" else f"Talk about {young}."
    if player.ID in source["members"]:
        label = "Talk about my first day here." if "account" in used else "Ask how I came to the Clan."
    value = dict(
        account=row["id"],
        mode=mode,
        speaker=speaker.ID,
        listener=player.ID,
        group=group,
        tick=news.tick(game),
        used=sorted(used),
        label=label,
    )
    value["signature"] = news.seal(dict(world=id(game.clan), **value))
    return value


def offer(speaker, player, owner, game):
    rows = {
        row["id"]: row for cat in (speaker, player) for row in recent(cat, owner, game)
    }
    return next(
        (
            value
            for row in sorted(
                rows.values(), key=lambda row: (-row["source"]["tick"], row["id"])
            )
            if (value := ticket(speaker, player, row, owner, game)) is not None
        ),
        None,
    )


def resolve(speaker, player, owner, game, offered):
    if not isinstance(offered, dict):
        return None
    return next(
        (
            row
            for cat in (speaker, player)
            for row in recent(cat, owner, game)
            if row["id"] == offered.get("account")
            and ticket(speaker, player, row, owner, game) == offered
        ),
        None,
    )


def open_topic(speaker, player, owner, game, offered):
    from .social_news_ui import META, _tone, choice, effects

    row = resolve(speaker, player, owner, game, offered)
    if row is None:
        return dict(
            block={
                META: {},
                "intro": ["Let's talk about that another time."],
            },
            actors=[],
        )
    source = row["source"]
    asking = offered["mode"] == "ask"
    young = names(source, "members")
    tone = _tone(speaker, player)
    kit = player.ID in source["members"]
    already_heard = "account" in offered["used"]
    if kit:
        intro = {
            "close": "“There you are! What’s on your mind?”",
            "neutral": "“What is it, little one?”",
            "guarded": "“I can listen for a bit. Go on.”",
        }[tone]
    elif asking:
        intro = {
            "close": f"“It’s good to see you, {player.name}. Have you come to see {young}?”",
            "neutral": f"“Did you want to ask me about {young}?”",
            "guarded": f"“Shh. If it’s about {young}, we can talk over here.”",
        }[tone]
    else:
        intro = {
            "close": f"“How are you holding up? I can lend a paw with {young}.”",
            "neutral": f"“How’s it going with {young}?”",
            "guarded": f"“I’ve been meaning to ask you how {young} came to be here.”" if not already_heard
            else f"“How are things in the nursery, {player.name}?”",
        }[tone]
    reporter, listener = (speaker, player) if asking else (player, speaker)
    text = account_text(source, reporter.ID, listener.ID)
    care = {
        "close": "“I'll help you line the nest. I know where the softest moss grows.”",
        "neutral": "“A little fresh moss wouldn't hurt. I'll fetch some.”",
        "guarded": "“I can spare some moss for the nest.”",
    }[tone]
    if asking:
        care = {
            "close": "“Stay a while? I could use the company.”",
            "neutral": "“Could you bring us some fresh moss?”",
            "guarded": "“We've got enough moss for now. Thanks.”",
        }[tone]
    if kit:
        care = {
            "close": "“Of course. I was hoping you’d stay.”",
            "neutral": "“There’s room here. I’d like the company.”",
            "guarded": "“All right. Just for a little while.”",
        }[tone]
    subject = "the kit" if len(source["members"]) == 1 else "the kits"
    block = {
        META: dict(arrival=deepcopy(offered), arrival_completed=False),
        "intro": [intro],
        "intro_choices": {
            "account": choice(
                "How did I get here?" if kit else "How did they get here?" if asking else "I’ll tell you how it happened.",
                "account",
            ),
            "care": choice("Can I sit with you?" if kit else "Can I help?" if asking else "I could use some help.", "care"),
            "private": choice(
                "I don’t want to talk about it yet." if kit else "Let’s give them some quiet." if asking
                else "I’d rather keep that private.", "private"
            ),
            "later": choice("Maybe later.", "later"),
        },
        "account": [f"“{text}”" if asking else f"You tell {speaker.name}, “{text}”"],
        "account_scene_effects": effects("trust", "respect"),
        "care": [care],
        "care_scene_effects": effects("comfort", "like"),
        "private": [
            "“That’s all right. You can ask me another day.”" if kit
            else "“Thanks. I could use a little quiet myself.”" if asking
            else "“All right. I won’t press you.”"
        ],
        "later": ["“Another time, then.”"],
    }
    if (
        not asking
        and source["unexplained"]
        and authority(speaker, owner, game, source["group"])
        and speaker.personality.lawfulness >= 12
    ):
        block["private"] = [
            f"“Go on, then. See to {subject}. We’ll talk about this later.”"
        ]
        block["private_scene_effects"] = {
            "relationships": [
                dict(cats_from=["t_c"], cats_to=["y_c"], values=["trust"], amount=-1)
            ]
        }
    for used in offered["used"]:
        block["intro_choices"].pop(used, None)
    return dict(block=block, actors=list(source["names"]))


def apply(dialogue, scene, block, cast, native_effects, owner, game):
    meta = block["_ww_social_news"]
    if scene not in ("account", "care", "private", "later") or meta.get(
        "arrival_completed"
    ):
        return
    speaker, player = dialogue.cat, dialogue.you
    row = resolve(speaker, player, owner, game, meta.get("arrival"))
    if row is None or scene in meta["arrival"]["used"]:
        return
    from .leadership_journey import savepoint
    from .life_events import brook_record_life
    import random

    with savepoint(owner, game, random):
        if scene != "later":
            native_effects(dialogue, scene, block, cast)
            reporter, listener = (
                (speaker, player)
                if meta["arrival"]["mode"] == "ask"
                else (player, speaker)
            )
            if scene == "account" and listener is game.clan.your_cat:
                account = fact(row, reporter)
                if not news.knows(listener, account["uid"]) and not news.heard(
                    reporter, listener, owner, game, account
                ):
                    raise ValueError("The arrival account could not be recorded.")
            text = block[scene][0]
            source = dict(
                account=deepcopy(row),
                speaker=speaker.ID,
                listener=player.ID,
                tick=news.tick(game),
                choice=scene,
                text=text,
                reporter=reporter.ID if scene == "account" else None,
                recipient=listener.ID if scene == "account" else None,
            )
            receipt = dict(id=news.seal(source), source=source)
            if not valid_talk(receipt):
                raise ValueError("The arrival conversation could not be recorded.")
            for cat in (speaker, player):
                value = deepcopy(book(cat))
                value["talks"].append(deepcopy(receipt))
                history_beginning(cat)[KEY] = value
            brook_record_life(
                [speaker, player],
                game.clan.age,
                row["source"]["clan_name"],
                "Kit arrival conversation",
                text,
                dict(
                    private=True,
                    ww_tick=news.tick(game),
                    arrival=row["id"],
                    choice=scene,
                ),
                key="kit-arrival-talk|" + news.seal(receipt),
                recipients=[speaker.ID, player.ID],
            )
    meta["arrival_completed"] = True
    if scene != "later":
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)
