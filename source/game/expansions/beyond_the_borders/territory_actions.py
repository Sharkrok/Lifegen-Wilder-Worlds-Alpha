from copy import deepcopy
from . import flood_routes
from wilder_worlds_core import field_conditions as conditions
import random

from integration.quarter_moon.clock import Calendar
from integration.quarter_moon import rewards
from wilder_worlds_core.services import rank, history_beginning, skill_paths
from .herbs import habitat_herbs
from .patrol_locations import REALM_SITES, site_fits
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

    def available(self, actor, *, supervised=False):
        from wilder_worlds_core.early_training import pupil

        return bool(
            actor is not None
            and self.owner.all_cats.get(actor.ID) is actor
            and actor.status.alive_in_player_clan
            and actor.in_camp
            and (actor.moons >= 6 or supervised and pupil(actor))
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
        outside = (current.get("residence_scope") or {}).get("kind") == "outside"
        from wilder_worlds_core import outsider_factions, outsider_reputation

        contact = None
        faction = None
        contact_group = site.get("contact_clan")
        if site["category"] == "clan_contact":
            if action not in outsider_reputation.ACTIONS:
                return False, "Choose how you want to approach this Clan."
            contact = outsider_reputation.contact(actor, contact_group, action, self.owner, self.game)
            if contact is None:
                return False, "There is no available Clan cat for this encounter right now."
        if action in outsider_factions.ACTIONS:
            if not outside:
                return False, "Only outsiders can approach City groups here."
            faction = outsider_factions.claim(self.game.clan, site_id)
            contact = outsider_factions.contact(actor, faction, self.owner, self.game, action)
            if contact is None:
                return False, "There is no available group member to speak with here right now."
        travel = None
        if outside and site.get("region"):
            from wilder_worlds_core import outsider_regions

            place = outsider_regions.location(actor)
            if place is not None and site["region"] != place[0]:
                if action != "travel":
                    return False, "Travel to this region before exploring its locations."
                if reason := outsider_regions.travel_error(actor, self.clock().moon, site["region"]):
                    return False, reason
                travel = dict(origin=place[0], destination=site["region"])
        if action == "travel" and travel is None:
            return False, "Choose a location in another region."
        options = allowed.get(site["category"], {"observe"}).copy()
        if faction is not None:
            options = set(outsider_factions.ACTIONS)
        elif contact is not None:
            options = set(outsider_reputation.ACTIONS)
        if outside and site_fits(site, "hunting"):
            options.add("hunt")
        if outside and site.get("region") == "Farm" and site_fits(site, "med"):
            options.add("forage")
        if action not in ("scout", "travel") and action not in options:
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
        if action == "request_join" and (reason := outsider_reputation.application_error(actor, contact_group, clock.tick)):
            return False, reason
        unknown = [
            row
            for row in current["sites"].values()
            if not row["discovered"]
            and row["available"]
            and not row.get("quest")
            and row["category"] not in (*REALM_SITES, "meeting", "realm", "clan_contact")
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
        pile = getattr(self.game.clan, "freshkill_pile", None)
        if action == "offer_prey" and (pile is None or sum(pile.active_pile.values()) < 1):
            return False, "You need prey in your own food supply to share it."
        prey = []
        if action == "hunt":
            from wilder_worlds_core.wildlife_habitats import profile
            field = conditions.wildlife(site, profile(site["biome"], site.get("habitat_camp", "")),
                                        self.game.clan.current_season)
            prey = sorted(set(field["land"] + list(field["fish"])))
            if pile is None or not prey:
                return False, "There is no suitable prey to hunt here."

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
        food_before = deepcopy(pile.pile) if action in ("hunt", "offer_prey") else None
        contact_graph = None
        faction_before = deepcopy(outsider_factions.groups(self.game.clan)) if faction is not None else None
        if contact is not None:
            from wilder_worlds_core.object_graph import Graph

            contact_graph = Graph()
            for cat in (actor, contact):
                contact_graph.object(cat.history)
                contact_graph.relationships(cat)
                if action in ("raid_faction", "revenge_faction"):
                    contact_graph.visit(cat.injuries)
                    fields.append((cat, "also_got", hasattr(cat, "also_got"), getattr(cat, "also_got", None)))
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
            caught = None
            encounter = None
            survey = None
            clue = None
            followed = surveys.clue_for(current, clock.tick, actor.ID, site_id)
            if faction is not None:
                encounter, text = outsider_factions.interact(
                    actor, contact, faction, action, clock.tick, token, self.game, self.rng, site)
            elif contact is not None:
                encounter, text = outsider_reputation.encounter(
                    actor, contact, contact_group, action, clock.tick, token, self.game, self.rng)
            elif action == "travel":
                text = (f"{actor.name} leaves {travel['origin']} and travels to {travel['destination']}, "
                        f"settling near {site['name']} for now.")
            elif action == "scout":
                proposal["last_scout"] = clock.moon
                if followed or self.rng.random() < 0.7:
                    discovered = followed or self.rng.choice(unknown)["id"]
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
                        + (" follows the trail from " + site["name"] + " and reaches " if followed else " discovers ")
                        + proposal["sites"][discovered]["name"]
                        + ". The route is recorded in the territory map."
                    )
                else:
                    text = (
                        str(actor.name)
                        + " scouts unfamiliar ground, but finds no safe new route this moon."
                    )
            elif action == "hunt":
                animal = self.rng.choice(prey)
                experience = max(0, actor.experience)
                chance = 0.42 + min(0.30, experience / 500)
                if "HUNTER" in skill_paths(actor):
                    chance += 0.12
                chance += conditions.catch_adjustment(field) / 100
                if actor.moons < 12:
                    chance -= 0.10
                if self.rng.random() < chance:
                    size = conditions.size(animal, field)
                    amount = 1 if size in ("very_small", "small") else 3 if size == "huge" else 2
                    pile.add_freshkill(amount, apply_outsider_yield=False)
                    caught = dict(prey=animal, amount=amount)
                    text = f"{actor.name} catches a {conditions.describe_prey(animal, field)} at {site['name']} and carries it home."
                else:
                    caught = dict(prey=None, amount=0)
                    text = f"{actor.name} picks up the trail of a {animal} at {site['name']}, but it slips away. The hunt yields no prey."
            elif action == "forage":
                herb = self.rng.choice(herbs)
                resource_key = (
                    self.resource_key(supply)
                    if self.resource_key is not None
                    else supply.PLAYER_CLAN_KEY
                )
                level = conditions.herb_level(len(herbs), getattr(self.game.clan, "current_season", ""))
                extra = level >= 3 and self.rng.random() < (level - 2) * 0.20
                count = rewards.carry(
                    self.game.clan, "territory-herb:" + resource_key + ":" + herb, 1 + int(extra)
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
            elif action == "observe":
                clue = followed or surveys.new_clue(current, site, unknown, actor.ID)
                if clue:
                    text += (f" {actor.name} notices {surveys.clue_text(current, clue)}. "
                             "It may be worth returning here to follow the trail.")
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
            if caught is not None:
                receipt["caught"] = caught
            if travel is not None:
                receipt["travel"] = travel
            if encounter is not None:
                receipt["contact"] = encounter
            if clue is not None:
                receipt["route_clue"] = clue
            if action == "scout" and followed is not None:
                receipt["followed_clue"] = followed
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
            if travel is not None:
                outsider_regions.move(actor, clock.moon, site)
            event_key = "poi|" + str(committed["revision"]) + "|" + token
            from hashlib import sha256
            from wilder_worlds_core.personal_knowledge import learn

            prefix = "location:" + sha256(current["clan"].encode()).hexdigest() + ":"
            topics = ["experience:territory", prefix + site_id]
            if discovered is not None:
                topics.append(prefix + discovered)
            if collected and collected["amount"] > 0:
                topics.append("herb:" + collected["herb"])
            if caught and caught["amount"]:
                topics.append("experience:hunting")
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
            if caught is not None:
                details["caught"] = deepcopy(caught)
            if travel is not None:
                details["travel"] = deepcopy(travel)
            if encounter is not None:
                details["contact"] = deepcopy(encounter)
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
            if (actor is player and action in ("observe", "scout")
                    and "interwoven-fates" in getattr(getattr(self.game, "_wilder_worlds_runtime", None), "selected", ())):
                from expansions.interwoven_fates import private_sightings

                private_sightings.location_encounter(self.game, self.owner, actor, site, period)
            events.append(self.event_factory(text, ["misc", "relation"] if faction else
                                             ["misc", "other_clans"] if contact else ["misc"],
                                             [actor.ID, contact.ID] if contact else [actor.ID]))
            if not self.host.same_frame(frame) or self.game.clan.your_cat is not player:
                raise ValueError("The active world changed during territory activity")
        except BaseException:
            if faction_before is not None:
                setattr(self.game.clan, outsider_factions.KEY, faction_before)
            if contact_graph is not None:
                contact_graph.restore()
            for history, beginning in histories:
                history.beginning = beginning
            for obj, name, existed, value in fields:
                if existed:
                    setattr(obj, name, value)
                elif hasattr(obj, name):
                    delattr(obj, name)
            for name, value in stock.items():
                setattr(supply, name, value)
            if food_before is not None:
                pile.pile = food_before
                pile.update_total_amount()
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
        if actor is player and action in ("observe", "scout"):
            from wilder_worlds_core.twoleg_vet import observe

            if sighting := observe(self.game, self.owner, actor, site):
                text += "\n\n" + sighting
        return True, text
