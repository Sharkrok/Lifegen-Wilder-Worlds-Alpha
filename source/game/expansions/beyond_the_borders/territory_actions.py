from copy import deepcopy
from . import flood_routes
import random

from integration.quarter_moon.clock import Calendar
from integration.quarter_moon import rewards
from wilder_worlds_core.services import rank, history_beginning
from .herbs import habitat_herbs
from .patrol_locations import REALM_SITES
from .territory_inventory import collect
from . import territory_surveys as surveys


class TerritoryActions:
    def __init__(
        self,
        host,
        *,
        rng,
        event_factory,
        away=lambda cat: False,
        blocked=lambda: False,
        resource_key=None,
        describe=None,
        herb_pool=None,
    ):
        self.host, self.game, self.owner = host, host.game, host.owner
        self.rng, self.event_factory = rng, event_factory
        self.away, self.blocked = away, blocked
        self.running = False
        self.resource_key = resource_key
        self.describe, self.herb_pool = describe, herb_pool

    def clock(self):
        clan = self.game.clan
        return Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))

    def available(self, actor):
        return bool(
            actor is not None
            and self.owner.all_cats.get(actor.ID) is actor
            and actor.status.alive_in_player_clan
            and actor.in_camp
            and actor.moons >= 6
            and actor.available_to_work()
            and not self.away(actor)
        )

    def perform(self, expected, site_id, actor, action, *, period="daytime"):
        if self.running:
            raise ValueError("A territory activity is already active")
        if getattr(self.game, "_ww_weekly_loop_enabled", False) is not True:
            raise ValueError("Territory activities require the native weekly calendar")
        if getattr(self.game, "_ww_weekly_turn_processing", False):
            raise ValueError("Wait for the current weekly turn before exploring.")
        current = self.host.read()
        if current != expected:
            return False, "The territory changed. Reopen the map."
        if not self.available(actor):
            return False, "This cat is unavailable for a territory activity."
        if reason := surveys.permission(self.owner, self.game, actor, period):
            return False, reason
        site = current["sites"].get(site_id)
        if (
            not site
            or not site["discovered"]
            or not site["available"]
            or site["category"] in (*REALM_SITES, "meeting")
        ):
            return False, "This location is undiscovered or currently inaccessible."
        closure = flood_routes.restriction(self.game, current, site)
        if closure == flood_routes.HIGH:
            return False, "The path is underwater. Choose another route."
        if closure and action != "observe":
            return False, "Check the bank first or wait a week."
        if site["category"] == "moonplace" and self.blocked():
            return False, "The ancestral route is currently inaccessible."
        allowed = {"water": {"forage", "observe"}, "moonplace": {"commune"}}
        if action != "scout" and action not in allowed.get(
            site["category"], {"observe"}
        ):
            return False, "That activity is unavailable here."
        if action == "commune" and rank(actor) not in {
            "leader",
            "medicine cat",
            "medicine cat apprentice",
        }:
            return False, "An ancestral visit needs a medicine cat or leader."
        clock = self.clock()
        token = surveys.actor_token(clock.tick, actor, period)
        used = current.get("used_weeks", {})
        if not isinstance(used, dict):
            raise ValueError("Weekly territory activity records need review")
        if reason := surveys.spent(current, actor, clock, period, self.game):
            return False, reason
        unknown = [
            row
            for row in current["sites"].values()
            if not row["discovered"]
            and row["available"]
            and not row.get("quest")
            and row["category"] not in (*REALM_SITES, "meeting", "realm")
        ]
        if action == "scout":
            if not unknown:
                return False, "All nearby ordinary routes have been mapped."
            if current.get("last_scout") == clock.moon:
                return False, "The Clan has already sent a scouting party this moon."
        supply = self.game.clan.herb_supply
        herbs = (
            (
                self.herb_pool(site)
                if self.herb_pool is not None
                else habitat_herbs(site, supply.base_herb_list)
            )
            if action == "forage" and supply is not None
            else []
        )
        if action == "forage" and not herbs:
            return False, "No suitable herbs can be collected here."

        participants = {cat.ID: cat for cat in [*self.host.holders(), actor]}
        histories = [
            (cat.history, cat.history.beginning) for cat in participants.values()
        ]
        fields = []
        for obj, names in (
            (actor, ("experience", "_ww_weekly_reward_carry")),
            (self.game.clan, ("_ww_weekly_reward_carry",)),
        ):
            fields += [
                (obj, name, hasattr(obj, name), deepcopy(getattr(obj, name, None)))
                for name in names
            ]
        stock = (
            {
                name: deepcopy(getattr(supply, name))
                for name in ("_storage_groups", "_collected_groups", "log")
            }
            if supply is not None
            else {}
        )
        events = self.game.cur_events_list
        events_before = list(events)
        patrolled = self.game.patrolled
        patrolled_before = list(patrolled)
        saved = self.host.get_saved()
        rng_state, native_state = self.rng.getstate(), random.getstate()
        frame = self.host.frame()
        player = self.game.clan.your_cat
        from wilder_worlds_core.services import optional_callback

        record_time = optional_callback(self.game, "weekly.territory.record")
        book = getattr(self.game.clan, "_ww_journal", None)
        if record_time is not None and (
            book is None or not isinstance(book.extra, dict) or book.error
        ):
            raise ValueError(
                "The weekly timetable is unavailable. Reload your last save before exploring."
            )
        journal_before = (
            (book.extra, dict(book.extra), book.dirty)
            if record_time is not None
            else None
        )
        self.running = True
        try:
            proposal = deepcopy(current)
            text = ""
            discovered = None
            collected = None
            survey = None
            if action == "scout":
                proposal["last_scout"] = clock.moon
                if self.rng.random() < 0.7:
                    discovered = self.rng.choice(unknown)["id"]
                    target = proposal["sites"][discovered]
                    target.update(
                        discovered=True, found_moon=clock.moon, found_week=clock.week
                    )
                    from .residence_ecology import SOURCE

                    if target.get("source") == SOURCE:
                        target["discovery_source"] = "territory scouting"
                    else:
                        target["source"] = "territory scouting"
                    text = (
                        str(actor.name)
                        + " discovers "
                        + proposal["sites"][discovered]["name"]
                        + ". The route is recorded in the territory map."
                    )
                else:
                    text = (
                        str(actor.name)
                        + " scouts unfamiliar ground, but finds no safe new route this moon."
                    )
            elif action == "forage":
                herb = self.rng.choice(herbs)
                resource_key = (
                    self.resource_key(supply)
                    if self.resource_key is not None
                    else supply.PLAYER_CLAN_KEY
                )
                count = rewards.carry(
                    self.game.clan, "territory-herb:" + resource_key + ":" + herb, 1
                )
                collect(supply, herb, count, key=resource_key)
                collected = dict(herb=herb, amount=count)
                text = (
                    str(actor.name)
                    + " gathers "
                    + str(count)
                    + " "
                    + herb
                    + " at "
                    + site["name"]
                    + "."
                    if count
                    else str(actor.name)
                    + " checks the herb patches at "
                    + site["name"]
                    + "; no full bundle is ready to bring back yet."
                )
            elif action == "commune":
                text = (
                    str(actor.name)
                    + " rests at "
                    + site["name"]
                    + ". The ancestors offer quiet reassurance, but no new prophecy."
                )
            else:
                text = (
                    str(actor.name)
                    + " studies the paths around "
                    + site["name"]
                    + ", learning the scents and safe approaches."
                )
            if closure:
                text = (
                    f"{actor.name} tests the mud at {site['name']} one paw at a time. "
                    "The bank holds. Patrols can use the path again."
                )
            if self.describe is not None and action in ("observe", "scout"):
                surveyed = proposal["sites"][discovered or site_id]
                survey = surveys.observation(
                    self.describe(proposal, surveyed), surveyed
                )
                if not closure:
                    text += " " + surveys.summary(survey)
            receipt = dict(
                site=site_id,
                action=action,
                moon=clock.moon,
                week=clock.week,
                discovered=discovered,
                collected=collected,
                period=period,
                actor=actor.ID,
                site_name=site["name"],
            )
            if survey is not None:
                receipt["survey"] = survey
            proposal.setdefault("used_weeks", {})[token] = receipt
            proposal["sites"][site_id]["visits"].append(
                dict(
                    moon=clock.moon,
                    week=clock.week,
                    cat=actor.ID,
                    action=action,
                    period=period,
                )
            )
            if closure:
                proposal["sites"][site_id]["visits"][-1]["bank_check"] = True
            proposal["journal"].append(
                dict(moon=clock.moon, week=clock.week, text=text, cats=[actor.ID])
            )
            committed = self.host.commit(current, proposal)
            rewards.apply(self.game, actor, "experience", 2)
            actor.history.beginning = deepcopy(actor.history.beginning)
            event_key = "poi|" + str(committed["revision"]) + "|" + token
            from hashlib import sha256
            from wilder_worlds_core.personal_knowledge import learn

            prefix = "location:" + sha256(current["clan"].encode()).hexdigest() + ":"
            topics = ["experience:territory", prefix + site_id]
            if discovered is not None:
                topics.append(prefix + discovered)
            if collected and collected["amount"] > 0:
                topics.append("herb:" + collected["herb"])
            details = dict(
                method="territory activity",
                event_key=event_key,
                action=action,
                site=site_id,
                site_name=site["name"],
                territory=current["clan"],
                tick=clock.tick,
                collected=deepcopy(collected),
                discovered=discovered,
                participants=[actor.ID],
            )
            learn(actor, topics, clock.moon, event_key, details)
            history_beginning(actor).setdefault("brook_life_events", []).append(
                dict(
                    moon=clock.moon,
                    week=clock.week,
                    kind="territory",
                    key=event_key,
                    text=text,
                    involved=[actor.ID],
                    details=dict(
                        knowledge_learned=topics, learner_ids=[actor.ID], **details
                    ),
                )
            )
            if record_time is not None:
                record_time(actor, receipt, event_key, text)
            if actor.ID not in patrolled:
                patrolled.append(actor.ID)
            events.append(self.event_factory(text, ["misc"], [actor.ID]))
            if not self.host.same_frame(frame) or self.game.clan.your_cat is not player:
                raise ValueError("The active world changed during territory activity")
        except BaseException:
            for history, beginning in histories:
                history.beginning = beginning
            for obj, name, existed, value in fields:
                if existed:
                    setattr(obj, name, value)
                elif hasattr(obj, name):
                    delattr(obj, name)
            for name, value in stock.items():
                setattr(supply, name, value)
            events[:] = events_before
            patrolled[:] = patrolled_before
            self.host.set_saved(saved)
            if journal_before is not None:
                extra, contents, dirty = journal_before
                extra.clear()
                extra.update(contents)
                book.extra, book.dirty = extra, dirty
            self.rng.setstate(rng_state)
            random.setstate(native_state)
            raise
        finally:
            self.running = False
        return True, text
