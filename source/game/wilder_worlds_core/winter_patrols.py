CONTRACTS = {
    "bch_hunt_leafbaresnowstorm1": "5d8d4c3a09a1eaabdf7f5c9ef18f9237e9a897787e8b327129fb9d992a587ae8",
    "bch_hunt_leafbaresnowstorm2": "e0cf7f7ad00a05d01ea6dc9599ee64e7e13b297d29e34abd447363e6302cda71",
    "bch_hunt_leafbaresnowstorm3": "f3822612ef8e7598f14514d4dcfda40cbd7e7e70f077e3f574f6634dd0438c67",
    "fst_hunt_leafbare_snowstorm1": "6e539c039b7eea795026f15a36d3cc1216dbcc8e0651799b68f51959c8f91aec",
    "fst_hunt_leafbare_snowstorm2": "ac15cf14ef88eec9de62c815bc1d21bf3a618fb814ec268a48019a2b67025576",
    "fst_hunt_leafbare_snowstorm3": "8155748a4f1d89d2b5ef5376d81810b85464d9d4d376732023669050d16f7b49",
    "mtn_hunt_leaf-fall_snowstorm1": "e91e00d825d1fb11f1ad11e51674efbabee8933500174ea54444e0161b77546e",
    "mtn_hunt_leaf-fall_snowstorm2": "3cd582b3e1fd66cd0160cbb034e2a0d92c3cdf7cfbe59d497502bd9a5dc3baeb",
    "mtn_hunt_leaf-fall_snowstorm3": "16e7b1a3f2659044f50f386ca99f06d291e8a19f95813c670e5b56bc8340658b",
    "mtn_hunt_leafbare_snowstorm1": "c2cc39f927f1bda7ff6cd9311b39dcd455eabe686776486a913475002971476c",
    "mtn_hunt_leafbare_snowstorm2": "ec3aea4880cc792e167e9a0e78bae29f60b9f0663f0773e3afb84edd04e87ae1",
    "mtn_hunt_leafbare_snowstorm3": "315c6cdeefd6a5ff97947a5401e0ded7dc5e013ec01758393ce1edb4194dd5d9",
    "mtn_hunt_newleaf_snowstorm1": "73162bb961a1de6c69556f0dc187bc8576c691a179f4e675f75b363857e298cf",
    "mtn_hunt_newleaf_snowstorm2": "be2cff232834123125db88ac184be78a61e13abf8818c1f7f4d99d699f4e439f",
    "mtn_hunt_newleaf_snowstorm3": "aa0367cc2eef2b5a10115cf2ecc7a7844e0b36fbabaa56a12e94692c9bafa4cb",
    "pln_hunt_leafbare_snowstorm1": "5bb24026a0c611bae6b6bcbdd6b48c3b451c4202a6b821e79ada6327bb6b4bbf",
    "pln_hunt_leafbare_snowstorm2": "fd6c1e55cc19090f73d63845b13b81adaf5be88db4f6cc8535248d2ccdc12649",
    "pln_hunt_leafbare_snowstorm3": "d62318d1be25a9e1fdaa02e5881f78030770a115e8d7f029f2e38ee2440c2c0c",
    "wtlnd_hunt_leafbaresnowstorm1": "1764a9968e3db2dbd342e3438ecaa54b0a91706b68a5b5a295a17e591c6cb5c4",
    "wtlnd_hunt_leafbaresnowstorm2": "8e4617d9ed828c78ed889140d5bd1588b189722391491fce2c0c99e116cf6b24",
    "wtlnd_hunt_leafbaresnowstorm3": "46a7baa7ef316a0fd7a05390367265deeb0b4fb20d9bf84fffcd63469f18e40b",
}

FATAL = {
    "fst_hunt_leafbare_snowstorm3": {
        "text": "The blizzard overwhelms the hunting patrol. When r_c becomes "
        "unsteady, the others crowd around {PRONOUN/r_c/object} to share "
        "warmth and try to help {PRONOUN/r_c/object} home. Despite their "
        "efforts, r_c loses consciousness and dies before they can reach "
        "camp.",
        "death": "m_c died from exposure during a blizzard on a hunting trip.",
    },
    "mtn_hunt_leafbare_snowstorm2": {
        "text": "The blizzard swallows the route home. r_c finds cover on the "
        "sheltered side of a rocky outcrop, but the prolonged cold leaves "
        "{PRONOUN/r_c/object} unable to move on. {PRONOUN/r_c/subject/CAP} "
        "{VERB/r_c/lose/loses} consciousness and {VERB/r_c/die/dies} "
        "before reaching camp.",
        "death": "m_c died from exposure during a blizzard on a hunting trip.",
    },
    "mtn_hunt_leafbare_snowstorm3": {
        "text": "The blizzard overwhelms the hunting patrol. When r_c becomes "
        "unsteady, the others crowd around {PRONOUN/r_c/object} to share "
        "warmth and try to help {PRONOUN/r_c/object} home. Despite their "
        "efforts, r_c loses consciousness and dies before they can reach "
        "camp.",
        "death": "m_c died from exposure during a blizzard on a hunting trip.",
    },
    "pln_hunt_leafbare_snowstorm3": {
        "text": "The blizzard overwhelms the hunting patrol. When r_c becomes "
        "unsteady, the others crowd around {PRONOUN/r_c/object} to share "
        "warmth and try to help {PRONOUN/r_c/object} home. Despite their "
        "efforts, r_c loses consciousness and dies before they can reach "
        "camp.",
        "death": "m_c died from exposure during a blizzard on a hunting trip.",
    },
    "wtlnd_hunt_leafbaresnowstorm3": {
        "text": "The blizzard overwhelms the hunting patrol. When r_c becomes "
        "unsteady, the others crowd around {PRONOUN/r_c/object} to share "
        "warmth and try to help {PRONOUN/r_c/object} home. Despite their "
        "efforts, r_c loses consciousness and dies before they can reach "
        "camp.",
        "death": "m_c died from exposure during a blizzard on a hunting trip.",
    },
}


