from hashlib import sha256


_MAIN_SAVES = ("m_c", "r_c")
_OTHER_SAVES = ("r_c", "m_c")
_SHORT_ROLES = {
    "bch_injury_waterinlungs_anyapp1": ("11ff8938a973fc6c74f2", _OTHER_SAVES),
    "bch_injury_clawwound_anycamp1kit1": ("06e8ff9ea6fd29f48168", _OTHER_SAVES),
    "bch_injury_clawwound_anypelicankit1": ("6eaf9d5e672c063cc5d1", _OTHER_SAVES),
    "dst_injury_bitewound_anymultiagestatustraitnotfighterothercat1": (
        "ec482c70ec32861bd7ac",
        _MAIN_SAVES,
    ),
    "dst_injury_dingolackfighter1": ("59d57c854e628adb25b6", _MAIN_SAVES),
    "fst_injury_burn_greenleafmultiage1": ("71083e03814930487261", _MAIN_SAVES),
    "multi_injury_anykithawk1": ("3e864db52ba7cbb30c63", _OTHER_SAVES),
    "gen_injury_bruises_anymultiagestatustraitfighter4": (
        "366e6e2c065508476601",
        _MAIN_SAVES,
    ),
    "gen_injury_bruises_anymultiagestatustraitfighter5": (
        "ccf78b38d7218096b4eb",
        _MAIN_SAVES,
    ),
    "gen_injury_scrapes_anymultiagestatustraitfighter3": (
        "1cbb5fca5ac864b1285b",
        _MAIN_SAVES,
    ),
    "gen_injury_bitewound_anymultiagestatustraitnotfighterothercat1": (
        "2d7ef7b0b48f40e73c76",
        _MAIN_SAVES,
    ),
    "gen_injury_brokenbone_anymultiagestatustraitnotfighterothercat1": (
        "fd4e771ce9a3b9b9b4bb",
        _MAIN_SAVES,
    ),
    "gen_injury_clawwound_anymultiagestatustraitnotfighterothercat1": (
        "38c31d34569a1c658d23",
        _MAIN_SAVES,
    ),
    "gen_injury_war_minorinjury_senseskill": ("bffb12582b0875172ac1", _MAIN_SAVES),
    "gen_injury_war_minorinjury_romance": ("f28eef6fab27691357db", _MAIN_SAVES),
    "gen_injury_war_battleinjury_romance": ("737743e804f1d52fba63", _MAIN_SAVES),
    "gen_injury_war_minorinjury_parentchild": ("7d84969b2c92d78f4e1f", _OTHER_SAVES),
    "gen_injury_war_minorbattle_childparent": ("0235f0e66703c568b414", _MAIN_SAVES),
    "gen_injury_war_minorinjury_mates": ("23b71a714476198a6b41", _MAIN_SAVES),
    "multi_misc_any_adultsavingkitapprentice1": ("752cf8d891f0193670dd", _OTHER_SAVES),
    "mtn_new_cat_cliffrescue": ("d2445112108195d7635f", ("m_c", "n_c:0")),
    "pln_new_cat_lost_kittypet1": ("b4097482d320cb08eeb8", ("m_c", "n_c:0")),
    "gen_death_drown_anylead1": ("511b391f868e1cfb6b3c", _MAIN_SAVES),
    "gen_death_snake_anylead2": ("6a884447a26e8cabc593", _MAIN_SAVES),
}
ENEMY_NAME = "WWRESCUEDWARRIOR"
_ENEMY_SCENES = {
    "bch_injury_war_savedenemy1": (
        "04ac44eb28ca9e55575d",
        f"A wave nearly sweeps {ENEMY_NAME}, a warrior of o_c_n, away during a shoreside battle. "
        "Despite {PRONOUN/m_c/poss} injuries, m_c dives in and pulls the warrior back to the beach.",
    ),
    "gen_injury_war_cliffsaved": (
        "1358b3e579b6fd005309",
        f"{ENEMY_NAME} of o_c_n slips at the cliff edge during a border skirmish. "
        "Despite {PRONOUN/m_c/poss} battle injuries, m_c pulls the warrior back to safety.",
    ),
    "gen_injury_war_predatorsaved": (
        "c2a52d68975cfc3a7787",
        f"A predator corners {ENEMY_NAME} of o_c_n. m_c acts without thinking and drives it off, saving the warrior.",
    ),
}


