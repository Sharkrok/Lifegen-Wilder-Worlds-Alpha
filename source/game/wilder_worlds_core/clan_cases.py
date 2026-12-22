"""Optional investigations. A suspicion never changes the actual murder record."""
import random

from .hearing_jurisdiction import current_group
from . import claim_corrections as claims, case_dialogue
from .services import history_beginning, skill_paths
from .sneaking import in_camp as present
from .twoleg_food import tick

KEY = "ww_death_inquiries"
GUIDE = (
    "An attempt and discovery use different rolls. Your traits, skills, the other cat "
    "and an accomplice can change the first roll. Dark Forest training also helps. "
    "The game adds a random −10 to +10, then compares a roll from 0 to 100 with "
    "the result, with a minimum threshold of 5.\n\n"
    "Discovery rolls from 1 to 100. Camp adds 8 points. A daytime attack adds 7. "
    "An accomplice who refused adds 35. A willing cat who dislikes or distrusts "
    "you adds 18. Dark Forest training reduces the result. A surviving leader "
    "can push it to 70–90. Later confessions can still bring the truth out.\n\n"
    "In Clan stories, choose Investigate and pick a recent death. Follow one lead per case each week. "
    "A trusted friend can help you search. Ask a Clanmate about the fur you found or give them time to talk. "
    "After two clues you can confront a suspect. A failed accusation costs trust. "
    "You can promise to keep quiet or warn the cat you plan to tell. To go public, "
    "choose Tell the Clan on a later turn. Breaking your word can cost you trust. "
    "Once you know who did it, ask a Clanmate to speak beside you. You won’t give away "
    "the name. A cat who agrees must still be willing and in camp when you speak."
)


def remember(cat, owner, game):
    actor = getattr(game.clan, "your_cat", None)
    if not actor or not cat or cat is actor or actor.dead or cat.faded or getattr(cat, "example", False):
        return
    home = current_group(actor, game.clan)
    group = cat.status.get_last_living_group() if cat.dead else cat.status.group_ID
    if not home or str(group) != home or actor.moons < 6 or not present(actor, owner, game):
        return
    # Freeze the eligible roster before the next week's births and arrivals.
    local = [c.ID for c in owner.all_cats.values()
             if c is not cat and c.moons >= 6 and current_group(c, game.clan) == home
             and present(c, owner, game)]
    now = tick(game)
    ledger = history_beginning(actor).setdefault(KEY, {})
    ledger[cat.ID] = dict(home=home, tick=now, roster=local, last=-1, clues=[],
                          notes=[], helper=None, claim=None, closed=False)
    deaths = getattr(cat.history, "died_by", None)
    if deaths and isinstance(deaths[-1], dict):
        ledger[cat.ID]["moon"] = deaths[-1].get("moon")
        ledger[cat.ID]["death_index"] = len(deaths)
    for key in sorted(ledger, key=lambda cid: ledger[cid]["tick"])[:-24]:
        del ledger[key]


def cases(owner, game):
    actor = game.clan.your_cat
    home = current_group(actor, game.clan)
    if not home or actor.moons < 6 or not present(actor, owner, game):
        return
    ledger = (actor.history.beginning or {}).get(KEY, {})
    for cid, row in sorted(ledger.items(), key=lambda item: -item[1]["tick"]):
        victim = owner.all_cats.get(cid)
        if (victim and victim.dead and not victim.faded and row["home"] == home
                and ("death_index" not in row
                     or row["death_index"] == len(victim.history.died_by or ()))
                and 0 <= tick(game) - row["tick"] <= 48):
            yield victim, row


