from contextvars import ContextVar
from copy import copy, deepcopy
from functools import wraps

from . import ceremony_news, social_news as news
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank

KEY = "ww_relationship_celebrations"
EVENT = "like_inc_med2"
TEXT = "Both m_c and r_c enthusiastically congratulate another Clanmate on something."
_FRAME = ContextVar("ww_relationship_occasion", default=None)


PRIVATE_LINES = (
    "m_c had a dream about ", "m_c had a good dream about ",
    "m_c had a terrible dream about ", "m_c had a lovely dream about ",
    "m_c had a funny dream about ", "m_c has had a lot of good dreams about ",
    "m_c keeps having bad dreams about ", "m_c hopes ",
    "m_c wonders ", "m_c thinks ", "m_c realizes ", "m_c remembers ",
    "m_c imagines ", "m_c can't stop thinking about ", "m_c believes ",
    "m_c feels like ", "m_c is worried that ", "m_c is afraid that ",
    "m_c dreams about ", "m_c daydreams about ", "m_c wishes ",
    "m_c suspects ", "m_c is thinking about ", "m_c is admiring r_c from afar",
    "m_c stayed up all night thinking ", "m_c doesn't think ", "m_c worries ",
    "m_c can't imagine ", "m_c couldn't imagine ", "m_c is jealous ",
    "m_c is developing a crush ", "m_c is starting to have doubts ",
    "m_c is glad to have ", "m_c is disappointed in ", "m_c never realized ",
    "m_c has a sudden realization ", "m_c immediately thinks ",
    "m_c guiltily wonders ", "m_c guiltily imagines ", "m_c would give it all ",
    "m_c can think of ", "m_c considers ", "m_c likes to think ",
    "m_c wants ", "m_c is faced with a tough decision and wonders ",
    "m_c knows that r_c is hiding ", "m_c can't help but admire ",
    "m_c can't believe ", "m_c can't understand why ", "m_c feels ignored ",
    "The bad dreams that m_c has about ", "Even though r_c is a respectable Clanmate, m_c ",
    "When it comes down to it, m_c doesn't think ", "If it were a life-or-death situation, m_c thinks ",
    "r_c caught a giant piece of prey that m_c wishes ", "r_c gets all the praise that m_c wishes ",
    "r_c blurts out something. m_c wishes ", "m_c sees r_c stumble while hunting and thinks ",
)


def private_thinker(line):
    if line.startswith(("r_c thinks ", "m_c is the first cat that r_c thinks of ")):
        return "r_c"
    if line.startswith(PRIVATE_LINES):
        return "m_c"
    return None


def private_scene(game, relation, line):

    role = private_thinker(line)
    if role is None:
        return None
    from .relationship_options import have_met

    if not have_met(relation.cat_from, relation.cat_to):
        return False
    from scripts.event_class import Single_Event

    actors = {"m_c": relation.cat_from, "r_c": relation.cat_to}
    event = Single_Event(relation.adjust_interaction_string(line), ["relation", "interaction"], cat_dict=actors)
    event._ww_event_unknown_fields = {"ww_private_thought": str(actors[role].ID)}
    game.cur_events_list.append(event)
    return True


def valid(row):
    return (
        isinstance(row, dict)
        and set(row)
        == {
            "schema",
            "world",
            "tick",
            "group",
            "first",
            "second",
            "subject",
            "name",
            "ceremony",
            "id",
        }
        and type(row["schema"]) is int
        and row["schema"] == 1
        and type(row["tick"]) is int
        and row["tick"] >= 0
        and all(
            isinstance(row[key], str) and row[key]
            for key in ("world", "group", "first", "second", "subject", "name", "id")
        )
        and len({row["first"], row["second"], row["subject"]}) == 3
        and ceremony_news.valid(row["ceremony"])
        and row["ceremony"]["origin"]["subject"] == row["subject"]
        and row["ceremony"]["origin"]["world"] == row["world"]
        and row["ceremony"]["origin"]["group"] == row["group"]
        and 0 <= row["tick"] - row["ceremony"]["origin"]["tick"] <= 1
        and row["id"]
        == news.seal({key: value for key, value in row.items() if key != "id"})
    )


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
        or any(
            not valid(row)
            or cat.ID not in (row["first"], row["second"], row["subject"])
            for row in value["records"]
        )
    ):
        raise ValueError("The saved ceremony congratulations need review.")
    return value


def shared(row, owner, game):
    if (
        not valid(row)
        or row["world"] != str(game.clan.name)
        or not 0 <= news.tick(game) - row["tick"] <= news.MAX_NEWS_AGE
    ):
        return False
    for key in ("first", "second", "subject"):
        cat = owner.all_cats.get(row[key])
        if cat is None or getattr(cat, "faded", False):
            return False
        saved = (news.history(cat) or {}).get(KEY)
        if (
            not isinstance(saved, dict)
            or saved.get("schema") != 1
            or not isinstance(saved.get("records"), list)
            or row not in saved["records"]
        ):
            return False
    ceremonies = ceremony_news.read(owner.all_cats[row["subject"]])
    return ceremonies is not None and row["ceremony"] in ceremonies["records"]


