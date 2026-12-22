from wilder_worlds_core.hearing_jurisdiction import official, shunned
from wilder_worlds_core.services import rank
from . import gathering_commissions as commissions

SOURCE_EVENTS = frozenset(
    ("fst_bord_smalldog2", "dst_bord_smalldog2", "dst_bord_smalldog3")
)
SMALL_DOG = "small_dog_reported"
SCOUT_EVENT = "ww_expedition_scout_small_dog"
BADGER_SETT = "possible_badger_sett"
INVESTIGATION_EVENT = "ww_expedition_investigate_sett"
BADGER_SKIRMISH = "confirmed_badger_sett"
SKIRMISH_EVENT = "ww_expedition_skirmish_sett"
BORDER_DISPUTE = "border_marking_dispute"
DIPLOMACY_EVENT = "ww_expedition_border_talks"
DISPUTE_EVENTS = frozenset(("life_lead_og3", "life_medi_og5"))
BLOCKED_PATH = "reported_blocked_border_path"
CLEAR_BLOCKAGE = "surveyed_blocked_border_path"
SURVEY_EVENT = "ww_expedition_survey_blocked_path"
CLEAR_EVENT = "ww_expedition_clear_blocked_path"
COMMISSION_REQUESTS = {
    BLOCKED_PATH: (
        "A tree’s down across our path. Could you send a patrol to see if we can shift those branches?",
        "survey the blockage",
    ),
    **commissions.COMMISSION_REQUESTS,
}
REPORT_KINDS = (SMALL_DOG, BADGER_SETT, BORDER_DISPUTE, *COMMISSION_REQUESTS)
DIPLOMACY_FAMILIES = (
    BORDER_DISPUTE,
    commissions.MARKER_REPORT,
    commissions.MARKER_WITNESSES,
)
FOLLOW_UPS = {
    INVESTIGATION_EVENT: (BADGER_SKIRMISH, True),
    SURVEY_EVENT: (CLEAR_BLOCKAGE, True),
    commissions.FOX_SEARCH: (commissions.FOX_CONFIRMATION, True),
    commissions.BADGER_SEARCH: (commissions.BADGER_CONFIRMATION, True),
    commissions.MARKER_TALKS: (commissions.MARKER_WITNESSES, False),
}
SECOND_STAGES = {
    SKIRMISH_EVENT: BADGER_SKIRMISH,
    CLEAR_EVENT: CLEAR_BLOCKAGE,
    commissions.FOX_RESPONSE: commissions.FOX_CONFIRMATION,
    commissions.BADGER_RESPONSE: commissions.BADGER_CONFIRMATION,
    commissions.MARKER_REVIEW: commissions.MARKER_WITNESSES,
}


def source_report(event, kind, path, neighbor=None):

    if path != "decline" or not isinstance(event, str):
        return None
    if (
        kind == "life"
        and event in DISPUTE_EVENTS
        and isinstance(neighbor, str)
        and neighbor.strip()
    ):
        return BORDER_DISPUTE
    if kind != "border":
        return None
    if event in SOURCE_EVENTS:
        return SMALL_DOG
    if event == "fst_bord_sett2":
        return BADGER_SETT
    return None


def issue(row):
    return (
        row["moon"],
        row["site"],
        row["outcome"]["expedition_report"],
        row.get("neighbor"),
    )


def dispatch_moon(row):

    return row["moon"] + int(row["kind"] == "gathering")


def source_kind(row):

    if not isinstance(row, dict) or not isinstance(row.get("outcome"), dict):
        return None
    outcome = row["outcome"]
    event = row.get("event")
    if (
        row.get("kind") == "gathering"
        and row.get("status") == "reported"
        and isinstance(event, str)
        and event in COMMISSION_REQUESTS
        and outcome.get("expedition_report") == event
    ):
        return event
    if (
        row.get("kind") == "expedition"
        and isinstance(event, str)
        and event in FOLLOW_UPS
        and row.get("status") == "completed"
        and row.get("path") == "proceed"
    ):
        next_stage, required_result = FOLLOW_UPS[event]
        return next_stage if outcome.get("success") is required_result else None
    if row.get("status") == "declined":
        kind = source_report(
            row.get("event"), row.get("kind"), row.get("path"), row.get("neighbor")
        )
        if kind is not None and outcome.get("expedition_report") == kind:
            return kind
    return None