def _reviewed(table, event):
    entry = table.get(event.event_id)
    if (
        entry is not None
        and sha256(event.text_template.encode("utf-8")).hexdigest()[:20] == entry[0]
    ):
        return entry[1]
    return None


_REVIEWED_FIRE_RESCUES = {
    "dst_injury_flame_anymultiage1": ("1d64c75be9026f082d52", ("m_c", "r_c")),
    "fst_injury_burn_greenleafmultiage1": ("bd7b493eda50177a7d7f", ("m_c", "r_c")),
}


def short_roles(event):
    return _reviewed(_REVIEWED_FIRE_RESCUES, event) or _reviewed(_SHORT_ROLES, event)


def enemy_scene(event):
    return _reviewed(_ENEMY_SCENES, event)


_PATROL_ROLES = {
    "bch_hunt_eagleswim1": {
        "a23e87cea84185846dfd": (("patrol", "r_c"),),
    },
    "pln_bord_glnllf_apprenticetunnel1": {
        "dae187a1351fe37fd288": (("patrol", "app1"),),
        "266f20dc965e6028ecc9": (("patrol", "app1"),),
        "71e9d96df10b41d15828": (),
    },
    "gen_bord_dislike": {
        "d6b7209bc6f1728084a5": (("p_l", "r_c"),),
    },
    "gen_bord_dislike2": {
        "9c7932772b308f84ce6e": (("p_l", "r_c"),),
    },
    "pln_train_stuck1": {
        "9479cd60bf97d482df26": (("patrol", "r_c"),),
        "4739586bb9c1cf381a5f": (("p_l", "r_c"),),
    },
    "pln_train_stuck2": {
        "4739586bb9c1cf381a5f": (("p_l", "r_c"),),
    },
    "gen_bord_elder_rescue1": {
        "fc7c08451cd51031d27c": (("p_l", "n_c:0"), ("r_c", "n_c:0")),
        "d137abdb2a8883a0c66c": (("s_c", "n_c:0"),),
        "66f95f933f1c4ee6b020": (),
        "9b3535d0e8b3107d17e0": (),
    },
    "gen_bord_elder_rescuewelcoming1": {
        "92ee5788b39f07593081": (("p_l", "n_c:0"), ("r_c", "n_c:0")),
        "d48f4560a80d18809939": (("s_c", "n_c:0"),),
        "737d0d4e86775e233bd9": (),
        "7f894a0798573670c33b": (),
    },
}


def patrol_roles(patrol_id, text):
    outcomes = _PATROL_ROLES.get(patrol_id)
    return (
        outcomes.get(sha256(text.encode("utf-8")).hexdigest()[:20])
        if outcomes is not None
        else None
    )