def facts(victim, owner, row=None):
    """Match the latest death, including its place among repeated deaths that moon."""
    from .death_disclosure import matching
    from .hearing_jurisdiction import disclosure_groups
    from .hearings import confirmed_killing

    deaths = getattr(victim.history, "died_by", None) or []
    death = deaths[-1] if deaths else {}
    if not isinstance(death, dict) or (row or {}).get("death_index", len(deaths)) != len(deaths):
        return None, {}
    moon = (row or {}).get("moon", death.get("moon"))
    if deaths and (type(moon) is not int or death.get("moon") != moon):
        return None, {}
    # Older notebooks didn't keep a death index. Still require both histories.
    records = (victim.history.murder or {}).get("is_victim", [])
    if not isinstance(records, list):
        return None, {}
    candidates = [r for r in records if isinstance(r, dict) and type(r.get("moon")) is int
                  and (moon is None or r["moon"] == moon)]
    if not candidates:
        return None, {}
    entry = candidates[-1]
    killer = owner.all_cats.get(str(entry.get("murderer")))
    if not killer or killer is victim or killer.faded:
        return None, {}
    if deaths:
        same = [d for d in deaths if isinstance(d, dict) and d.get("moon") == moon]
        if (len(candidates) > len(same) or
                (death.get("involved") is not None and str(death["involved"]) != str(killer.ID)) or
                (len(candidates) < len(same) and (
                    not death.get("involved") or any(
                        d.get("involved") is None or str(d["involved"]) == str(killer.ID)
                        for d in same[:-1])))):
            return None, {}
    pair = matching(killer.history, victim, killer.ID)
    if len(pair) != 2 or pair[1] is not entry:
        return None, {}
    if not all(confirmed_killing(r) for r in pair):
        return None, {}

    def read(record):
        revealed = record.get("revealed", False)
        if isinstance(revealed, bool):
            return dict(to_clan=revealed, aware_individuals=[])
        if not isinstance(revealed, dict) or not isinstance(revealed.get("aware_individuals", []), list):
            return None
        return revealed

    # Hearing follow-ups use the victim's original disclosure object. Merging
    # witness lists could turn a later listener into an earlier witness.
    known = read(entry)
    if known is None:
        return None, {}
    try:
        disclosure_groups(known)
    except ValueError:
        return None, {}
    return killer, known


def trusted(cat, actor):
    link = cat.relationships.get(actor.ID)
    return link is not None and link.trust >= 25 and link.like >= 20


def trace(cat):
    pelt = cat.pelt
    shade = str(pelt.colour).lower().replace("_", " ")
    for prefix in ("pale", "dark", "light", "golden"):
        if shade.startswith(prefix) and shade != prefix:
            shade = prefix + " " + shade[len(prefix):].lstrip()
            break
    return shade, getattr(pelt, "length", None)


def find_clue(victim, killer, row, owner, actor):
    color, length = trace(killer)
    if not row["clues"]:
        return f"A few strands of {color} fur are caught under one of {victim.name}’s claws."
    if len(row["clues"]) == 1:
        texture = {"long": "long, trailing hairs", "short": "short, stiff hairs",
                   "medium": "medium-length hairs"}.get(length, "more of the same fur")
        return f"At the edge of a scuffed patch of earth, you find {texture} snagged on a root."
    if killer.ID not in row["roster"]:
        return "The scent fades at the edge of camp. There’s no telling who else passed this way."
    # Never single out the actual killer when the visible evidence fits multiple cats.
    matches = [str(cat.name) for cid in row["roster"] if (cat := owner.all_cats.get(cid))
               and cat is not actor and not getattr(cat, "faded", False)
               and trace(cat) == (color, length)]
    if len(matches) == 1:
        return f"The fur could be {matches[0]}’s. You’ll need more than that to convince the Clan."
    if len(matches) == 2:
        return f"The fur could belong to {matches[0]} or {matches[1]}. Who else was there?"
    return "Too many Clanmates have fur like this. It’s time to start asking questions."


QUESTIONS = ("ask", "listen", "compare", "check", "stand")


def supporters(victim, row, owner, game, killer, known):
    actor = game.clan.your_cat
    aware = known.get("aware_individuals", ())
    if not killer or actor.ID not in aware:
        return
    for cid, record in row.get("support", {}).items():
        cat = owner.all_cats.get(cid)
        if (cat and cat is not actor and cat is not killer and cid in aware
                and cid in row["roster"] and record.get("agreed") is True
                and record.get("player") == actor.ID and record.get("victim") == victim.ID
                and record.get("culprit") == killer.ID and not cat.dead and not cat.faded
                and current_group(cat, game.clan) == row["home"] and present(cat, owner, game)
                and case_dialogue.willing(cat, actor)):
            yield cat


