"""Follow up on something the player noticed without telling anyone else."""
from dialogue.voices import temperament
from . import camp_questions, family_time, social_news as news
from .camp_life import available
from .hearing_jurisdiction import current_group
from .services import history_beginning

KEY = "ww_private_questions"
LABELS = {**camp_questions.LABELS, "seat": "About the Gathering…", "reading": "Bring up the butterfly.", "patient": "Visit after your rounds.", "night": "Ask why they were up so late.", "risk": "Talk about your doubts.",
          "family_time": "Talk about the new apprentice."}


def records(player):
    rows = (news.history(player) or {}).get(KEY, [])
    return rows if isinstance(rows, list) and all(isinstance(row, dict) for row in rows) else None


def recent(player, speaker, game):
    if not (news.history(player) or {}).get(KEY):
        return
    now = news.tick(game)
    for row in reversed(records(player) or []):
        if (row.get("player") == player.ID and row.get("speaker") == speaker.ID
                and row.get("world") == str(game.clan.name)
                and type(row.get("tick")) is int and 0 <= now - row["tick"] <= 6
                and row.get("kind") in ("night", "risk")):
            yield row


def observe(game, player, speaker, line):
    if player is not getattr(game.clan, "your_cat", None):
        return
    if line.startswith("m_c wonders why they always see r_c out "):
        kind = "night"
    elif line.startswith("m_c is worried that r_c might be sending the Clan "):
        kind = "risk"
    else:
        return
    group = current_group(player, game.clan)
    if group is None or current_group(speaker, game.clan) != group or min(player.moons, speaker.moons) < 6:
        return
    rows = records(player)
    if rows is None or news.history(player) is None:
        return
    now = news.tick(game)
    if any(row["kind"] == kind and now - row["tick"] <= 2 for row in recent(player, speaker, game)):
        return
    duty = False
    if kind == "night" and "the-warriors-path" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
        from expansions.the_warriors_path.activities import assigned

        job = assigned(speaker, game, "night")
        duty = bool(job and job["status"] in ("active", "completed"))
    row = dict(kind=kind, tick=now, speaker=speaker.ID, player=player.ID,
               world=str(game.clan.name), group=group, duty=duty)
    history_beginning(player)[KEY] = (rows + [row])[-12:]


VISIT = "ww_after_rounds"


def after_rounds(patient, player, game):
    from .medicine_rounds import KEY as rounds_key

    book = (news.history(player) or {}).get(rounds_key)
    if not isinstance(book, dict) or book.get("schema") != 1:
        return None
    rows = book.get("rounds")
    if not isinstance(rows, list) or not rows or not isinstance(rows[-1], dict):
        return None
    last = rows[-1]
    now = news.tick(game)
    if (last.get("tick") != now or last.get("group") != current_group(player, game.clan)
            or not isinstance(last.get("crew"), list) or player.ID not in last["crew"]
            or last.get("choice") not in ("review", "practise") or not isinstance(last.get("patients"), list)
            or not any(isinstance(row, dict) and row.get("cat") == patient.ID for row in last["patients"])
            or not (patient.illnesses or patient.injuries) or news.history(patient) is None):
        return None
    saved = (news.history(patient) or {}).get(VISIT, {})
    if not isinstance(saved, dict):
        return None
    prior = None
    if (saved.get("visitor") == player.ID and saved.get("world") == str(game.clan.name)
            and type(saved.get("tick")) is int):
        if saved["tick"] == now:
            return None
        if 0 < now - saved["tick"] <= 4:
            prior = saved.get("choice")
    return dict(kind="patient", speaker=patient.ID, player=player.ID, world=str(game.clan.name),
                tick=now, prior=prior, quiet=temperament(patient) == "quiet" or guarded(player, patient, game))


def visit_words(ticket):
    if ticket["prior"] == "ask":
        return ("Could you fix the moss the way you did last time? I slept better afterwards."
                if ticket["quiet"] else "Whatever you did to my nest last time, could you do it again?")
    if ticket["prior"] == "challenge":
        return "[As soon as you duck inside, t_c makes room beside the nest for you again.]"
    if ticket["prior"] == "leave":
        return ("[You start to turn away, but t_c pats the moss beside the nest.] You can stay a little."
                if ticket["quiet"] else "I slept through half the day after you left. Have you got time to sit with me now?")
    if ticket["quiet"]:
        return "You’ve already asked me how I am. Could we just sit for a bit?"
    return "If you ask me how I slept again, I’ll make you try this lumpy nest yourself."


