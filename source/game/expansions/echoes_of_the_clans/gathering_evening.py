"""One evening at the Gathering, remembered by the attending player."""
from html import escape
from random import Random

from dialogue.voices import temperament
from wilder_worlds_core.death_knowledge import subject
from wilder_worlds_core.services import history_beginning, rank
from . import clearing
from .roster_groups import living
from .island import clustered, layout, open_seat

KEY = "ww_gathering_evening"


def evening(player, report):
    row = (getattr(getattr(player, "history", None), "beginning", None) or {}).get(KEY)
    if isinstance(row, dict) and row.get("meeting") == report["id"]:
        return row
    return {}


def previous_touch(player, other, week):
    rows = (getattr(getattr(player, "history", None), "beginning", None) or {}).get(clearing.SEATING, [])
    for row in reversed(rows):
        if (isinstance(row, dict) and row.get("friend") == other.ID and row.get("touch")
                and type(row.get("week")) is int and 0 < week - row["week"] <= 16):
            return {
                "tail": "“Do you remember when I put my tail over yours? I couldn’t have told you a word the leaders said after that.”",
                "fur": "“I had your scent on my fur all the way home that night.”",
                "paw": "“I was so nervous. Then you pressed your paw against mine, and suddenly I could breathe again.”",
            }.get(row["touch"])
    return None


DECLINES = "ww_gathering_declines"


def declined(player, report):
    record = (player.history.beginning or {}).get(DECLINES, {})
    return record.get("cats", []) if record.get("meeting") == report["id"] else []


def decline(report, player, inviter, chosen=None):
    """An unanswered invitation can sting once, even after a reload."""
    from .social import relationship

    if chosen is inviter or evening(player, report):
        return ""
    passed = declined(player, report)
    if inviter.ID in passed:
        return ""
    history_beginning(player)[DECLINES] = dict(meeting=report["id"], cats=passed + [inviter.ID])
    rng = Random(f"{report['id']}|{player.ID}|{inviter.ID}|passed")
    if rng.random() >= .08:
        return ""
    if chosen and rng.random() < .5:
        relationship(inviter, chosen, {"like": -2})
        text = f"{inviter.name} gives {chosen.name} a long look, then turns away with a flick of the tail."
        edge = inviter.relationships[chosen.ID]
    else:
        relationship(inviter, player, {"comfort": -2})
        text = f"{inviter.name}’s ears droop. They tuck their tail against their paws."
        edge = inviter.relationships[player.ID]
    edge.log.append(text)
    return text


def company(report, player, owner, positions=None):
    from .gathering_observations import perspective
    from .social import distant

    if positions is None:
        positions = places(report, player, {}, owner)
    passed = declined(player, report)
    groups = {i: g for g, ids in report["delegations"].items() for i in ids}
    order = perspective(player, owner, groups)
    offers, others = [], []
    for i, group in groups.items():
        cat = owner.all_cats.get(i)
        if cat is player or not living(cat):
            continue
        if i in passed or str(cat.status.rank) == "leader" or getattr(cat, "faded", False):
            continue
        edge = cat.relationships.get(player.ID)
        if distant(cat, player) or getattr(edge, "respect", 0) < 0:
            continue
        familiar = order(cat)[0] <= 1
        fond = getattr(edge, "like", 0) >= 25
        loved = sweethearts(player, cat)
        willing = familiar or loved or any(
            getattr(edge, key, 0) >= 5 for key in ("like", "trust", "comfort", "romance")
        )
        if not willing or not open_seat(positions, i):
            continue
        rng = Random(f"{report['id']}:{player.ID}:{i}:welcome")
        note = ""
        if fond or familiar or loved:
            if rng.random() < (.8 if familiar else .55):
                if group != str(player.status.group_ID):
                    note = rng.choice(("catches your eye and shifts over.", "meets your gaze for a heartbeat, then glances at the gap beside them."))
                elif temperament(cat) == "wry":
                    note = "calls, “Hurry up! My tail can only save so much space.”"
                elif temperament(cat) == "blunt":
                    note = "calls, “Over here! I’ve saved you a place.”"
                else:
                    note = "pats a patch of soft grass beside them."
        (offers if note else others).append((cat, group, note))
    return offers + others