def can_plan(clan):
    actor = getattr(clan, "your_cat", None)
    if actor is None or getattr(actor, "dead", False) or getattr(actor, "faded", False):
        return False
    return (getattr(actor, "moons", 6) >= 6
            and str(getattr(getattr(actor, "status", None), "rank", "")) not in ("newborn", "kitten"))


def eligible_leaders(cats, family=None):
    roles = (
        ("warrior", "deputy", "leader", "mediator")
        if family in DIPLOMACY_FAMILIES
        else ("warrior", "deputy", "leader")
    )
    return [cat for cat in cats if cat.moons >= 12 and rank(cat) in roles]


def available_delegates(owner, world, neighbor):

    return [
        cat
        for office in ("deputy", "leader")
        if (cat := official(owner, world, neighbor, office)) is not None
        and owner.all_cats.get(cat.ID) is cat
        and not cat.not_working()
        and not shunned(cat, neighbor)
    ]


def _warnings(records, clock):
    warnings = {}
    for key, row in records.items():
        if source_kind(row) in REPORT_KINDS and (row["moon"], row["week"]) <= (
            clock.moon,
            clock.week,
        ):
            subject = issue(row)
            if (
                subject not in warnings
                or row["sequence"] < records[warnings[subject]]["sequence"]
            ):
                warnings[subject] = key
    return warnings


def _attempts(records, clock):
    attempts, subjects = {}, {}
    for key, row in sorted(records.items(), key=lambda item: item[1]["sequence"]):
        if row["kind"] != "expedition" or (row["moon"], row["week"]) > (
            clock.moon,
            clock.week,
        ):
            continue
        source = row["expedition_source"]
        subject = (
            subjects[source]
            if row["event"] in SECOND_STAGES
            else issue(records[source])
        )
        subjects[key] = subject
        attempts.setdefault(subject, []).append(key)
    return attempts


def available(state, clock):

    records = state.get("patrols", {}).get("records", {})
    spent = _attempts(records, clock)
    leads = []
    for subject, key in _warnings(records, clock).items():
        row = records[key]
        site = state["sites"].get(row["site"])
        if (
            dispatch_moon(row) != clock.moon
            or not site
            or not site["discovered"]
            or not site["available"]
            or site.get("neighbor") != row["neighbor"]
        ):
            continue
        attempts = spent.get(subject, ())
        if not attempts:
            leads.append((row["sequence"], key, dict(site, expedition_kind=subject[2])))
        elif len(attempts) == 1:
            last = attempts[0]
            if (stage := source_kind(records[last])) in SECOND_STAGES.values():
                leads.append((row["sequence"], last, dict(site, expedition_kind=stage)))
    return {key: site for _, key, site in sorted(leads)}


def reports(state, clock):

    records = state.get("patrols", {}).get("records", {})
    attempts = _attempts(records, clock)
    rows = []
    for subject, source in _warnings(records, clock).items():
        warning = records[source]
        history = attempts.get(subject, [])
        attempt = history[-1] if history else None
        row = records[attempt] if attempt is not None else None
        if row is None:
            status = "unattempted"
        elif row["status"] in ("departed", "pending"):
            status = "unreturned"
        elif row["status"] == "declined":
            status = "withdrawn"
        elif row["outcome"]["success"] is True:
            status = "followed"
        else:
            status = "inconclusive"
        stage = SECOND_STAGES.get(row["event"], subject[2]) if row else subject[2]
        family = FAMILIES[stage]
        if "status_prefix" in family:
            status = family.get("statuses", {}).get(
                status, family["status_prefix"] + status
            )
        site = state["sites"][warning["site"]]
        rows.append(
            dict(
                source=source,
                attempt=attempt,
                attempts=history,
                stage=stage,
                status=status,
                location=site["name"],
                kind=subject[2],
                neighbor=warning["neighbor"],
                moon=warning["moon"],
                week=warning["week"],
                origin="gathering" if warning["kind"] == "gathering" else "patrol",
            )
        )
    return sorted(
        rows,
        key=lambda row: (row["moon"], row["week"], records[row["source"]]["sequence"]),
    )


