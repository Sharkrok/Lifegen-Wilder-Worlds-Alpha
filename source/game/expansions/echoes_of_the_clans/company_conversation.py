from copy import deepcopy
from wilder_worlds_core import social_news as news, social_news_ui as ui
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import optional_callback, register_optional_callbacks
from .gathering_observations import KEY as OBSERVATIONS, witnesses

KEY = "ww_company_questions"


def valid_basis(value, ids, tick):
    return (
        isinstance(value, dict)
        and value.get("ids") == ids
        and isinstance(value.get("reports"), list)
        and bool(value["reports"])
        and all(isinstance(i, str) and i for i in value["reports"])
        and len(set(value["reports"])) == len(value["reports"])
        and type(value.get("last_moon")) is int
        and 0 <= value["last_moon"] <= tick // 4
    )


def ledger(player):
    beginning = news.history(player)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, answers=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("answers"), list)
        or any(
            not isinstance(row, dict)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or not isinstance(row.get("speaker"), str)
            or not isinstance(row.get("ids"), list)
            or len(row["ids"]) != 2
            or any(not isinstance(i, str) for i in row["ids"])
            or len(set(row["ids"])) != 2
            or row["speaker"] not in row["ids"]
            or not isinstance(row.get("reply"), str)
            or "basis" in row
            and not valid_basis(row["basis"], row["ids"], row["tick"])
            or type(row.get("disclosed")) is not bool
            for row in value["answers"]
        )
    ):
        return None
    return value


def observations(speaker, player, owner, game):
    beginning = news.history(player)
    if beginning is None:
        return []
    seen = beginning.get(OBSERVATIONS, {})
    state = beginning.get("brook_gatherings", {})
    if (
        not isinstance(seen, dict)
        or not isinstance(state, dict)
        or not isinstance(state.get("reports", []), list)
    ):
        return []
    result = []
    for key, identifiers in seen.items():
        if not isinstance(key, str) or not isinstance(identifiers, list):
            continue
        ids = key.split("|")
        if (
            len(ids) != 2
            or len(set(ids)) != 2
            or speaker.ID not in ids
            or player.ID in ids
        ):
            continue
        other = owner.all_cats.get(next(i for i in ids if i != speaker.ID))
        if other is None or getattr(other, "faded", False):
            continue
        reports = witnesses(ids, player, game, identifiers, state.get("reports", []))
        if len(set(reports.values())) >= 2:
            result.append(
                dict(
                    ids=sorted(ids),
                    reports=sorted(reports),
                    last_moon=max(reports.values()),
                )
            )
    return sorted(result, key=lambda row: (-row["last_moon"], row["ids"]))


def present(speaker, player, owner, game):
    if not news.eligible(speaker, player, owner, game) or ledger(player) is None:
        return False
    beginning = news.history(player)
    state = beginning.get("brook_gatherings", {})
    if not isinstance(state, dict) or not isinstance(state.get("reports", []), list):
        return False
    for row in state.get("reports", []):
        if (
            isinstance(row, dict)
            and row.get("attended") is True
            and row.get("mc_id") == player.ID
            and row.get("phase") in ("active", "farewell")
            and row.get("moon") == game.clan.age
            and not row.get("superseded")
        ):
            delegates = row.get("delegations", {})
            if not isinstance(delegates, dict):
                continue
            attending = {
                i
                for ids in delegates.values()
                if isinstance(ids, list)
                for i in ids
                if isinstance(i, str)
            }
            if {speaker.ID, player.ID} <= attending:
                return True
    if current_group(speaker, game.clan) != current_group(player, game.clan):
        return False
    provider = optional_callback(game, "native.social.activity.present")
    if provider is not None:
        return provider(speaker, player)
    away = optional_callback(game, "native.camp.away_on_journey")
    return all(
        getattr(cat, "in_camp", False) and not (away is not None and away(cat))
        for cat in (speaker, player)
    )


def ticket(speaker, player, owner, game, basis):
    return dict(
        world=id(game.clan),
        world_name=str(game.clan.name),
        tick=news.tick(game),
        speaker=speaker.ID,
        listener=player.ID,
        group=current_group(player, game.clan),
        basis=deepcopy(basis),
    )


def answered(player, offered):
    value = ledger(player)
    if value is None:
        return True
    basis = offered["basis"]
    for row in value["answers"]:
        if row["speaker"] != offered["speaker"] or row["ids"] != basis["ids"]:
            continue
        if row["tick"] == offered["tick"]:
            return True
        if row["tick"] > offered["tick"]:
            continue
        previous = row.get("basis")
        if previous is not None:
            if set(basis["reports"]) <= set(previous["reports"]):
                return True
        elif basis["last_moon"] <= row["tick"] // 4:
            return True
    return False


