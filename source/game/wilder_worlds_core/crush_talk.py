from copy import deepcopy
from itertools import combinations

from dialogue.voices import disposition, temperament, upbringing
from . import social_news as news
from .hearing_jurisdiction import current_group
from .player_crushes import CAST_KEY, selected
from .young_parenthood import flirt_allowed


def local(cat, group, game):
    return (
        group is not None
        and current_group(cat, game.clan) == group
        and not cat.status.is_lost(group)
    )


def candidates(actor, other, group, registry, game):
    choices = selected(actor, registry) if actor is game.clan.your_cat else actor.relationships
    result = []
    for ident in choices:
        bond = actor.relationships.get(ident)
        if getattr(bond, "romance", 0) < 20:
            continue
        target = registry.get(ident)
        if (
            target is not None and target is not other
            and ident not in actor.mate and actor.ID not in target.mate
            and local(target, group, game) and flirt_allowed(actor, target)
        ):
            result.append(ident)
    return result


def outings(cat):
    rows = (news.history(cat) or {}).get("brook_life_events")
    return rows if isinstance(rows, list) else []


def friendly(changes, first, second):
    delta = changes.get(first, {})
    if not isinstance(delta, dict) or not isinstance(delta.get("relationships"), dict):
        return False
    bond = delta["relationships"].get(second)
    return isinstance(bond, dict) and any(
        type(bond.get(field)) in (int, float) and bond[field] > 0
        for field in ("like", "comfort")
    )


def witnessed(speaker, player, registry, game, group):
    now = news.tick(game)
    for row in reversed(outings(speaker)):
        if not isinstance(row, dict) or row.get("kind") != "Weekly activity":
            continue
        details = row.get("details")
        if not isinstance(details, dict):
            continue
        when = details.get("ww_tick")
        members = details.get("participants")
        activity = details.get("activity")
        changes = details.get("changes")
        if (
            type(when) is not int or not 0 <= now - when <= news.MAX_NEWS_AGE
            or not isinstance(activity, str) or not activity.startswith(f"planned_patrol|{when}|")
            or row.get("key") != activity + "|completed"
            or row.get("clan") != str(game.clan.name)
            or details.get("kind") not in ("border", "hunting")
            or not details.get("native_patrol") or not isinstance(changes, dict)
            or not isinstance(members, list) or not all(isinstance(i, str) for i in members)
            or speaker.ID not in members or player.ID in members
            or len(set(members)) != len(members) or row.get("involved") != members
            or row.get("knowledge_witnesses") != {"schema": 1, "ids": members}
        ):
            continue
        others = [registry.get(i) for i in members if i != speaker.ID]
        for a, b in combinations(others, 2):
            if (
                local(a, group, game) and local(b, group, game)
                and min(a.moons, b.moons) >= 12 and not a.mate and not b.mate
                and (friendly(changes, a.ID, b.ID) or friendly(changes, b.ID, a.ID))
                and row in outings(a) and row in outings(b) and flirt_allowed(a, b)
            ):
                return a.ID, b.ID, details["kind"]
    return None


def gossip(block, speaker, pair):
    first, second, duty = pair
    result = deepcopy(block)
    result["relationships"] = []
    result["cats"]["r_c:0"][CAST_KEY] = [first]
    result["cats"]["r_c:1"][CAST_KEY] = [second]
    question = {
        "wry": "Think I should leave a little more room between us next time?",
        "blunt": "I think they fancy each other. What do you reckon?",
        "quiet": "I wonder if... Oh, you'd better keep this to yourself.",
    }.get(temperament(speaker), "Do you think there's something between them?")
    if upbringing(speaker) == "kittypet":
        question = "My housefolk used to call that a date. What do you call it here?"
    result.update(
        intro=[
            f"I was out on a {duty} patrol with r_c:0 and r_c:1. Those two got on like a pair of old friends.",
            question,
        ],
        intro_choices={
            "choice1": {"text": "What did you see?", "next_scene": "where"},
            "choice2": {"text": "Maybe they're just friends.", "next_scene": "knewit"},
            "choice3": {"text": "Don't go spreading that around.", "next_scene": "madeup"},
        },
        where=["They seemed happy together. That's all.", "I was hoping you'd know more than I do."],
        knewit=["I suppose so. I hope no one's making guesses about us while we sit here."],
        madeup=["I won't. I'd hate for it to get back to either of them."],
    )
    return result