def account(row):


    return dict(
        kind="congratulations", world=row["world"], tick=row["tick"],
        occasion=row["id"], role=row["ceremony"]["origin"]["role"],
        first=row["first"], second=row["second"], subject=row["subject"],
        name=row["name"],
    )


def verified(origin, owner, game):
    if not isinstance(origin.get("subject"), str):
        return False
    subject = owner.all_cats.get(origin["subject"])
    if subject is None:
        return False
    saved = (news.history(subject) or {}).get(KEY)
    if not isinstance(saved, dict) or not isinstance(saved.get("records"), list):
        return False
    return any(
        isinstance(row, dict) and row.get("id") == origin.get("occasion")
        and shared(row, owner, game) and account(row) == origin
        for row in saved["records"]
    )


def statement(origin, speaker, owner):
    first, second = origin["first"], origin["second"]
    role = origin["role"]
    occasion = (
        "retiring to the elders’ den" if role == "elder"
        else "becoming " + ("an " if role[0] in "aeiou" else "a ") + role
    )
    if speaker in (first, second):
        partner = second if speaker == first else first
        pair = f"{owner.all_cats[partner].name} and I"
    else:
        pair = f"{owner.all_cats[first].name} and {owner.all_cats[second].name}"
    who = "me" if speaker == origin["subject"] else origin["name"]
    return f"{pair} congratulated {who} on {occasion}."


def facts(speaker, owner, game):
    saved = (news.history(speaker) or {}).get(KEY)
    if not isinstance(saved, dict) or not isinstance(saved.get("records"), list):
        return []
    result = []
    for row in saved["records"]:
        if not shared(row, owner, game):
            continue
        actors = [row["first"], row["second"], row["subject"]]
        if speaker.ID not in actors:
            continue
        origin = account(row)
        source = (
            "They came over to congratulate me. I thanked them both."
            if speaker.ID == row["subject"]
            else f"I was there. {row['name']} thanked us both."
        )
        result.append(dict(
            schema=1, uid=news.seal(origin), origin=origin, world=row["world"],
            kind="announcement", private=False, tick=row["tick"], actors=actors,
            title="Congratulations for " + row["name"],
            statement=statement(origin, speaker.ID, owner), source_text=source,
            chain=[], firsthand=True, topic="congratulations", witnesses=actors.copy(),
        ))
    return result


def friendly(one, two):
    relation = one.relationships.get(two.ID)
    return relation is None or min(relation.like, relation.trust) >= 0


def candidates(relation, game):
    from .mediator_crush import present

    first, second = relation.cat_from, relation.cat_to
    owner = type(first)
    group = current_group(first, game.clan)
    if (
        group is None
        or current_group(second, game.clan) != group
        or min(first.moons, second.moons) < 3
        or not all(present(cat, owner, game) for cat in (first, second))
    ):
        return []
    pair = {first.ID, second.ID}
    previous = [*book(first)["records"], *book(second)["records"]]
    pool = []
    for subject in owner.all_cats.values():
        if (
            subject in (first, second)
            or current_group(subject, game.clan) != group
            or not present(subject, owner, game)
            or not all(
                friendly(one, two)
                for other in (first, second)
                for one, two in ((subject, other), (other, subject))
            )
        ):
            continue
        ceremonies = ceremony_news.read(subject)
        if ceremonies is None:
            continue
        for row in ceremonies["records"]:
            if not ceremony_news.valid(row):
                continue
            origin = row["origin"]
            if (
                origin["world"] != str(game.clan.name)
                or origin["group"] != group
                or origin["subject"] != subject.ID
                or origin["role"] != rank(subject)
                or not 0 <= news.tick(game) - origin["tick"] <= 1
                or any(
                    old["ceremony"]["id"] == row["id"]
                    and {old["first"], old["second"]} == pair
                    for old in previous
                )
            ):
                continue

            book(subject)
            pool.append((subject, deepcopy(row)))
    return pool


