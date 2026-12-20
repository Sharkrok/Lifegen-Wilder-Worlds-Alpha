from dialogue.voices import temperament, upbringing
from . import social_news
from .talk_facts import beginning


def after_a_dream(cat, stance, quiet, practiced):
    if stance == "hostile":
        return "I haven’t told anyone. Now leave me be."
    if stance == "guarded":
        return "Nobody else has heard a word from me. I’d rather leave it there."
    if practiced:
        return "Tuck that shoulder in. There, just like we practiced. Does it help when you’re asleep, too?"
    if quiet:
        if stance == "devoted":
            return "See that spot beside me? I’ve been keeping it warm for you. We can be quiet again."
        if temperament(cat) == "blunt":
            return "Move over. I liked sitting with you. Who says we have to talk?"
        return "I liked it when we sat together. Want to do that again?"
    if upbringing(cat) == "kittypet":
        return "My housefolk used to put a ticking thing by my bed. Sounded like a heartbeat. Would it help to sleep near someone?"
    if stance == "devoted":
        return "How’ve you been sleeping? My ears prick up every time I hear you stir."
    if temperament(cat) == "wry":
        return "Any better dreams? I had one about a vole the size of a badger. Woke up hungry."
    return "Did it come back? That dream you told me about."


def after_a_confidence(cat, row, stance):
    if stance == "hostile":
        return "Don’t. I wish I’d kept my mouth shut that day."
    if stance == "guarded":
        return "That thing I told you… it’s still between us, right?"
    if row["reply"] == "space":
        if stance in ("close", "devoted"):
            return "I wanted to be alone then. I don’t now. Will you stay a bit?"
        return "Thanks for letting me be. I needed a little time."
    if row.get("pledged") and stance in ("close", "devoted"):
        return "When you said you wouldn’t tell, I could finally get the words out. I don’t think I thanked you for that."
    if row["fact"]["sentiment"] == "uneasy":
        if temperament(cat) == "blunt":
            return "I hate admitting when I’m scared. You made it easier."
        if stance == "devoted":
            return "I nearly lost my nerve. Then you offered to sit with me, and I could breathe again."
        return "I’m glad you stayed. I didn’t want to be on my own just then."
    if stance == "devoted":
        return "You know who else I can count on? You. In case I’ve never said it."
    return "I’ve been thinking. It’s odd how much easier it is to tell you I’m fond of someone than to tell them."


def follow_up(cat, player, game, stance, recent, *, include_vigil=False):

    now = social_news.tick(game)
    world = str(game.clan.name)
    mine, theirs = beginning(player), beginning(cat)
    candidates = []

    def add(kind, when, line):
        if type(when) is int and 1 <= now - when <= 4:
            key = f"remember.{kind}.{when}"
            if key not in recent:
                candidates.append((when, key, line))

    enabled = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    if "echoes-and-embers" in enabled:
        dream, response = mine.get("ww_waking"), theirs.get("ww_private_practice")
        if (isinstance(dream, dict) and isinstance(response, dict)
                and dream.get("world") == world and dream.get("cat") == player.ID
                and dream.get("listener") == cat.ID and response.get("cat") == player.ID
                and response.get("topic") == "bad dream"
                and dream.get("answer") in ("listen", "practice")
                and type(dream.get("week")) is int and type(response.get("week")) is int
                and dream["week"] <= response["week"] <= dream["week"] + 4
                and response.get("practiced") is (dream["answer"] == "practice")):
            add("dream", response["week"], after_a_dream(
                cat, stance, dream.get("sat_quietly"), response["practiced"]))

    for row in reversed((social_news.ledger(cat) or {}).get("talks", [])):
        fact = row.get("fact")
        if (row.get("speaker") == cat.ID and row.get("listener") == player.ID
                and row.get("reply") in ("support", "space") and row.get("id")
                and isinstance(fact, dict) and fact.get("world") == world
                and fact.get("private") is True and fact.get("kind") == "confidence"
                and fact.get("sentiment") in ("uneasy", "rely")
                and type(row.get("tick")) is int and 1 <= now - row["tick"] <= 4
                and social_news.memory(player, row["id"]) == row):
            add("confidence", row["tick"], after_a_confidence(cat, row, stance))
            break

    if include_vigil and not candidates and stance in ("close", "devoted") and "ww_warrior_vigil" in mine:
        from .warrior_vigils import read
        from .hearing_jurisdiction import current_group
        from dialogue.voices import confiding

        try:
            vigil = read(player, game)
        except ValueError:
            return None
        if (vigil and not vigil.get("discussed_with") and vigil["state"] == "completed" and vigil.get("ceremony_tick") is not None
                and vigil["ceremony_tick"] <= vigil["completed_tick"]
                and vigil["group"] == current_group(player, game.clan) == current_group(cat, game.clan)
                and str(player.status.rank) == "warrior" and cat.moons >= 12
                and confiding(player, cat)):
            if upbringing(cat) == "kittypet":
                line = "My housefolk tried three names on me before one stuck. Did yours feel like it fit by the end of your vigil?"
            elif temperament(cat) == "wry":
                line = "How long was it before you tried out your new name? Tell me you at least waited till your vigil was over."
            elif temperament(cat) == "blunt":
                line = "Be honest. Did you spend half your vigil saying your new name in your head?"
            elif stance == "devoted":
                line = "y_c. I like saying it. What was it like, sitting out there all night with a brand-new name?"
            else:
                line = "Once the Clan went quiet and you were out there on watch… did you feel like a warrior?"
            add("vigil", vigil["completed_tick"], line)

    if candidates:
        _, key, text = max(candidates)
        return key, text
