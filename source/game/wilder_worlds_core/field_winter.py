from .hearing_jurisdiction import current_group, shunned
from .services import optional_callback, rank


def _fit(cat, owner, game, group, *, support=False, working=True, bound=False):
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or cat.faded
        or cat.moons < 6
        or current_group(cat, game.clan) != group
        or not cat.in_camp
        or working
        and cat.not_working()
        or cat.status.is_lost(group)
        or cat.status.is_exiled(group)
        or shunned(cat, group)
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    if bound and not support:
        return not any(
            check(cat)
            for name, check in getattr(game, "_ww_optional_callbacks", {}).items()
            if name != "native.camp.absence.weekly_activities"
            and (
                name == "native.camp.away_on_journey"
                or name.startswith("native.camp.absence.")
            )
        )
    reserved = (
        optional_callback(game, "native.camp.absence.weekly_activities")
        if support
        else None
    )
    return not (away and away(cat) or reserved and reserved(cat))


def _permission(event, patrol, game):

    if REVIEWED[event.patrol_id]["deputy"]:
        return True, False
    callback = optional_callback(game, "native.patrol.outing-context")
    if callback is None:
        return (
            "the-warriors-path"
            not in getattr(
                getattr(game, "_wilder_worlds_runtime", None), "selected", ()
            )
        ), False
    kind = (
        "border"
        if event.patrol_id == "pln_bord_leafbare_longdistancemarking_group1"
        else "hunting"
    )
    result = callback(patrol, kind)
    return result is None or result is True, result is True


def _crew(event, patrol, owner, game):
    spec = REVIEWED[event.patrol_id]
    people = getattr(patrol, "patrol_cats", ())
    leader = getattr(patrol, "patrol_leader", None)
    if (
        leader is None
        or leader not in people
        or not 1 <= len(people) <= 6
        or getattr(patrol, "random_cat", None) not in people
        or any(c is None for c in people)
        or len({id(c) for c in people}) != len(people)
    ):
        return None
    group = current_group(leader, game.clan)
    permitted, bound = _permission(event, patrol, game)
    if (
        not permitted
        or group is None
        or any(not _fit(c, owner, game, group, bound=bound) for c in people)
    ):
        return None
    route = getattr(patrol, "_ww_territory_route", None)
    if route is not None and (
        route.get("category") != "clangen"
        or route.get("expedition")
        or route.get("residence", {}).get("group", group) != group
    ):
        return None
    if spec["pupil"]:
        pupils = getattr(patrol, "patrol_apprentices", ())
        if (
            len(people) != 1
            or len(pupils) != 1
            or pupils[0] is not leader
            or rank(leader) != "apprentice"
        ):
            return None
        if spec["mentor"]:
            mentor = owner.all_cats.get(str(leader.mentor))
            if (
                mentor is None
                or mentor.dead
                or mentor.faded
                or current_group(mentor, game.clan) != group
            ):
                return None
    if spec["deputy"] and (
        leader is not game.clan.your_cat or rank(leader) != "deputy"
    ):
        return None
    return group


def _cast(event, patrol, owner, game, group):
    if not REVIEWED[event.patrol_id]["deputy"]:
        return True
    cast = getattr(event, "chosen_lifegen_cats", ())
    if (
        len(cast) != 3
        or len({id(c) for c in (*patrol.patrol_cats, *cast)})
        != len(patrol.patrol_cats) + 3
    ):
        return False
    for cat, expected in zip(cast, ("leader", "medicine cat", "warrior")):
        if (
            not _fit(cat, owner, game, group, support=True)
            or rank(cat) != expected
            or cat.moons < 12
        ):
            return False
    return True


def _weather(required, leader, game):
    if required is None:
        return True
    from .ground_conditions import evidence

    value = evidence(
        "snow" if required in ("storm", "blizzard") else required, leader, game
    )
    return value is not None and (
        required not in ("storm", "blizzard")
        or any(
            row["name"] == "Great Blizzard"
            and row["phase"] >= (2 if required == "blizzard" else 1)
            for row in value["conditions"]["sources"]
        )
    )


def allowed(event, patrol, owner, game, choices, *, cast_ready=False):
    spec = REVIEWED.get(event.patrol_id)
    if spec is None:
        return True
    if choices.contract(choices._authored_event(event)) != spec["contract"]:
        return False
    group = _crew(event, patrol, owner, game)
    return (
        group is not None
        and _weather(spec["opening"], patrol.patrol_leader, game)
        and (not cast_ready or _cast(event, patrol, owner, game, group))
    )


