from functools import wraps
from html import escape

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .services import optional_callback


EVENT = "gen_misc_guardsneakout"


def history(cat):
    value = cat.history.beginning
    if value is not None and not isinstance(value, dict):
        return None
    value = value or {}
    events = value.get("brook_life_events", [])
    return (
        value
        if isinstance(events, list) and all(isinstance(row, dict) for row in events)
        else None
    )


def in_camp(cat, owner, game):
    """A planned patrol reserves a cat's time, but they can still talk before leaving."""
    return present(cat, owner, game, before_departure=True)


def present(cat, owner, game, *, before_departure=False):
    if (
        cat is None
        or owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or cat.faded
        or not cat.in_camp
        or history(cat) is None
    ):
        return False
    group = current_group(cat, game.clan)
    if group is None or cat.status.is_lost(group) or cat.status.is_exiled(group):
        return False
    if before_departure:
        physical = optional_callback(game, "native.camp.physical-presence")
        if physical is not None:
            return bool(physical()(cat))
    away = optional_callback(game, "native.camp.away_on_journey")
    return not (away is not None and away(cat))


def _partner(subject, partner, owner, game):
    group = current_group(partner, game.clan)
    return (
        partner is not None
        and owner.all_cats.get(partner.ID) is partner
        and group is not None
        and group != current_group(subject, game.clan)
        and not partner.status.is_lost(group)
        and not partner.status.is_exiled(group)
    )


def _meeting(subject, partner, game, reason, source):
    clan = groups(game.clan)[current_group(partner, game.clan)]
    name = (
        str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan")
        + "Clan"
    )
    return dict(
        reason=reason,
        partner=partner.ID,
        source=source,
        text=f"{escape(str(subject.name))} had hoped to meet {escape(str(partner.name))} of {escape(name)} before being stopped.",
    )


def motive(subject, owner, game):
    if not present(subject, owner, game):
        return None
    beginning = history(subject)
    selected = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    if "interwoven-fates" in selected:
        from expansions.interwoven_fates import (
            cross_clan_records as records,
            courtship_progress,
        )

        try:
            for key, row in sorted(records.mapping(subject).items()):
                if not isinstance(row, dict) or not isinstance(row.get("cats"), list):
                    continue
                partner = next(
                    (owner.all_cats.get(i) for i in row["cats"] if i != subject.ID),
                    None,
                )
                if not _partner(subject, partner, owner, game):
                    continue
                if records.mapping(partner).get(key) != row:
                    continue
                pair = records.find(subject, partner)
                courtship_progress._pair(pair, subject, partner, game.clan.age)
                relation = subject.relationships.get(partner.ID)
                if (
                    pair["stage"] in ("secret_meetings", "secret_mates")
                    and not pair["revealed"]
                    and relation is not None
                    and relation.romance >= 20
                ):
                    return _meeting(
                        subject, partner, game, "cross_clan_meeting", pair["key"]
                    )
        except (ValueError, TypeError, KeyError):
            pass
    for identifier in sorted(subject.mate):
        partner = owner.all_cats.get(identifier)
        if _partner(subject, partner, owner, game) and subject.ID in partner.mate:
            return _meeting(subject, partner, game, "cross_clan_mate", partner.ID)
    if subject.joined_df and not beginning.get("brook_soul_lost"):
        return dict(
            reason="dark_forest",
            source=subject.ID,
            text=f"{escape(str(subject.name))} had been looking for a secluded place to meet their Dark Forest allies.",
        )
    if "beneath-silverpelt" in selected and str(subject.status.rank) != "leader":
        from expansions.beneath_silverpelt import false_signs

        state = getattr(game.clan, "_ww_journal", None)
        if state is not None and not state.error and not state.save_error:
            try:
                plots = false_signs.read(state)["plots"]
                edges = None
                for uid, row in sorted(plots.items()):
                    dates = [row.get("agreed"), row.get("endorsed")]
                    if (
                        row["actor"] != subject.ID
                        or type(dates[0]) is not int
                        or any(
                            value is not None
                            and (
                                type(value) is not int
                                or not 0 <= value <= game.clan.age
                            )
                            for value in dates
                        )
                        or not 0
                        <= game.clan.age
                        - max(value for value in dates if value is not None)
                        <= 12
                    ):
                        continue
                    if edges is None:
                        edges = false_signs.family(owner, game)
                    pair = false_signs.pair(row, owner, game, edges, present=False)
                    if pair is None or not false_signs.ready(row, *pair):
                        continue
                    relative = pair[1]
                    return dict(
                        reason="false_sign_plot",
                        source=uid,
                        partner=relative.ID,
                        text=f"{escape(str(subject.name))} had hoped to work in private on the false-StarClan-sign plot agreed with {escape(str(relative.name))}.",
                    )
            except (ValueError, TypeError, KeyError):
                pass
    return None


def allowed(event, guard, subject, owner, game):
    if event.event_id != EVENT:
        return True
    return (
        guard is not subject
        and present(guard, owner, game)
        and present(subject, owner, game)
        and current_group(guard, game.clan) == current_group(subject, game.clan)
        and motive(subject, owner, game) is not None
    )


def candidates(event, cats, guard, owner, game):
    return (
        [cat for cat in cats if allowed(event, guard, cat, owner, game)]
        if event.event_id == EVENT
        else cats
    )


def install_execute(owner, game, cats):
    if owner.__dict__.get("_ww_explained_sneaking", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if self.event_id != EVENT:
            return native(self, *args, **kwargs)
        guard, subject = self.main_cat, self.random_cat
        if not allowed(self, guard, subject, cats, game):
            return None
        from integration.quarter_moon.clock import Calendar
        from .accessory_milestones import atomic
        from .life_events import brook_record_life

        now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
        key = f"sneaking|{now.tick}|{guard.ID}|{subject.ID}|{self.event_id}"
        if any(
            row.get("key") == key + "|subject"
            for row in history(subject).get("brook_life_events", ())
        ):
            return None
        plan = motive(subject, cats, game)
        result = []

        def commit():
            before = {id(row) for row in game.cur_events_list}
            result.append(native(self, *args, **kwargs))
            entries = [
                row
                for row in game.cur_events_list
                if id(row) not in before
                and {guard.ID, subject.ID} <= set(row.cats_involved)
            ]
            if not entries:
                return False

            story = (self.text + " " + self.additional_event_text).strip()
            details = dict(
                plan, guard=guard.ID, subject=subject.ID, ww_tick=now.tick, private=True
            )
            brook_record_life(
                [guard, subject],
                now.moon,
                game.clan.name,
                "Caught sneaking with a motive",
                story + " " + plan["text"],
                details,
                key=key + "|subject",
                recipients=[subject.ID],
            )
            brook_record_life(
                [guard, subject],
                now.moon,
                game.clan.name,
                "Caught a cat sneaking out",
                story,
                dict(guard=guard.ID, subject=subject.ID, ww_tick=now.tick),
                key=key + "|guard",
                recipients=[guard.ID],
            )
            entries[-1].text += " " + plan["text"]
            return True

        atomic(game, [guard, subject], commit)
        return result[0]

    owner.execute_event = execute
    owner._ww_explained_sneaking = True
