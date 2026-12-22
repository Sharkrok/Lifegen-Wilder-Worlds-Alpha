"""Investigation pages in Clan stories. Browsing a lead never takes a turn."""

from . import case_dialogue, claim_corrections, clan_cases, feature_ui as ui
from .twoleg_food import tick


PAGES = ("case", "roster", "interview", "notes", "answer", "confirm")
GROUPS = {"ask": "Question a cat", "help": "Find a helper", "frame": "Blame a cat"}
PROMPTS = {
    "ask": "What do you remember?",
    "listen": "Take your time. I’ll listen.",
    "compare": "Do you recognize this fur?",
    "check": "Was it you?",
    "stand": "Will you speak up with me?",
}
PUBLIC = ("report", "cover", "confess", "frame")
PER_PAGE = 4


def summary(victim, row, owner, game):
    killer, known = clan_cases.facts(victim, owner, row)
    actor = game.clan.your_cat
    public = claim_corrections.public_here(known, row)
    if public:
        status = f"The Clan knows {killer.name} killed {victim.name}."
    elif row["closed"]:
        status = "You’ve finished following this trail."
    elif actor.ID in known.get("aware_individuals", ()) and killer:
        source = row.get("source") or {}
        other = owner.all_cats.get(source.get("cat"))
        if other and source.get("culprit") == killer.ID and not other.faded:
            if other is killer:
                status = f"{killer.name} admitted it to you in private."
            else:
                status = f"{other.name} told you in private that {killer.name} killed {victim.name}."
        else:
            status = f"You know {killer.name} killed {victim.name}. The Clan hasn’t heard it yet."
    else:
        status = "You can follow one lead this week." if row["last"] < tick(game) else ""
    if not public and not row["closed"] and row["last"] >= tick(game):
        status = (status + " Come back next week to follow another lead.").strip()
    return status


def notes(victim, row, owner, game):
    lines = [summary(victim, row, owner, game)]
    if row.get("claim"):
        lines.append(claim_corrections.description(row, owner))
    if row["clues"]:
        lines.append("What you found\n" + "\n".join(row["clues"]))
    if row.get("support") and not row["closed"]:
        killer, known = clan_cases.facts(victim, owner, row)
        allies = list(clan_cases.supporters(victim, row, owner, game, killer, known))
        if allies:
            lines.append("Ready to speak with you\n" + ", ".join(str(cat.name) for cat in allies))
    field = [n for n in reversed(row["notes"]) if n not in row["clues"]]
    if field:
        lines.append("Recent leads\n" + "\n\n".join(field))
    return "\n\n".join(lines)


def actions(options):
    seen = set()
    for key, label, detail in options:
        kind = key[0]
        if kind in GROUPS and kind not in seen:
            seen.add(kind)
            yield ("roster", kind), GROUPS[kind], detail
        elif kind not in GROUPS and kind not in clan_cases.QUESTIONS:
            yield key, label, detail