def permits(patrol, outcome, owner, game, choices):
    spec = REVIEWED.get(patrol.patrol_event.patrol_id)
    if spec is None:
        return True
    if not allowed(patrol.patrol_event, patrol, owner, game, choices, cast_ready=True):
        return False
    from .winter_patrols import herb_signature

    rule = spec["rules"].get(herb_signature(outcome))
    return rule is not None and _weather(rule["weather"], patrol.patrol_leader, game)


def _patient(outcome, patrol, cat):
    people = patrol.patrol_cats
    pupils = getattr(patrol, "patrol_apprentices", ())
    supports = getattr(patrol.patrol_event, "chosen_lifegen_cats", ())
    roles = {
        "p_l": [patrol.patrol_leader],
        "r_c": [patrol.random_cat],
        "s_c": [outcome.stat_cat]
        if getattr(outcome, "stat_cat", None) in people
        else [],
        "patrol": people,
        "multi": people,
        "app1": pupils[:1],
        "app2": pupils[1:2],
    }
    roles.update({f"r_c:{n}": [c] for n, c in enumerate(supports)})
    return any(
        cat in roles.get(role, ()) for block in outcome.injury for role in block["cats"]
    )


def acquire(outcome, patrol, cat, name, *, lethal, potential_scars, choices, game):

    from scripts.cat.cats import Cat
    from .winter_patrols import herb_signature

    event = patrol.patrol_event
    spec = REVIEWED[event.patrol_id]
    rule = spec["rules"].get(herb_signature(outcome))
    group = current_group(cat, game.clan)
    permitted, bound = _permission(event, patrol, game)

    if (
        not permitted
        or group is None
        or rule is None
        or choices.contract(choices._authored_event(event)) != spec["contract"]
        or not _weather(spec["opening"], cat, game)
        or not _weather(rule["weather"], cat, game)
        or not _patient(outcome, patrol, cat)
        or not _fit(cat, Cat, game, group, working=False, bound=bound)
        or any(
            Cat.all_cats.get(str(c.ID)) is not c
            or not c.dead
            and current_group(c, game.clan) != group
            for c in patrol.patrol_cats
        )
    ):
        raise ValueError(
            "The cold-exposure result no longer matches the available participants."
        )
    before = cat.injuries.get(name)
    result = cat.get_injured(
        name, lethal=lethal, potential_scars=potential_scars, allow_additional=False
    )
    if (
        name == "shivering"
        and rule["care"]
        and getattr(game, "_ww_weekly_health_enabled", False)
    ):
        from .cold_recovery import record
        from .ground_conditions import snapshot

        record(
            cat,
            game,
            patrol.patrol_event.patrol_id,
            before,
            snapshot(game, current_group(cat, game.clan), cat),
        )
    return result


