"""Optional local customs. Only the cats who heard something react to it."""
from copy import deepcopy

from .clan_relations import groups
from . import warrior_code
from .hearing_jurisdiction import current_group
from .patrol_authority import command
from .services import history_beginning
from .twoleg_food import tick

KEY = "ww_clan_customs"
HONOR = "ww_kept_promises"
RULES = {
    "gossip": ("Speak fairly", "Don’t spread rumors. A cat who hears you gossip loses trust in you."),
    "testimony": ("Tell the truth", "If a false accusation comes to light, those who believed it lose more trust in the speaker."),
    "mentor": ("Guide with care", "Insulting your own apprentice costs extra trust when the insult lands."),
    "stories": ("Remember our roots", "Welcoming another Clan’s stories helps the storyteller feel at home."),
}


def restore(clan, data):
    warrior_code.restore(clan, data)
    saved = data.get(KEY, {})
    if not isinstance(saved, dict) or any(
        group not in groups(clan) or not isinstance(rules, list)
        or any(not isinstance(key, str) or key not in RULES for key in rules)
        for group, rules in saved.items()
    ):
        raise ValueError("The saved Clan code needs review.")
    setattr(clan, KEY, deepcopy(saved))


def save(clan, data):
    data[warrior_code.KEY] = warrior_code.selection(clan)
    rows = getattr(clan, KEY, {})
    if rows:
        data[KEY] = deepcopy(rows)


def active(game):
    group = current_group(game.clan.your_cat, game.clan)
    return getattr(game.clan, KEY, {}).get(group, [])


def toggle(owner, game, key):
    if key not in RULES or command(owner, game) != "leader":
        raise ValueError("Only the current leader can change the code.")
    group = current_group(game.clan.your_cat, game.clan)
    rows = getattr(game.clan, KEY, {})
    rules = rows.setdefault(group, [])
    if key in rules:
        rules.remove(key)
    else:
        rules.append(key)
    setattr(game.clan, KEY, rows)


def _identity(row):
    return row["week"], row["rule"], row["kept"], row["witness"]


def witness(game, cat, rule, *, kept=False, claim=None, subject=None, words=None):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if not group or cat is actor or current_group(cat, game.clan) != group:
        return
    # A false claim can come to light weeks later. Never reconstruct an old
    # law from today's settings, including on saves from before this record.
    if rule == "testimony":
        if not claim or claim.get("truth_required") is not True:
            return
    elif rule not in active(game):
        return
    record = history_beginning(actor).setdefault(HONOR, {}).setdefault(
        group, {"score": 0, "entries": []})
    entry = dict(week=tick(game), rule=rule, kept=kept, witness=cat.ID, name=str(cat.name))
    if subject is not None:
        entry["about"] = str(subject.name)
    if rule == "gossip" and words:
        entry["words"] = words
    if any(_identity(row) == _identity(entry) for row in record["entries"]):
        return
    change = 1 if kept else -1
    link = cat.create_one_relationship(actor)
    before = link.trust
    link.trust += 3 * change
    entry["trust"] = link.trust - before
    record["score"] = max(-100, min(100, record["score"] + change))
    record["entries"] = (record["entries"] + [entry])[-24:]


BREACHES = {
    "gossip": "You spread a rumor",
    "testimony": "You made an accusation that turned out to be false",
    "mentor": "You insulted your apprentice",
}


def breaches(actor, group, game):
    """Only use rules the listener actually saw broken in this Clan."""
    book = (actor.history.beginning or {}).get(HONOR, {})
    history = book.get(group, {}) if isinstance(book, dict) else {}
    entries = history.get("entries") if isinstance(history, dict) else None
    if not isinstance(entries, list):
        return
    now = tick(game)
    seen = set()
    for entry in reversed(entries):
        if (not isinstance(entry, dict) or entry.get("kept") is not False
                or not isinstance(entry.get("rule"), str) or entry["rule"] not in BREACHES
                or type(entry.get("week")) is not int or not 0 <= entry["week"] <= now
                or not isinstance(entry.get("witness"), str) or not entry["witness"]
                or entry["witness"] == actor.ID or _identity(entry) in seen):
            continue
        seen.add(_identity(entry))
        yield entry


def settled(entry, game):
    reply = entry.get("reply")
    if (not isinstance(reply, dict) or type(reply.get("week")) is not int
            or not entry["week"] <= reply["week"] <= tick(game)):
        return False
    if "accepted" in reply:
        return reply["accepted"] is True
    # Older replies only saved the change in trust.
    return type(reply.get("trust")) in (int, float) and reply["trust"] > 0


def breach_text(entry):
    text = BREACHES[entry["rule"]]
    if entry["rule"] == "gossip" and entry.get("about"):
        text += " about " + entry["about"]
    return text + "."


