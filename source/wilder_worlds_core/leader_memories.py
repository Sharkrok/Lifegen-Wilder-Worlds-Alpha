from copy import deepcopy
from html import escape, unescape
import random
import re

from .life_events import brook_record_life
from .services import optional_callback

THEMES = {
    "love": (
        "love",
        "affection",
        "friendship",
        "warmth",
        "nurtur",
        "tender",
        "gentle",
        "compassion",
        "empathy",
        "unity",
        "devotion",
    ),
    "courage": (
        "courage",
        "brav",
        "bold",
        "daring",
        "strength",
        "confidence",
        "fear",
        "protect",
        "backbone",
        "ferocity",
    ),
    "endurance": (
        "endurance",
        "endure",
        "survival",
        "resilien",
        "persist",
        "tenac",
        "resolve",
        "determination",
        "energy",
        "steadiness",
        "momentum",
        "carry on",
    ),
    "healing": ("healing", "selfless", "benevol", "mercy", "sympathy"),
    "wisdom": (
        "wisdom",
        "judgment",
        "judgement",
        "clear sight",
        "clear judgment",
        "sense",
        "instinct",
        "caution",
        "wariness",
        "vigilance",
        "patience",
        "balance",
        "perspective",
        "wit",
        "clever",
        "calculation",
        "farsight",
        "restraint",
    ),
    "loyalty": (
        "loyal",
        "duty",
        "faith",
        "honest",
        "integrity",
        "justice",
        "fairness",
        "respect",
        "trust",
        "commitment",
        "accountability",
        "mentoring",
        "leadership",
        "discipline",
    ),
    "ambition": (
        "ambition",
        "greed",
        "power",
        "authority",
        "control",
        "pride",
        "drive",
        "shaping",
        "inspiration",
        "inspiring",
        "single-minded",
    ),
    "deceit": (
        "deceit",
        "manipul",
        "cunning",
        "guile",
        "opportun",
        "silence",
        "shameless",
    ),
    "vengeance": (
        "bloodlust",
        "brutal",
        "spite",
        "wrath",
        "anger",
        "sharp claws",
        "sharp fangs",
        "ruthless",
        "aggression",
        "hunger for battle",
        "hardness",
        "disdain",
    ),
    "hope": (
        "hope",
        "happiness",
        "cheer",
        "humor",
        "curiosity",
        "adventure",
        "excitement",
        "enthusiasm",
        "dawn",
        "brighter",
        "forgive",
        "accept",
        "adapt",
        "understanding",
    ),
}
PATTERNS = {
    "love": "\\b(?:mate|mates|love|loved|loving|kit|kits|kitten|kittens|family|friend|friends|gift|affection|foster|adopt)\\b",
    "courage": "\\b(?:rescue|rescued|rescues|saved|battle|war|fight|fought|defend|defended|protect|flood|fox|badger|injured|injury)\\b",
    "endurance": "\\b(?:survived|survive|survival|injured|injury|scar|scars|illness|ill|grief|loss|exile|exiled|shunned|hardship|refuses|refused|stolen|recovery)\\b",
    "healing": "\\b(?:heal|healed|healing|herbs|medicine|rescued|rescues|saved|protect|mercy|spared)\\b",
    "wisdom": "\\b(?:mentor|mentored|apprentice|apprentices|trained|training|planned|planning|stealth|judgment|decision|trial|trials|boundary|warns|warning)\\b",
    "loyalty": "\\b(?:clan|clanmates|defend|defended|protect|duty|mentor|apprentice|warrior|secret|loyalty|trust)\\b",
    "ambition": "\\b(?:leader|deputy|command|commander|chosen|promotion|territory|raid|raiders|takes|claims|overthrown|ambition)\\b",
    "deceit": "\\b(?:fabricated|false|manipulate|manipulates|secret|secretly|stealth|denies|deception|deceit|hidden)\\b",
    "vengeance": "\\b(?:killed|murdered|murder|attack|attackers|raid|raiders|stole|stolen|steal|cruel|battle)\\b",
    "hope": "\\b(?:survived|rescued|saved|return|returned|recovery|birth|born|kit|kits|reunion|reunited|forgiven|forgives|friend|friends|gift|graduation)\\b",
}
EXPLANATIONS = {
    "love": "care for those whose lives are entrusted to you",
    "courage": "stand firm when others need your protection",
    "endurance": "carry on through loss and hardship",
    "healing": "ease suffering whenever you can",
    "wisdom": "think carefully before deciding another cat's fate",
    "loyalty": "honor the bonds and responsibilities that hold a Clan together",
    "ambition": "pursue the future you mean to shape",
    "deceit": "recognize the power of secrets and careful planning",
    "vengeance": "understand the lasting cost and power of violence",
    "hope": "believe that a better future can still be built",
}
KEY = "brook_ceremony_memories"
UNBOUND = re.compile(
    r"\b(?:m_c|r_c|n_c|p_l|c_n|lead_name|dep_name|med_name)\b|\{(?:PRONOUN|VERB)/"
)


def theme(virtue, rendered):
    value = str(virtue or "").lower()
    if not value:
        match = re.search(r"life (?:for|of) ([\w -]+)", rendered.lower())
        value = match[1].split(".")[0] if match else ""
    return next(
        (key for key, words in THEMES.items() if any(word in value for word in words)),
        None,
    )