def offer(speaker, player, owner, game):
    group = current_group(player, game.clan)
    ticket = None
    if group and (news.history(player) or {}).get("ww_noticed_absences"):
        ticket = camp_questions.absence(speaker, player, group, news.tick(game))
    if not ticket:
        ticket = family_time.offer(speaker, player, owner, game) or after_rounds(speaker, player, game)
    if not ticket and (news.history(player) or {}).get("ww_gathering_seats"):
        from expansions.echoes_of_the_clans.clearing import question

        ticket = question(player, speaker, owner, game, news.tick(game))
    if not ticket and (news.history(player) or {}).get(KEY):
        now = news.tick(game)
        ticket = next((dict(row) for row in recent(player, speaker, game)
                       if "answer" not in row and now - row["tick"] <= 2 and group == row.get("group")), None)
    if not ticket:
        from .faith_reflections import reading

        ticket = reading(speaker, player, owner, game)
    if not ticket and group and news.can_meet(speaker, player, owner, game):
        ticket = camp_questions.offer(speaker, player, owner, game, group, news.tick(game))
    if (ticket and group is not None and news.can_meet(speaker, player, owner, game)
            and all(available(cat, owner, game, group) for cat in (speaker, player))):
        return ticket
    return None


def conversation(ticket):
    from .social_news_ui import META, choice

    if ticket["kind"] in camp_questions.LABELS:
        intro, gentle, sharp = camp_questions.lines(ticket)
    elif ticket["kind"] == "seat":
        from expansions.echoes_of_the_clans.clearing import ask

        intro, gentle, sharp = ask(ticket)
    elif ticket["kind"] == "reading":
        intro = "[You remember the torn blue butterfly in the clearing.]"
        gentle = ("I’d like another opinion. What do you make of the torn blue butterfly I saw in camp?" if ticket["second"]
                  else "I saw a torn butterfly in camp. Do you think it meant something?")
        sharp = "I saw a torn blue butterfly in the clearing. That’s all I know."
    elif ticket["kind"] == "patient":
        intro = visit_words(ticket)
        gentle = "Let me smooth out that moss for you."
        sharp = "I’ll stay. We don’t have to talk."
    elif ticket["kind"] == "family_time":
        intro, gentle, sharp = family_time.lines(ticket)
    elif ticket["kind"] == "night":
        intro = "[You remember watching t_c slip out of the den in the dark.]"
        gentle = "I saw you up late. Is something keeping you awake?"
        sharp = "I saw you slip out in the dark. What were you hiding?"
    else:
        intro = "[You wait until you and t_c are out of earshot.]"
        gentle = "I keep thinking about what could go wrong. Have you thought about it too?"
        sharp = "Would you still think it was worth it if someone got hurt?"
    return {META: {"concern": ticket}, "intro": [intro],
            "intro_choices": {"ask": choice(gentle, "ask"), "challenge": choice(sharp, "challenge"),
                              "leave": choice("Wait for now." if ticket["kind"] == "reading" else "Let it go.", "leave")},
            "ask": ["Give me a moment."], "challenge": ["What?"],
            "leave": ["[You let the moment pass.]"]}


def guarded(player, speaker, game):
    now = news.tick(game)
    return any(row.get("answer") == "challenge" and type(row.get("answered")) is int
               and row["tick"] <= row["answered"] <= now < row["answered"] + 2
               for row in recent(player, speaker, game))