def sweethearts(player, cat):
    return cat.ID in player.mate or (
        getattr(player.relationships.get(cat.ID), "romance", 0) >= 12
        and getattr(cat.relationships.get(player.ID), "romance", 0) >= 12
        and player.is_dateable(cat) and cat.is_dateable(player)
    )


def places(report, player, seat, owner=None):
    cats = owner.all_cats if owner is not None else None
    positions = {i: dict(pos) for i, pos in layout(report)["placements"].items()
                 if cats is None or living(cats.get(i))}
    target = seat.get("friend")
    clustered(report, positions, player.ID, cats)
    space = open_seat(positions, target) if target else None
    if space and player.ID in positions:
        positions[player.ID].update(x=space[0], y=space[1])
    return positions


def distance(a, b):
    return (a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2


def choose(report, player, owner, target, week, *, invitations=()):
    if evening(player, report):
        return
    chosen = owner.all_cats.get(target)
    reactions = [decline(report, player, cat, chosen) for cat in invitations if cat is not chosen]
    row = dict(meeting=report["id"], friend=target, step=0, reactions=[s for s in reactions if s])
    positions = places(report, player, row, owner)
    origin = positions.get(target) or positions.get(player.ID)
    nearby = []
    if origin:
        nearby = sorted(
            (i for i, p in positions.items() if i != player.ID and distance(p, origin) <= 52**2),
            key=lambda i: distance(positions[i], origin),
        )[:7]
    row["nearby"] = nearby
    cat = owner.all_cats.get(target)
    if cat is not None:
        rng = Random(f"{report['id']}|{target}|whiskers")
        if sweethearts(player, cat) and rng.random() < .55:
            row["touch"] = rng.choice(("tail", "fur", "paw"))
        row["aside"] = clearing.remember_seat(report, owner, player, cat, week,
                                             nearby=nearby, touch=row.get("touch"))
    # Keep what you overheard stable if the game is saved or a profile opens.
    heard, used = [], set()
    for exchange in report.get("social", ()):
        if (exchange.get("heard") and player.ID not in exchange["ids"]
                and any(i in nearby for i in exchange["ids"])):
            heard.append(exchange["heard"])
            witnesses = exchange.setdefault("witnesses", [])
            if player.ID not in witnesses:
                witnesses.append(player.ID)
    for i in nearby:
        other = owner.all_cats.get(i)
        if other and not other.dead and clearing.moments(report, player, other):
            key, story = clearing.glimpse(report, other)
            if key not in used:
                heard.append(story[0].format(cat=other.name))
                used.add(key)
        if len(heard) >= 3:
            break
    row["heard"] = heard
    if row.get("touch"):
        row["step"] = -1
    history_beginning(player)[KEY] = row


def speakers(report, owner=None):
    result = []
    for group, cats in report.get("attendance", {}).items():
        if owner is not None:
            cats = [c for c in cats if living(owner.all_cats.get(c["id"]))]
        speaker = next((c for role in ("leader", "deputy") for c in cats if c["role"] == role), None)
        if speaker:
            result.append((group, speaker))
    Random(report["id"]).shuffle(result)
    return result


def style(cat):
    trait = getattr(getattr(cat, "personality", None), "trait", "")
    if trait in ("bloodthirsty", "aggressive", "vengeful", "troublesome"):
        return "hostile"
    if trait in ("secretive", "suspicious", "careful", "reserved"):
        return "quiet"
    return temperament(cat) if cat else "plain"


OPEN = {
    "quiet": ("“I have little to say tonight.”", "“I’ll be brief. My Clan can speak for itself.”"),
    "blunt": ("“Prick up your ears. I won’t say this twice.”", "“Let’s get on with it. My Clan has news.”"),
    "wry": ("“If the apprentices at the back are quite finished, I’d like a turn.”", "“I’ll try to be quicker than the moon crossing the sky.”"),
    "hostile": ("“I see some of you have remembered where the border lies. See that you remember it tomorrow.”", "“Any cat with a complaint can bring it to me. I’m right here.”"),
    "plain": ("“It’s good to see so many of you here tonight.”", "“I’m glad we can meet in peace beneath the full moon.”"),
}
CLOSE = {
    "quiet": "“That’s all for tonight. May you reach your camps safely.”",
    "blunt": "“The Gathering is over. Take your Clans home.”",
    "wry": "“Go on, off to your nests. I can hear some of you snoring already.”",
    "hostile": "“We’re done here. Keep to your own side of the scent marks on the way home.”",
    "plain": "“May StarClan light your way home. Until the next full moon.”",
}


def kit_vigils(report, owner, group):
    # Announcements merge identical text. Keep namesakes neutral unless
    # every death with that name in the speaking Clan was a kit.
    kits = {}
    for fact in report.get("facts", ()):
        if fact.get("group") != group or not (identifier := subject(fact)):
            continue
        cat = owner.all_cats.get(identifier)
        text = fact["text"]
        kits[text] = kits.get(text, True) and cat is not None and rank(cat) in ("newborn", "kitten")
    return {text for text, young in kits.items() if young}


def speak_news(facts, voice, rng, kit_losses=()):
    """Only put an announcement in a leader's mouth when we know what it means."""
    import re

    lines = []
    for text in facts:
        if text.endswith(" has died."):
            cat = text.removesuffix(" has died.")
            if text in kit_losses:
                lines.append(rng.choice((
                    f"“We sat vigil for {cat} this moon. I wish I could have brought that little one here someday.”",
                    f"“We lost a kit this moon.” A long pause follows. “I’d like you all to hear the name. {cat}.”",
                    f"“{cat} died before ever seeing a Gathering. Will you sit in silence with us for a moment?” "
                    "One by one, the cats around you bow their heads.",
                )))
                continue
            lines.append(rng.choice((
                f"“We sat vigil for {cat} this moon. Our camp feels quieter without them.”",
                f"“I’m sorry to tell you that {cat} has died.” For a moment, even the apprentices fall quiet.",
                f"“We’ve lost {cat}.” The name travels in low voices from one end of the clearing to the other.",
            )))
        elif text.startswith("The medicine den has run out of "):
            herbs = text.split("run out of ", 1)[1].rstrip(".")
            if voice == "hostile":
                lines.append(f"“We’re short of {herbs}. I trust no one here mistakes a bare patch of earth for a weak Clan.”")
            else:
                lines.append(f"“Our medicine cats are out of {herbs}. If you can spare any, speak to them before you leave.”")
        elif text.endswith(" to the nursery"):
            lines.append(f"“{text}.” A purr of welcome rises from the crowd.")
        elif match := re.fullmatch(r"(.+?) (?:is now a warrior|are now warriors)\.", text):
            welcome = "a new warrior" if " is now " in text else "new warriors"
            lines.append(f"“Join me in welcoming {welcome}!” Calls of “{match[1]}!” ring across the clearing.")
        elif " is now " in text or " are now " in text or "expecting kits" in text:
            lines.append(f"“{text}”")
        else:
            lines.append(text)
    return lines


def speech(report, owner, lineup, index, facts):
    group, person = lineup[index]
    voice = style(owner.all_cats.get(person["id"]))
    name = person["name"]
    turn = report["moon"] + index
    rng = Random(f"{report['id']}|{person['id']}")
    if person["role"] == "deputy":
        intro = f"{name} steps forward in the leader’s place."
    else:
        intro = (
            f"{name} lifts a tail for silence.",
            f"You crane your neck to see past a pair of ears as {name} begins.",
            f"{name} lets the whispers die away before speaking.",
            f"The moon catches the tips of {name}’s whiskers.",
            f"{name} takes a step forward, claws flexing.",
            f"A hush spreads out from the foot of the tree as {name} begins.",
        )[turn % 6]
    # A leader can pass over a public detail without undoing the news cats
    # have already passed around. Keep deliberate disclosures and requests.
    required = {d["text"] for d in report.get("disclosures", ()) if d["decision"] == "shared"}
    good = [s for s in facts if any(k in s for k in (" is now ", " are now ", "welcomed ", "expecting kits"))]
    if voice in ("quiet", "wry"):
        chosen = good[:1] if voice == "quiet" else good or facts
        facts = [s for s in facts if s in chosen or s in required or "“" in s]
    elif voice == "hostile":
        facts = sorted(facts, key=lambda s: not any(k in s.lower() for k in ("border", "patrol", "war")))
    prior = sum(style(owner.all_cats.get(s["id"])) == voice for _, s in lineup[:index])
    body = [intro]
    appeals = {row["text"] for row in report.get("facts", ())
               if row.get("group") == group and row.get("key", "").startswith("missing|")}
    mourning = any(text.endswith(" has died.") for text in facts)
    if appeals.intersection(facts):
        body.append(f"{name} draws a breath. “Before I say anything else, I need your help.”")
        facts = sorted(facts, key=lambda text: text not in appeals)
    elif not mourning and prior < len(OPEN[voice]) and (facts or voice not in ("plain", "blunt")):
        body.append(OPEN[voice][(report["moon"] + prior) % len(OPEN[voice])])
    words = speak_news(facts, voice, rng, kit_vigils(report, owner, group))
    body.extend(words)
    if words and any("medicine cats are out" in s for s in words):
        body.append(("Two medicine cats exchange a glance. One tilts an ear towards the edge of the clearing."
                     if turn % 2 else "Close by, someone murmurs, “I’ll ask when we get back.”"))
    if not facts:
        body.append({
            "quiet": "“Anything else is a matter for my Clan.” A few cats lean forward, but no more news follows.",
            "blunt": "“Nothing to report. Who’s next?”" if index + 1 < len(lineup) else "“My Clan has nothing to add.”",
            "wry": "“You’ll have to get your gossip from someone else this moon.”",
            "hostile": "“We can take care of our own affairs.” A growl answers from somewhere behind you.",
            "plain": (
                "“It’s been a quiet moon for my Clan. I hope it’s been as kind to yours.”",
                "“My Clan is well. I’ve no more to say tonight.”",
                "“For once I can let you all get back to your nests a little sooner.”",
                "“There’s nothing my Clan needs to bring before the Gathering this moon.”",
            )[(report["moon"] + prior) % 4],
        }[voice])
    if index + 1 == len(lineup):
        farewell = CLOSE["quiet"] if mourning and voice in ("wry", "hostile") else CLOSE[voice]
        body.extend([f"{name} looks from one leader to the next. No one steps forward.", farewell,
                     "Cats rise around you, stretching stiff legs. Above the scrape of paws you hear patrolmates calling to one another."])
    else:
        nxt = lineup[index + 1][1]["name"]
        if mourning:
            body.append(f"{nxt} waits for a nod from {name} before speaking.")
        else:
            body.append((
                f"“{nxt}, what news do you bring?”",
                f"{name} steps aside with a nod to {nxt}.",
                f"The tip of {nxt}’s tail flicks impatiently. At last, {name} makes room.",
                f"“I believe {nxt} wanted to speak.”",
                f"Before the murmurs have died away, {nxt} is on the move.",
            )[turn % 5])
    return "<br><br>".join(map(escape, body))


def beside(row, owner):
    friend = owner.all_cats.get(row["friend"])
    if not friend:
        return "You settle at the edge of the crowd, ears pricked."
    name = str(friend.name)
    return {
        "tail": f"{name} lays a tail over yours. For a few heartbeats, you forget how many eyes are on the clearing.",
        "paw": f"As the voices around you die down, {name} touches a paw to yours. You press back, just once.",
        "fur": f"{name} settles so close that your fur brushes. “I missed you,” comes a whisper meant for you alone.",
    }.get(row.get("touch"), f"{name} shifts over. You tuck your paws beneath you and listen together.") + row.get("aside", "")
