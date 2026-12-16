from copy import copy, deepcopy
from functools import wraps
from hashlib import sha256
import random

from integration.quarter_moon.clock import Calendar
from . import border_patrol_cast as cast
from .hearing_jurisdiction import current_group
from .services import optional_callback

KEY = "ww_border_hunt_accounts"
FIELD = "border_hunt"
KINDS = frozenset(
    (
        "unseen_catch",
        "miss",
        "return_rabbit",
        "stop",
        "seen_miss",
        "chased",
        "fatal_attack",
        "bitten",
        "unseen_miss",
        "leave_trace",
        "mocked",
    )
)
CONTACT = frozenset(
    ("return_rabbit", "stop", "seen_miss", "chased", "fatal_attack", "bitten", "mocked")
)


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def policy(outcome):
    value = getattr(outcome, "_ww_border_hunt", None)
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "kind", "actor"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or not isinstance(value["kind"], str)
        or value["kind"] not in KINDS
        or value["actor"] not in ("r_c", "s_c")
    ):
        raise ValueError("This border hunt needs a reviewed witness rule.")
    return value


def permits(patrol, outcome, game):
    value = policy(outcome)
    if value is None:
        return True
    if (
        not cast.authored(patrol.patrol_event)
        or patrol.patrol_event.patrol_id not in cast.RABBIT_ENCOUNTERS
    ):
        return False
    if value["kind"] in CONTACT and not patrol.patrol_event.chosen_lifegen_cats:
        return False
    if value["kind"] == "fatal_attack":
        from .clan_wars import at_war_with

        home = current_group(patrol.patrol_leader, game.clan)
        neighbor = cast.neighboring_group(patrol, game.clan)
        selected = patrol.patrol_event.chosen_lifegen_cats
        contact = selected[0] if len(selected) == 1 else None
        personality = getattr(contact, "personality", None)
        violent = (
            getattr(personality, "trait", None) in ("bloodthirsty", "vengeful")
            or getattr(personality, "aggression", 0) >= 12
        )
        return (
            home is not None
            and neighbor is not None
            and violent
            and at_war_with(game.clan, home, neighbor)
        )
    return True


def frame(outcome, patrol, game, owner):
    value = policy(outcome)
    if not permits(patrol, outcome, game):
        raise ValueError(
            "The cats or conflict at this border have changed. Choose a fresh outing."
        )
    home = current_group(patrol.patrol_leader, game.clan)
    neighbor = cast.neighboring_group(patrol, game.clan)
    people = tuple(patrol.patrol_cats)
    if (
        home is None
        or neighbor is None
        or not people
        or len({cat.ID for cat in people}) != len(people)
        or any(
            owner.all_cats.get(cat.ID) is not cat
            or cat.dead
            or getattr(cat, "faded", False)
            or current_group(cat, game.clan) != home
            for cat in people
        )
    ):
        raise ValueError("The actual border patrol is no longer available.")
    hunter = outcome.stat_cat if value["actor"] == "s_c" else patrol.random_cat
    if not any(hunter is cat for cat in people):
        raise ValueError("The hunter must belong to this patrol.")
    named = [hunter.ID]
    if value["kind"] in ("return_rabbit", "stop"):
        mediator = outcome.stat_cat
        if not any(mediator is cat for cat in people):
            raise ValueError(
                "The cat intervening in this hunt must belong to the actual patrol."
            )
        named.append(mediator.ID)
    contact = None
    if value["kind"] in CONTACT:
        selected = patrol.patrol_event.chosen_lifegen_cats
        away = optional_callback(game, "native.camp.away_on_journey")
        if (
            len(selected) != 1
            or not cast.available(selected[0], neighbor, owner, game.clan, away)
            or not cast.adult(selected[0])
        ):
            raise ValueError("The opposing border witness is no longer available.")
        contact = selected[0]
        named.append(contact.ID)

    for block in outcome.relationship_effects:
        if any(
            alias in ("clan", "other_clan")
            for key in ("cats_from", "cats_to")
            for alias in block.get(key, ())
        ):
            raise ValueError("This border hunt contains an unreviewed audience.")
    return dict(
        schema=1,
        world=str(game.clan.name),
        tick=tick(game),
        group=home,
        neighbor=neighbor,
        patrol_id=patrol.patrol_event.patrol_id,
        source_contract=sha256(outcome.text.encode()).hexdigest(),
        kind=value["kind"],
        hunter=hunter.ID,
        participants=[cat.ID for cat in people],
        contact=contact.ID if contact is not None else None,
        visible=list(dict.fromkeys(named)),
        witnesses=[cat.ID for cat in people]
        + ([contact.ID] if contact is not None and value["kind"] != "stop" else []),
    )