def permits(patrol, outcome, owner, game, choices):

    from . import tunnel_ecology

    if not tunnel_ecology.permits(patrol, outcome, owner, game, choices):
        return False
    event = patrol.patrol_event
    identifier = event.patrol_id
    from . import winter_encounters

    if identifier in winter_encounters.REVIEWED:
        return winter_encounters.permits(patrol, outcome, owner, game, choices)
    from . import winter_rescues

    if identifier in winter_rescues.REVIEWED:
        return winter_rescues.permits(patrol, outcome, owner, game, choices)
    from . import field_winter

    if identifier in field_winter.REVIEWED:
        return field_winter.permits(patrol, outcome, owner, game, choices)
    if identifier in TUNNELS:
        return tunnel_permits(patrol, outcome, owner, game, choices)
    if identifier in SEARCHES:
        return search_permits(patrol, outcome, owner, game, choices)
    if identifier in HERBS:
        return herb_permits(patrol, outcome, owner, game, choices)
    if identifier not in CONTRACTS or not (outcome.dead_cats or outcome.murder):
        return True
    expected = FATAL.get(identifier)
    if (
        expected is None
        or choices.contract(choices._authored_event(event)) != CONTRACTS[identifier]
        or outcome.text != expected["text"]
        or outcome.history_death != expected["death"]
        or outcome.dead_cats != ["r_c"]
        or outcome.murder
        or outcome.injury
        or outcome.lost_cats
    ):
        return False
    patient = patrol.random_cat
    leader = patrol.patrol_leader
    if any(
        cat is None
        or cat not in patrol.patrol_cats
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
        for cat in (leader, patient)
    ):
        return False
    from .ground_conditions import evidence

    value = evidence("snow", leader, game)
    return value is not None and any(
        row["name"] == "Great Blizzard" and row["phase"] >= 2
        for row in value["conditions"]["sources"]
    )


RESCUES = {
    "fst_hunt_leafbare_kingfisher_storylorehunterclimberteacherlocked1": {
        "text": "app1 misjudges a pounce from "
        "the bank and splashes into "
        "the shallows. p_l steadies "
        "{PRONOUN/app1/object} from "
        "firm ground while "
        "{PRONOUN/app1/subject} "
        "{VERB/app1/scramble/scrambles} "
        "out. The apprentice is "
        "shivering, so the group "
        "returns promptly to camp for "
        "drying, warmth and care.",
        "death": "m_c died from complications "
        "of cold exposure after a "
        "fall into a stream.",
        "scar": "m_c was scarred by cold exposure after a fall into a stream.",
        "contract": "df8d635315d883b8e89c40531f1b7bdaabbf56570f5470abe0b6d87729f2759f",
    },
    "wtlnd_hunt_leafbare_kingfisher_storylorehunterclimberteacherlocked1": {
        "text": "app1 misjudges a pounce "
        "from the bank and splashes "
        "into the shallows. p_l "
        "steadies "
        "{PRONOUN/app1/object} from "
        "firm ground while "
        "{PRONOUN/app1/subject} "
        "{VERB/app1/scramble/scrambles} "
        "out. The apprentice is "
        "shivering, so the group "
        "returns promptly to camp "
        "for drying, warmth and "
        "care.",
        "death": "m_c died from "
        "complications of cold "
        "exposure after a fall "
        "into a stream.",
        "scar": "m_c was scarred by cold exposure after a fall into a stream.",
        "contract": "1a421084760f0e1301ad42935904e1ee45966f55b889f2971fdc0b7138116cac",
    },
}