def offer(speaker, player, owner, game):
    if not present(speaker, player, owner, game):
        return None
    return next(
        (
            value
            for basis in observations(speaker, player, owner, game)
            if not answered(
                player, value := ticket(speaker, player, owner, game, basis)
            )
        ),
        None,
    )


def current(speaker, player, owner, game, offered):
    return (
        isinstance(offered, dict)
        and present(speaker, player, owner, game)
        and any(
            ticket(speaker, player, owner, game, basis) == offered
            for basis in observations(speaker, player, owner, game)
        )
    )


def fact(speaker, player, owner, game, basis):
    other = owner.all_cats[next(i for i in basis["ids"] if i != speaker.ID)]
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    name = "interwoven-fates.company-account"
    account = (
        runtime.get(name)(speaker, other, player)
        if name in getattr(runtime, "capabilities", {})
        else None
    )
    if account is not None and account.get("boundary"):
        return None
    if (account or {}).get("claim") != "public_mates" and not news.confides(
        speaker, player
    ):
        return None
    if account is None:
        edge = speaker.relationships.get(other.ID)
        if edge is None:
            return None
        if edge.comfort <= -20:
            claim = "uneasy"
            text = f"I can’t quite relax around {other.name}. I always feel like I’ve said the wrong thing."
        elif edge.like >= 40:
            claim = "friendship"
            text = f"I like sitting with {other.name}. The whole Gathering goes by in a blink."
        elif edge.trust >= 40:
            claim = "trust"
            text = f"If I had a hard choice to make, I’d want to know what {other.name} thought."
        elif edge.comfort >= 40:
            claim = "comfort"
            text = f"I can sit beside {other.name} without having to think of something clever to say."
        else:
            return None
        account = dict(claim=claim, statement=text, revision=None)
    source = dict(
        kind="gathering_company",
        world=str(game.clan.name),
        speaker=speaker.ID,
        listener=player.ID,
        tick=news.tick(game),
        basis=deepcopy(basis),
        account=deepcopy(account),
    )
    private = account["claim"] != "public_mates"
    return dict(
        schema=1,
        uid=news.seal(source),
        origin=source,
        world=str(game.clan.name),
        kind="confidence" if private else "announcement",
        private=private,
        tick=news.tick(game),
        actors=[speaker.ID, other.ID],
        title="A Gathering connection",
        statement=account["statement"],
        source_text="You asked me, so I’m telling you how I feel.",
        chain=[],
        firsthand=True,
        claim=account["claim"],
    )


def resolve(speaker, player, owner, game, value):
    if not news.valid(value, game, owner) or not present(speaker, player, owner, game):
        return None
    return next(
        (
            candidate
            for basis in observations(speaker, player, owner, game)
            if (candidate := fact(speaker, player, owner, game, basis)) == value
        ),
        None,
    )