def brook_rescue_pairs(text, mapping):
    import re

    text = str(text)
    text = re.sub("\\{PRONOUN/([^/}]+)/[^}]+\\}", "\\1", text)
    text = re.sub("\\{VERB/([^/}]+)/([^/}]+)/([^/}]+)\\}", "\\3", text)
    safe = {}
    for key, cat in mapping.items():
        if cat is not None and hasattr(cat, "ID") and hasattr(cat, "name"):
            safe[str(key)] = cat
    for key, cat in list(safe.items()):
        name = str(cat.name)
        if name and len({c.ID for c in safe.values() if str(c.name) == name}) == 1:
            text = re.sub("(?<!\\w)" + re.escape(name) + "(?!\\w)", key, text)
    keys = sorted(safe, key=len, reverse=True)
    if not keys:
        return []
    token = "(?:" + "|".join((re.escape(k) for k in keys)) + ")"
    patterns = [
        "("
        + token
        + ")\\s+(?:bravely |valiantly |successfully |luckily )?(?:saves?|saved|rescues?|rescued|spares?|spared)\\s+("
        + token
        + ")",
        "(" + token + ")[^.!?]{0,100}?saving\\s+(" + token + ")\\s*(?:\\x27s)?\\s+life",
        "("
        + token
        + ")\\s+(?:pulls?|pulled|drags?|dragged|hauls?|hauled)\\s+("
        + token
        + ")\\s+(?:out of|away from|from)\\s+(?:the )?(?:river|water|predator|fox|badger|hawk|eagle|danger|fire)",
    ]
    patterns.extend(
        [
            "(" + token + ")\\s+(?:had|has) to save\\s+(" + token + ")\\b",
            "("
            + token
            + ")\\s+was part of the patrol that saved\\s+("
            + token
            + ")\\b",
            "("
            + token
            + ")\\s+(?:saw|finds?|found|spots?|spotted)\\s+("
            + token
            + ")\\s+being attacked[^.!?]*[.!?]?\\s*(?:(?:he|she|they)\\s+)?(?:helps?|helped)\\s+"
            + token
            + "\\s+escape\\b",
            "(" + token + ")\\s+helps?\\s+(" + token + ")\\s+escape\\b",
            "(" + token + ")\\s+helped\\s+(" + token + ")\\s+escape\\b",
            "("
            + token
            + ")[^.!?]{0,100}?saving the life of\\s+(?:a |an |the )?(?:\\w+Clan\\s+)?(?:warrior\\s+)?("
            + token
            + ")\\b",
            "("
            + token
            + ")\\s+(?:pulls?|pulled|drags?|dragged|hauls?|hauled)\\s+("
            + token
            + ")\\s+(?:out of|away from|from)\\s+(?:a |an |the |pack of )*(?:dogs?|foxes|badgers|hawks|eagles)\\b",
        ]
    )
    pairs = []
    if not re.search(
        "\\b(?:life|death|dying|drowning|dogs?|hawks?|eagles?|fox(?:es)?|badgers?|boars?|wolves|cougars?|snakes?|predators?|battle|fight|attack\\w*|danger|river|water|fire|kill\\w*|injur\\w*)\\b",
        text,
        re.I,
    ):
        return []
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.I):
            clause = re.split("[.!?]", text[: match.start()])[-1] + match.group(0)
            if not re.search(
                "\\b(?:could|would|might|tries to|trying to|attempts to|fails to|failed to|unable to|story about)\\b",
                clause,
                re.I,
            ):
                pairs.append((safe[match[1]], safe[match[2]]))
    for match in re.finditer(
        "("
        + token
        + ")\\s+was (?:rescued|saved)\\s+from[^.!?]{0,65}?\\bby\\s+("
        + token
        + ")\\b",
        text,
        re.I,
    ):
        pairs.append((safe[match[2]], safe[match[1]]))
    group = re.search(
        "("
        + token
        + ")\\s+(?:valiantly |bravely )?(?:rescues?|saved|saves)\\s+(?:the entire|the rest of the) patrol",
        text,
        re.I,
    )
    if group:
        rescuer = safe[group[1]]
        patrol = [c for k, c in safe.items() if k.startswith("brook_patrol_")] or list(
            safe.values()
        )
        pairs.extend(((rescuer, c) for c in patrol if c.ID != rescuer.ID))
    saved = re.search(
        "(?:the rest of the|the entire|the) patrol (?:needs? to |have to |had to |to )?(?:rescues?|rescuing|save[sd]?)\\s+(?:("
        + token
        + ")|their annoying Clanmate)",
        text,
        re.I,
    )
    if saved:
        victim = safe.get(saved[1]) if saved[1] else safe.get("s_c")
        patrol = [c for k, c in safe.items() if k.startswith("brook_patrol_")] or list(
            safe.values()
        )
        if victim:
            pairs.extend(((c, victim) for c in patrol if c.ID != victim.ID))
    shove = re.search("(" + token + ")\\s+shoving them both out of the way", text, re.I)
    if shove and "r_c" in safe:
        pairs.append((safe[shove[1]], safe["r_c"]))
    rallied = re.search(
        "(" + token + ") rallies the patrol to drive the dog away", text, re.I
    )
    if rallied and re.search("grateful for the rescue", text, re.I):
        heroes = [c for k, c in safe.items() if k.startswith("brook_patrol_")]
        if heroes:
            victims = [
                c
                for c in safe.values()
                if str(c.status.group_ID) != str(heroes[0].status.group_ID)
            ]
            pairs.extend(((hero, victim) for hero in heroes for victim in victims))
    return list({(a.ID, b.ID): (a, b) for a, b in pairs if a.ID != b.ID}.values())