def acquire(outcome, patrol, cat, name, *, lethal, potential_scars, choices, game=None):

    event = patrol.patrol_event
    from . import winter_encounters

    if event.patrol_id in winter_encounters.REVIEWED:
        return winter_encounters.acquire(
            outcome,
            patrol,
            cat,
            name,
            lethal=lethal,
            potential_scars=potential_scars,
            choices=choices,
            game=game,
        )
    from . import winter_rescues

    if event.patrol_id in winter_rescues.REVIEWED:
        return winter_rescues.acquire(
            outcome,
            patrol,
            cat,
            name,
            lethal=lethal,
            potential_scars=potential_scars,
            choices=choices,
            game=game,
        )
    from . import field_winter

    if event.patrol_id in field_winter.REVIEWED and name in ("shivering", "frostbite"):
        return field_winter.acquire(
            outcome,
            patrol,
            cat,
            name,
            lethal=lethal,
            potential_scars=potential_scars,
            choices=choices,
            game=game,
        )
    if (
        event.patrol_id in TUNNELS
        and name == "shivering"
        and getattr(game, "_ww_weekly_health_enabled", False)
    ):
        from scripts.cat.cats import Cat

        rule = TUNNELS[event.patrol_id]["rules"].get(herb_signature(outcome))
        if (
            rule is not None
            and rule["care"]
            and cat in patrol.patrol_cats
            and tunnel_permits(patrol, outcome, Cat, game, choices)
        ):
            before = cat.injuries.get(name)
            result = cat.get_injured(
                name,
                lethal=lethal,
                potential_scars=potential_scars,
                allow_additional=False,
            )
            from .cold_recovery import record
            from .ground_conditions import snapshot
            from .hearing_jurisdiction import current_group

            record(
                cat,
                game,
                event.patrol_id,
                before,
                snapshot(game, current_group(cat, game.clan), cat),
            )
            return result
    spec = SEARCHES.get(event.patrol_id)
    if (
        spec is not None
        and spec["cold"]
        and name == "shivering"
        and cat is patrol.random_cat
    ):
        from scripts.cat.cats import Cat

        if search_permits(patrol, outcome, Cat, game, choices):
            before = cat.injuries.get(name)
            result = cat.get_injured(
                name,
                lethal=lethal,
                potential_scars=potential_scars,
                allow_additional=False,
            )
            from .cold_recovery import record
            from .ground_conditions import snapshot
            from .hearing_jurisdiction import current_group

            record(
                cat,
                game,
                event.patrol_id,
                before,
                snapshot(game, current_group(cat, game.clan), cat),
            )
            return result
    if (
        event.patrol_id in HERBS
        and name in ("shivering", "frostbite")
        and getattr(game, "_ww_weekly_health_enabled", False)
    ):
        from scripts.cat.cats import Cat

        if herb_permits(patrol, outcome, Cat, game, choices):
            before = cat.injuries.get(name)
            result = cat.get_injured(
                name,
                lethal=lethal,
                potential_scars=potential_scars,
                allow_additional=False,
            )
            if name == "shivering":
                from .cold_recovery import record
                from .ground_conditions import snapshot
                from .hearing_jurisdiction import current_group

                record(
                    cat,
                    game,
                    event.patrol_id,
                    before,
                    snapshot(game, current_group(cat, game.clan), cat),
                )
            return result
    scene = RESCUES.get(event.patrol_id)
    pupils = getattr(patrol, "patrol_apprentices", ())
    leader = getattr(patrol, "patrol_leader", None)
    if (
        scene is not None
        and name == "shivering"
        and pupils
        and cat is pupils[0]
        and cat in patrol.patrol_cats
        and leader in patrol.patrol_cats
        and not cat.dead
        and not leader.dead
        and outcome.text == scene["text"]
        and outcome.history_death == scene["death"]
        and outcome.history_scar == scene["scar"]
        and outcome.injury == [dict(cats=["app1"], injuries=["shivering"])]
        and choices.contract(choices._authored_event(event)) == scene["contract"]
    ):
        before = getattr(cat, "injuries", {}).get(name)
        result = cat.get_injured(
            name, lethal=lethal, potential_scars=potential_scars, allow_additional=False
        )
        if getattr(game, "_ww_weekly_health_enabled", False):
            from .cold_recovery import record
            from .ground_conditions import snapshot
            from .hearing_jurisdiction import current_group

            record(
                cat,
                game,
                event.patrol_id,
                before,
                snapshot(game, current_group(cat, game.clan), cat),
            )
        return result
    return cat.get_injured(name, lethal=lethal, potential_scars=potential_scars)


def herb_signature(outcome):
    from hashlib import sha256
    import json

    values = [
        outcome.text,
        outcome.injury,
        outcome.dead_cats,
        outcome.lost_cats,
        outcome.murder,
        outcome.history_death,
        outcome.history_scar,
        outcome.relationship_effects,
    ]
    return sha256(
        json.dumps(values, sort_keys=True, ensure_ascii=True).encode()
    ).hexdigest()


def herb_permits(patrol, outcome, owner, game, choices):

    if not (outcome.injury or outcome.dead_cats or outcome.lost_cats or outcome.murder):
        return True
    spec = HERBS[patrol.patrol_event.patrol_id]
    if (
        choices.contract(choices._authored_event(patrol.patrol_event))
        != spec["contract"]
    ):
        return False
    rule = spec["rules"].get(herb_signature(outcome))
    if rule is None:
        return False
    leader = patrol.patrol_leader
    pupils = getattr(patrol, "patrol_apprentices", ())
    roles = {
        "p_l": [leader],
        "r_c": [patrol.random_cat],
        "app1": list(pupils[:1]),
        "patrol": list(patrol.patrol_cats),
    }
    targets = set(outcome.dead_cats)
    for block in outcome.injury:
        targets.update(block["cats"])
    if any(role not in roles or not roles[role] for role in targets):
        return False
    cats = [leader] + [cat for role in targets for cat in roles[role]]
    if any(
        cat is None
        or cat not in patrol.patrol_cats
        or cat.dead
        or getattr(cat, "faded", False)
        or owner.all_cats.get(str(cat.ID)) is not cat
        for cat in cats
    ):
        return False
    from .hearing_jurisdiction import current_group

    group = current_group(leader, game.clan)
    if group is None or any(current_group(cat, game.clan) != group for cat in cats):
        return False
    if spec["mentor"] and (
        not pupils or str(getattr(pupils[0], "mentor", None)) != str(leader.ID)
    ):
        return False
    if rule == "fall":
        return True
    from .ground_conditions import evidence

    value = evidence("ice" if rule == "ice" else "snow", leader, game)
    return value is not None and (
        rule == "ice"
        or any(
            row["name"] == "Great Blizzard" and row["phase"] >= 2
            for row in value["conditions"]["sources"]
        )
    )


def search_allowed(event, patrol, owner, game, choices):

    spec = SEARCHES.get(event.patrol_id)
    if spec is None:
        return True
    if choices.contract(choices._authored_event(event)) != spec["contract"]:
        return False
    leader, patient = patrol.patrol_leader, patrol.random_cat
    if (
        leader is patient
        or leader not in patrol.patrol_cats
        or patient not in patrol.patrol_cats
    ):
        return False
    if any(
        cat is None
        or cat.dead
        or getattr(cat, "faded", False)
        or owner.all_cats.get(str(cat.ID)) is not cat
        for cat in patrol.patrol_cats
    ):
        return False
    from .hearing_jurisdiction import current_group

    group = current_group(leader, game.clan)
    if group is None or any(
        current_group(cat, game.clan) != group for cat in patrol.patrol_cats
    ):
        return False
    if spec["weather"] is None:
        return True
    from .ground_conditions import evidence

    return evidence(spec["weather"], leader, game) is not None


