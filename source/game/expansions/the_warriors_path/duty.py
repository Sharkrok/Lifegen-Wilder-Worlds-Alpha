import re

from wilder_worlds_core.services import history_beginning

KEY = "brook_tick_duty"


def _record(cat):
    record = (cat.history.beginning or {}).get(KEY, {})
    if not isinstance(record, dict):
        raise ValueError("The saved tick-duty record needs review.")
    return record


def _deadline(record):
    assigned, months = record.get("assigned_moon"), record.get("months", 1)
    if any(type(value) is not int or value < 0 for value in (assigned, months)):
        return None
    return assigned + months


def weekly_deadline(record):

    assigned, until = record.get("assigned_week_tick"), record.get("until_week_tick")
    moon, months = record.get("assigned_moon"), record.get("months", 1)
    if (
        any(
            type(value) is not int or value < 0
            for value in (assigned, until, moon, months)
        )
        or months not in (1, 2)
        or assigned // 4 != moon
        or until != assigned + months * 4
    ):
        return None
    return until


def _timing(record, game):
    if any(key in record for key in ("assigned_week_tick", "until_week_tick")):
        from integration.quarter_moon.clock import Calendar

        clan = getattr(game, "clan", None)
        clock = getattr(clan, "_ww_weekly_clock", None)
        if clock is None:
            return None, weekly_deadline(record)
        return Calendar.load(clan.age, clock).tick, weekly_deadline(record)
    return getattr(getattr(game, "clan", None), "age", None), _deadline(record)


def tick_duty_active(cat, game=None):
    if cat is None or cat.dead:
        return False
    record = _record(cat)
    if record.get("status") != "active":
        return False
    current, deadline = _timing(record, game)

    if type(current) is not int or current < 0 or deadline is None:
        return True
    return current < deadline


def patrol_allowed(cat, patrol_type, category, game):
    return not tick_duty_active(cat, game) or (
        category == "clangen" and patrol_type in ("med", "herb_gathering")
    )


def duty_summary(cat, game):
    if not tick_duty_active(cat, game):
        return ""
    record = _record(cat)
    current, deadline = _timing(record, game)
    duration = "Saved deadline needs review."
    if deadline is not None and current is not None:
        if "assigned_week_tick" in record:
            remaining = max(0, deadline - current)
            duration = (
                str(remaining)
                + (" week" if remaining == 1 else " weeks")
                + " remaining."
            )
        else:
            duration = f"Until Clan moon {deadline}."
    return (
        "Tick duty - "
        + duration
        + " Medicine den work; herb-gathering patrols only. Mood: disgruntled."
    )