def ask_to_stand(cat, actor, victim, killer, known, row, when):
    source = row.get("source") or {}
    promised = source.get("cat") == cat.ID and source.get("answer") == "promise"
    informed = cat.ID in known.get("aware_individuals", ())
    line, agreed = case_dialogue.stand(cat, actor, victim, killer, informed, promised)
    row.setdefault("support", {})[cat.ID] = dict(
        player=actor.ID, victim=victim.ID, culprit=killer.ID, week=when, agreed=agreed
    )
    if promised and agreed:
        source["released"] = True
    return line


def questions(cat, actor, row):
    yield ("ask", cat.ID), f"Question {cat.name}", "Ask what they remember."
    if cat.ID not in row.get("listened", ()):
        yield ("listen", cat.ID), "Give them time", "Let them speak at their own pace."
    if row["clues"]:
        yield ("compare", cat.ID), "Show the fur", "Ask who else has fur like this."
    if len(row["clues"]) >= 2:
        yield ("check", cat.ID), f"Confront {cat.name}", "A wrong accusation costs trust."


def interview(cat, actor, victim, killer, known, row, kind, roll, chance, owner, when):
    previous = row.setdefault("questioned", [])
    repeat = cat.ID in previous
    if not repeat:
        previous.append(cat.ID)
    aware = known.get("aware_individuals", ())
    knows = bool(killer and (cat is killer or cat.ID in aware))
    informed = actor.ID in aware
    if kind == "listen":
        row.setdefault("listened", []).append(cat.ID)
        if case_dialogue.receptive(cat, actor):
            link = cat.relationships.get(actor.ID)
            if link is None:
                link = cat.create_one_relationship(actor)
            link.trust = min(100, link.trust + 2)
            chance += 15
    if kind == "compare":
        chance += 10
    if kind == "check":
        if cat is not killer or roll >= chance:
            text = case_dialogue.challenge(cat, actor, victim)
            link = cat.relationships.get(actor.ID)
            if link is None:
                link = cat.create_one_relationship(actor)
            link.trust = max(-100, link.trust - 4)
            return text
        share = True
    else:
        share = (knows and not informed and case_dialogue.willing(cat, actor)
                 and roll < chance - case_dialogue.reluctance(cat, actor, killer))

    if share:
        if not informed:
            killer.history.reveal_murder(victim, killer.ID, aware_individuals=[actor.ID])
            row["source"] = dict(cat=cat.ID, culprit=killer.ID, confession=cat is killer,
                                 player=actor.ID, victim=victim.ID, week=when)
        if kind == "check":
            return case_dialogue.private_confession(cat, actor, victim)
        return case_dialogue.reply(cat, actor, victim, killer, share=True)
    if informed and row.get("source", {}).get("cat") == cat.ID:
        return case_dialogue.reminder(cat, actor, victim)
    if kind == "compare":
        sample = row.get("sample")
        matches = []
        if sample and case_dialogue.receptive(cat, actor):
            matches = [c for cid in row["roster"] if (c := owner.all_cats.get(cid)) is not None
                       and c is not actor and not c.faded
                       and list(trace(c))[:len(sample)] == sample]
        return case_dialogue.compare(cat, actor, matches)
    if kind == "listen":
        return case_dialogue.listen(cat, actor, victim)
    return case_dialogue.reply(cat, actor, victim, None, repeat=repeat)


def confidence(row, victim, owner, game):
    source = row.get("source") or {}
    actor = game.clan.your_cat
    cat = owner.all_cats.get(source.get("cat"))
    if (source.get("week") != tick(game) or row["last"] != source["week"] or source.get("answer")
            or source.get("player") != actor.ID or source.get("victim") != victim.ID
            or row.get("closed") or not cat or not present(cat, owner, game)
            or current_group(cat, game.clan) != row["home"]):
        return None
    killer, known = facts(victim, owner, row)
    if (killer and source["culprit"] == killer.ID and actor.ID in known.get("aware_individuals", ())
            and not claims.public_here(known, row)):
        return cat