def search_permits(patrol, outcome, owner, game, choices):

    if not (outcome.injury or outcome.dead_cats or outcome.lost_cats or outcome.murder):
        return True
    spec = SEARCHES[patrol.patrol_event.patrol_id]
    return herb_signature(outcome) == spec["rescue"] and search_allowed(
        patrol.patrol_event, patrol, owner, game, choices
    )


def allowed(event, patrol, owner, game, choices, *, cast_ready=False):

    from . import tunnel_ecology

    if not tunnel_ecology.allowed(event, patrol, owner, game, choices):
        return False
    from . import winter_encounters

    if event.patrol_id in winter_encounters.REVIEWED:
        return winter_encounters.allowed(event, patrol, owner, game, choices)
    from . import winter_rescues

    if event.patrol_id in winter_rescues.REVIEWED:
        return winter_rescues.allowed(event, patrol, owner, game, choices)
    from . import field_winter

    if event.patrol_id in field_winter.REVIEWED:
        return field_winter.allowed(
            event, patrol, owner, game, choices, cast_ready=cast_ready
        )
    if event.patrol_id in TUNNELS:
        return tunnel_allowed(event, patrol, owner, game, choices)
    return search_allowed(event, patrol, owner, game, choices)


def tunnel_allowed(event, patrol, owner, game, choices):
    spec = TUNNELS.get(event.patrol_id)
    if spec is None:
        return True
    if choices.contract(choices._authored_event(event)) != spec["contract"]:
        return False
    leader = patrol.patrol_leader
    cats = patrol.patrol_cats
    if (
        leader is None
        or leader not in cats
        or any(
            cat is None
            or cat.dead
            or getattr(cat, "faded", False)
            or owner.all_cats.get(str(cat.ID)) is not cat
            for cat in cats
        )
    ):
        return False
    from .hearing_jurisdiction import current_group

    group = current_group(leader, game.clan)
    if group is None or any(current_group(cat, game.clan) != group for cat in cats):
        return False
    if spec["opening"] is None:
        return True
    from .ground_conditions import evidence

    return evidence(spec["opening"], leader, game) is not None


def disasters_enabled():
    from scripts.clan_package.settings import get_clan_setting

    return bool(get_clan_setting("disasters"))


def tunnel_permits(patrol, outcome, owner, game, choices):

    if not tunnel_allowed(patrol.patrol_event, patrol, owner, game, choices):
        return False
    rule = TUNNELS[patrol.patrol_event.patrol_id]["rules"].get(herb_signature(outcome))
    if rule is None or rule["mass"] and not disasters_enabled():
        return False
    if rule["weather"] is None:
        return True
    from .ground_conditions import evidence

    value = evidence(
        "snow" if rule["weather"] == "blizzard" else rule["weather"],
        patrol.patrol_leader,
        game,
    )
    return value is not None and (
        rule["weather"] != "blizzard"
        or any(
            row["name"] == "Great Blizzard" and row["phase"] >= 2
            for row in value["conditions"]["sources"]
        )
    )