def recent(game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    record = (actor.history.beginning or {}).get(HONOR, {}).get(group, {})
    return list(reversed(record.get("entries", [])))


_REACTIONS = {
    ("gossip", False): "How would you feel if I went around camp saying that about you?",
    ("gossip", True): "I’m glad you spoke up. It’s easy to forget there’s another side to a story.",
    ("mentor", False): "You’re supposed to teach me. How am I meant to ask for help now?",
    ("testimony", False): "I believed you. I even told myself you’d never lie about something like that.",
    ("stories", True): "I thought the kits might get bored. They’ve already asked me for another story!",
}


def _can_answer(row, cat, owner, game):
    from .sneaking import present

    actor = game.clan.your_cat
    return (not row["kept"] and "reply" not in row and cat is not actor
            and present(cat, owner, game) and present(actor, owner, game)
            and current_group(cat, game.clan) == current_group(actor, game.clan)
            and actor.ID in cat.relationships)


def _key(game, row):
    actor = game.clan.your_cat
    return actor.ID, current_group(actor, game.clan), _identity(row)


def answer(owner, game, action):
    from .clan_cases import trusted

    _, identity, choice = action
    row = next((r for r in recent(game) if _key(game, r) == identity), None)
    cat = owner.all_cats.get(row["witness"]) if row else None
    if (choice not in ("apology", "explain") or not row or not _can_answer(row, cat, owner, game)
            or getattr(game, "_ww_weekly_turn_processing", False)):
        raise ValueError("You can’t have that conversation right now.")
    actor = game.clan.your_cat
    link = cat.relationships[actor.ID]
    before = link.trust
    close = trusted(cat, actor)
    accepted = link.trust >= 10 if choice == "apology" else close
    if choice == "apology":
        if link.trust < 10:
            words = "I heard you. I still need some time."
        elif close:
            words = "I forgive you. Just promise me it won’t happen again."
            link.trust += 2
        else:
            words = "Thanks for saying that. I’ll see how things go."
            link.trust += 1
    elif close:
        words = "I wish you’d told me sooner. I think I understand now."
        link.trust += 1
    else:
        words = "I know what you meant. It still hurt."
    if row["rule"] == "gossip" and row.get("about"):
        name = row["about"]
        if choice == "apology":
            if not accepted:
                words = "I need some time. I can’t just forget what I heard."
            elif close:
                words = f"I forgive you. But I think {name} deserves an apology, too."
            else:
                words = f"All right. If someone asks me about {name}, I’ll leave it there."
        elif accepted:
            words = f"I see why you told me. Next time, talk to {name} first."
        else:
            words = f"I’d still rather hear what {name} has to say."
    row["reply"] = {"choice": choice, "words": words, "week": tick(game),
                    "accepted": accepted, "trust": link.trust - before}
    if row["rule"] == "mentor":
        from .clan_stories import _hurt

        incident = _hurt(actor, cat)
        if (incident and incident.get("code") and incident["week"] == row["week"]
                and incident["group"] == current_group(actor, game.clan)):
            incident.update(answered=choice, reply=words)


def review(owner, game, index, button, x, y):
    """Shared by the leader's den and the player's Clan stories."""
    rows = recent(game)
    if not rows:
        return "There’s nothing to look back on yet."
    index = max(0, min(index, len(rows) - 1))
    row = rows[index]
    cat = owner.all_cats.get(row["witness"])
    name = row.get("name") or (str(cat.name) if cat and not cat.faded else "A Clanmate")
    age = tick(game) - row["week"]
    when = "This week" if age == 0 else "Last week" if age == 1 else f"{age} weeks ago"
    title = RULES[row["rule"]][0]
    result = "Rule kept" if row["kept"] else "Rule broken"
    words = _REACTIONS.get((row["rule"], row["kept"]))
    if row["rule"] == "gossip" and row.get("words"):
        words = row["words"]
    if row["rule"] == "testimony":
        title += " · Your false claim came to light."
    elif row["rule"] == "mentor":
        title += " · You insulted your apprentice."
    elif row["rule"] == "stories":
        title += " · You welcomed a story from another Clan."
    elif row.get("about"):
        topic = "You spoke up for" if row["kept"] else "You spread a rumor about"
        title += f' · {topic} {row["about"]}.'
    result += f' · Trust {row["trust"]:+}' if "trust" in row else ""
    text = [f"{when} · {result}   ({index + 1}/{len(rows)})\n{title}",
            f'{name} said, “{words}”' if words else str(name)]
    if "reply" in row:
        reply = row["reply"]
        said = "You apologized." if reply["choice"] == "apology" else "You explained yourself."
        if "trust" in reply:
            change = reply["trust"]
            said += f" Trust {change:+}" if change else " Trust unchanged."
        text.append(f'{said}\n{name} replied, “{reply["words"]}”')
    elif _can_answer(row, cat, owner, game):
        for i, (choice, label) in enumerate((("apology", "Apologize"), ("explain", "Explain yourself"))):
            button((x + 194*i, y, 182, 34), label, ("answer", _key(game, row), choice))
    elif not row["kept"] and cat and not cat.dead and not cat.faded:
        text.append("You can talk when you’re both in the same camp.")
    for offset, step, label in ((0, 1, "Older"), (194, -1, "Newer")):
        if 0 <= index + step < len(rows):
            left = x + (97 if index in (0, len(rows)-1) else offset)
            button((left, y + 44, 182, 34), label, ("review", index + step))
    return "\n\n".join(text)


def summary(game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    record = (actor.history.beginning or {}).get(HONOR, {}).get(group, {})
    return f"Your honor in this Clan · {record.get('score', 0)}"


def draw(win, previous):
    from . import feature_ui as ui

    if getattr(win, "review_index", None) is not None:
        text = review(win.owner, win.game, win.review_index, win.button, 158, 480)
        win.details = win.text(win, (29, 242, 640, 224), ui.safe(win.notice or text))
        win.button((250, 588, 195, 34), "Back to rules", ("rules",))
        ui.focus(win.actions, previous, fallback=("rules",))
        return
    if recent(win.game):
        win.button((475, 246, 195, 34), "What happened?", ("review", 0))
    win.details = win.text(win, (29, 242, 435, 64), ui.safe(
        summary(win.game) + "\nChoose your Clan’s rules."))
    for i, (key, (title, words)) in enumerate(RULES.items()):
        y = 318 + 65 * i
        enabled = key in active(win.game)
        win.button((24, y, 240, 36), ("On - " if enabled else "Off - ") + title,
                   ("custom", key), selected=enabled)
        win.text(win, (277, y-7, 402, 65), ui.safe(words))
    win.button((250, 588, 195, 34), "Back to den", ("close",))
    ui.focus(win.actions, previous, fallback=("close",))
