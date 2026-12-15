from .death_record_review import token_subject


def subject(fact):
    if (
        not isinstance(fact, dict)
        or fact.get("schema") != 1
        or fact.get("private") is not False
        or fact.get("kind") != "announcement"
        or fact.get("topic") != "death"
    ):
        return None
    value = fact.get("death")
    origin = fact.get("origin")
    if (
        not isinstance(value, dict)
        or set(value) != {"subject", "episode"}
        or not isinstance(origin, dict)
        or origin.get("death") != value
        or origin.get("kind") != "announcement"
        or value.get("subject") not in fact.get("actors", ())
    ):
        return None
    try:
        if token_subject(value["episode"]) != value["subject"]:
            return None
    except (ValueError, KeyError, TypeError):
        return None
    key = origin.get("fact", "")
    if (
        not isinstance(key, str)
        or key != "death|" + value["subject"]
        and not key.startswith("death|" + value["subject"] + "|")
    ):
        return None
    return value


def valid_receipt(beginning, recipient, episode, *, current_tick=None):
    if not isinstance(beginning, dict):
        return False
    known = beginning.get("ww_known_deaths", {})
    row = known.get(episode) if isinstance(known, dict) else None
    if (
        not isinstance(row, dict)
        or row.get("source") != "conversation"
        or row.get("recipient") != recipient
        or type(row.get("tick")) is not int
        or row["tick"] < 0
        or current_tick is not None
        and row["tick"] > current_tick
        or not isinstance(row.get("messenger"), str)
        or row["messenger"] in ("", recipient)
        or not isinstance(row.get("conversation"), str)
    ):
        return False
    from . import social_news as news

    ledger = beginning.get(news.KEY, {})
    if (
        not isinstance(ledger, dict)
        or ledger.get("schema") != 1
        or not isinstance(ledger.get("talks"), list)
    ):
        return False
    matches = [
        talk
        for talk in ledger["talks"]
        if isinstance(talk, dict) and talk.get("id") == row["conversation"]
    ]
    if len(matches) != 1:
        return False
    talk = matches[0]
    fact = talk.get("fact")
    value = subject(fact)
    if (
        value is None
        or value["episode"] != episode
        or fact.get("uid") != row.get("news_uid")
        or talk.get("speaker") != row["messenger"]
        or talk.get("listener") != recipient
        or talk.get("tick") != row["tick"]
        or type(fact.get("tick")) is not int
        or not 0 <= fact["tick"] <= row["tick"]
        or row["conversation"]
        != str(row["tick"])
        + "|"
        + row["messenger"]
        + "|"
        + recipient
        + "|"
        + fact["uid"]
    ):
        return False
    try:
        return fact["uid"] == news.seal(fact["origin"])
    except (ValueError, TypeError, KeyError):
        return False


def record(speaker, listener, owner, game, fact):
    from . import social_news as news
    from .services import history_beginning

    value = subject(fact)
    if value is None:
        return False
    beginning = history_beginning(listener)
    known = beginning.setdefault("ww_known_deaths", {})
    if not isinstance(known, dict):
        raise ValueError("The saved death knowledge needs review.")
    episode = value["episode"]
    if episode in known:
        return False
    known[episode] = dict(
        source="conversation",
        messenger=speaker.ID,
        recipient=listener.ID,
        tick=news.tick(game),
        conversation=news.conversation_id(speaker, listener, game, fact),
        news_uid=fact["uid"],
    )
    if not valid_receipt(beginning, listener.ID, episode, current_tick=news.tick(game)):
        del known[episode]
        raise ValueError(
            "The heard death announcement could not be linked to its conversation."
        )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "echoes-of-the-clans.heard-death"
    if key in getattr(runtime, "capabilities", ()):
        runtime.get(key)(listener, value["subject"], episode)
    return True