SCOUT = {
    "patrol_id": SCOUT_EVENT,
    "types": ["border"],
    "patrol_art": "bord_general_intro",
    "intro_text": (
        "The patrol returns to the border where a small dog was reported. Fresh pawprints "
        "lead through the scrub, but the wind carries no scent of dog. p_l pauses to "
        "decide how far to follow the tracks."
    ),
    "decline_text": (
        "p_l calls the patrol back. They mark the last clear pawprint and return to "
        "camp without learning where the dog went."
    ),
    "chance_of_success": 65,
    "min_cats": 2,
    "success_outcomes": [
        {
            "text": (
                "The pawprints lead to a Twoleg trail beyond the border. From "
                "cover, the patrol watches the dog follow a Twoleg away. p_l "
                "returns to camp with the route and the last place they saw it."
            ),
            "frequency": 4,
            "exp": 12,
        }
    ],
    "fail_outcomes": [
        {
            "text": (
                "The tracks cross a stretch of bare ground and disappear. p_l "
                "returns to camp with the last confirmed sighting. The patrol "
                "cannot tell where the dog went."
            ),
            "frequency": 4,
            "exp": 4,
        }
    ],
}


INVESTIGATE_SETT = {
    "patrol_id": INVESTIGATION_EVENT,
    "types": ["border"],
    "patrol_art": "bord_general_intro",
    "intro_text": (
        "The patrol finds the burrow mentioned in camp. Old leaves half cover the entrance, "
        "and there are no clear tracks. p_l considers whether the patrol can watch without "
        "being seen."
    ),
    "decline_text": (
        "p_l leads the patrol away from the burrow. They mark a bend in the path so the next "
        "patrol can steer clear. No one has seen what lives inside."
    ),
    "chance_of_success": 55,
    "min_cats": 2,
    "success_outcomes": [
        {
            "text": (
                "A badger noses out of the burrow at dusk. p_l waits until it is out of "
                "sight before leading the patrol home. The Clan now knows the sett "
                "is occupied and which path to avoid."
            ),
            "frequency": 4,
            "exp": 12,
        }
    ],
    "fail_outcomes": [
        {
            "text": (
                "The light fades without anything stirring at the entrance. p_l calls the "
                "patrol home before it gets too dark to see. They cannot tell whether "
                "the sett is occupied."
            ),
            "frequency": 4,
            "exp": 4,
        }
    ],
}


SKIRMISH_SETT = {
    "patrol_id": SKIRMISH_EVENT,
    "types": ["border"],
    "patrol_art": "gen_scarybadger",
    "intro_text": (
        "The scouts' report brings a larger patrol back to the sett. The badger is out on "
        "the Clan's side of the boundary, close to the path the scouts marked. p_l gives "
        "the patrol a moment to decide whether to drive it off or take the detour home."
    ),
    "decline_text": (
        "p_l keeps the patrol back and takes the detour home. The Clan will have to keep "
        "clear of the path for now."
    ),
    "chance_of_success": 48,
    "min_cats": 4,
    "success_outcomes": [
        {
            "text": (
                "The badger gives ground and lumbers away from the Clan's side of "
                "the boundary. p_l stops the patrol there. They watch from a distance "
                "until it is out of sight, then take the news back to camp."
            ),
            "frequency": 4,
            "exp": 16,
        }
    ],
    "fail_outcomes": [
        {
            "text": (
                "The badger holds its ground and catches p_l with a swipe. "
                "The patrol takes the detour home so p_l can get the wound treated. "
                "The path beside the sett is still unsafe."
            ),
            "injury": [{"cats": ["p_l"], "injuries": ["claw-wound", "non_lethal"]}],
            "history_text": {
                "scar": "m_c was wounded while trying to drive a badger off the border."
            },
            "frequency": 4,
            "exp": 6,
        }
    ],
}