class DutyRules:
    def __init__(self, owner, event_factory):
        self.owner, self.event_factory = owner, event_factory

    def _resident(self, cat, game):
        if cat is None or cat.dead or getattr(cat, "faded", False):
            return False
        clan = getattr(game, "clan", None)
        groups = {"1"} | {str(c.group_ID) for c in getattr(clan, "all_other_clans", ())}
        group = str(getattr(cat.status, "group_ID", ""))
        if group not in groups or getattr(cat.status, "is_outsider", False):
            return False
        if group == "1" and not cat.status.alive_in_player_clan:
            return False
        for key in ("is_shunned", "is_lost"):
            value = getattr(cat.status, key, False)
            if value() if callable(value) else value:
                return False
        return self.owner.fetch_cat(cat.ID) is cat

    def _authority(self, cat, game, apprentice):
        mentor = (
            self.owner.fetch_cat(getattr(cat, "mentor", None)) if apprentice else None
        )
        group = str(cat.status.group_ID)
        if group == "1":
            officials = (game.clan.leader, game.clan.deputy)
        else:
            officials = []
            for role in ("leader", "deputy"):
                candidates = [
                    c
                    for c in self.owner.all_cats_list
                    if not c.dead
                    and not getattr(c, "faded", False)
                    and str(getattr(c.status, "group_ID", "")) == group
                    and str(c.status.rank) == role
                ]
                if len(candidates) > 1:
                    raise ValueError(
                        "Conflicting resident Clan officials need review before duty assignment."
                    )
                officials.append(candidates[0] if candidates else None)
        for authority in (mentor, *officials):
            if (
                self._resident(authority, game)
                and str(authority.status.group_ID) == group
            ):
                if authority.ID == cat.ID:
                    return None
                return authority
        return None

    def _finish(self, cat, game):
        duty = _record(cat)
        if duty.get("status") != "active":
            return False
        authority = self.owner.fetch_cat(duty.get("authority_id"))
        months = duty.get("months", 1)
        reason = str(duty.get("reason", "their assigned work"))
        amount, unit = (
            (months * 4, "weeks")
            if "assigned_week_tick" in duty
            else (months, "moon" if months == 1 else "moons")
        )
        text = (
            str(cat.name)
            + f" completes {amount} "
            + unit
            + " of tick duty in the medicine den, assigned"
            + (" by " + str(authority.name) if authority else "")
            + " for "
            + reason
            + ". Their usual duties resume."
        )
        if reason == "serious apprentice troublemaking" and duty.get("offense_event"):
            text = text.replace(
                "for serious apprentice troublemaking.",
                "after " + str(duty["offense_event"]).rstrip(".!?") + ".",
            )
        event = self.event_factory(
            text, ["misc"], [c.ID for c in (cat, authority) if c is not None]
        )
        duty.update(status="completed", completed_moon=game.clan.age, mood="normal")
        if "assigned_week_tick" in duty:
            duty["completed_week_tick"] = _timing(duty, game)[0]
        if str(getattr(cat, "thought", "")).startswith(
            "Feels disgruntled about tick duty"
        ):
            cat.thought = "Is relieved to have finished tick duty in the medicine den."
        game.cur_events_list.append(event)
        return True

    def expire(self, game):
        if getattr(game, "clan", None) is None:
            return 0
        current = game.clan.age
        if type(current) is not int or current < 0:
            raise ValueError("Tick-duty expiry needs the current Clan moon.")
        changed = 0
        for cat in list(self.owner.all_cats_list):
            duty = _record(cat)
            if duty.get("status") != "active":
                continue
            if cat.dead:
                duty.update(status="cancelled", mood="normal")
                changed += 1
                continue
            now, deadline = _timing(duty, game)
            if now is not None and deadline is not None and deadline <= now:
                changed += self._finish(cat, game)
        return changed

    def assign(
        self, event, actor, other, game, *, rendered_text=None, include_reason=True
    ):
        template = str(getattr(event, "text_template", ""))
        ident = str(getattr(event, "event_id", ""))

        if ident == "gen_misc_any_misc5":
            return None
        if (
            re.search(
                r"\b(?:murder\w*|kill\w*|maul\w*|war|raid\w*|blood|severely|death)\b",
                template,
                re.I,
            )
            or getattr(event, "injury", [])
            or getattr(event, "death", [])
        ):
            return None
        other_rank = str(getattr(getattr(other, "status", None), "rank", ""))
        cat = (
            other
            if (
                ident == "gen_misc_guardsneakout"
                or (
                    other is not None
                    and "apprentice" in other_rank
                    and "r_c" in template
                    and "apprentice"
                    not in str(getattr(getattr(actor, "status", None), "rank", ""))
                )
            )
            else actor
        )
        if (
            cat is None
            or cat.dead
            or cat.moons < 6
            or not self._resident(cat, game)
            or getattr(game, "clan", None) is None
        ):
            return None
        apprentice = "apprentice" in str(cat.status.rank)
        reason, severity = None, 0
        if re.search(
            r"(fell|falls|fall) asleep.{0,90}(guard|watch)|(?:guard|watch).{0,90}(fell|falls|fall) asleep",
            template,
            re.I,
        ):
            reason, severity = "falling asleep on guard duty", 3
        elif ident == "gen_misc_guardsneakout":
            reason, severity = "trying to slip past the camp guard", 2
        elif ident == "witnessed_twoleg_food":
            reason, severity = "accepting food from a Twoleg", 2
        elif apprentice and ident == "gen_misc_any_apprentice4":
            reason, severity = "trying to sneak out of camp", 2
        elif apprentice and re.search(
            r"disobey|ignore.{0,25}mentor|reckless|endanger|starts? a fight|prank|caus.{0,15}trouble|ruin.{0,20}(herb|prey)",
            template,
            re.I,
        ):
            reason = "serious apprentice troublemaking"
            severity = 5 if re.search(r"endanger|reckless|fight", template, re.I) else 2
        if reason is None:
            return None
        authority = self._authority(cat, game, apprentice)
        if authority is None:
            return None
        moon = game.clan.age
        if type(moon) is not int or moon < 0:
            raise ValueError("Tick-duty assignment needs the current Clan moon.")
        weekly = getattr(game, "_ww_weekly_loop_enabled", False) is True
        now_tick = None
        if weekly:
            from integration.quarter_moon.clock import Calendar

            clock = getattr(game.clan, "_ww_weekly_clock", None)
            if clock is None:
                raise ValueError("Tick-duty assignment needs the weekly clock.")
            now_tick = Calendar.load(moon, clock).tick
        old = _record(cat)
        if old.get("status") == "active":
            now, deadline = _timing(old, game)
            if deadline is None or now is None:
                raise ValueError(
                    "The saved active tick-duty deadline needs review before reassignment."
                )
            if deadline <= now:
                self._finish(cat, game)
        assigned = old.get("assigned_moon")
        if weekly:
            previous = old.get(
                "assigned_week_tick", assigned * 4 if type(assigned) is int else None
            )
            repeat = type(previous) is int and 0 < now_tick - previous <= 12
        else:
            repeat = type(assigned) is int and 0 < moon - assigned <= 3
        months = 2 if severity >= 4 or repeat or tick_duty_active(cat, game) else 1

        duty = dict(old)
        for key in (
            "completed_moon",
            "completed_week_tick",
            "assigned_week_tick",
            "until_week_tick",
        ):
            duty.pop(key, None)
        duty.update(
            status="active",
            assigned_moon=moon,
            months=months,
            apprentice_at_assignment=apprentice,
            reason=reason,
            authority_id=authority.ID,
            authority_role="mentor"
            if apprentice and str(authority.ID) == str(getattr(cat, "mentor", None))
            else "Clan leadership",
            mood="disgruntled",
            source_event_id=ident,
            location="medicine den",
            offense_event=str(
                rendered_text
                if rendered_text is not None
                else getattr(event, "text", "")
            ).strip(),
        )
        if weekly:
            duty.update(
                assigned_week_tick=now_tick, until_week_tick=now_tick + months * 4
            )
        amount, unit = (
            (months * 4, "weeks")
            if weekly
            else (months, "moon" if months == 1 else "moons")
        )
        history_beginning(cat)[KEY] = duty
        cat.thought = (
            f"Feels disgruntled about tick duty: {amount} "
            + unit
            + " of work in the medicine den."
        )
        return (
            str(authority.name)
            + " assigns "
            + str(cat.name)
            + f" {amount} "
            + unit
            + " of tick duty"
            + (" for " + reason if include_reason else "")
            + ". They must work in the medicine den and may only join herb-gathering patrols, leaving them disgruntled."
        )

    def count(self, game, anchor=None):
        if anchor is None:
            return sum(
                tick_duty_active(cat, game)
                for cat in self.owner.all_cats_list
                if cat.status.alive_in_player_clan
            )
        from wilder_worlds_core.hearing_jurisdiction import current_group
        from wilder_worlds_core.services import optional_callback

        group = current_group(anchor, game.clan)
        if (
            group is None
            or not self._resident(anchor, game)
            or self.owner.fetch_cat(anchor.ID) is not anchor
            or not getattr(anchor, "in_camp", False)
        ):
            return 0
        away = optional_callback(game, "native.camp.away_on_journey")
        if away is not None and away(anchor):
            return 0
        workers = 0
        for cat in self.owner.all_cats_list:
            if (
                str(cat.status.group_ID) != group
                or not self._resident(cat, game)
                or not getattr(cat, "in_camp", False)
                or cat.not_working()
                or away is not None
                and away(cat)
            ):
                continue
            record = _record(cat)
            if record.get("status") != "active":
                continue
            now, deadline = _timing(record, game)
            assigned = record.get("assigned_week_tick", record.get("assigned_moon"))

            if (
                type(now) is int
                and type(assigned) is int
                and deadline is not None
                and record.get("months") in (1, 2)
                and 0 <= assigned <= now < deadline
            ):
                workers += 1
        return workers
