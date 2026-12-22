from copy import deepcopy


ADULTS = ("warrior", "deputy", "leader", "medicine cat", "mediator", "elder", "queen")
OLDER = ("adolescent", "young adult", "adult", "senior adult", "senior")
EXPLORERS = ("daring", "impulsive", "troublesome")
PLAYFUL = ("daring", "bullying", "impulsive", "noisy", "troublesome")
SOURCES = (
    (
        "gen_injury_bruises_anykitten1",
        "209f15df5590b5dcd17c54d3ef540a0afcba2cf01c6e05216a8a37f791e02476",
        "entrance_bruise",
    ),
    (
        "gen_injury_bruises_anykitten2",
        "e57d65ad00fc0e36674da07f3d8b66c93cd9af3cd7db26dda6c05fe67ddec326",
        "outside_bruise",
    ),
    (
        "gen_injury_bruises_anykitten3",
        "1aa7b602409f6a6d86fa9d43942476fe5a67be0be8db6928a1f9b7f353ed59be",
        "kit_bruise",
    ),
    (
        "gen_injury_scrapes_anykitten1",
        "ae8488eb379d619ca64f645b2dfbb8643abf45e0f6336b55728960fbea2595cc",
        "entrance_scrapes",
    ),
    (
        "gen_injury_scrapes_anykitten2",
        "ca3fa76dbc9adcd50b947209c2cb98782ccdc8e66963c5e94516596bfc0add64",
        "outside_scrapes",
    ),
    (
        "gen_injury_scrapes_anykitten3",
        "ae25fa584c33e6bb74632d61fc68f1cd4858fd6b8e7da8c84ae29e8ad55cc2b7",
        "kit_scrapes",
    ),
    (
        "gen_injury_bruisessore_anymultiageclankits1",
        "9c653becefa19df38160e64a6e58256d0a8b8f7534b8ade8edb4d09bbcba87a6",
        "adult_play",
    ),
    (
        "gen_injury_jointpain_anymultiage1",
        "e8dae35577afabee2fe37d177eb8633dcb5d88a9ab15ab0be366e90a779c10b4",
        "work_ache",
    ),
    (
        "gen_injury_bruises_anyapprentice3",
        "f4613aab9a1d572d55f5382a4b9a2ba00a799fa35278b247db59f242fc4ea116",
        "pounce",
    ),
    (
        "gen_injury_soreapp_clankits",
        "becf74796773ec32489800c93c6edcb4c3400aa58000713e522d9387d58cfa4d",
        "after_lesson",
    ),
    (
        "dst_injury_notcampskill1",
        "d2cb804292e1cd6b622962d56efda08f013685d80c2675736f7da6662444924a",
        "work_strain",
    ),
)
TEXTS = {
    "entrance_bruise": (
        "Trying to squeeze through the camp entrance, m_c catches a paw and tumbles "
        "onto {PRONOUN/m_c/poss} side. r_c helps the kit up and checks the tender bruise."
    ),
    "outside_bruise": (
        "A few steps beyond the camp entrance, m_c trips and lands heavily on "
        "{PRONOUN/m_c/poss} side. r_c brings the kit back and checks the tender bruise."
    ),
    "kit_bruise": (
        "m_c wrestles with r_c and lands awkwardly during a tumble. The bout ends "
        "with m_c nursing a tender bruise."
    ),
    "entrance_scrapes": (
        "Trying to squeeze through the camp entrance, m_c scrapes a paw along "
        "the rough ground. r_c calls the kit back and checks the scratches."
    ),
    "outside_scrapes": (
        "m_c crawls beneath the camp entrance and scrapes {PRONOUN/m_c/poss} side. "
        "r_c spots the kit just outside and brings {PRONOUN/m_c/object} back to have the scrapes checked."
    ),
    "kit_scrapes": (
        "m_c chases r_c around the nursery entrance, loses footing and scrapes "
        "{PRONOUN/m_c/poss} side. The two kits stop their game while m_c catches {PRONOUN/m_c/poss} breath."
    ),
    "adult_play": (
        "m_c keeps r_c entertained with gentle wrestling by the nursery. A few awkward "
        "tumbles leave m_c aching, and the pair stops to rest."
    ),
    "work_ache": (
        "While helping r_c clear old bedding from a den, m_c keeps working past the "
        "point of comfort. When {PRONOUN/m_c/poss} joints begin to ache, r_c suggests a break."
    ),
    "pounce": (
        "m_c misjudges a pounce in front of r_c and lands heavily on {PRONOUN/m_c/poss} side. "
        "Bruised, m_c insists it was an earlier training mishap, even as r_c looks at the spot "
        "where {PRONOUN/m_c/subject} just fell."
    ),
    "after_lesson": (
        "After a lesson, m_c stays to play chasing games with r_c instead of resting. "
        "The extra running leaves {PRONOUN/m_c/object} sore, and the game ends with both settling down."
    ),
    "work_strain": (
        "While helping r_c move a heavy bundle of old bedding, m_c loses footing and "
        "twists a paw. The awkward effort also leaves {PRONOUN/m_c/poss} muscles sore, and r_c "
        "helps {PRONOUN/m_c/object} stop and rest."
    ),
}