BORDER_TALKS = {
    "patrol_id": DIPLOMACY_EVENT,
    "types": ["border"],
    "patrol_art": "life_lead_og3",
    "intro_text": (
        "r_c:0 of o_c_n stops on the far side of the border. “Show me where your patrol "
        "usually turns back,” r_c:0 calls to p_l. “I’ll stay on my side if you stay on yours.”"
    ),
    "decline_text": (
        "p_l signals for the patrol to head home. The two Clans leave the markings "
        "as they found them, and no agreement is made."
    ),
    "chance_of_success": 55,
    "min_cats": 2,
    "success_outcomes": [
        {
            "text": (
                "p_l stops and points with a tail. “Here?” Across the border, r_c:0 nods. "
                "“That’s where we turn too.” They walk the rest of the boundary together, "
                "each on their own side, and agree on the marks to show their Clanmates."
            ),
            "frequency": 4,
            "exp": 12,
            "other_clan_rep": 1,
            "relationships": [
                {
                    "cats_from": ["p_l"],
                    "cats_to": ["r_c:0"],
                    "mutual": True,
                    "values": ["trust", "respect"],
                    "amount": 4,
                    "log": {
                        "cats_from": "cat_from and cat_to agreed on the landmarks along the disputed border."
                    },
                }
            ],
        }
    ],
    "fail_outcomes": [
        {
            "text": (
                "“That’s never been the border,” r_c:0 protests. p_l points out the old marks "
                "again, but neither cat will give ground. The two patrols part without an agreement."
            ),
            "frequency": 4,
            "exp": 4,
            "relationships": [
                {
                    "cats_from": ["p_l"],
                    "cats_to": ["r_c:0"],
                    "mutual": True,
                    "values": ["trust"],
                    "amount": -2,
                    "log": {
                        "cats_from": "cat_from and cat_to left the border talks disagreeing over the old landmarks."
                    },
                }
            ],
        }
    ],
}


SURVEY_PATH = {
    "patrol_id": SURVEY_EVENT,
    "types": ["border"],
    "patrol_art": "bord_general_intro",
    "intro_text": (
        "A tangle of branches lies across the border path described at the Gathering. "
        "p_l stops the patrol where the ground is clear to see how far the damage reaches."
    ),
    "decline_text": (
        "p_l leads the patrol home before they examine the blockage. The branches "
        "are still in place, and the Clan has no new route to recommend."
    ),
    "chance_of_success": 65,
    "min_cats": 2,
    "success_outcomes": [
        {
            "text": (
                "The patrol finds firm ground around the trunk. Several loose branches block "
                "the way through, but p_l sees enough space for a larger team to move them "
                "and reopen the path without touching the trunk."
            ),
            "frequency": 4,
            "exp": 10,
        }
    ],
    "fail_outcomes": [
        {
            "text": (
                "The patrol cannot see which branches are bearing the weight of the trunk. "
                "p_l brings everyone home and warns both patrols to avoid the blockage."
            ),
            "frequency": 4,
            "exp": 4,
        }
    ],
}


CLEAR_PATH = {
    "patrol_id": CLEAR_EVENT,
    "types": ["border"],
    "patrol_art": "bord_general_intro",
    "intro_text": (
        "The larger team reaches the firm ground the scouts found beside the trunk. "
        "Moving the loose branches could reopen the shared path. p_l checks whether "
        "there is enough room for the patrol to work."
    ),
    "decline_text": (
        "p_l calls everyone back. The patrol leaves the branches in place and "
        "returns along the detour."
    ),
    "chance_of_success": 60,
    "min_cats": 4,
    "success_outcomes": [
        {
            "text": (
                "The patrol shifts the loose branches aside, leaving the heavy trunk where it fell. "
                "p_l walks the reopened path before bringing the news home for both Clans."
            ),
            "frequency": 4,
            "exp": 14,
        }
    ],
    "fail_outcomes": [
        {
            "text": (
                "The branches catch under one another and will not shift. p_l stops the work "
                "and brings everyone home. The path is still blocked."
            ),
            "frequency": 4,
            "exp": 5,
        }
    ],
}