def plain(text):
    return unescape(re.sub(r"<[^>]+>", "", str(text))).strip()


def native_memory(row, giver, owner, game):
    from scripts.events_module.text_adjust import event_text_adjust
    from .clan_relations import groups

    text = str(row.get("text", ""))
    other = owner.fetch_cat(row.get("involved")) if row.get("involved") else None

    if re.search(r"\b(?:lead_name|dep_name|med_name|n_c|p_l)\b", text):
        return None
    if re.search(r"\br_c\b|\{(?:PRONOUN|VERB)/r_c/", text) and other is None:
        return None
    clan = groups(game.clan).get(str(giver.status.get_last_living_group()), game.clan)
    text = plain(
        event_text_adjust(owner, text, main_cat=giver, random_cat=other, clan=clan)
    )
    return text if text and not UNBOUND.search(text) else None


def memories(giver, owner, game):
    if (
        giver is None
        or not giver.dead
        or giver.faded
        or (giver.history.beginning or {}).get("brook_soul_lost")
    ):
        return []
    death_moons = [
        row["moon"]
        for row in (giver.history.died_by or ())
        if isinstance(row, dict) and type(row.get("moon")) is int
    ]
    cutoff = max(death_moons) if death_moons else None
    result = []
    for row in (giver.history.beginning or {}).get("brook_life_events", ()):
        if not isinstance(row, dict):
            continue
        kind = str(row.get("kind", "")).lower()
        if any(
            word in kind
            for word in (
                "afterlife",
                "soul_lost",
                "spirit",
                "leadership_life_memory",
                "dark_forest_graduation",
            )
        ):
            continue
        actor = next(
            (
                p
                for p in row.get("participants", ())
                if str(p.get("id")) == str(giver.ID)
            ),
            None,
        )
        if actor is None or actor.get("dead") is True:
            continue
        moon = row.get("moon")
        if type(moon) is not int or moon > game.clan.age:
            continue
        if cutoff is not None and moon > cutoff:
            continue

        if actor.get("dead") is not False and (cutoff is None or moon >= cutoff):
            continue
        text = plain(row.get("text", "")).split("Participants at the time:")[0].strip()
        if text and not UNBOUND.search(text):
            result.append(
                dict(
                    text=text,
                    moon=moon,
                    kind=kind,
                    key=str(row.get("key", "life|" + str(moon) + "|" + text)),
                )
            )
    for field in ("scar_events", "died_by"):
        for index, row in enumerate(getattr(giver.history, field, ()) or ()):
            if (
                not isinstance(row, dict)
                or type(row.get("moon")) is not int
                or row["moon"] > game.clan.age
            ):
                continue
            if cutoff is not None and row["moon"] > cutoff:
                continue
            text = native_memory(row, giver, owner, game)
            if text:
                result.append(
                    dict(
                        text=text,
                        moon=row["moon"],
                        kind=field,
                        key=field + "|" + str(index),
                    )
                )
    return result


def render_life(rendered, giver, virtue, raw, leader, game, owner):
    category = theme(virtue, plain(rendered))
    if category is None:
        return rendered
    matching = [
        row
        for row in memories(giver, owner, game)
        if re.search(PATTERNS[category], row["text"], re.I)
    ]
    if not matching:
        return rendered
    if leader.history.beginning is None:
        leader.history.beginning = {}
    used = leader.history.beginning.setdefault(KEY, [])
    fresh = [row for row in matching if str(giver.ID) + "|" + row["key"] not in used]
    memory = random.choice(fresh or matching)
    identity = str(giver.ID) + "|" + memory["key"]
    if identity not in used:
        used.append(identity)
    if virtue:
        from scripts.events_module.text_adjust import leader_ceremony_text_adjust

        virtue = plain(
            leader_ceremony_text_adjust(
                owner, "[virtue]", leader, life_giver=giver, virtue=virtue
            )
        )
    else:
        virtue = category
    addition = (
        f"{giver.name} recalls a memory from their life in moon {memory['moon']}: "
        f"“{memory['text']}” “That is why I give you this life for {virtue}: {EXPLANATIONS[category]}.”"
    )
    details = dict(
        giver_id=str(giver.ID),
        virtue=virtue,
        theme=category,
        memory_key=memory["key"],
        memory_moon=memory["moon"],
        memory_text=memory["text"],
    )

    brook_record_life(
        [leader, giver],
        game.clan.age,
        game.clan.name,
        "leadership_life_memory",
        addition,
        details,
        recipients=[str(leader.ID)],
    )
    return rendered + " " + escape(addition)


def generate(cat, owner, game, native):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    history, beginning = cat.history.lead_ceremony, cat.history.beginning
    saved, rng = deepcopy(beginning), random.getstate()
    flag = switch_get_value(Switch.saved_clan)
    try:
        result = native()
        if cat.history.lead_ceremony != history or cat.history.beginning != saved:
            switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        if isinstance(beginning, dict):
            beginning.clear()
            beginning.update(saved)
        cat.history.beginning, cat.history.lead_ceremony = beginning, history
        random.setstate(rng)
        switch_set_value(Switch.saved_clan, flag)
        raise


def initial_lives(cat, game):
    callback = optional_callback(game, "native.leadership.initial_lives")
    value = callback(cat) if callback is not None else 9
    if type(value) is not int or not 1 <= value <= 9:
        raise ValueError("The ceremony life grant needs review.")
    return value
