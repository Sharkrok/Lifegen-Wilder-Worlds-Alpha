from functools import wraps
import re

from .hearing_jurisdiction import current_group
from .clan_relations import groups
from .sneaking import history, present

EVENT = "gen_misc_any_traitmisc1"
RETRAINING = frozenset(
    ("medicine cat apprentice", "mediator apprentice", "queen's apprentice")
)
PROFESSIONS = frozenset(
    ("warrior", "deputy", "leader", "elder", "medicine cat", "mediator", "queen")
)
RESOLVED = frozenset(
    ("complete", "completed", "resolved", "cancelled", "withdrawn", "rejected", "ended")
)


def foreign_partner(actor, partner, owner, game):
    return (
        partner is not None
        and partner is not actor
        and owner.all_cats.get(str(partner.ID)) is partner
        and not partner.dead
        and not partner.faded
        and current_group(partner, game.clan) is not None
        and current_group(partner, game.clan) != current_group(actor, game.clan)
    )


def pair_state(actor, partner, game):

    selected = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    if "interwoven-fates" not in selected:
        return None
    from expansions.interwoven_fates import cross_clan_records as records

    try:
        first = records.mapping(actor).get(records.pair_key(actor, partner))
        second = records.mapping(partner).get(records.pair_key(actor, partner))
        if first is None and second is None:
            return None
        pair = records.find(actor, partner)
        if pair is not None and pair["stage"] == "ended":
            return "ended"
        if first is None or first != second:
            return "unverified"
        if pair is not None and pair["since"] <= game.clan.age:
            return pair["stage"]
    except (ValueError, TypeError, KeyError):
        return "unverified"
    return "unverified"


def retraining(actor):
    current = str(actor.status.rank)
    rows = getattr(actor.status, "group_history", ())
    if current not in RETRAINING or len(rows) < 2:
        return False
    latest, earlier = rows[-1], rows[-2]
    return (
        str(latest.get("rank")) == current
        and str(latest.get("group")) == str(actor.status.group_ID)
        and type(latest.get("moons_as")) is int
        and latest["moons_as"] >= 0
        and str(earlier.get("rank")) in PROFESSIONS
    )


def recent_plan(actor, game):

    for row in reversed(history(actor).get("brook_life_events", ())):
        involved = row.get("involved", ())
        details = row.get("details") or {}
        moon = row.get("moon")
        if (
            not involved
            or str(involved[0]) != str(actor.ID)
            or type(moon) is not int
            or not 0 <= game.clan.age - moon <= 3
            or not isinstance(details, dict)
            or details.get("resolved") is True
            or isinstance(details.get("status"), str)
            and details["status"] in RESOLVED
        ):
            continue
        source = str(row.get("text", ""))

        subject = r"(?:" + re.escape(str(actor.name)) + r"|[Yy]ou)"
        leaving = re.search(
            subject
            + r"\s+(?:considers? leaving|plans? to leave|(?:is |are )?thinking (?:of|about) leaving)\b",
            source,
        )
        role = re.search(
            subject
            + r"\s+(?:(?:is |are )?considering (?:a role change|changing (?:roles?|paths?)|becoming)|wants? to become)\b",
            source,
        )
        if leaving:
            group = current_group(actor, game.clan)
            recorded = details.get("clan_group", details.get("group"))
            if recorded is not None and str(recorded) != group:
                continue
            label = row.get("clan")
            if label:
                clan = groups(game.clan)[group]
                normalize = lambda value: (
                    str(value).casefold().removesuffix("clan").strip()
                )
                if normalize(label) not in {
                    normalize(clan.name),
                    normalize(getattr(clan, "displayname", clan.name)),
                }:
                    continue
            return "recorded_departure_intent"
        if role:
            target = source[role.end() :].casefold()
            desired = re.match(
                r"\s*(?:an?\s+)?(medicine cat|mediator|queen|warrior|deputy|leader|elder)\b",
                target,
            )
            if desired and str(actor.status.rank) == desired[1]:
                continue
            return "recorded_role_intent"
    return None


def reason(actor, owner, game):
    if not present(actor, owner, game):
        return None
    if retraining(actor):
        return "active_professional_retraining"
    from .wandering import unhappy, read

    if unhappy(actor, owner, game) is not None:
        return "current_discontent"
    inclination = read(actor, game)
    if (
        inclination is not None
        and inclination["group"] == current_group(actor, game.clan)
        and inclination["stage"] == "considering"
        and inclination["score"] > 0
    ):
        return "saved_wandering_inclination"
    for partner in owner.all_cats.values():
        if not foreign_partner(actor, partner, owner, game):
            continue
        state = pair_state(actor, partner, game)
        if state in ("ended", "unverified"):
            continue
        if partner.ID in actor.mate and actor.ID in partner.mate:
            return "current_cross_clan_mates"
        if state in ("secret_meetings", "secret_mates"):
            return "active_cross_clan_bond"
        relation = actor.relationships.get(partner.ID)
        if (
            partner.ID not in actor.previous_mates
            and actor.ID not in partner.previous_mates
            and relation is not None
            and relation.romance >= 30
        ):
            return "current_cross_clan_feelings"
    return recent_plan(actor, game)


def allowed(event, actor, owner, game):
    return event.event_id != EVENT or reason(actor, owner, game) is not None


def install_execute(owner, game, cats):
    if owner.__dict__.get("_ww_contextual_path_reflection", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if not allowed(self, self.main_cat, cats, game):
            return None
        return native(self, *args, **kwargs)

    owner.execute_event = execute
    owner._ww_contextual_path_reflection = True