def actor(status=("any",), *, age=("any",), traits=(), skill=()):
    return dict(
        age=list(age),
        status=list(status),
        relationship_status=[],
        skill=list(skill),
        not_skill=[],
        trait=list(traits),
        not_trait=[],
        backstory=[],
        dies=False,
        gender=[],
    )


def scenes():
    reviewed = []
    for identifier, digest, kind in SOURCES:
        kitten = kind.startswith(("entrance_", "outside_", "kit_"))
        peer = kind.startswith("kit_")
        old_actor = (
            actor(("kitten",), traits=PLAYFUL if peer else EXPLORERS)
            if kitten
            else actor()
        )
        conditions = ["scrapes"] if "scrapes" in kind else ["bruises"]
        old_tags = ["clan:kitten"] if kind in ("adult_play", "after_lesson") else []
        old_partner = {}
        old_relationships = []
        if kind == "adult_play":
            old_actor = actor(age=OLDER, skill=["KIT,1"])
            old_partner = actor(("kitten",))
            conditions = ["bruises", "sore"]
            old_relationships = [
                dict(
                    cats_to=["r_c"],
                    cats_from=["m_c"],
                    mutual=True,
                    values=["like", "trust", "comfort"],
                    amount=5,
                    log=dict(
                        cats_from="cat_from had lots of fun play-fighting with cat_to."
                    ),
                )
            ]
        elif kind == "work_ache":
            old_actor = actor(age=OLDER, skill=["CAMP,2"])
            conditions = ["joint pain"]
        elif kind == "work_strain":
            old_actor = actor(age=("senior", *OLDER[:-1]), skill=["-CAMP,2"])
            conditions = ["sprain", "sore"]
        elif kind == "pounce":
            old_actor = actor(
                ("apprentice",),
                traits=(
                    "ambitious",
                    "arrogant",
                    "charismatic",
                    "competitive",
                    "cunning",
                    "fierce",
                    "insecure",
                    "grumpy",
                    "shameless",
                    "sneaky",
                ),
            )
        elif kind == "after_lesson":
            old_actor = actor(
                ("apprentice",),
                traits=(
                    "charismatic",
                    "childish",
                    "compassionate",
                    "flamboyant",
                    "loving",
                    "loyal",
                    "playful",
                    "sincere",
                ),
            )
            conditions = ["sore"]
        if kind.startswith("outside_"):
            old_relationships = [
                dict(
                    cats_from=["clan", "low_lawful"],
                    cats_to=["m_c"],
                    values=["respect", "like"],
                    amount=15,
                    mutual=False,
                    log=dict(
                        cats_from="cat_from was amused and impressed that m_c managed to sneak out of camp."
                    ),
                )
            ]
        injury = (
            [dict(cats=["m_c"], injuries=[name]) for name in conditions]
            if kind == "work_strain"
            else [dict(cats=["m_c"], injuries=conditions)]
        )
        child_partner = peer or kind in ("adult_play", "after_lesson")
        relationship = (
            deepcopy(old_relationships)
            if kind == "adult_play"
            else [
                dict(
                    cats_from=["r_c" if kind == "pounce" else "m_c"],
                    cats_to=["m_c" if kind == "pounce" else "r_c"],
                    values=["trust"]
                    if kind == "pounce"
                    else ["like", "comfort"]
                    if child_partner
                    else ["trust"],
                    amount=-2 if kind == "pounce" else 2,
                    mutual=child_partner,
                    log=dict(
                        cats_from="cat_from saw cat_to misjudge a pounce, then blame the bruise on an earlier lesson."
                        if kind == "pounce"
                        else "cat_from enjoyed a game with cat_to before stopping to rest."
                        if child_partner
                        else "cat_to helped cat_from after a minor accident in camp."
                    ),
                )
            ]
        )
        row = dict(
            identifier=identifier,
            source_hash=digest,
            mode="camp_play_or_work",
            camp=True,
            source_m_c=old_actor,
            source_r_c=old_partner,
            source_season=["any"],
            source_optional=dict(
                location=["desert"] if kind == "work_strain" else ["any"], sub_type=[]
            ),
            source=dict(
                history=[],
                injury=deepcopy(injury),
                tags=old_tags,
                relationships=old_relationships,
            ),
            text=TEXTS[kind],
            injury=injury,
            history=[],
            relationships=relationship,
            camp_helper="mentor"
            if kind == "pounce"
            else "playmate"
            if child_partner
            else "workmate",
            independent_helper=True,
            helper_roles=["kitten"] if child_partner else list(ADULTS),
            helper_minimum_moons=2 if child_partner else 12,
            minimum_moons=2 if kitten else 6,
            onset_conditions=conditions,
            suppress_additional=True,
        )
        if kitten:
            row.update(actor_roles=["kitten"], maximum_moons=5)
        if child_partner:
            row["helper_maximum_moons"] = 5
        if kind in ("pounce", "after_lesson"):
            row["actor_roles"] = ["apprentice"]
        if kind == "pounce":
            row["helper_roles"] = ["warrior", "deputy", "leader"]
        if kind == "after_lesson":
            row["after_training"] = True
        if kind in ("work_ache", "work_strain"):
            row["camp_work"] = True
        if kind == "work_strain":
            row["exposure"] = "desert"
        reviewed.append(row)
    return reviewed