def read(cat):
    beginning = cat.history.beginning
    value = (
        (beginning or {}).get(KEY, dict(schema=1, accounts=[]))
        if isinstance(beginning, (dict, type(None)))
        else None
    )
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("accounts"), list)
    ):
        raise ValueError(
            "This cat’s border accounts need review. Their original history is preserved."
        )
    ids = set()
    for row in value["accounts"]:
        if not valid(row) or row["id"] in ids or cat.ID not in row["witnesses"]:
            raise ValueError(
                "A saved border account needs review. Its original history is preserved."
            )
        ids.add(row["id"])
    return deepcopy(value)


def valid(row):
    if (
        not isinstance(row, dict)
        or type(row.get("schema")) is not int
        or row["schema"] != 1
        or not isinstance(row.get("kind"), str)
        or row["kind"] not in KINDS
        or not isinstance(row.get("patrol_id"), str)
        or row["patrol_id"] not in cast.RABBIT_ENCOUNTERS
        or type(row.get("tick")) is not int
        or row["tick"] < 0
        or type(row.get("sequence")) is not int
        or row["sequence"] < 1
        or any(
            not isinstance(row.get(key), str) or not row[key]
            for key in (
                "id",
                "world",
                "group",
                "neighbor",
                "hunter",
                "source_contract",
                "account",
            )
        )
        or row["group"] == row["neighbor"]
        or len(row["source_contract"]) != 64
        or not isinstance(row.get("participants"), list)
        or not row["participants"]
        or any(not isinstance(i, str) or not i for i in row["participants"])
        or len(set(row["participants"])) != len(row["participants"])
        or row["hunter"] not in row["participants"]
        or row.get("contact") is not None
        and (
            not isinstance(row["contact"], str) or row["contact"] in row["participants"]
        )
        or (row.get("contact") is not None) != (row["kind"] in CONTACT)
        or (
            row.get("witnesses") != [*row["participants"], *([row["contact"]] if row.get("contact") else [])]
            and not (row["kind"] == "stop" and row.get("witnesses") == row["participants"])
        )
    ):
        return False
    from .social_news import seal

    visible = row.get(
        "visible", [row["hunter"], *([row["contact"]] if row["contact"] else [])]
    )
    return (
        isinstance(visible, list)
        and all(isinstance(i, str) and (i in row["participants"] or i == row["contact"]) for i in visible)
        and len(set(visible)) == len(visible)
        and row["id"] == seal({key: value for key, value in row.items() if key != "id"})
    )


def remember(context, result, owner, game):
    from integration.core_features.patrol_results import native_text
    from .social_news import seal

    account = native_text(result[0])
    value = dict(
        context,
        account=account,
        sequence=len(read(owner.all_cats[context["hunter"]])["accounts"]) + 1,
    )
    value["id"] = seal(value)
    if (
        game.clan is None
        or str(game.clan.name) != context["world"]
        or tick(game) != context["tick"]
        or not valid(value)
    ):
        raise ValueError("The border account no longer matches the outing.")
    for identifier in context["witnesses"]:
        cat = owner.all_cats[identifier]
        book = read(cat)
        if any(row["id"] == value["id"] for row in book["accounts"]):
            continue
        book["accounts"].append(deepcopy(value))
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = book
    return value