def answer(victim, row, cat, choice, owner, game):
    if (cat is None or choice not in ("promise", "warn", "wait")
            or not any(v is victim and r is row for v, r in cases(owner, game))
            or confidence(row, victim, owner, game) is not cat):
        raise ValueError("That conversation is over.")
    actor = game.clan.your_cat
    source = row["source"]
    line = case_dialogue.answer(cat, actor, choice, source["confession"])
    source["answer"] = choice
    row["notes"] = (row["notes"] + [line])[-8:]
    return line


def after_report(row, owner, game, killer):
    source = row.get("source") or {}
    actor = game.clan.your_cat
    if (source.get("answer") != "promise" or source.get("released") or source["player"] != actor.ID
            or source["culprit"] != killer.ID):
        return ""
    cat = owner.all_cats.get(source["cat"])
    source["broken"] = True
    if not cat or current_group(cat, game.clan) != row["home"] or not present(cat, owner, game):
        return "You broke your promise to keep quiet."
    link = cat.relationships.get(actor.ID)
    if link is None:
        link = cat.create_one_relationship(actor)
    reply = case_dialogue.broken_word(cat, actor)
    link.trust = max(-100, link.trust - 15)
    return reply


def options(victim, row, owner, game):
    actor = game.clan.your_cat
    killer, known = facts(victim, owner, row)
    yield from claims.choices(victim, row, owner, game, known)
    if row["closed"] or claims.public_here(known, row) or row["last"] >= tick(game):
        return
    people = [owner.all_cats.get(i) for i in row["roster"]]
    local = [c for c in people if c and c is not actor and present(c, owner, game)
             and current_group(c, game.clan) == row["home"]]
    if killer is actor:
        yield ("confess", actor.ID), "Confess", "Admit what you did to the Clan."
        if not row["claim"]:
            for c in local:
                yield ("frame", c.ID), f"Blame {c.name}", "Tell the Clan this cat did it. The lie might unravel."
        return
    if len(row["clues"]) < 3:
        yield ("search", victim.ID), "Look for clues", "Go over the trail again. This takes your turn for the week."
    helper = owner.all_cats.get(row["helper"])
    if helper not in local or not case_dialogue.willing(helper, actor):
        for c in local:
            if case_dialogue.willing(c, actor):
                yield ("help", c.ID), f"Ask {c.name}", "Ask this cat to help you investigate."
    if killer in local and actor.ID in known.get("aware_individuals", []):
        detail = f"Tell the Clan what you know about {killer.name}."
        for ally in supporters(victim, row, owner, game, killer, known):
            detail += f" {ally.name} will speak with you."
        yield ("report", killer.ID), "Tell the Clan", detail
        if (not row["claim"] and actor.ID in row["roster"] and
                (trusted(killer, actor) or killer.ID in actor.mate or killer.is_sibling(actor)
                 or killer.is_parent(actor) or actor.is_parent(killer))):
            yield ("cover", killer.ID), "Take the blame", f"Try to protect {killer.name}. Others may see through it."
    for c in local:
        informed = killer is not None and actor.ID in known.get("aware_individuals", ())
        for item in questions(c, actor, row):
            if informed and c is not killer and item[0][0] == "check":
                continue
            yield item
        if informed and c is not killer and c.ID not in row.get("support", {}):
            yield ("stand", c.ID), "Ask for support", "Ask what they can tell the Clan without naming a suspect."


