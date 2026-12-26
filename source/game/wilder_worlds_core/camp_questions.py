"""Questions that depend on who is present and what still needs doing."""
from dialogue.voices import temperament, disposition
from .camp_life import available
from .services import history_beginning, rank

KEY = "ww_camp_answers"
LABELS = {"absence": "Ask where they went.", "moss": "Offer to help with bedding.", "portion": "Ask about the prey.",
          "roster": "Ask about the patrol.", "fragment": "What did you hear?"}


def absence(speaker, player, group, now):
    seen = (player.history.beginning or {}).get("ww_noticed_absences", [])
    if isinstance(seen, list):
        for row in seen:
            if (isinstance(row, dict) and row.get("cat") == speaker.ID and row.get("group") == group
                    and row.get("tick") == now - 1 and row.get("period") in ("dusk", "night")
                    and not row.get("answered")):
                return dict(kind="absence", tick=now, speaker=speaker.ID, player=player.ID,
                            group=group, period=row["period"])


def offer(speaker, player, owner, game, group, now):
    if not group or min(player.moons, speaker.moons) < 6:
        return None
    memory = (player.history.beginning or {}).get(KEY, {})
    if not isinstance(memory, dict):
        return None
    ticket = dict(tick=now, speaker=speaker.ID, player=player.ID, group=group)
    fragment = (speaker.history.beginning or {}).get("ww_half_heard")
    if (isinstance(fragment, dict) and fragment.get("player") == player.ID
            and type(fragment.get("tick")) is int and 0 < now - fragment["tick"] <= 3
            and isinstance(fragment.get("words"), str) and not fragment.get("answered") and fragment.get("group") == group):
        return dict(ticket, kind="fragment", heard=fragment["words"])
    if (hasattr(getattr(game.clan, "_ww_journal", None), "extra")
            and "the-warriors-path" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())):
        from expansions.the_warriors_path import activities, time_slots

        plans = (activities.current(game) or {}).get("plans", ())
        for row in plans:
            if row["group"] != group or row["status"] != "planned" or row.get("optional"):
                continue
            if (row["kind"] == "camp" and row["focus"] == "camp duties" and not row.get("camp_watch")
                    and not row.get("mentor_cover") and row["participants"] == [speaker.ID]
                    and memory.get("moss") != row["id"] and activities.fit(player, group, game)
                    and not time_slots.error(player, row["period"], game)
                    and activities.live(row, owner, game)):
                return dict(ticket, kind="moss", plan=row["id"], revision=row["revision"])
            if (row.get("automatic_crew") and row["decided_by"] == speaker.ID
                    and rank(speaker) == "deputy" and memory.get("roster") != now):
                for ident, bond in player.relationships.items():
                    if ident in row["participants"] or ident in (speaker.ID, player.ID) or bond.like < 35:
                        continue
                    friend = owner.all_cats.get(ident)
                    if (friend and rank(friend) == "warrior" and available(friend, owner, game, group)
                            and (friend.illnesses or friend.not_working())):
                        return dict(ticket, kind="roster", subject=ident, plan=row["id"])
    if (rank(speaker) not in ("elder", "queen", "medicine cat") or memory.get("portion") == now
            or not getattr(game.clan, "freshkill_pile", None) or group != "1"):
        return None
    pile = game.clan.freshkill_pile
    if not hasattr(pile, "active_pile") or sum(pile.active_pile.values()) < 1:
        return None
    hungry = []
    for ident, nutrition in pile.nutrition_info.items():
        cat = owner.all_cats.get(ident)
        if (cat and cat is not speaker and cat is not player and nutrition.max_score - nutrition.current_score >= 1
                and cat.moons >= 6 and available(cat, owner, game, group)):
            hungry.append((nutrition.percentage, ident))
    if hungry:
        from .leader_counsel_facts import food

        supply = food(owner, game)
        if supply and supply["stock"] >= 1:
            return dict(ticket, kind="portion", subject=min(hungry)[1], short=supply["short"])
    return None


def lines(row):
    if row["kind"] == "absence":
        when = "at dusk" if row["period"] == "dusk" else "after dark"
        return (f"[You remember looking for t_c {when} last week. You couldn’t find them anywhere.]",
                "I missed you the other day. Was everything all right?",
                "Where did you slip off to? What are you hiding?")
    if row["kind"] == "fragment":
        return ("[t_c keeps glancing your way.]", "Did you hear us talking?", "Were you listening in?")
    if row["kind"] == "moss":
        return ("[t_c pauses over a heap of bedding and stretches out a stiff foreleg.]",
                "I can finish that for you.", "Shall we do it together?")
    if row["kind"] == "roster":
        return ("[You listen to t_c call out the patrol. You don’t hear the name you expected.]",
                "Can I ask you in private why you left r_c:0 behind?",
                "Wait! Why isn’t r_c:0 going with them?")
    opening = "[There’s little to spare. " if row["short"] else "[Beside the fresh-kill pile, "
    return (opening + "t_c nudges a piece of prey to one side.]",
            "Who’s that for? I can take it over.", "Put that back. Everyone needs to eat.")


