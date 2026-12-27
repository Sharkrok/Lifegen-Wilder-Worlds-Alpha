from .residence import read as residence
from .residence_resources import medical_scope
from .territory_actions import TerritoryActions


class ActivityHost:
    def __init__(self, maps):
        self.maps, self.bound = maps, maps.bind()
        self.game, self.owner = maps.home.game, maps.home.owner
        self.scope = maps.scope()
        self.get_saved, self.set_saved = maps.home.get_saved, maps.home.set_saved

    def frame(self):
        return self.bound.frame()

    def same_frame(self, frame):
        return self.bound.same_frame(frame) and self.maps.scope() == self.scope

    def read(self):
        return self.bound.read()

    def holders(self):
        return self.maps.home.holders()

    def commit(self, expected, proposed):
        if self.maps.scope() != self.scope:
            raise ValueError("The exploration residence changed.")
        return self.bound.commit(expected, proposed)


class LocalActions(TerritoryActions):
    def __init__(self, host, admission, **kwargs):
        super().__init__(host, **kwargs)
        self.admission = admission

    def available(self, actor):
        return self.admission(actor)


class ResidenceActions:
    def __init__(self, home, maps):
        self.home, self.maps = home, maps
        self.game, self.owner = home.game, home.owner
        self.running = False

    def available(self, actor, *, supervised=False):
        from wilder_worlds_core.early_training import pupil

        current = residence(self.owner, self.game)
        if current["kind"] == "home":
            return self.home.available(actor, supervised=supervised)
        return bool(
            current["kind"] in ("foreign", "outside")
            and actor is not None
            and self.owner.all_cats.get(actor.ID) is actor
            and not actor.dead
            and not getattr(actor, "faded", False)
            and actor.in_camp
            and (actor.moons >= 6 or supervised and current["kind"] == "foreign" and pupil(actor))
            and not actor.not_working()
            and not self.home.away(actor)
            and str(actor.status.group) == current["group_type"]
            and actor.status.group_ID == current["group"]
            and (current["group"] is not None or actor is self.game.clan.your_cat)
        )

    def perform(self, expected, site_id, actor, action, *, period="daytime"):
        if self.running:
            raise ValueError("A residence exploration activity is already active.")
        if residence(self.owner, self.game)["kind"] == "home":
            return self.home.perform(expected, site_id, actor, action, period=period)
        if (
            action == "forage"
            and residence(self.owner, self.game)["group_type"] == "household"
        ):
            return False, "Herbs are not gathered or stored for a household."
        if not self.available(actor):
            return False, "Choose an available cat from the current residence."
        self.running = True
        try:
            host = ActivityHost(self.maps)
            actions = LocalActions(
                host,
                self.available,
                rng=self.home.rng,
                event_factory=self.home.event_factory,
                resource_key=lambda supply: supply.active_key,
                describe=self.home.describe,
                herb_pool=self.home.herb_pool,
            )
            with medical_scope(self.game, actor):
                return actions.perform(expected, site_id, actor, action, period=period)
        finally:
            self.running = False

    def available_action(self, actor, action, *, period="daytime"):
        if not self.available(actor):
            return False
        from .territory_surveys import permission

        if permission(self.owner, self.game, actor, period):
            return False
        current = residence(self.owner, self.game)
        if action == "hunt":
            return current["kind"] == "outside" and getattr(self.game.clan, "freshkill_pile", None) is not None
        if action == "travel":
            from wilder_worlds_core.outsider_regions import travel_error

            return current["kind"] == "outside" and not travel_error(actor, self.game.clan.age)
        if action == "offer_prey":
            pile = getattr(self.game.clan, "freshkill_pile", None)
            return current["kind"] == "outside" and pile is not None and sum(pile.active_pile.values()) >= 1
        return not (
            action == "forage"
            and current["group_type"] == "household"
        )