def project_public(patrol, value):

    if value["path"] == "decline":
        return
    completed = getattr(patrol, "_ww_border_hunt_completed", None)
    outcome = getattr(patrol, "_ww_public_patrol_outcome", None)
    if policy(outcome) is None:
        return
    if (
        not valid(completed)
        or completed["patrol_id"] != value["patrol_id"]
        or completed["source_contract"] != value["source_contract"]
        or completed["tick"] != value["moon"] * 4 + value["week"]
        or completed["participants"] != [cat["id"] for cat in value["participants"]]
    ):
        raise ValueError("The border report does not match its witnessed incident.")
    value["public"] = False
    value[FIELD] = deepcopy(completed)


def witnesses(row):
    # Older saves counted the passing cat as a witness. They only came into
    # view after the patrol had already decided to leave the rabbit alone.
    return row["participants"] if row["kind"] == "stop" else row["witnesses"]


def tell(row, speaker, owner):
    hunter = owner.all_cats[row["hunter"]]
    name = str(hunter.name)
    kind = row["kind"]
    if speaker.ID not in witnesses(row):
        raise ValueError("This cat didn't see the hunt.")
    if speaker.ID == row["contact"]:
        return {
            "return_rabbit": f"I caught {name} hunting on our side. I asked for the rabbit back and they gave it to me.",
            "seen_miss": f"{name} came over the border after a rabbit. They missed it. I sent them back.",
            "chased": f"I chased {name} back over the border. They dropped the rabbit as soon as I charged.",
            "fatal_attack": f"I pinned {name} at the border. I bit down on their throat and they went still.",
            "bitten": f"I bit {name} on the leg when I caught them hunting on our side. They dropped the rabbit and ran.",
            "mocked": f"{name} stumbled right over our border after a rabbit. I couldn't resist teasing them about it.",
        }[kind]

    who = "I" if hunter is speaker else name
    pronoun = "I" if hunter is speaker else "They"
    if kind == "stop":
        if hunter is speaker:
            return "I nearly went over the border after a rabbit. Good thing I waited. A cat walked right past us on the other side."
        if speaker.ID in row.get("visible", ()):
            return f"I stopped {name} just before they sprang. A cat walked past on the other side of the border a heartbeat later."
        return f"{name} nearly chased a rabbit over the border. We let it go. A cat walked by on the other side just after that."
    if kind == "return_rabbit" and speaker is not hunter and speaker.ID in row.get("visible", ()):
        return f"{name} caught a rabbit across the border. I offered to give it back, and the other cat let us go."
    if kind == "fatal_attack":
        if hunter is speaker:
            return "I crossed the border after a rabbit. Another cat pinned me and bit down on my throat."
        return f"{name} crossed the border after a rabbit. Another cat pinned them and bit down on their throat."
    return {
        "unseen_catch": f"{who} caught a rabbit on the wrong side of the border. We brought it back. I didn't see anyone else there.",
        "miss": f"{who} tripped over a stone chasing a rabbit across the border. We came back without it.",
        "return_rabbit": f"{who} caught a rabbit on the other side of the border. A cat there wanted it back, so we handed it over.",
        "seen_miss": f"{who} missed a rabbit across the border. A cat on the other side saw and sent us back.",
        "chased": f"{who} caught a rabbit across the border. {pronoun} had to drop it and run when another cat charged.",
        "bitten": f"{who} caught a rabbit across the border. {pronoun} got bitten on the leg and had to leave the rabbit behind.",
        "unseen_miss": f"{who} crossed the border after a rabbit. It got away and we slipped back. I didn't see any other cats.",
        "leave_trace": f"{who} caught a rabbit across the border. We left fur and scuff marks behind. I don't know if anyone's found them.",
        "mocked": f"{who} stumbled chasing a rabbit across the border. A cat on the other side called out, 'Was that meant to impress me?'",
    }[kind]