def answer(ticket, speaker, player, owner, game, reply):
    kind = ticket["kind"]
    if kind == "absence":
        seen = history_beginning(player)["ww_noticed_absences"]
        record = next(r for r in seen if isinstance(r, dict) and r.get("cat") == speaker.ID
                      and r.get("tick") == ticket["tick"] - 1 and r.get("group") == ticket["group"])
        record["answered"] = reply
        if reply == "leave":
            return "[Perhaps you’ll let t_c bring it up first.]"
        voice = temperament(speaker)
        bond = disposition(speaker, player)
        if reply == "challenge":
            return {
                "quiet": "[t_c draws back.] Is that what you think of me?",
                "blunt": "If you’ve got something to accuse me of, say it.",
                "wry": "What else did you count while I was gone? The fleas in my nest?",
                "plain": "I was out of camp. Since when does that mean I’ve done something wrong?",
            }[voice]
        if bond in ("guarded", "hostile"):
            return ("[t_c glances past you.] I’m back now. That’s all you need to know."
                    if voice == "quiet" else "Why the sudden interest in where I go?")
        if record.get("alone"):
            return {
                "quiet": "I needed a walk on my own. It was good to hear my paws on the ground and nothing else.",
                "blunt": "I was in a foul mood. A walk seemed better than picking a fight.",
                "wry": "I couldn’t settle. I went out on my own and chased leaves like a kit. Don’t laugh!",
                "plain": "I went for a walk. By the time I turned back, I could barely smell my own trail.",
            }[voice]
        if bond in ("close", "devoted"):
            return ("[t_c rests their chin on your shoulder.] I wish I could tell you. Can you give me a little time?"
                    if voice == "quiet" else "You were looking for me that late? I’m sorry. I didn’t mean to worry you."
                    if ticket["period"] == "night" else "I’m all right. [t_c brushes your cheek.] I should’ve known you’d worry.")
        return {
            "quiet": "[For a moment t_c seems about to answer.] I’m all right. I’d rather leave it there.",
            "blunt": "I had something to see to. Did you need me for anything?",
            "wry": "Why, did I miss something good? [You wait, but t_c says nothing more.]",
            "plain": "Everything’s fine. How long were you looking for me?",
        }[voice]
    if kind == "fragment":
        if reply == "leave":
            return "[You let the question go.]"
        history_beginning(speaker)["ww_half_heard"]["answered"] = True
        heard = ticket["heard"]
        if reply == "challenge":
            return f"I was walking past! All I heard was “{heard}.”"
        return f"Just a few words. “{heard},” I think. Why?"
    book = history_beginning(player).setdefault(KEY, {})
    if kind == "moss":
        if reply == "leave" or disposition(speaker, player) in ("guarded", "hostile"):
            book[kind] = ticket["plan"]
            return "[You leave the moss alone.]" if reply == "leave" else "I can manage my own duties."
        from expansions.the_warriors_path import activity_native
        activity_native.camp_work(game, owner, ticket["plan"], ticket["revision"])
        book[kind] = ticket["plan"]
        if reply == "ask":
            if temperament(speaker) == "quiet":
                return "[t_c lets out a long breath.] Thank you. [You line the last nest while t_c rests.]"
            if temperament(speaker) == "wry":
                return "You’re a better friend to my paws than I am. [You finish the last nest for t_c.]"
            return "Take the last bundle, would you? [You finish spreading the moss while t_c rests.]"
        if temperament(speaker) == "wry":
            return "First one to find a thorn wins. [You tease the moss apart together until it’s soft underpaw.]"
        return "You take that end. [You work side by side until the last nest is lined.]"
    book[kind] = ticket["tick"]
    if reply == "leave":
        return "[You decide to leave it there.]"
    if kind == "roster":
        if reply == "challenge":
            return "[Several heads turn.] If r_c:0 wants to tell you, ask them. I won’t discuss it in front of the whole Clan."
        if temperament(speaker) == "blunt":
            return "[t_c draws you aside.] Have you seen how tired r_c:0 looks? I can spare one warrior today."
        return "[t_c lowers their voice.] I’d sooner have r_c:0 back on the next patrol than see them struggle to finish this one."
    if reply == "challenge":
        return "I’d noticed. [t_c slides the piece back onto the pile.] I was saving that for r_c:0."
    pile = game.clan.freshkill_pile
    nutrition = pile.nutrition_info[ticket["subject"]]
    before = sum(pile.active_pile.values())
    pile.remove_freshkill(1)
    taken = before - sum(pile.active_pile.values())
    if taken <= 0:
        return "[The piece is gone by the time you turn around.]"
    nutrition.current_score += taken
    return "It’s for r_c:0. [You carry the piece over and settle beside r_c:0 while they eat.]"


def interruption(speaker, player, owner, game):
    """Only the cover story is audible. Never put the confidence in a witness record."""
    from .hearing_jurisdiction import current_group
    from .social_news import tick

    now = tick(game)
    group = current_group(player, game.clan)
    if not group or (now + sum(map(ord, speaker.ID))) % 5:
        return None
    if not all(available(cat, owner, game, group) for cat in (speaker, player)):
        return None
    for other in owner.all_cats.values():
        if (other is speaker or other is player or other.moons < 6
                or not available(other, owner, game, group)):
            continue
        last = (other.history.beginning or {}).get("ww_half_heard")
        if last and (not isinstance(last, dict) or type(last.get("tick")) is not int or now - last["tick"] <= 3):
            continue
        voice = temperament(speaker)
        if voice == "blunt":
            words = "find somewhere else"
            intro = "[Pawsteps stop behind you.] If you want to sit down, find somewhere else."
        elif voice == "wry":
            words = "fleas in my nest"
            intro = "[You catch a familiar scent behind you. Suddenly t_c speaks up.] I swear there are fleas in my nest."
        elif voice == "quiet":
            words = "the moss needs changing"
            intro = "[Paws scuff the ground behind you.] I was just saying the moss needs changing."
        else:
            words = "a moment alone"
            intro = "[Someone brushes past.] Can we have a moment alone, please?"
        history_beginning(other)["ww_half_heard"] = dict(player=player.ID, tick=now, group=group, words=words)
        return intro + " [You wait until the pawsteps fade. Then t_c leans closer.] "
