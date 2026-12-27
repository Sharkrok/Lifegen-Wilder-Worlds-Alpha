import logging
from threading import Lock
from contextlib import contextmanager

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.read_queries import patrol_batch
from .patrol_receipts import begin, complete, expedition_decision

logger = logging.getLogger(__name__)


class PatrolExecution:
    def __init__(self, host, summarize, *, host_for=None, pending_states=lambda: ()):
        self.host, self.summarize = host, summarize
        self.host_for, self.pending_states = host_for, pending_states
        self.lock = Lock()
        self.pending = None

    def _flush(self, *, allow_reloaded_world=False):
        execution = self.pending
        if (
            execution is not None
            and allow_reloaded_world
            and self.host.game.clan is not execution["frame"][0]
        ):
            self.pending = execution = None
        if execution is not None:
            host = execution.get("host", self.host)
            if not host.same_frame(execution["frame"]):
                raise ValueError(
                    "Reload the last save before continuing an interrupted patrol."
                )
            if "outcome" not in execution:
                raise ValueError(
                    "The patrol was interrupted. Reload the last save before saving or starting another patrol."
                )
            state = host.read()
            proposed = complete(state, execution["key"], **execution["outcome"])
            if proposed != state:
                host.commit(state, proposed)
            self.pending = None
        states = [self.host.read(), *self.pending_states()]
        if any(
            row["status"] == "pending"
            for state in states
            for row in state.get("patrols", {}).get("records", {}).values()
        ):
            raise ValueError(
                "This save contains an unfinished patrol outcome that needs review; it cannot be replayed."
            )

    def flush(self):

        with self.saving():
            pass

    def depart_expedition(self, patrol):
        with self.saving():
            context = patrol._ww_territory_route
            host = self.host_for(context) if self.host_for is not None else self.host
            if not host.same_frame(context["frame"]):
                raise ValueError(
                    "The Clan or week changed before the expedition departed."
                )
            state = host.read()
            if state["revision"] != context["revision"]:
                raise ValueError("Territory changed before the expedition departed.")
            clan = host.game.clan
            clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
            delegate = context.get("expedition_delegate")
            proposed, key = begin(
                state,
                site=context["site"]["id"],
                kind="expedition",
                cats=context["cat_ids"],
                event=patrol.patrol_event.patrol_id,
                path=None,
                moon=clock.moon,
                week=clock.week,
                neighbor=context["site"].get("neighbor"),
                expedition=context["expedition"],
                leader=context["expedition_leader"],
                delegate=delegate.ID if delegate else None,
            )
            host.commit(state, proposed)
            return key

    @contextmanager
    def saving(self):

        if not self.lock.acquire(blocking=False):
            raise ValueError(
                "Wait for the patrol to finish before saving or starting another patrol."
            )
        try:
            self._flush(allow_reloaded_world=True)
            yield
        finally:
            self.lock.release()

    def run(self, patrol, path, execute, check):
        if not self.lock.acquire(blocking=False):
            raise ValueError("A patrol outcome is already being processed.")
        try:
            previous = getattr(patrol, "_ww_territory_execution", None)
            if previous is not None:
                if previous["path"] != path or not previous.get(
                    "host", self.host
                ).same_frame(previous["frame"]):
                    raise ValueError(
                        "This patrol already has a different decision or saved date."
                    )
                if "result" not in previous:
                    raise ValueError(
                        "This patrol was interrupted and cannot be executed again. Reload the last save."
                    )
                self._flush()
                return previous["result"]
            self._flush(allow_reloaded_world=True)
            check()
            context = patrol._ww_territory_route
            host = self.host_for(context) if self.host_for is not None else self.host
            state = host.read()
            clock = Calendar.load(
                self.host.game.clan.age,
                getattr(self.host.game.clan, "_ww_weekly_clock", None),
            )
            expedition = context.get("expedition")
            if expedition:
                key = context["expedition_receipt"]
                delegate = context.get("expedition_delegate")
                proposed = expedition_decision(
                    state,
                    key,
                    path,
                    source=expedition,
                    cats=context["cat_ids"],
                    leader=context["expedition_leader"],
                    clock=clock,
                    delegate=delegate.ID if delegate else None,
                )
            else:
                proposed, key = begin(
                    state,
                    site=context["site"]["id"],
                    kind=context["kind"],
                    cats=context["cat_ids"],
                    event=patrol.patrol_event.patrol_id,
                    path=path,
                    moon=clock.moon,
                    week=clock.week,
                    neighbor=context["site"].get("neighbor"),
                    period=context.get("activity_period"),
                )
            host.commit(state, proposed)
            # The territory ledger lives in cat histories. Include its in-memory
            # intent in the same rollback, after any earlier patrol was flushed.
            graph = getattr(patrol, "_ww_outcome_graph", None)
            if graph is not None:
                graph.object(self)
            execution = dict(key=key, path=path, frame=host.frame(), host=host)
            patrol._ww_territory_execution = execution
            self.pending = execution

            result = execute()
            execution["result"] = result
            try:
                execution["outcome"] = self.summarize(patrol, path, result)
                self._flush()
            except Exception:
                # The last automatic crew has no next departure to retry this
                # write before the week changes. Never repeat native effects.
                if graph is not None or patrol_batch() is not None:
                    if "outcome" not in execution or self.pending is not execution:
                        raise
                    self._flush()
                    return result
                logger.exception(
                    "Native patrol completed; location result publication remains pending"
                )
            return result
        finally:
            self.lock.release()


@contextmanager
def save_scope(game):

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if (
        runtime is not None
        and "beyond-the-borders" in runtime.selected
        and game.clan is not None
    ):
        with runtime.get("beyond-the-borders.patrol-saving")():
            yield
    else:
        yield
