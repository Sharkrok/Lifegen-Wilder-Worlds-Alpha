from copy import deepcopy
from hashlib import sha256
import json

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import optional_callback
from . import patrol_expeditions as expeditions
from .patrol_receipts import patrol_names


class Reports:
    def __init__(self, owner, game, routes):
        self.owner, self.game, self.routes = owner, game, routes

    def snapshot(self):
        return self.routes.read()

    def stamp(self, state):
        game = self.game
        return sha256(
            json.dumps(
                dict(
                    group=current_group(game.clan.your_cat, game.clan),
                    actor=game.clan.your_cat.ID,
                    tick=Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick,
                    state=state,
                ),
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode()
        ).hexdigest()

    def read(self):
        state = self.snapshot()
        game = self.game
        clock = Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
        ready = expeditions.available(state, clock)
        assigned = optional_callback(game, "weekly.report-order.find")
        rows = []
        for report in reversed(expeditions.reports(state, clock)):
            source = state["patrols"]["records"][report["source"]]
            available_source = next(
                (key for key in (report["attempt"], report["source"]) if key in ready),
                None,
            )
            plan = (
                assigned(available_source)
                if assigned is not None and available_source is not None
                else None
            )
            family = (
                ready[available_source]["expedition_kind"]
                if available_source is not None
                else report["stage"]
            )
            spec = expeditions.FAMILIES[family]
            people = source["cats"]
            names = list(
                patrol_names(
                    people,
                    source["outcome"],
                    getattr(getattr(game.clan, "_ww_journal", None), "records", {}),
                    self.owner.fetch_cat,
                ).values()
            )
            latest = state["patrols"]["records"].get(report["attempt"])
            rows.append(
                dict(
                    id=report["source"],
                    source=available_source,
                    group=current_group(game.clan.your_cat, game.clan),
                    location=report["location"],
                    objective=spec["objective"],
                    moon=report["moon"],
                    week=report["week"],
                    origin=report["origin"],
                    reporters=people if report["origin"] == "patrol" else [],
                    reporter_names=names,
                    text=source["outcome"]["narrative"],
                    latest=latest["outcome"].get("narrative", "") if latest else "",
                    status=report["status"],
                    minimum=spec["event"]["min_cats"],
                    plan=deepcopy(plan),
                    expected=self.stamp(state),
                )
            )
        return rows

    def ticket(self, source, expected):
        state = self.snapshot()
        if self.stamp(state) != expected:
            raise ValueError(
                "The report or territory changed. Review the current report before giving an order."
            )
        clock = Calendar.load(self.game.clan.age, self.game.clan._ww_weekly_clock)
        site = expeditions.available(state, clock).get(source)
        if site is None:
            raise ValueError(
                "This report has already been followed up or is no longer current."
            )
        family = expeditions.FAMILIES[site["expedition_kind"]]
        return dict(
            group=current_group(self.game.clan.your_cat, self.game.clan),
            source=source,
            site=site["id"],
            location=site["name"],
            objective=family["objective"],
            minimum=family["event"]["min_cats"],
        )

    def route(self, order, people, leader, period):
        if order["group"] != current_group(self.game.clan.your_cat, self.game.clan):
            raise ValueError("This follow-up belongs to another Clan.")
        state = self.snapshot()
        return self.routes.prepare(
            state,
            order["site"],
            people,
            "border",
            expedition=order["source"],
            leader=leader,
            period=period,
        )

    def register(self):
        from wilder_worlds_core.services import register_optional_callbacks

        register_optional_callbacks(
            self.game,
            {
                "native.leader.reports": self.read,
                "native.leader.report-ticket": self.ticket,
                "native.leader.report-route": self.route,
            },
        )
