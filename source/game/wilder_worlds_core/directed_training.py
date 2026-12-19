from .hearing_jurisdiction import current_group, official
from .services import optional_callback


_OFFICE_EXERCISE = (
    "gen_injury_clawwoundcatbite_anymultiagenotfighterothercatmultitrait3"
)
_BORDER_ORDER = "gen_injury_clawwoundcatbite_anymultiagenotfighterothercatmultitrait2"
_FOX_ORDER = (
    "gen_injury_mangledleg_anyapprenticenotfighterothercatmultistatusmultitrait2"
)
_FORCED_FIGHT = "gen_injury_mangledleg_multidislikeforcefight1"
_MENTOR_PUNISHMENT = (
    "gen_injury_clawwoundcatbite_anyapprenticemultitraitappmentorothercat3"
)
_MENTOR_HARSH_EXERCISES = {
    "gen_injury_catbite_anyapprenticemultitraitappmentor1",
    "gen_injury_clawwound_appmentorharshtraining",
}
_MENTOR_EVENTS = _MENTOR_HARSH_EXERCISES | {
    _MENTOR_PUNISHMENT,
    "gen_injury_clawwound_appmentorclawsout",
}
_CRUEL_ORDERS = {
    _OFFICE_EXERCISE,
    _FORCED_FIGHT,
    _MENTOR_PUNISHMENT,
    "gen_injury_catbite_anyothercat1",
}
_FIELD_ORDERS = {_BORDER_ORDER, _FOX_ORDER, _FORCED_FIGHT}
_REVIEWED = _CRUEL_ORDERS | _FIELD_ORDERS | _MENTOR_EVENTS
_HARSH_TRAITS = {"bloodthirsty", "cold", "fierce", "vengeful"}
_OFFICES = ("leader", "deputy")
_INTERPERSONAL_SKILLS = {"MATCHMAKER", "COMFORTER", "INSIGHTFUL", "SPEAKER"}


def review_rows(rows):
    for row in rows:
        if row.get("event_id") in _MENTOR_HARSH_EXERCISES and row["event_text"] in (
            "m_c could not handle r_c's harsh training and was injured as a result.",
            "m_c could not handle {PRONOUN/m_c/poss} mentor's, r_c, harsh training, and was injured as a result.",
        ):
            yield dict(
                row,
                event_text="m_c was injured during a harsh training session led by {PRONOUN/m_c/poss} mentor, r_c.",
            )
            continue
        if row.get("event_id") != _OFFICE_EXERCISE:
            yield row
            continue
        text = row["event_text"]
        if text == "m_c was wounded during a harsh training exercise lead by r_c.":
            text = "m_c was wounded during a harsh training exercise led by r_c."
        yield dict(
            row, event_text=text, r_c=dict(row["r_c"], trait=sorted(_HARSH_TRAITS))
        )


def candidates(event_id, subject, other_clan, owner, game):

    if event_id not in _REVIEWED:
        return None
    group = current_group(subject, game.clan)
    if group is None or subject.status.is_lost(group):
        return []
    away = optional_callback(game, "native.camp.away_on_journey")
    if away is not None and away(subject):
        return []
    if event_id == _BORDER_ORDER and (
        other_clan is None or str(other_clan.group_ID) == group
    ):
        return []

    if event_id in _MENTOR_EVENTS:
        actors = [owner.all_cats.get(subject.mentor)]
    else:
        actors = [official(owner, game.clan, group, rank) for rank in _OFFICES]
    return [
        actor
        for actor in actors
        if actor is not None
        and actor is not subject
        and current_group(actor, game.clan) == group
        and not actor.status.is_lost(group)
        and not actor.not_working()
        and (away is None or not away(actor))
        and (
            not _requires_harsh_trait(event_id, actor)
            or actor.personality.trait in _HARSH_TRAITS
        )
    ]


def _requires_harsh_trait(event_id, actor):
    return event_id in _CRUEL_ORDERS or (
        event_id in _MENTOR_HARSH_EXERCISES and actor.status.rank in _OFFICES
    )


def accountable_actor(event):

    return event.random_cat if event.event_id in _REVIEWED else None


def allowed(event_id, actor, roll):

    if event_id not in _REVIEWED:
        return True

    trait = actor.personality.trait
    chance = 0.65 if trait in _HARSH_TRAITS else 0.30 if trait == "strict" else 0.45
    chance /= 1 + max(0, int(actor.empathy)) / 8
    chance /= 1 + max(0, actor.experience) / 100

    relevant = (
        {"SENSE", "TRACKER", "GUARDIAN"} if event_id in _FIELD_ORDERS else {"TEACHER"}
    )
    relevant |= _INTERPERSONAL_SKILLS | {"FIGHTER"}
    tier = max(
        (
            skill.tier
            for skill in (actor.skills.primary, actor.skills.secondary)
            if skill is not None and skill.path.name in relevant
        ),
        default=0,
    )
    chance /= 1 + tier
    return roll() < chance