REVIEWED = {
    "fst_hunt_leaf-bare_oddbird": {
        "contract": "1940030d06cd1d0e67ff0d6db46a4c8a92006cf974f00c92bdcb7651cd94894b",
        "opening": "storm",
        "pupil": False,
        "mentor": False,
        "deputy": False,
        "rules": {
            "61d62e22519b28401e58078bec8778a1b909a7d9e85359189bd6bd4248b692f0": {
                "weather": None,
                "care": False,
            },
            "5376b4f87992463b265233312850032deb3f1f7d7d789ceb3ccd6bdfa201e487": {
                "weather": None,
                "care": False,
            },
            "adce06277ec2c2b741a42f69bfa705a0ed388cbdf0652d168faa3dc13a15d8e9": {
                "weather": "blizzard",
                "care": False,
            },
            "ac20d8f31735dad29784408df8482982a2856416005ba7f95722de96c7c9c802": {
                "weather": None,
                "care": True,
            },
        },
    },
    "fst_hunt_random_leafbaresolowarrior1": {
        "contract": "06c4b899d8ed12534ba60a62aaa2f5cc5c03b8b42f124a79a96d348340f2f434",
        "opening": "snow",
        "pupil": False,
        "mentor": False,
        "deputy": False,
        "rules": {
            "d3f4e784ec9e03d9ae63f8c62142d0e963b84cb6fcdf43579f04f1193164f49b": {
                "weather": None,
                "care": False,
            },
            "0c654233253639a202c090436965ac224502bc7f80e2508c7834f2053c63650a": {
                "weather": None,
                "care": False,
            },
            "f3a2ab048f71f5e6b85eb3d771dfeecfdf28fb1d5f9e62cab35e99efa10fed98": {
                "weather": None,
                "care": False,
            },
            "1249a05e1b8660bbe428b64131d4c798db0ea73b0ec388da92a8ddc222633718": {
                "weather": None,
                "care": False,
            },
            "bee23bb93d43b217c67241ef9d9ca8035e11e4cc3caf57eb81415daa1e46aeed": {
                "weather": None,
                "care": False,
            },
            "01d17553f268cb6ab2fcb696967435b035220bb67ff915cee935867726a5d3c2": {
                "weather": None,
                "care": True,
            },
            "9e8641f9bfb56558758e57a6fa9d2116ac5ad8a1ec79e2b9dd78ba62bfd1d989": {
                "weather": None,
                "care": True,
            },
        },
    },
    "fst_hunt_random_leafbaresoloapp1": {
        "contract": "e2f59f2d077297d883d3f5e2bf59e00cd81d8cbe67816e3c5f87927d66d27c9f",
        "opening": "snow",
        "pupil": True,
        "mentor": True,
        "deputy": False,
        "rules": {
            "00fa9c7c7dbe45f11f265fbcf3f77be24d09873d6e4a7efed3f6362f0884b4e6": {
                "weather": None,
                "care": False,
            },
            "e91456b6ef30b4a83cf9fca46cccdffcd34af05d644fd22fb3f3b369a2479eae": {
                "weather": None,
                "care": False,
            },
            "b45fad415dc85a63feb6b3ceb6143886752ac938683b25a0f51f14822ddac402": {
                "weather": None,
                "care": False,
            },
            "49eee12a619d2bbabd15aef4617f08989aa30a775dee9999e9e260e6357aaee5": {
                "weather": "blizzard",
                "care": False,
            },
            "5f710c4086a9d1f511951dda82ec2e6ead3708e3f6d9a9f46f5f1db0ecd2968c": {
                "weather": None,
                "care": True,
            },
            "ad66d240722520c5ccceaa30b528fc8cbb51500f095e0bfd02079d67b12138f7": {
                "weather": "blizzard",
                "care": False,
            },
            "7a1933fd62ee97bd5e5fb7b405a47c9dba9a71b9af595cc75b3f622fb80c4f7f": {
                "weather": None,
                "care": True,
            },
        },
    },
    "gen_hunt_harshleafbare": {
        "contract": "5f3905c863d2cf7ea0c5d71faddfa523a751bab5b521a8ea54ac0a4858a1151b",
        "opening": "snow",
        "pupil": False,
        "mentor": False,
        "deputy": False,
        "rules": {
            "ad89a2369a4934f379ea06727d085fef85d63bdd15e82b704d7052cbb7b4f08c": {
                "weather": None,
                "care": False,
            },
            "f971faaaac59f23f386c8622e07e26e3fa33e97ae218056e3af3c96c7883b86b": {
                "weather": None,
                "care": False,
            },
            "63ec7ecfb92ca354ee59d94f86444e0c5fd7d5c94f7f5e98b5e7a0458746353c": {
                "weather": None,
                "care": False,
            },
            "c9a3c72d0b8e50420bae75209d1bf9a3e525e3edf8c4105a16bcb6f3aab7ff8d": {
                "weather": None,
                "care": True,
            },
            "5f4e8f0725839c879271c2ecc2651bb71668708540bb2d786572d81c0df59128": {
                "weather": None,
                "care": False,
            },
            "fe490692b4574249c3d46191b7ad7d14f82999a2d760b2aa9130acdae6ce8005": {
                "weather": None,
                "care": False,
            },
            "bcfc1203233ec4e00b247875e6ca8c925b4a81c5aa07f98c2c5fca3798882c9d": {
                "weather": None,
                "care": False,
            },
            "76d10e316f1871c9a5ef1a3fa69f1e35bab5b444f73d7b433855366b100e5b71": {
                "weather": None,
                "care": False,
            },
            "2f4ebdefb2903c742facabbf8dfefa961ed74fd56ca5642d34892cd48358ef92": {
                "weather": None,
                "care": False,
            },
            "f0d59e2394e97466ba360ec5ce064201e1bc80ac389f6aec7ccab4b9d5149827": {
                "weather": None,
                "care": False,
            },
            "87c91cf11615f6ce552dbb950d70bb3607e0374b08a8d012c6e5229a6394d6a1": {
                "weather": None,
                "care": False,
            },
            "c7b055700b3239187e649e9c6663684bb622c5ed67fcff2e4574622e178a810e": {
                "weather": None,
                "care": False,
            },
            "9bd94de79cccfe8058bce417ce9f637a4ea6a2b6dc673ec04943ff40d4fc9355": {
                "weather": "ice",
                "care": False,
            },
            "a591f7e30b345d356a093f0f98717bda2287bec68aadf248eedb7d24609a7fc2": {
                "weather": None,
                "care": False,
            },
            "13d981072521c476008499a94228b1e99131a0e62047963eea2650fa4c8dec85": {
                "weather": "blizzard",
                "care": False,
            },
        },
    },
    "lifegen_deputy_SQ1": {
        "contract": "fcfb659f4fdd7da246a87c5cf5d9e85049512105a06765a7e98f2f73f2e0eb3e",
        "opening": "ice",
        "pupil": False,
        "mentor": False,
        "deputy": True,
        "rules": {
            "f3a04de51eec6e2a8359ae6554eeb39170365e73667611a13955c1c34b56df1b": {
                "weather": None,
                "care": False,
            },
            "4d3984bcb6348c0fddbdf4406cf52cd76ba9a2bdb75eab32804cb65599b99ffc": {
                "weather": None,
                "care": False,
            },
            "37780d083f870691c0b678c9894231039ded46e8742286fe33d9d3633b93d709": {
                "weather": None,
                "care": False,
            },
            "fc2d26a96905ad3f22d986e1ef07d20ad12220448f6167ff7419cf34ed099c17": {
                "weather": None,
                "care": False,
            },
            "09416b5fe56756f39c1e537819f71e1e6d9d9c4fdafbaac1e5aa1f4685ba12af": {
                "weather": "storm",
                "care": False,
            },
            "1e78e81ab4e7422cdcf1f6d6954e897e5734f55bc90a08a4e68763306595152b": {
                "weather": None,
                "care": False,
            },
            "2c92db9d4256b60d89d5c5484f619495a913f472dd7deae4ac540d7947c3e20a": {
                "weather": "storm",
                "care": True,
            },
            "90b05e67d24ba40e007e410a05a6089fa97c377e918da2b47343e4d7649bf21d": {
                "weather": None,
                "care": False,
            },
        },
    },
    "pln_bord_leafbare_longdistancemarking_group1": {
        "contract": "43f389083063098761fbcef02ed271fd2ca3af7b0168116c6b858d107e68d85b",
        "opening": "snow",
        "pupil": False,
        "mentor": False,
        "deputy": False,
        "rules": {
            "c5d2f1957d3b58e4c55944ee1341393544e81c78517605de10870586e8a7857f": {
                "weather": None,
                "care": False,
            },
            "b0e936b904152bab2a238e18a03d210dbb97c3a3bf15c6d8c8463f51ed4d6783": {
                "weather": None,
                "care": False,
            },
            "c46c47382673b8684c38d45fd8dc0eb0252f273380e9b236aa5544008ec42712": {
                "weather": None,
                "care": False,
            },
            "d291b9538875438c79efdee70566ff5b162b4f0e3e1ca8869fedf0c4d43a39a0": {
                "weather": None,
                "care": False,
            },
            "89d83722d727f82e1f3751a4f5b29bc6bbb79acb91acc3bfce5855cc9c64d74d": {
                "weather": None,
                "care": False,
            },
            "3ab4de0d580878ab70e03b80b1f545829ea6939f8f8215a43bc64d9b5c67486f": {
                "weather": "ice",
                "care": False,
            },
            "67006ccfc5e8e23aa198d78cbb45b070520e715f39c18d1cb5d64921a948e761": {
                "weather": None,
                "care": True,
            },
        },
    },
    "pln_hunt_leaf-bare_soloappmouse1": {
        "contract": "9da3043551e3334b59e37f62b9a00748337adcf7259c6a89cfbb2852d1fc783b",
        "opening": "snow",
        "pupil": True,
        "mentor": False,
        "deputy": False,
        "rules": {
            "cd4b6b1b8e34a227fdd4827144d70aaee024def0ebeeda70b0425a9fc0ce942e": {
                "weather": None,
                "care": False,
            },
            "22e93f6468b528a9c122cc2016f400af62f0443b6ec1ba5306c5931edd7e172a": {
                "weather": None,
                "care": False,
            },
            "3b8b55afbfcc6eef73620a4db69de0c59e27ed8ea5ab747a9c9ddf3e0ba18515": {
                "weather": None,
                "care": False,
            },
            "cb8aa777ea5f6dd91e25e69c0f7a4a99f161d36abe2a943aa7f83f8799b50355": {
                "weather": None,
                "care": False,
            },
        },
    },
}