def open_topic(speaker, player, owner, game, offered):
    if not current(speaker, player, owner, game, offered) or answered(player, offered):
        return dict(
            block={ui.META: {}, "intro": ["We should talk another time."]}, actors=[]
        )
    other = owner.all_cats[next(i for i in offered["basis"]["ids"] if i != speaker.ID)]
    from wilder_worlds_core.relationship_knowledge import confided_relationship

    prior = confided_relationship(player, speaker, other, owner, game)
    if prior is not None and prior["origin"]["speaker"] != speaker.ID:
        prior = None
    if prior is not None:
        question = f"[You ask how things are going with {other.name}.] "
    else:
        question = f"[You’ve seen them sitting together at Gatherings. You ask about {other.name}.] "
    value = fact(speaker, player, owner, game, offered["basis"])
    if value is not None:
        block = ui.conversation(value, speaker=speaker, player=player)
        claim = value["claim"]
        if value["private"]:
            # Keep the nature of the connection private until the listener agrees.
            request = (
                "Walk with me? I’d rather talk away from the others."
                if prior else "Can we talk about this somewhere quieter?"
            )
            block["intro"] = [question + request]
            if prior is not None and prior["claim"] == claim:
                if claim == "cross_clan_mates":
                    block["confidence"] = [
                        f"I still look for {other.name} as soon as I get there. "
                        "Sometimes I wish we could just walk home together."
                    ]
                elif claim == "cross_clan_courtship":
                    block["confidence"] = [
                        "We’re still meeting in secret. It’s getting harder to pretend "
                        f"I’m only there to hear the news when I see {other.name}."
                    ]
            if claim == "uneasy":
                block["confidence_choices"]["support"]["text"] = "You can always sit with me."
                block["support"] = ["I’d like that. Save me a spot?"]
            elif claim in ("cross_clan_mates", "cross_clan_courtship"):
                block["confidence_choices"]["support"]["text"] = "I won’t breathe a word."
                block["support"] = [
                    "I’m glad I can still talk to you about this."
                    if prior else "Thank you. I was afraid to say it out loud."
                ]
            elif claim == "friendship":
                block["confidence_choices"]["support"]["text"] = "Mind if I join you next time?"
                block["support"] = ["Come find us next time!"]
            elif claim == "trust":
                block["confidence_choices"]["support"]["text"] = "It helps to have someone like that."
                block["support"] = ["It does. Especially when I can’t make up my own mind."]
            elif claim == "comfort":
                block["confidence_choices"]["support"]["text"] = "It’s nice when you can just sit together."
                block["support"] = ["Exactly. There’s enough noise at a Gathering as it is."]
            block["confidence_choices"]["space"]["text"] = "We can leave it there."
            block["space"] = ["Thanks for listening."]
        else:
            block["intro"] = [question + value["statement"]]
            block["intro_choices"]["source"]["text"] = "Do the Clans know?"
            block["source"] = ["Yes. Both Clans know."]
    else:
        block = {
            ui.META: dict(fact=None, reveal=None, replies=["respect", "press"]),
            "intro": [question + f"I’d rather keep that between {other.name} and me."],
            "intro_choices": {
                "respect": ui.choice("All right. I won't pry.", "respect"),
                "press": ui.choice("Why won't you tell me?", "press"),
            },
            "respect": ["Thanks. Come on, let’s talk about something else."],
            "press": ["I said I’d rather keep it between us."],
            "respect_scene_effects": ui.effects("trust"),
            "press_scene_effects": ui.effects("trust", "comfort", amount=-2),
        }
    block[ui.META]["company"] = deepcopy(offered)
    return dict(block=block, actors=list(offered["basis"]["ids"]))


def apply(dialogue, scene, block, cast, native_effects, owner, game):
    meta = block[ui.META]
    speaker, player = dialogue.cat, dialogue.you
    offered = meta["company"]
    if not current(speaker, player, owner, game, offered):
        return
    value = meta.get("fact")
    identity = news.conversation_id(speaker, player, game, value) if value else None
    receipt = news.memory(player, identity) if value else None
    reveal = value is not None and scene == meta.get("reveal")
    response = scene in meta.get("replies", ())
    leave = value is not None and scene == "leave"
    if reveal:
        if (
            answered(player, offered)
            or receipt is not None
            or resolve(speaker, player, owner, game, value) is None
        ):
            return
    elif response:
        if value is not None:
            if receipt is None or receipt["reply"] is not None:
                return
        elif answered(player, offered):
            return
    elif not leave or answered(player, offered):
        return
    from wilder_worlds_core.leadership_journey import savepoint
    import random

    with savepoint(owner, game, random):
        if reveal:
            if not news.heard(
                speaker, player, owner, game, value, pledged=meta["pledged"]
            ):
                raise ValueError("The confidence changed.")
        elif response and value is not None:
            if not news.reply(speaker, player, game, value, scene):
                raise ValueError("The reply changed.")
        native_effects(dialogue, scene, block, cast)
        if reveal or value is None or leave:
            book = deepcopy(ledger(player))
            book["answers"].append(
                dict(
                    tick=offered["tick"],
                    speaker=speaker.ID,
                    ids=list(offered["basis"]["ids"]),
                    basis=deepcopy(offered["basis"]),
                    reply=scene,
                    disclosed=reveal,
                )
            )
            if player.history.beginning is None:
                player.history.beginning = {}
            player.history.beginning[KEY] = book


def register(owner, game):
    register_optional_callbacks(
        game,
        {
            "native.social.company.offer": lambda speaker, player: offer(
                speaker, player, owner, game
            ),
            "native.social.company.open": lambda speaker, player, value: open_topic(
                speaker, player, owner, game, value
            ),
            "native.social.company.resolve": lambda speaker, player, value: resolve(
                speaker, player, owner, game, value
            ),
            "native.social.company.apply": lambda dialogue, scene, block, cast, native: (
                apply(dialogue, scene, block, cast, native, owner, game)
            ),
        },
    )