HERBS = {
    "gen_med_gatheringblackberry_leaf-bare1": {
        "contract": "bae077666878a72592883fb2c74f083ded6170d0e59065718457cc3499ec88f9",
        "rules": {
            "3ac7d3f2a1fc98529955d93029bfab540cd69cd9662d233753f5be00cdab3408": "ice",
            "cf90217167080755f517559c5d62389f7d891b985204a9247c316c08f9557e4e": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringblackberry_leaf-bare2": {
        "contract": "4a1e0eb00e8ec3cd4bb22f0c39c05964f50de65586cebc62ef378b8248568bc6",
        "rules": {
            "ee700799606d50856e1cbf881d29128068e622de0939887854c55a1641f965e3": "ice",
            "8a356cc5092dcbb56d05acb5f09334d3078e1526a0599affb51a5eb9b553b253": "ice",
            "9c6e767e8898e01b4f07c43218a82f266911ce9767dc6e6431367d442aeb2d9f": "blizzard",
            "77d60fb9a10649786dea3f9c9d9f103d165a958b0a7e5efc780a6fe0f0f51ee8": "blizzard",
            "bb91a5e2f07fab83b77e06d9a33f0d244c1b6d09c31d40727a7463c78df4c6e9": "ice",
            "d6ecc2a9e2a825b3e489378ba4b81960e88b0092e6c165087dcbee18b072d22a": "blizzard",
        },
        "mentor": True,
    },
    "gen_med_gatheringblackberry_leaf-bare3": {
        "contract": "bbcb5bc9582684f3bd58372a3f2c501885cef3f4e780d959b45f918ce31fbd36",
        "rules": {
            "0d52ab06df966a2da6bb2ce7d9150eec0c0c4c34ecd813cda0836ebb517865d5": "ice",
            "5f07d74ea83c3785853f08c68ab16b0862e425ecc0be756c542136f30bbdf491": "ice",
            "b8315cdf63ecb2b8f0d76b0d3ba38deb4374059d34d831f1432b8b63bc46faa8": "blizzard",
            "98dc63dbedf089307bd821f7a796aeb5cc19b2fc769da5a328248bfc9bb91a64": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringburdock_leaf-bare1": {
        "contract": "04fb8ec23f8d169608ffbcb0dd5a70f1d39436dae6df27ee9610f04eea249cb8",
        "rules": {
            "a0f959102b8101f9b4d6fb10e7517ba67bc8ace398bb6432c39a9971ede5e1b6": "ice",
            "9389117cc140030a309f758598136beb66213270d099d8a6fbdd0e249dee5634": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringburdock_leaf-bare2": {
        "contract": "1cb927e9847af444f723f7e062eff9ebebda928091be1cad51d7a76350c9fe3d",
        "rules": {
            "5c9f3c25f7d9e6a1dcee05c7094740a40d7b93b461c82fb1d415969a1af51e7e": "ice",
            "53812e629ae476b95b5f3bea67c8e650d30c7bc8e527efe42b4907a9a57a7de1": "ice",
            "0e81b2fd8a70444a306bec15fe2b54126937e73c5cb9836ef6b3908f3f5f005e": "blizzard",
            "68d5ae7b9cfc5999b7648fad90fb4efb12a8c1adbddcf7df8501e2aab4b89d8d": "blizzard",
            "70f39a9327fa71b40d28447e4f3e4371aa2c262a7f3e0e377d488d5e72a5e18e": "ice",
            "c9d68acf3afbb3ce7e7d78e3743650d77bcd9f7f872495e8b92bd61919f983e6": "blizzard",
        },
        "mentor": True,
    },
    "gen_med_gatheringburdock_leaf-bare3": {
        "contract": "bf3874367219b1194555816b451de9f5ddf48e9fb2d544a6e7a87a1cbd21a4d0",
        "rules": {
            "a2b403ded66c0f915a473a994683e78b0725247a30d5c74cb2b4175f34e5063f": "ice",
            "b0179ecdf463a0c639609b7edb9376728cbeaa2ae7b71c6fdd264a04d847dc06": "ice",
            "cc46413780a870c114c84fb2d8d12416dc5b24265ec7ec8984fdc9bdb1e9169a": "blizzard",
            "ccf347418041fb14c67b999f3c5962c0ef3df54cc35533ed45a8233737647613": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringdaisy_leaf-bare1": {
        "contract": "560fae8e6f443cd7378950c54407805060914bd12d814e33d02dabeef554b7e8",
        "rules": {
            "c2d525f7fff4d5367081a47efd630f596748f4193f4a8ccf7f876c321bf97ac2": "ice",
            "fbfe8dab54ba9965baee38f5348d79aafe30e5c6e7f2c6858e4e0d9f3c106736": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringdaisy_leaf-bare2": {
        "contract": "347f73c02ed86f807d5aa61563280a78160d8aaedaa7f1b479733e9ddf876ebc",
        "rules": {
            "662cd24ca666e4d07b90eac3cd8543756e66cf5ef20a11947da7327d519aea9e": "ice",
            "fa6c56b61c3f73e550a275e762adba55d2b57ef0ca9383c7b17740381201bc34": "ice",
            "a685432e7b7b909a094fdb2e3766280b9d74dbaef28a2d232159f79e8ee77237": "blizzard",
            "55314fc4f6575f8a3580ad502141ecdb5a1f1fcd69c64ab87e87a5d20e5b465d": "blizzard",
            "6f8ebf399e3c769a4a3b7d91dd0cd37dba97aa2ab3de3bf722f0306bba35ab99": "ice",
            "1d60e9572cb5566b3ba06e39154162b89368933e251235a607073e1e2d86100e": "blizzard",
        },
        "mentor": True,
    },
    "gen_med_gatheringdaisy_leaf-bare3": {
        "contract": "2dcfb96ba38b9812f8f622768331b8b72ca9cca2c9a086b62cf3a6230cfedcc0",
        "rules": {
            "11bb692bba4d669da68e02c29f48504ecb908dc624e952a3326da45a17d72b58": "ice",
            "50c4d2081a485d6802e32be16cc1d428d7d5831c06f2476b4a3c1794e05f627c": "ice",
            "e02d4e3004d775b5f2d10000cf4f0c62845c8303a975346b795b51f743c3526a": "blizzard",
            "0347b9827a1beb8e68fac897cacf5ecfede2a11ad7bbe4eab539e18afe3a9a27": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringdandelion_leaf-bare1": {
        "contract": "e6a2490718cf171f8d251397ec455016986e59fdb85acd8b58189b1c5f159b80",
        "rules": {
            "9ec1f9d8db2a41eb7098f0de825c74975c6b0870c558c4d7710fe6c357877005": "ice",
            "c86a386da3786eb7335edebcb886d435778fc561c0b8f1ce058e26afff10c03a": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringdandelion_leaf-bare2": {
        "contract": "0d9ac06cffb7874b772af87c0f93711e57684add2cbdc26ff655ac84b68762e8",
        "rules": {
            "c4b7c29f5aecd940db8c9194dcf87e12a6fff740316f88e0845e871464822ccb": "ice",
            "71ecefc41436dd439ed4a65938523168a35a91729bd2d1ec7ae7910916002b63": "ice",
            "d47298ae4aa4a099a0c48488f985233ea31696c689c5755b8a7f8537ac0978dd": "blizzard",
            "627dcdf128781fc76d9fb6def3576ea33a17bf73a01920095df08b1c8e8d0370": "blizzard",
            "09caec54dedc793d36066e44b78c2339dcbc29a3667bd9780f8d751ccc3988c2": "ice",
            "71b8c7476e679def54216dc046873efcbbbd0167b4d7aef94c627db44830415b": "blizzard",
        },
        "mentor": True,
    },
    "gen_med_gatheringdandelion_leaf-bare3": {
        "contract": "acdbb90ecfe466b5a6ae34765d3bb37e35b343119bafc10fa62182db91274ebb",
        "rules": {
            "5e545de244c256ea4faf16e1210b36a444baa3f4809c47c68f49bd9ea951ed80": "ice",
            "aa77ab6e668bee692cff449bb7964f95a08bdeb9e1386f25372132b39a1c1813": "ice",
            "79ba8e77a895ee0a7cf08851f380a3c2cfcbd97084321fdd13e41b546e3d1a40": "blizzard",
            "7d99abd57758df4fc669007bcb94454710167902d00ff659c0deac5cadf28b41": "blizzard",
        },
        "mentor": False,
    },
    "gen_med_gatheringjuniper_leaf-bare1": {
        "contract": "305f5791c26a42fcc54dd8606ba47c8238afac2b4b680c949408ff7ef2af91fd",
        "rules": {
            "10d3e9dd3364c13e2bd687c5a6e1689be7621be08e363136fe1c0dd43b106297": "fall",
            "598e09a8f24d5fa1deb46bcc9129fd9a7a3f9510250f7a888610719af39ec5eb": "fall",
        },
        "mentor": False,
    },
    "gen_med_gatheringjuniper_leaf-bare2": {
        "contract": "7443b071ec84d629cd0573ef2ae030f2e61b082b04752d87f4bc064ad283df8c",
        "rules": {
            "ce20d8e863b1dab30f62cb48499b5f5ad9dc96a48402172c05c6b68ea58681f4": "fall",
            "10d3e9dd3364c13e2bd687c5a6e1689be7621be08e363136fe1c0dd43b106297": "fall",
            "28f0a24f9bb659ac1a43bf96cb8811915d4a78f5d98fcb48fd06c4837091983b": "fall",
            "614e165b0f2ded3d878c6bdd9294ab23f2d7be6c6580363c1bb762e7e239f007": "fall",
            "598e09a8f24d5fa1deb46bcc9129fd9a7a3f9510250f7a888610719af39ec5eb": "fall",
            "e5fd6e31b9bd50d294756b6a0145c3fd00fb3942a2913602042360eecbc0528a": "fall",
        },
        "mentor": True,
    },
    "gen_med_gatheringjuniper_leaf-bare3": {
        "contract": "f821db8dc42b0ce3d948b8fa88b5f8daa4861c4c6150fdd32c115725600a4e7f",
        "rules": {
            "16a023f474be481142afc290c594eec063b940c0a772c487ef39f11dd43dd3ef": "fall",
            "10d3e9dd3364c13e2bd687c5a6e1689be7621be08e363136fe1c0dd43b106297": "fall",
            "c7eda99e79af805d8aeb2cd9e2ad42100a9aae9523be529e056268abe38b14dd": "fall",
            "598e09a8f24d5fa1deb46bcc9129fd9a7a3f9510250f7a888610719af39ec5eb": "fall",
        },
        "mentor": False,
    },
}


SEARCHES = {
    "fst_hunt_greenleaf_vanish1": {
        "contract": "4753a5e6a21dea263dee3d3ee6aff416916bf229deed7ed2865c0055652051f8",
        "weather": None,
        "rescue": "8a06bea291ee90cd4c898d1bd21bbd7060c2c7d5554ab6aedae2c250a4fcbeac",
        "cold": False,
    },
    "fst_hunt_leaf-bare_vanish1": {
        "contract": "b54bb3a15067f43404b8ee5e06e53963036662a81c64ad29b6b1fb3f7b37c4b7",
        "weather": "snow",
        "rescue": "b9afb0e6bc79b9e8ace849fda7c54397c52fd9b7b77b37279b0e39bf0087e75a",
        "cold": True,
    },
    "fst_hunt_leaffall_vanish1": {
        "contract": "fdc2ea6fdaa974b7254e0e48974d9a459be4416f1b26e9e7f155db3c5bc716b7",
        "weather": "rain",
        "rescue": "0543ca3db5be9e54bec71ec78556f27e7be914036370e5af40d88d2d308aa888",
        "cold": True,
    },
    "fst_hunt_newleaf_vanish1": {
        "contract": "a405d7eef88377aa2c117744318be301793bf2daade08a73f589ea65422984c2",
        "weather": "mud",
        "rescue": "e4ea227be95a2385ceecfb4128d385ab13487816f255d1ab86a56c7261352f38",
        "cold": False,
    },
}


TUNNELS = {
    "pln_bord_leafbare_tunnel1": {
        "contract": "99d2728ea991b888dc05145cfaa5713c421370f80e393726b135e83ba90a2336",
        "opening": "snow",
        "rules": {
            "b1f2220b69d6ef2c283d298918bab59753cf81674a5b17939ba9a85603218c0d": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "f2fc6bc0d30c211f31bccf68e0be7fd04d06c64750fd286a6a1f9371bcdbdfbc": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "864f1c88e56d9a75d8fb37ce090dbb1f6d451fc424996409b0f42b006bab386c": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "632da99383ed5448a8b96703dac581ba27a6c942381783e09822adb6f6fd6fde": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "d137918e2736920308124ea8af5ae522d1b12829e024173637efb2faef7d66c7": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "72dd44ee04f2cc8f6e2eb24a3e51d9dcf23c1731f71f52c3e2f36afc2f261cd6": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "af55c9b7953f75fa03383b182a77caf92fc02e55302aee70133f972267b24e6f": {
                "weather": "snow",
                "care": True,
                "mass": False,
            },
            "f84a38f50d3f68a89b9a332e6234a26890578c0cfd1856c10dd70f2ad2d9aba9": {
                "weather": "snow",
                "care": True,
                "mass": False,
            },
            "24e5280b945aa3c9bc8e64e04492f6885f4eb5bca2591f92325d00afd90f72cd": {
                "weather": "blizzard",
                "care": True,
                "mass": False,
            },
            "2c910892b73cce840809afff596be19d80e09a5b6c88500f0dcf1cc1413f0299": {
                "weather": "blizzard",
                "care": False,
                "mass": False,
            },
            "7f5d4bb634cb723141cb8ee9adb1ea15bbc903b5bf7be6705f3ae72cdc4cda28": {
                "weather": "blizzard",
                "care": False,
                "mass": False,
            },
            "08b6d1ac73b99affe184462d94b1e5cfc9e33b6b0eaca7c69dfa1e9170892df1": {
                "weather": "blizzard",
                "care": False,
                "mass": True,
            },
            "00796a44e016376073d7b36aae3416465cf30417f8c4f5e1aaf4796f02989e8d": {
                "weather": "blizzard",
                "care": False,
                "mass": False,
            },
        },
    },
    "pln_bord_leafbare_warriorpairtunnel1": {
        "contract": "af731a05fe0d85409069f8ca1c7feea793b2190b54b5c3a94a7436760a434ee4",
        "opening": None,
        "rules": {
            "23fee497031974b8c1b0dda3a9f18e297e9332799dc03d139cf418c606f9eed5": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "af9d66905c360b938449a38d8c135f0d8e1f9ad76cf2d886e8fc8a7aad8bff98": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "d2b553024e0b962dd04240bfe6920efec8d23e8bdbf22b1d025e3418d84d2a1b": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "8d8b63d17fa902712a1dc78f9c6d6c40318eb08b774975a7a01c878036fcb7a6": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "afea080f590bdad6c1235a168130dd9aa3f5e54fba6d38ac2a3126a080d4c1da": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "8a80be62aa5246cde7bf38f9b81ed9add07a7c61b5acfdf6abbbf8d48fbe8c23": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "c6a200fee1e1fc6f17e91cfc8d32927e307132371f9da863db4fd09d39bfc285": {
                "weather": "ice",
                "care": True,
                "mass": False,
            },
            "26ca4f40ff37cc79804479240cc51a2a598e477ab362cd3585be3c03f0642410": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "4ea07b3f211ef13040f70c3105f0f46237f9fa78235e6d6873c70c1ba6b1ddb1": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "474bb7e527cd82110ebdcc3bcef74b075925540ec2a69bc10e881b62b67f059c": {
                "weather": None,
                "care": False,
                "mass": False,
            },
        },
    },
    "pln_bord_leafbare_warriorappenticepairtunnel1": {
        "contract": "29016398e31568e2fb39cf00cf3a4eee33b6dba849e3aa2cf2cbca58a36f9307",
        "opening": None,
        "rules": {
            "5657de876345bc6d30e6eeb9027a7229043f9428e7db8ccc37d6fb5b190a3f92": {
                "weather": "rain",
                "care": False,
                "mass": False,
            },
            "f01af987b4f5d8e5ae645768f023d8bbc44f938318e8b5a3d761875016cde36c": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "78221ff317ea842838dcb2a25bfe5dc8a2588b075f03cabda2528bfe25d1d7de": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "00031f46b89bb7ea0c73dfb1e655aa4f7feda7f724ca04051ed14d0e3881cc90": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "de73b01152684b3b8271a5bffa3a8465c6a9ff5fc3a69a9cc61fbe545a2995db": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "663811425724cefac4e53e1fd9ffc254bebe90be7a02211d4eb2ac30dd8974ed": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "15f85d2dff31bb825593d0137e7554aa5d0466123871ad6771fa96f8508e5e17": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "185a245dad7368def2e04f8d57e8e4f102425bb4137e0ada70d612bfdb904b42": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "357e50a565a9d650474d1cdbc555bd5283bf8a226e7ae9b9f3f7cab46fd6f0fc": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "995797cc89ef4ebf5b15cc27b3a0036f8e146c5b5d944fea5a7262c1ac07b68f": {
                "weather": "ice",
                "care": False,
                "mass": False,
            },
            "9ca40c3ca609e6460931724226c5e1a535db8d50ecdd037aa1bc799ff1ec889c": {
                "weather": "ice",
                "care": True,
                "mass": False,
            },
            "ab8e1d9b7f3f3d119492dec668cc2014e5937c296cd1787163f7901870549b9f": {
                "weather": "snow",
                "care": True,
                "mass": False,
            },
            "0e0cc99cc90e69ad969dc10829379afa1c819ff301bbaf7de66d2b23109630fd": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "8fbd0e146b0bd0c9376aa5952c504d8959038d314907424e149633acfd3e597b": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "2c0da9dd81060440876e0085e36b01cb00df3fc61f03e9f7bcbf44193659f68d": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "eb6c88fb2f31c2bf27d76095ff969c663cf61e39985f72bb403cb7719b6d484b": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "9cb9d67265d3698a312a5dce5285a81d545d8c0ce08d6629bcab199ed1182e30": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "e390c49f9bf3a6c32d5610c6fd6daa3786503874f6424236866dd7d77a4e9b2b": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "58fe215cc4c737fcb6d401cd425710c43415c20c5fffec1af83a934df7f814ee": {
                "weather": None,
                "care": False,
                "mass": False,
            },
        },
    },
    "pln_bord_leafbare_warriorsolotunnel1": {
        "contract": "49ce688f7a49c1f9b4ea57280469ac74701bee252c10f496c725b58b81c940bf",
        "opening": None,
        "rules": {
            "97dc899b5e3e6dc99d2fe2439a72de94e9757569516315612526a64a44d50f2c": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "d5e160f239988137441fbf8b24616ce4a0be00f295774b5d9d923eb9695ad98d": {
                "weather": "rain",
                "care": False,
                "mass": False,
            },
            "28f16c2aef83cf3f3b95386a1ac044d3c8a3fdba129bac671839110cc0275f1d": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "4eec6986f842460312c4633739e61cb183ed383b85a547041048dfe35c039c89": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "045708ae2c8ed46a6d9d50467a365cc0cf1352877bee2ecb16fc5ef61fd8ff2c": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "12a6e336f32ff525c8ff95bbe11d42d225e47ed792bfe6806fb9e6366666c6a1": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "46c4a32a10806fb5cc67f21fbc37b5fd826a2cbffa55d57d9546bac9e0f0340a": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "a4d19bdacd1f32d7f84aab1597ccec4e39c6a57e274538a4451900aa4c0f17d7": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "db70484a66e943d65f9c4ae7ca89bee5d814ac4d1852a5c9ee341bfa08851c53": {
                "weather": "rain",
                "care": True,
                "mass": False,
            },
            "847330d34a84a3db9c7cf30188a665809689d91189f0ce7a1cdcb3e080e3636c": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "99a28266aaa9ccbc6b4b6a422d42268ca81f10e970f761a8aafde018683db7c5": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "17bc419ca07a72b8ea53d9647b3632573b068a048d3e0fd3112981448298bd9a": {
                "weather": None,
                "care": False,
                "mass": False,
            },
        },
    },
    "pln_bord_leafbare_apprenticesolotunnel1": {
        "contract": "f38ebc8e9c73d754f5b1cdcbcd13cb18e42844173578ee2c8a40e801e4471cf0",
        "opening": None,
        "rules": {
            "69cfaa9e77c87dd0ead7f0e0bf5bd41ffb575117cb21e185c04a3e16839ba826": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "e6268dcb576244f07ab355831f961757667947652b4421393ff242a349436419": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "598f432859027c597af621aa5d9ac0861dee406f095515667e84c1c40aac4d8c": {
                "weather": "ice",
                "care": False,
                "mass": False,
            },
            "bc45ad9039640ae621fcfbcaa39633546b9ab445729c0695660afc9d3d3802cf": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "7f1ff7c7b8b612abf61d126f6485409753fdf699c5aef0a692eabcfee8ea17d0": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "59c1334812fa65f3ee9327ffe6152bd2c60643bd23736d61dc9df1371f3433a4": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "6698488649c2af495e4a368f5e7f6d38ea263d5eec9666462afd06a34d932966": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "8f7b03a1f5946c5bfad9614f55797a62191d65c0d0a49fb6139e8a298848b4c3": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "b5001d94141430278f5645e6694c63555e8f660ae2d007855c18eee5028b59bf": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "dff24969400de00e913805645044c5a56ab8339c6a40d6709cc5e2045b9ab7a5": {
                "weather": "ice",
                "care": False,
                "mass": False,
            },
            "e5e54b42d445482a55e17d21726b6874d14edf953e13c6839c743e0602a7dbfd": {
                "weather": "blizzard",
                "care": False,
                "mass": False,
            },
            "fda9801961f5009c7ce516158e0e6d3d224c674d6fbeda5ba34a5397c0f17a8d": {
                "weather": "ice",
                "care": True,
                "mass": False,
            },
            "064e2f6a46f9c7031218953d83aabcc7a7c1306ffe54ba4c6f2b74972a9453c0": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "090f56af46325b2155b12dbde92f5dab488e12f85aa11481070c16ed882a39c3": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "048f94381d564e295d9f369fc5e43313437789156bd62e904f84d59bf1cbbb48": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "7c17f9b631e868af1ce1fba4ca6312fac5238266a00017000a78fb7e1c2c80ee": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "593c76921cf9f0eebf7a9d1cff999b36488c47abb9549b50398a975ed839d03c": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": {
                "weather": None,
                "care": False,
                "mass": False,
            },
        },
    },
    "pln_bord_leafbare_apprenticegrouptunnel1": {
        "contract": "3b5ae2fa1255ed7e97b3a73208e80bc71818e6c022e26b06ed5df0aed8fd0017",
        "opening": None,
        "rules": {
            "4cc4f4cc020f70f18104224c9b8198e639dd6dfe46803cbfafd42f8a09d3d9e2": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "49389a7b6e4d7f580881fdbfdac9e7a6dce3d7c094b9d87029db7d3ef8c5eefe": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "bb8654d8445a0e8ad1f8e9540e750c0e0d4c56d5cbca933cba426b838933178d": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "4551f93b72c067775a5650a128cc8dc4293760b298c759158390010f4107e7aa": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "cfff58eaf9d3709fb2bbdef5693803f3dad59e784ad002b3cc3e22030c064234": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "ff527f063e4d004c8b7d5b61dc2fefdf57ab35455e98df93c74c3524a00031f9": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "9f3a3e233cd65867b8ddfec8f6f63595a54faf0d25e36898789e73d2b04db6c9": {
                "weather": "snow",
                "care": False,
                "mass": False,
            },
            "284f2a16ecbb6ef21edf7fdc8bddcd74c86878ee584c4d55694306b348ae509f": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "b3f9337e4c34c73892965699a15c836f2305a387e51923e861f6f4d7f7c2b20e": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "30034566a8ad009d4b1c77f74f08bf4f7a3624f58863838a60dd561fcb1898d8": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "090f56af46325b2155b12dbde92f5dab488e12f85aa11481070c16ed882a39c3": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "0a91a4a47fea47b878dc731242ae7bd5971883a4cd45babbbd63fbe4e9bbfbdf": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "2d1c4b06bbd824103d66209c462db1a58556d91fd535d42e05c1f207360628d7": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": {
                "weather": None,
                "care": False,
                "mass": False,
            },
            "f59ad62f4a3796d851add6fdd01715fe99664a2876dc87f5a462ed642b6cb7bb": {
                "weather": "blizzard",
                "care": True,
                "mass": True,
            },
            "b01acf67fb020eef45916042755197b7661c05c9fb52fb4fb444f523d62e8ba2": {
                "weather": "blizzard",
                "care": False,
                "mass": True,
            },
            "5ae460a8fb6e9ffdf10f55821d7fba389edcf7f6c1f6845e2d2252474cd2ac2e": {
                "weather": "blizzard",
                "care": True,
                "mass": False,
            },
        },
    },
}