def draw(view, add, notice):
    victim, row, owner, game = view.victim, view.row, view.owner, view.game
    actor = game.clan.your_cat
    view.list = None
    page = view.page
    options = list(clan_cases.options(victim, row, owner, game))

    def text(rect, line, *, heading=False, centered=True, small=False):
        return add(ui.text(view.window, rect, ui.safe(line), centered=centered, heading=heading, small=small))

    def button(rect, key, label, detail=None):
        control = add(ui.button(view.window, rect, ui.fitted(label, rect[2]-18), tooltip=detail or label))
        view.actions[control] = key
        return control

    if page == "case":
        text((30, 12, 590, 40), f"Investigating {victim.name}’s death", heading=True)
        add(ui.portrait(view.window, victim, 45, 66, 110))
        age = tick(game) - row["tick"]
        when = "This week" if age == 0 else "Last week" if age == 1 else f"{age} weeks ago"
        count = len(row["clues"])
        helper = owner.all_cats.get(row.get("helper"))
        details = f"{when}   ·   {count} " + ("clue" if count == 1 else "clues")
        if helper and not helper.faded:
            details += f"   ·   Asked {helper.name} for help"
        text((165, 66, 440, 38), details, centered=False)
        text((165, 104, 440, 86), summary(victim, row, owner, game), centered=False)
        last = notice or (row["notes"][-1] if row["notes"] else
                          "Start with the trail or find a Clanmate who was around that week.")
        add(ui.panel(view.window, (33, 194, 585, 113), framed=True))
        text((47, 205, 551, 90), last, centered=False)
        items = list(actions(options))
        if clan_cases.confidence(row, victim, owner, game):
            items.append((("resume",), "Answer them", "Go back to the private conversation."))
        if row["notes"] or row["clues"] or row.get("claim"):
            items.append((("notes",), "Review notes", "Read the clues and your recent conversations."))
        for i, (key, name, hint) in enumerate(items):
            x = 189 if i == len(items)-1 and i % 2 == 0 else 49 + 283*(i % 2)
            button((x, 331 + 49*(i//2), 268, 37), key, name, hint)
    elif page == "notes":
        text((32, 16, 588, 42), f"Notes on {victim.name}", heading=True)
        text((47, 75, 555, 437), notes(victim, row, owner, game), centered=False)
    elif page == "roster":
        roster = [key for key, _, _ in options if key[0] == view.group]
        text((32, 14, 588, 41), GROUPS[view.group], heading=True)
        start = min(view.offset, max(0, (len(roster)-1)//PER_PAGE * PER_PAGE))
        view.offset = start
        pages = max(1, (len(roster)+PER_PAGE-1)//PER_PAGE)
        text((52, 58, 545, 36), f"{victim.name}   ·   {start//PER_PAGE+1} / {pages}")
        if not roster:
            text((47, 235, 554, 70), "Nobody’s available right now.")
        for i, (kind, cid) in enumerate(roster[start:start+PER_PAGE]):
            cat = owner.all_cats[cid]
            y = 104 + 103*i
            add(ui.portrait(view.window, cat, 46, y, 88))
            text((155, y+6, 255, 34), str(cat.name), centered=False)
            details = f"{cat.status.rank} · {cat.moons} moons"
            if kind == "ask" and cid in row.get("questioned", ()):
                details += " · Asked"
            text((155, y+42, 263, 35), details, centered=False, small=True)
            verb = {"ask": "Talk", "help": "Ask for help", "frame": "Blame"}[kind]
            button((425, y+23, 171, 37), ("select", cid), verb, f"{verb} · {cat.name}")
        if start:
            button((35, 541, 150, 35), ("move", -PER_PAGE), "Previous")
        if start+PER_PAGE < len(roster):
            button((470, 541, 150, 35), ("move", PER_PAGE), "Next")
    elif page == "confirm":
        action, label, detail = view.confirm
        text((35, 24, 580, 45), label, heading=True)
        cat = owner.all_cats[action[1]]
        add(ui.portrait(view.window, cat, 245, 94, 160))
        source = row.get("source") or {}
        if action[0] == "report" and source.get("answer") == "promise" and not source.get("released"):
            detail += " You promised to keep quiet."
        text((56, 272, 540, 106), f"{cat.name} · {victim.name}’s death\n{detail}")
        button((160, 400, 330, 40), ("commit", action), label, detail)
    else:
        cat = view.speaker
        add(ui.portrait(view.window, actor, 97, 19, 125))
        add(ui.portrait(view.window, cat, 428, 19, 125))
        text((24, 146, 270, 40), str(actor.name))
        text((356, 146, 270, 40), str(cat.name))
        if page == "answer":
            text((54, 200, 544, 120), view.result, centered=False)
            if clan_cases.confidence(row, victim, owner, game) is cat:
                for i, (choice, label) in enumerate((
                    ("promise", "I’ll keep this between us."),
                    ("warn", "I mean to tell the Clan."),
                    ("wait", "I need time to think."),
                )):
                    button((130, 337+56*i, 390, 40), ("respond", choice), label)
            else:
                text((50, 405, 550, 88), summary(victim, row, owner, game))
        else:
            line = case_dialogue.opening(cat, actor, victim, cat.ID in row.get("questioned", ()))
            text((50, 193, 546, 101), f"“{line}”")
            choices = [(key, hint) for key, _, hint in options
                       if key[0] in PROMPTS and key[1] == cat.ID]
            for i, (key, hint) in enumerate(choices):
                button((130, 299+55*i, 390, 40), key, PROMPTS[key[0]], hint)
    view.back = button((220, 541, 213, 35), ("back",), "Back to case" if page in ("notes", "answer") else "Back")
    ui.focus(view.actions, ("back",))


def navigate(view, key):
    """Only return an action to the caller after the player has made a choice."""
    page, kind = view.page, key[0]
    if kind == "back":
        if page == "confirm":
            view.page = "roster" if view.confirm[0][0] == "frame" else "case"
        else:
            view.page = {"case": "cases", "interview": "roster"}.get(page, "case")
        if view.page != "roster":
            view.offset = 0
    elif kind == "roster":
        view.group, view.offset, view.page = key[1], 0, "roster"
    elif kind == "resume":
        view.speaker = clan_cases.confidence(view.row, view.victim, view.owner, view.game)
        if not view.speaker:
            raise ValueError("That conversation is over.")
        view.result, view.page = view.row["notes"][-1], "answer"
    elif kind == "notes":
        view.page = "notes"
    elif kind == "commit":
        return key[1]
    else:
        if kind == "select":
            key = (view.group, key[1])
            if view.group == "ask":
                view.speaker = view.owner.all_cats[key[1]]
                view.page = "interview"
                return
        if key[0] in PUBLIC:
            view.confirm = next((opt for opt in clan_cases.options(view.victim, view.row, view.owner, view.game)
                                 if opt[0] == key), None)
            if not view.confirm:
                raise ValueError('That lead is no longer available.')
            view.page = "confirm"
        else:
            return key
