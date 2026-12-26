"""Who waited at the entrance, and what the player can honestly tell them."""
from random import Random

from dialogue.voices import temperament
from wilder_worlds_core.camp_life import available
from wilder_worlds_core.relationship_knowledge import confided_relationship
from wilder_worlds_core.services import rank
from .gathering_evening import evening
from .state import player_group

KEY = "ww_gathering_homecoming"


def questions(player, report):
    row = (player.history.beginning or {}).get(KEY, {})
    if row.get("meeting") == report["id"]:
        return row.get("questions", [])
    return []


def outside_bonds(cat, owner, groups, home):
    """Interest in someone can motivate a question without revealing the bond."""
    mates = set(cat.mate or ())
    for ident in sorted(mates | set(cat.relationships)):
        target = owner.all_cats.get(ident)
        if not target or target.dead or target.faded:
            continue
        group = str(target.status.group_ID)
        if group == home or group not in groups or target.status.is_outsider:
            continue
        edge = cat.relationships.get(ident)
        interest = max(getattr(edge, "like", 0), getattr(edge, "romance", 0) * 2)
        if ident in mates or interest >= 24:
            yield target, 100 if ident in mates else min(90, interest)


def trusted_reason(cat, player, target, owner, game):
    # Hearing a rumour or being told by the other partner isn't mutual knowledge.
    confidence = confided_relationship(player, cat, target, owner, game)
    return bool(confidence and confidence["origin"].get("speaker") == cat.ID)


def plan(owner, game, report):
    player = game.clan.your_cat
    if not report.get("attended") or not player or player.dead or report.get("mc_id") != player.ID:
        return []
    home = player_group(report)
    if str(player.status.group_ID) != home:
        return []
    rng = Random(f"{report['id']}|{player.ID}|return")
    delegates = {i for group in report["delegations"].values() for i in group}
    if player.ID not in delegates:
        return []
    waiting, private = [], []
    for cat in owner.all_cats.values():
        if (cat.ID in delegates or cat.dead or str(cat.status.group_ID) != home
                or cat.moons < 6 or not available(cat, owner, game, home)):
            continue
        edge = cat.relationships.get(player.ID)
        trust = getattr(edge, "trust", 0)
        likes = getattr(edge, "like", 0)
        role = rank(cat)
        pupil = "apprentice" in role
        wants_rank = getattr(cat.personality, "trait", "") in ("ambitious", "bold", "bossy")
        if (pupil or role == "warrior") and likes >= 0:
            weight = 5 if pupil else 1
            if cat.mentor == player.ID or likes >= 25 or wants_rank:
                weight += 4
            if temperament(cat) == "quiet" and likes < 15:
                weight *= .4
            waiting.append((cat, weight, wants_rank))
        if trust < 0 or likes < 0:
            continue
        for target, weight in outside_bonds(cat, owner, report["delegations"], home):
            private.append((cat, target, trust, weight + max(0, trust)))

    rows = []
    if private and rng.random() < .65:
        cat, friend, trust, _ = rng.choices(private, weights=[p[-1] for p in private])[0]
        known = trusted_reason(cat, player, friend, owner, game)
        row = dict(speaker=cat.ID, subject=friend.ID, trusted=trust >= 30, known=known)
        row["there"] = friend.ID in delegates
        row["near"] = friend.ID in evening(player, report).get("nearby", [])
        row["talked"] = any(set(e.get("ids", [])) == {player.ID, friend.ID} for e in report.get("social", ()))
        if known and row["there"] and (row["near"] or row["talked"]):
            row["impression"] = {
                "quiet": "They sat quite still, but their ears kept turning towards our Clan.",
                "blunt": "They looked wide awake. You should’ve seen their whiskers twitch whenever a leader paused for breath.",
                "wry": "They looked well to me. I caught them trying not to laugh during the speeches.",
                "plain": "They seemed all right. They were grooming their chest when the leaders called for silence.",
            }[temperament(friend)]
        rows.append(row)
        waiting = [w for w in waiting if w[0] is not cat]
    if waiting and rng.random() < (.78 if any("apprentice" in rank(w[0]) for w in waiting) else .38):
        cat, _, wants_rank = rng.choices(waiting, weights=[w[1] for w in waiting])[0]
        rows.insert(0, dict(speaker=cat.ID, ambitious=wants_rank, mentor=cat.mentor == player.ID, pupil="apprentice" in rank(cat)))
    return rows