def install(cls, game, rng):
    if getattr(cls, "_ww_ceremony_occasions", False):
        raise ValueError("Ceremony congratulations are already installed")
    native_filter = cls.get_relevant_interactions
    native_adjust = cls.adjust_interaction_string
    native_start = cls.start_interaction

    @wraps(native_filter)
    def choose(relation, possible_interactions, intensity=None):
        result = []
        for row in native_filter(relation, possible_interactions, intensity):
            if row.id != EVENT or TEXT not in row.interactions:
                result.append(row)
                continue
            pool = candidates(relation, game)
            detached = copy(row)
            detached.interactions = list(row.interactions)
            if pool:
                detached._ww_ceremony_context = pool
            else:
                detached.interactions.remove(TEXT)
            if detached.interactions:
                result.append(detached)
        return result

    @wraps(native_adjust)
    def render(relation, string):
        from . import camp_news

        frame = _FRAME.get()
        if frame is not None and frame["relation"] is relation and isinstance(string, str):
            frame["private"] = private_thinker(string)
        if (
            frame is not None and frame["relation"] is relation
            and camp_news.CHATS.get(getattr(relation.chosen_interaction, "id", None)) == string
        ):
            pair = camp_news.exchange(
                relation.cat_from, relation.cat_to, type(relation.cat_from), game
            )
            if pair:
                frame["exchange"] = pair
                frame["chat"] = native_adjust(relation, "m_c and r_c stop to chat.")
                return frame["chat"]
            return native_adjust(relation, "m_c and r_c spend a little time chatting.")
        pool = getattr(relation.chosen_interaction, "_ww_ceremony_context", None)
        if (
            string != TEXT
            or not pool
            or frame is None
            or frame["relation"] is not relation
        ):
            return native_adjust(relation, string)
        subject, ceremony = rng.choice(pool)
        role = ceremony["origin"]["role"]
        occasion = (
            "retiring to the elders’ den"
            if role == "elder"
            else "becoming " + ("an " if role[0] in "aeiou" else "a ") + role
        )
        frame["source"] = dict(
            schema=1,
            world=str(game.clan.name),
            tick=news.tick(game),
            group=current_group(subject, game.clan),
            first=relation.cat_from.ID,
            second=relation.cat_to.ID,
            subject=subject.ID,
            name=str(subject.name),
            ceremony=ceremony,
        )
        frame["source"]["id"] = news.seal(frame["source"])
        return native_adjust(
            relation,
            "m_c and r_c congratulate "
            + str(subject.name)
            + " on "
            + occasion
            + ". "
            + str(subject.name)
            + " thanks them for their kind words.",
        )

    @wraps(native_start)
    def execute(relation):
        frame = dict(relation=relation, source=None)
        token = _FRAME.set(frame)
        before, log_before = len(game.cur_events_list), len(relation.log)
        try:
            result = native_start(relation)
            if frame.get("private"):
                for event in game.cur_events_list[before:]:
                    roles = getattr(event, "cat_dict", None) or {}
                    if ("interaction" in event.types and roles.get("m_c") is relation.cat_from
                            and roles.get("r_c") is relation.cat_to):
                        fields = dict(getattr(event, "_ww_event_unknown_fields", None) or {})
                        fields["ww_private_thought"] = str(roles[frame["private"]].ID)
                        event._ww_event_unknown_fields = fields
            if "exchange" in frame:
                from . import camp_news

                pair = frame["exchange"]
                events = [
                    event for event in game.cur_events_list[before:]
                    if {pair[0].ID, pair[1].ID} <= set(event.cats_involved)
                    and "interaction" in event.types
                ]
                if len(events) == 1:
                    camp_news.finish(pair, events[0], relation, log_before, game, frame["chat"])
                return result
            row = frame["source"]
            if row is None:
                return result
            if not valid(row):
                raise ValueError("The congratulations lost their completed ceremony.")
            events = [
                event
                for event in game.cur_events_list[before:]
                if {row["first"], row["second"]} <= set(event.cats_involved)
            ]
            if len(events) != 1:
                raise ValueError("The congratulations have no exact published event.")
            subject = type(relation.cat_from).all_cats[row["subject"]]
            people = (relation.cat_from, relation.cat_to, subject)
            event = events[0]
            event.cats_involved = list(
                dict.fromkeys([*event.cats_involved, subject.ID])
            )
            fields = deepcopy(getattr(event, "_ww_event_unknown_fields", {}))
            fields[KEY] = deepcopy(row)
            event._ww_event_unknown_fields = fields
            for cat in people:
                value = deepcopy(book(cat))
                value["records"].append(deepcopy(row))
                history_beginning(cat)[KEY] = value
            for other in people[:2]:
                for one, two in ((subject, other), (other, subject)):
                    edge = one.relationships.get(two.ID) or one.create_one_relationship(
                        two
                    )

                    edge.like += 1
            from .camp_news import share_catch

            share_catch(subject, people[:2], row, event, game)
            if game.clan.your_cat not in people:
                game.cur_events_list.remove(event)
                relation.log[log_before:] = [
                    "A conversation affected this relationship."
                    for _ in relation.log[log_before:]
                ]
            else:
                from .relationship_memories import moment

                moment(game, people, event, "ceremony_congratulations", row["id"], rng)
                player = game.clan.your_cat
                if player is not subject:
                    fact = next(
                        (
                            fact
                            for fact in ceremony_news.facts(
                                subject, type(subject), game
                            )
                            if fact["origin"]["ceremony"]
                            == row["ceremony"]["origin"]["ceremony"]
                            and fact["tick"] == row["ceremony"]["origin"]["tick"]
                        ),
                        None,
                    )


                    if (
                        fact is not None
                        and "absence_contract" not in fact["origin"]
                        and not news.knows(player, fact["uid"])
                    ):
                        if not news.heard(subject, player, type(subject), game, fact):
                            raise ValueError(
                                "The personally heard ceremony news could not be saved."
                            )
            return result
        finally:
            _FRAME.reset(token)

    cls.get_relevant_interactions = choose
    cls.adjust_interaction_string = render
    cls.start_interaction = execute
    cls._ww_ceremony_occasions = True