def act(victim, row, action, owner, game, rng=random):
    actor = game.clan.your_cat
    if not any(v is victim and r is row for v, r in cases(owner, game)) or not any(
        key == action for key, _, _ in options(victim, row, owner, game)
    ):
        raise ValueError("That lead is no longer available.")
    kind, cid = action
    cat = owner.all_cats[cid]
    killer, known = facts(victim, owner, row)
    if kind in ("correct", "challenge"):
        text = claims.correct(victim, row, owner, game, kind, known)
        row["last"] = tick(game)
        row["notes"] = (row["notes"] + [text])[-8:]
        return text
    helper = owner.all_cats.get(row["helper"])
    assisted = bool(helper and present(helper, owner, game) and case_dialogue.willing(helper, actor)
                    and current_group(helper, game.clan) == row["home"] and helper is not killer)
    if kind == "stand":
        row["last"] = tick(game)
        line = ask_to_stand(cat, actor, victim, killer, known, row, row["last"])
        row["notes"] = (row["notes"] + [line])[-8:]
        return line
    if kind == "help":
        row["helper"] = cat.ID
        row["last"] = tick(game)
        line = case_dialogue.help_offer(cat, actor, victim)
        row["notes"] = (row["notes"] + [line])[-8:]
        return line
    chance = 55 + 20 * assisted + 10 * bool(skill_paths(actor) & {"TRACKER", "INSIGHTFUL", "CLEVER"})
    if kind in ("cover", "frame"):
        chance = 45 + 15 * ("SPEAKER" in skill_paths(actor)) + 10 * (
            str(actor.personality.trait) in ("sneaky", "charismatic", "clever"))
    roll = rng.randrange(100)
    found = roll < chance
    reveal = kind in ("report", "confess")
    if kind in ("frame", "cover"):
        target = actor if kind == "cover" else cat
        listeners = [c for c in owner.all_cats.values() if c not in (actor, cat, victim)
                     and present(c, owner, game) and current_group(c, game.clan) == row["home"]]
        audience, losses = [], {}
        for listener in listeners:
            if listener.moons < 6:
                continue
            audience.append(listener.ID)
            if listener.ID in known.get("aware_individuals", []):
                continue
            persuaded = trusted(listener, actor) and found
            link = listener.create_one_relationship(target if persuaded else actor)
            before = link.trust
            link.trust -= 8 if persuaded else 3
            if persuaded:
                losses[listener.ID] = before - link.trust
        row["claim"] = claims.make(victim, row, target, kind, known, actor, audience, losses, game)
        cat.create_one_relationship(actor).trust += 6 if kind == "cover" else -10
        text = ("Some of the Clan believe you, but the case is still open." if losses else
                "No one will take your word for it. The case stays open.")
    elif kind == "search":
        if not found:
            text = (f"“Wait. Those prints are ours.” {helper.name} steps back. The trail’s gone cold."
                    if assisted else "The pawprints cross and double back. You lose the trail in a mess of churned earth.")
        elif not killer:
            text = "You find no sign that another cat caused this death."
            row["closed"] = True
        else:
            text = find_clue(victim, killer, row, owner, actor)
            row["clues"].append(text)
            row["sample"] = list(trace(killer))[:len(row["clues"])]
    elif kind in QUESTIONS:
        text = interview(cat, actor, victim, killer, known, row, kind, roll, chance, owner, tick(game))
    if reveal:
        allies = list(supporters(victim, row, owner, game, killer, known)) if kind == "report" else []
        killer.history.reveal_murder(victim, killer.ID, clan_reveal=True, shunned_cat=killer)
        if row["claim"]:
            claims.correct(victim, row, owner, game, "reveal", known)
        row["closed"] = True
        text = (case_dialogue.confession(killer, actor, victim) if kind != "report"
                else f"You tell the Clan that {killer.name} killed {victim.name}.")
        from scripts.event_class import Single_Event
        involved = [victim.ID, killer.ID, actor.ID]
        if allies:
            names = [str(ally.name) for ally in allies]
            if len(names) == 1:
                text += f" {names[0]} steps up beside you. “I know it too. Let me tell you what I know.”"
            else:
                together = ", ".join(names[:-1]) + " and " + names[-1]
                text += f" {together} step forward. One by one, they give their accounts."
            for ally in allies:
                involved.append(ally.ID)
                bond = actor.relationships.get(ally.ID) or actor.create_one_relationship(ally)
                bond.trust = min(100, bond.trust + 3)
        game.cur_events_list.append(Single_Event(text, ["birth_death"], list(dict.fromkeys(involved))))
        if kind == "report" and (reply := after_report(row, owner, game, killer)):
            text += " " + reply
    row["last"] = tick(game)
    row["notes"] = (row["notes"] + [text])[-8:]
    return text