FAMILIES = {
    SMALL_DOG: {
        "event": SCOUT,
        "title": "Small dog sighting",
        "objective": "Scout for the reported small dog",
        "warning": "a patrol spotted a small dog",
        "accounts": {
            "withdrawn": "Our scouts marked the last pawprint they could find and came home. We still don’t know which way the dog went.",
            "inconclusive": "The dog’s tracks vanished on bare ground. I wouldn’t count on it being gone.",
            "followed": "Our scouts saw the dog follow a Twoleg away. They stayed hidden until both were out of sight.",
        },
    },
    BADGER_SETT: {
        "event": INVESTIGATE_SETT,
        "title": "Possible badger sett",
        "objective": "Investigate the rumored badger sett",
        "warning": "we heard a rumor about a badger sett by the path",
        "accounts": {
            "withdrawn": "We’ve marked the path to avoid. Our patrol turned back before they could see what lives there.",
            "inconclusive": "Our patrol waited until dusk. Nothing stirred, but that doesn’t mean the sett’s empty.",
            "followed": "Our patrol saw a badger leave the sett at dusk. Stay off the path beside it.",
        },
    },
    BADGER_SKIRMISH: {
        "event": SKIRMISH_SETT,
        "title": "Confirmed badger sett",
        "objective": "Drive the badger away from the border path",
        "status_prefix": "skirmish_",
        "statuses": {"followed": "driven_away"},
        "accounts": {
            "skirmish_unreturned": "Our scouts confirmed the sett was in use. We’re still waiting for the larger patrol to come home.",
            "skirmish_withdrawn": "Our scouts confirmed the sett was in use. The second patrol took the long way round. Please do the same.",
            "skirmish_inconclusive": "The badger wouldn’t budge. Our cats had to turn back. Keep clear of the sett.",
            "driven_away": "Our patrol saw the badger leave our side of the border. We stopped there.",
        },
    },
    BORDER_DISPUTE: {
        "event": BORDER_TALKS,
        "title": "Disputed border markings",
        "objective": "Discuss the disputed border markings",
        "warning": "we heard the two patrols disagreed over the border marks",
        "status_prefix": "talks_",
        "statuses": {"followed": "border_agreement"},
        "accounts": {
            "talks_unattempted": "We haven’t met to talk it over yet.",
            "talks_unreturned": "Our cats left to talk it over. We’re still waiting for them to come back.",
            "talks_withdrawn": "Our cats turned back before the talks. The marks are right where we left them.",
            "talks_inconclusive": "We couldn’t even agree on which landmarks to use. The border’s still in dispute.",
            "border_agreement": "Our patrols walked both sides of the border. At last we agree on where it runs.",
        },
    },
    BLOCKED_PATH: {
        "event": SURVEY_PATH,
        "title": "Blocked shared border path",
        "objective": "Survey the fallen branches",
        "warning": "we heard a tree had fallen across the shared path",
        "status_prefix": "survey_",
        "statuses": {"followed": "blockage_surveyed"},
        "accounts": {
            "survey_unattempted": "We haven’t sent anyone to check the path yet.",
            "survey_unreturned": "Our scouts went to look at the fallen tree. We’re waiting for word.",
            "survey_withdrawn": "Our scouts turned back. We still don’t know a safe way round that tree.",
            "survey_inconclusive": "Our scouts couldn’t tell which branches would roll if they tried to move them.",
            "blockage_surveyed": "Our scouts found firm ground beside the trunk. There’s room for a bigger patrol to work, but the path’s still blocked.",
        },
    },
    CLEAR_BLOCKAGE: {
        "event": CLEAR_PATH,
        "title": "Clear the shared border path",
        "objective": "Move the loose branches",
        "status_prefix": "clearance_",
        "statuses": {"followed": "path_cleared"},
        "accounts": {
            "clearance_unreturned": "The ground’s firm enough to work on. We sent more cats out, and they haven’t come back yet.",
            "clearance_withdrawn": "Our cats went the long way round. The branches are still across the path.",
            "clearance_inconclusive": "Those branches wouldn’t move a whisker. We’ll have to keep taking the long way round.",
            "path_cleared": "We left the trunk where it fell and dragged the branches aside. Our patrol walked right through.",
        },
    },
    commissions.FOX_REPORT: {
        "event": commissions.FOX_INVESTIGATION,
        "title": "Fox tracks at the shared border",
        "objective": "Investigate the reported fox tracks",
        "warning": "we heard about fresh fox tracks",
        "status_prefix": "fox_search_",
        "statuses": {"followed": "foxes_spotted"},
        "accounts": {
            "fox_search_unattempted": "We haven’t sent anyone to follow those prints yet.",
            "fox_search_unreturned": "The patrol following those tracks hasn’t come back yet.",
            "fox_search_withdrawn": "Our patrol turned back at the prints. We still don’t know where they lead.",
            "fox_search_inconclusive": "The tracks vanished on the stones. None of our cats saw a fox.",
            "foxes_spotted": "Two foxes. Our scouts saw them leave the path and slip into the bracken.",
        },
    },
    commissions.FOX_CONFIRMATION: {
        "event": commissions.FOX_SKIRMISH,
        "title": "Foxes on the shared path",
        "objective": "Move the foxes away from the shared path",
        "status_prefix": "fox_response_",
        "statuses": {"followed": "foxes_driven_off"},
        "accounts": {
            "fox_response_unreturned": "We sent a bigger patrol after the foxes. No word yet.",
            "fox_response_withdrawn": "Our patrol took the long way home. Both foxes were still on the path.",
            "fox_response_inconclusive": "Neither fox gave ground. Our cats had to go the long way round.",
            "foxes_driven_off": "Our patrol watched both foxes disappear into the brush. The path was clear when our cats left.",
        },
    },
    commissions.BADGER_REPORT: {
        "event": commissions.BADGER_INVESTIGATION,
        "title": "Fresh diggings at the shared border",
        "objective": "Check the reported diggings",
        "warning": "we heard about fresh earth outside a burrow",
        "status_prefix": "badger_search_",
        "statuses": {"followed": "badger_seen"},
        "accounts": {
            "badger_search_unattempted": "No one’s gone to check the burrow yet.",
            "badger_search_unreturned": "Our cats went to look at the diggings. We’re still waiting to hear what they found.",
            "badger_search_withdrawn": "Our patrol marked a way round the burrow. They didn’t stay to see what lives there.",
            "badger_search_inconclusive": "Our cats watched till dark. All we’ve got to go on is that freshly dug earth.",
            "badger_seen": "It’s a badger. Our patrol saw it come out of the burrow and step right onto the path.",
        },
    },
    commissions.BADGER_CONFIRMATION: {
        "event": commissions.BADGER_RESPONSE_PATROL,
        "title": "Badger at the shared bend",
        "objective": "Move the badger away from the shared bend",
        "status_prefix": "badger_response_",
        "statuses": {"followed": "badger_driven_off"},
        "accounts": {
            "badger_response_unreturned": "We sent more cats to the bend. They haven’t come back yet.",
            "badger_response_withdrawn": "Our patrol went round the bend the long way. We’ve warned both Clans to keep clear.",
            "badger_response_inconclusive": "The badger caught our patrol leader with a claw. Our cats turned back. Don’t go near that bend.",
            "badger_driven_off": "Our patrol saw the badger leave the path. We didn’t chase it over the border.",
        },
    },
    commissions.MARKER_REPORT: {
        "event": commissions.MARKER_MEETING,
        "title": "Disputed marks at the shared border",
        "objective": "Hear the neighboring Clan’s account",
        "warning": "we were asked to check the old boundary marks",
        "status_prefix": "markers_",
        "statuses": {
            "followed": "commission_border_agreement",
            "inconclusive": "marker_witnesses_requested",
        },
        "accounts": {
            "markers_unattempted": "We still haven’t met to compare the old marks.",
            "markers_unreturned": "Our cats went to talk about the boundary. I’ll know more when they get home.",
            "markers_withdrawn": "Our cats turned back before the talks. Neither side moved a mark.",
            "marker_witnesses_requested": "Our cats remember the split stone differently. We need to hear from others who knew the old border.",
            "commission_border_agreement": "We found the old marks by the split stone. Both patrols agree that’s where the border runs.",
        },
    },
    commissions.MARKER_WITNESSES: {
        "event": commissions.MARKER_DELEGATION,
        "title": "Review the boundary accounts",
        "objective": "Compare the boundary accounts with a larger patrol",
        "status_prefix": "marker_review_",
        "statuses": {"followed": "commission_border_agreement"},
        "accounts": {
            "marker_review_unreturned": "We’ve sent a larger patrol to compare stories. They’re still out there.",
            "marker_review_withdrawn": "We turned back before anyone could compare stories. The old border’s still in dispute.",
            "marker_review_inconclusive": "Even with more cats there, we couldn’t agree. Both sides left their marks alone.",
            "commission_border_agreement": "The split stone and those roots beside it settled it. Both sides know which marks to follow now.",
        },
    },
}


def gathering_reports(state, clock):
    missing = {
        "unattempted": "No patrol followed up. We still don’t know what’s out there.",
        "unreturned": "We sent a patrol to find out. They haven’t come home yet.",
    }
    result = [
        row
        for row in reports(state, clock)
        if row["origin"] != "gathering" or row["moon"] < clock.moon
    ]
    for row in result:
        family = FAMILIES[row["kind"]]
        row["warning"] = family["warning"]
        status = row["status"]
        accounts = FAMILIES[row["stage"]]["accounts"]
        row["account"] = missing[status] if status in missing else accounts[status]
    return result