def question(block, speaker):
    first = {
        "blunt": "Do you fancy r_c:0? Go on. You can tell me.",
        "wry": "If I asked you out for a walk, would you be wishing I was r_c:0?",
        "quiet": "I've been meaning to ask... Do you like r_c:0?",
    }.get(temperament(speaker), "Can I ask you something? How do you feel about r_c:0?")
    block.update(
        intro=[first],
        intro_choices={
            "choice1": {"text": "Yes. I do.", "next_scene": "yes"},
            "choice2": {"text": "We're just friends.", "next_scene": "no"},
            "choice3": {"text": "I'd rather keep that to myself.", "next_scene": "private"},
        },
        yes=["Oh.", "[t_c kneads the ground with one paw.]", "I thought so. I was rather hoping I was wrong."],
        no=["Good! I mean... I'm glad you've got a friend.", "[t_c suddenly takes a great interest in a bit of moss.]"],
        private=["Of course. Sorry, y_c. I shouldn't have put you on the spot."],
    )


LINES = {
    "gen_crush": ["[Midway through a story, t_c trails off. Across the clearing, r_c:0 has just got up to leave.]", "Sorry. Where was I?"],
    "gen_crush1": ["[r_c:0 murmurs something to t_c. A heartbeat later they're both rolling in the dust, howling with laughter.]"],
    "gen_crush4": ["[r_c:0 brushes past. A little smile lingers on t_c's face long after the clearing empties.]"],
    "confront_crush": ["[t_c makes room beside r_c:0, then catches your eye.]", "What? There's a dry patch here. That's all."],
    "trust_crush": ["Can you keep a secret, y_c?", "I want to ask r_c:0 to go for a walk. Just the two of us.", "I've been over there three times today. All I've managed to ask is whether it's going to rain."],
    "crush_moveon": ["I think I'll stop waiting for r_c:0 to notice me.", "It'd be easier if I could get through one meal without looking up every time I hear pawsteps."],
    "gen_yourcrush": ["[t_c follows your gaze across the clearing to r_c:0.]", "Go on. I'll save your place."],
    "hater_yourcrush1": ["You might as well go and sit on r_c:0's tail. You're hardly being subtle."],
    "neurotic_yourcrush": ["You keep looking over at r_c:0. Want me to come with you?", "I can always slip away once you get talking."],
    "yourcrush_parent": ["You're hovering, little one. Is it r_c:0 you want to talk to?", "I'll be here if you need me."],
    "yourcrush_sibling1": ["[t_c bumps your shoulder.]", "If you're waiting for me to leave so you can talk to r_c:0, just say so."],
    "cool_tomedcat": ["[r_c:0 passes the den. You lose your place halfway through counting the leaves.]", "Shall we start again, y_c?"],
}


def comfortable(key, mine, trusted, hostile):
    if not mine:
        return trusted or key in (
            "gen_crush", "gen_crush1", "gen_crush4", "gen_crush5", "assertive_gen1"
        )
    if key in (
        "hater_yourcrush", "hater_yourcrush1", "gen_sh_crush_H1", "yourcrush_youshunned_J1",
        "valen_shunned_H7", "mediatormatchmaker_parent_JOL"
    ):
        return hostile
    if key == "Introspective_mentor_H14":
        return not hostile
    return trusted


def prepare(bank, speaker, player, game):
    if player is not game.clan.your_cat or speaker is player or player.dead or speaker.dead:
        return bank
    result = dict(bank)
    group = current_group(player, game.clan)
    together = local(player, group, game) and local(speaker, group, game)
    trusted = together and news.confides(speaker, player)
    hostile = disposition(speaker, player) in ("guarded", "hostile")
    registry = getattr(type(player), "all_cats", {})
    pools = {}
    for key, original in bank.items():
        rules = original.get("relationships") or ()
        if key == "rumor":
            pair = witnessed(speaker, player, registry, game, group) if trusted else None
            if pair:
                result[key] = gossip(original, speaker, pair)
            else:
                result.pop(key)
            continue
        if key == "gen_unkmur_H2":
            continue
        for rule in rules:
            origin = rule.get("cats_from")
            target = rule.get("cats_to")
            if (
                origin not in (["t_c"], ["y_c"]) or not target
                or not target[0].startswith("r_c:") or "min_romance_20" not in rule["relationship"]
            ):
                continue
            block = result[key] = deepcopy(result[key])
            role = target[0]
            if key in ("cool_you_kit_6_AJ", "valentine_focus_J3"):
                del block["cats"][role]
                block["relationships"].remove(rule)
                block["intro"] = (
                    ["Look, r_c:0, I've got a shadow!", "Can you put your paws right where I put mine, y_c?"]
                    if key == "cool_you_kit_6_AJ" else
                    ["[t_c tucks a little flower behind your ear.]", "There. Now you've got one, too."]
                )
                continue
            mine = origin == ["y_c"]
            if not together or not comfortable(key, mine, trusted, hostile):
                result.pop(key)
                break
            if mine not in pools:
                actor, other = (player, speaker) if mine else (speaker, player)
                pools[mine] = candidates(actor, other, group, registry, game)
            if not pools[mine]:
                result.pop(key)
                break
            block["cats"][role][CAST_KEY] = pools[mine]
            if key in LINES:
                block["intro"] = list(LINES[key])
            if key == "yourcrush_downbad1":
                question(block, speaker)
    return result