def confidences(speaker, player, owner, game):

    from . import social_news as news

    if not news.confides(speaker, player):
        return []
    from .border_reports import read as office_book

    public = set()
    for cat in (speaker, player):
        office = office_book(cat)
        public.update(
            row["source"]["incident"]["id"] for row in office["announcements"]
        )
        public.update(
            row["source"]["incident"]["id"]
            for row in office["reports"]
            if row["decision"] is not None and row["decision"]["kind"] == "announce"
        )
    result = []
    for row in reversed(read(speaker)["accounts"]):
        if (
            row["world"] != str(game.clan.name)
            or not 0 <= tick(game) - row["tick"] <= news.MAX_NEWS_AGE
            or row["id"] in public
            or speaker.ID not in witnesses(row)
            or player.ID in witnesses(row)
            or any(i not in owner.all_cats for i in witnesses(row))
        ):
            continue
        origin = dict(
            kind="border_hunt",
            incident=row["id"],
            speaker=speaker.ID,
            world=row["world"],
            tick=row["tick"],
            source_contract=row["source_contract"],
        )
        # Keep the speaker in the record so a confidence can be traced back
        # to them, but don't offer it again through another patrol member.
        if any(news.knows(player, news.seal(dict(origin, speaker=who))) for who in witnesses(row)):
            continue
        from .border_report_facts import described

        named = list(
            dict.fromkeys(
                [
                    speaker.ID,
                    *described(dict(mode="witness", witness=speaker.ID, incident=row)),
                ]
            )
        )
        fact = dict(
            schema=1,
            uid=news.seal(origin),
            origin=origin,
            world=row["world"],
            kind="confidence",
            private=True,
            tick=row["tick"],
            actors=named,
            title="A rabbit at the border",
            statement=tell(row, speaker, owner),
            source_text=(
                "I was on the other side of the border when I saw them."
                if speaker.ID == row["contact"]
                else "I was right on the other side of the marks, after that rabbit."
                if speaker.ID == row["hunter"] and row["kind"] != "stop"
                else "I was right there with the patrol, at the marks."
            ),
            hunt_kind=row["kind"],
            hunter=speaker.ID == row["hunter"],
            chain=[],
            firsthand=True,
            topic="border_hunt",
            witnesses=list(witnesses(row)),
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result


def install_outcome(cls, game, owner):
    if getattr(cls, "_ww_border_hunts_installed", False):
        return
    native = cls.execute_outcome

    @wraps(native)
    def execute(outcome, patrol, *args, **kwargs):
        if policy(outcome) is None:
            return native(outcome, patrol, *args, **kwargs)
        previous = getattr(patrol, "_ww_border_hunt_execution", None)
        if previous is not None:
            if previous["outcome"] is outcome and previous.get("result") is not None:
                return previous["result"]
            raise ValueError("This outing already has a submitted border outcome.")
        context = frame(outcome, patrol, game, owner)
        from .medicine_knowledge import transaction

        receipt = dict(outcome=outcome, result=None)
        patrol._ww_border_hunt_execution = receipt
        working = copy(outcome)
        working.relationship_effects = deepcopy(outcome.relationship_effects)
        world = game.clan
        try:
            with transaction(owner, game, random):
                result = native(working, patrol, *args, **kwargs)
                if (
                    game.clan is not world
                    or not isinstance(result, tuple)
                    or len(result) != 4
                    or not isinstance(result[0], str)
                ):
                    raise ValueError("The native border outcome did not finish.")
                patrol._ww_border_hunt_completed = remember(
                    context, result, owner, game
                )
                receipt["result"] = result
                return result
        except BaseException:
            patrol.__dict__.pop("_ww_border_hunt_execution", None)
            patrol.__dict__.pop("_ww_border_hunt_completed", None)
            raise

    cls.execute_outcome = execute
    cls._ww_border_hunts_installed = True


def install_patrol(cls):
    if getattr(cls, "_ww_border_hunt_setup", False):
        return
    native = cls.setup_patrol

    @wraps(native)
    def setup(patrol, *args, **kwargs):
        result = native(patrol, *args, **kwargs)
        patrol.__dict__.pop("_ww_border_hunt_execution", None)
        patrol.__dict__.pop("_ww_border_hunt_completed", None)
        return result

    cls.setup_patrol = setup
    cls._ww_border_hunt_setup = True