def answer(speaker, player, owner, game, ticket, reply):
    if (reply not in ("ask", "challenge", "leave") or not ticket or getattr(game, "_ww_weekly_turn_processing", False)
            or ticket != offer(speaker, player, owner, game)):
        return "[The moment has passed.]"
    if ticket["kind"] in camp_questions.LABELS:
        return camp_questions.answer(ticket, speaker, player, owner, game, reply)
    if ticket["kind"] == "seat":
        from expansions.echoes_of_the_clans.clearing import answer as respond

        return respond(ticket, player, speaker, reply)
    if ticket["kind"] == "reading":
        from .faith_reflections import read_sign

        return read_sign(speaker, player, ticket, reply)
    if ticket["kind"] == "patient":
        history_beginning(speaker)[VISIT] = dict(visitor=player.ID, world=ticket["world"], tick=ticket["tick"], choice=reply)
        if reply == "leave":
            return "[You give t_c a little room to rest.]"
        if reply == "ask":
            if ticket["prior"] == "ask":
                return (
                    "[You loosen the moss where it’s packed flat. Before you can ask if that’s better, you hear a soft snore.]",
                    "[You tuck a roll of moss under the edge of the nest.] There. That’s just how I like it.",
                    "[You work the lumps out of the bedding. A purr starts up beneath your paws.]",
                )[ticket["tick"] % 3]
            return "[You tease a twig out of the moss. A long sigh escapes t_c as the nest settles.]"
        if ticket["prior"] == "challenge":
            return ("[You settle into the familiar hollow. After a while, t_c’s tail comes to rest against yours.]"
                    if ticket["quiet"] else "I was hoping you’d stay again. [You sit together and watch the shadows cross the den.]")
        return ("[You sit with t_c until the tight curl of their tail comes loose.]" if ticket["quiet"] else
                "[For a while you listen to the camp together.] I like having you here when you’re off duty.")
    if ticket["kind"] == "family_time":
        return family_time.respond(player, speaker, ticket, reply)
    now = news.tick(game)
    wary = guarded(player, speaker, game)
    row = next(item for item in recent(player, speaker, game) if item == ticket)
    row.update(answer=reply, answered=now)
    if reply == "leave":
        return "[You decide to leave it there.]"
    style = temperament(speaker)
    quiet = style == "quiet"
    close = (not wary and news.confides(speaker, player)
             and news.confidence_tone(news.last_confidence(speaker, player, game), speaker, now) not in ("wait", "cautious"))
    if row["kind"] == "risk":
        if reply == "challenge":
            return ("[t_c looks down.] I’ve been asking myself that all day." if quiet else
                    "Of course I’ve thought about it. Who do you think would have to tell their kin?")
        if close:
            return ("I keep counting how many cats would have to carry one of us home. I haven’t said that to anyone." if quiet else
                    "Stay a little. Tell me where you think it could go wrong. I’d sooner hear it from you now.")
        return "If you’ve spotted a danger, tell me. We can start there."
    if row.get("duty") is True:
        if reply == "challenge":
            if style == "wry":
                return "My great secret? Night duty. Try to look surprised."
            return ("[t_c flattens both ears.] I was on night duty. You can ask the others."
                    if quiet else "I was on night duty. You could’ve asked me that without baring your teeth.")
        return {
            "quiet": "Night duty. Did I wake you? I tried to step over the dry leaves.",
            "blunt": "Night duty. I’d been asleep for all of two heartbeats when it was time to get up.",
            "wry": "Night duty. I can tell you exactly how many tails lie between my nest and the entrance.",
            "plain": "Night duty. I thought you were awake. I nearly stopped to say good night.",
        }[style]
    if reply == "challenge":
        if close:
            return {
                "quiet": "[t_c draws away.] I thought you’d ask if I was all right.",
                "blunt": "You know me better than that. Or I thought you did.",
                "wry": "A lovely night for a walk, wasn’t it? [For once, t_c doesn’t wait for you to laugh.]",
                "plain": "I nearly came to wake you. I’m glad I didn’t, if that’s what you think of me.",
            }[style]
        return ("[t_c tucks both paws out of sight.] I’d like to be alone." if quiet else
                "Am I supposed to wake you every time I put a paw outside my nest?")
    if not close:
        return ("[t_c glances at the other nests.] Can we talk about something else?" if quiet else
                "I had my reasons. I’d like to keep them to myself.")
    if "grief stricken" in (getattr(speaker, "illnesses", None) or {}):
        return {
            "quiet": "I woke up thinking I’d heard a voice I miss. For a moment I was so sure.",
            "wry": "I thought of something funny. I got all the way outside before I remembered I couldn’t tell them.",
            "blunt": "I know they’re gone. I still get up to look for them. [t_c meets your eyes.] Keep that between us.",
            "plain": "In my dream we were walking home together. When I woke up I wanted to feel the ground under my paws again.",
        }[style]
    if style == "wry":
        return "I tried counting snores. Got all the way to forty before I started wondering which cat was making that whistling sound. [t_c yawns.] Some help that was."
    if style == "blunt":
        return "I couldn’t sleep. I’d rather walk the length of camp a dozen times than lie there getting angrier."
    return ("I couldn’t sleep. It’s worse when you can hear every other cat breathing so easily." if quiet else
            "I kept turning over until I’d kicked half the moss out of my nest. Walk with me next time?")