def greeting(row, cat, target):
    voice = temperament(cat)
    name = str(cat.name)
    if target:
        friend = str(target.name)
        lead = f"Once the other cats have passed, {name} draws you aside."
        if row["known"]:
            words = {
                "blunt": f"“Did you see {friend}? Tell me straight. Did they look all right?”",
                "quiet": f"“You remember what I told you about {friend}? I’ve been worrying. How did they look?”",
                "wry": f"“I lasted all of three heartbeats before asking, didn’t I? Did you see {friend}? How are they?”",
                "plain": f"“You know why I couldn’t ask in front of everyone. Was {friend} there? Did they seem all right?”",
            }[voice]
        else:
            words = {
                "quiet": f"“Can I ask you something? Was {friend} there tonight?”",
                "wry": f"“Before you tell me which leader talked the longest… did you happen to see {friend}?”",
                "blunt": f"“Did {friend} come to the Gathering?”",
                "plain": f"“I was wondering if you saw {friend} among the other cats tonight.”",
            }[voice]
        return lead + " " + words
    if row["ambitious"]:
        return f"{name} falls into step beside you. “Who spoke for the other Clans? Did any of the deputies get a turn?”"
    if row["pupil"] and row.get("mentor"):
        return f"{name} bounds up to you. “You’re back! Did you see any of the other apprentices? Do you think I could go with you next time?”"
    if row["pupil"]:
        return {
            "quiet": f"{name} waits until the others stop clamouring for news. “I tried to stay awake. Did I miss anything?”",
            "wry": f"{name} springs out of the shadows. “I’m on guard duty. Nobody gets past without telling me what happened!”",
            "blunt": f"“Well? What happened?” {name} is at your shoulder before you’ve even shaken the burrs from your coat.",
            "plain": f"{name} skips alongside you. “Was it crowded? Who did you sit with? Oh, start at the beginning!”",
        }[voice]
    return {
        "wry": f"“I saved you a place in the den.” {name} grins. “Right beside me, so I’ll hear everything first.”",
        "quiet": f"{name} lifts a sleepy head as you pass. “I was hoping I’d catch you. How did it go?”",
        "blunt": f"{name} pushes through the returning cats. “What did the other Clans have to say for themselves?”",
        "plain": f"There’s fresh moss caught in {name}’s whiskers. “I kept an ear out for you. What news did you bring back?”",
    }[voice]


def why(row, cat, target):
    voice = temperament(cat)
    if row["known"]:
        return "“I know I can trust you. I just wish I could have seen for myself.”"
    if row["trusted"]:
        if target.ID in (cat.mate or ()):
            return "“I miss them. Some nights I think about going to the border just to hear their voice. Please keep that between us.”"
        return ("“We got to be friends. I know, I should’ve told you sooner.”" if voice == "blunt" else
                "“We used to talk whenever we got the chance. I’d like to know if they’re all right. I trust you to keep that quiet.”")
    return {
        "quiet": "“No reason. I was just wondering.” Their eyes drop to the ground.",
        "blunt": "“Can’t I be curious?”",
        "wry": "“We had a bet about who could catch the fattest mouse.” A whisker twitches. “What? We might have.”",
        "plain": "“Oh, I thought I heard someone mention them. That’s all.”",
    }[voice]


def reply(row, cat, target, report):
    if target:
        if not row["there"]:
            return f"“I didn’t see {target.name} there.” {cat.name} looks past you, as if another cat might have a different answer."
        if row["known"]:
            if row.get("impression"):
                where = "We spoke for a bit." if row["talked"] else "I sat quite close to them."
                return f"“{where} {row['impression']}” {cat.name} lets out a long breath."
            if row["near"]:
                return "“I sat a few tail-lengths away. I didn’t get a good look at them before we left.”"
            if row["talked"]:
                return "“We spoke for a bit. I wish I’d known you were worried. I’d have asked how they were.”"
            return "“I only saw them from across the clearing. I couldn’t tell you much more than that.”"
        return f"“Yes, {target.name} was there.” You catch the faintest purr before {cat.name} turns away."
    if row.get("mentor") and not row["ambitious"]:
        number = sum("apprentice" in c["role"] for g, cats in report["attendance"].items()
                     if g != player_group(report) for c in cats)
        detail = ("There were apprentices there." if number > 1 else "I saw one apprentice from another Clan."
                  if number else "I didn’t see any apprentices from the other Clans.")
        return f"“{detail} We’ll see about next time.” {cat.name} bounds away to tell the others."
    if row["ambitious"]:
        from .gathering_evening import speakers
        deputies = [c["name"] for _, c in speakers(report) if c["role"] == "deputy"]
        if deputies:
            return f"“{deputies[0]} spoke for their Clan.” {cat.name} pricks both ears. “And did the other leaders listen?”"
        return f"“I didn’t hear a deputy speak for their Clan tonight.” {cat.name} looks disappointed."
    from wilder_worlds_core.gathering_privacy import visible_facts
    news = next((f["text"] for f in visible_facts(report)
                 if f["group"] != player_group(report) and f.get("key", "").split("|")[0] in ("rank", "litter", "death")), None)
    if news:
        return f"You tell {cat.name} what you heard. “{news.rstrip('.')}.” " + (
            "You sit quietly together for a while." if "died" in news else "By the time you finish, a few more cats have edged closer.")
    return f"You describe the crowd beneath the Great Oak. {cat.name} settles down beside you, eager to hear the rest."
