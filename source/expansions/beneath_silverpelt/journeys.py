from copy import deepcopy
from math import isfinite
from wilder_worlds_core import clan_relations
from wilder_worlds_core.hearing_jurisdiction import member, official
from wilder_worlds_core.services import rank as pp_rank, history_beginning as pp_history
from .availability import JOURNEY_CLAN, journey_group, remains_with_party, traveling
from .eligibility import (
    available as pp_available,
    qualified as pp_qualified,
    receiver_valid as pp_receiver_valid,
    INTERWOVEN,
    EMBERS,
)
from .receivers import pp_receiver_weight
from .records import StateError, gift_record
from integration.quarter_moon.clock import Calendar


def diplomacy_target(active, owner, game):

    context = active.get("context") or {}
    source = context.get("source")
    key = context.get("key", "")
    if not isinstance(key, str) or not key.startswith("mates|"):
        raise StateError("The diplomacy prophecy bond needs review")
    if source is None:
        from expansions.interwoven_fates import cross_clan_records

        ids = context.get("ids", [])
        cats = (
            [owner.fetch_cat(ident) for ident in ids] if isinstance(ids, list) else []
        )
        if len(cats) != 2 or any(cat is None for cat in cats):
            raise StateError("The retained diplomacy participants need review")
        pair = cross_clan_records.find(*cats)
        if pair is None or pair["key"] != key[6:]:
            raise StateError("The retained diplomacy bond needs review")
        groups = pair["groups"]
        foreign = set(groups) - {"1"}
        target = next(iter(foreign)) if "1" in groups and len(foreign) == 1 else None
    elif isinstance(source, dict) and source.get("kind") == "cross_clan_bond":
        groups = source.get("groups")
        target = source.get("neighbor")
        if (
            source.get("pair_key") != key[6:]
            or not isinstance(groups, list)
            or len(groups) != 2
            or any(not isinstance(group, str) or not group for group in groups)
            or not isinstance(target, str)
            or set(groups) - {journey_group(game.clan, active)} != {target}
        ):
            raise StateError("The saved diplomacy Clan binding needs review")
    else:
        raise StateError("The diplomacy prophecy source needs review")
    matches = (
        [game.clan]
        if target == clan_relations.FOUNDING_GROUP
        else [
            clan for clan in game.clan.all_other_clans if str(clan.group_ID) == target
        ]
    )
    if len(matches) != 1:
        raise StateError(
            "The diplomacy prophecy Clan is missing or duplicated; preserve the journey for review"
        )
    return matches[0]


def party_roster(owner, world, active):

    group = journey_group(world, active)
    pool = [
        cat
        for cat in owner.all_cats_list
        if pp_available(cat, group)
        and not cat.not_working()
        and not cat.injuries.get("pregnant")
        and pp_rank(cat) not in ("leader", "deputy")
    ]
    healers = [
        cat
        for cat in pool
        if pp_rank(cat) in ("medicine cat", "medicine cat apprentice")
    ]
    home = max(
        healers,
        key=lambda cat: (pp_rank(cat) == "medicine cat", float(cat.experience)),
        default=None,
    )
    return [cat for cat in pool if cat is not home], home


def party_problem(party):
    if not 2 <= len(party) <= 4:
        return "Choose 2-4 cats for the journey."
    if not any(cat.moons >= 12 for cat in party):
        return "Choose at least one traveler aged 12 moons or older."
    return ""


class TrainingUnavailable(StateError):
    pass


def career_receiver_available(receiver, owner, group):
    return bool(
        receiver is not None
        and owner.all_cats.get(str(receiver.ID)) is receiver
        and pp_available(receiver, group)
        and pp_rank(receiver) in ("apprentice", "warrior")
    )


def medicine_training(receiver, owner, game, group):

    if not career_receiver_available(receiver, owner, group):
        return None, "This cat is no longer available to choose this training path."
    from wilder_worlds_core.specialist_roles import reason, teachers

    why = reason(receiver, "medicine cat apprentice", owner, game)
    if why:
        return None, why
    mentor = next(
        (
            cat
            for cat in teachers(receiver, "medicine", owner, game)
            if pp_available(cat, group)
        ),
        None,
    )
    return (
        (mentor, "")
        if mentor is not None
        else (None, "An available medicine cat with room for an apprentice is needed.")
    )


class JourneyEngine:
    def __init__(self, state, selected, game):
        self.current = deepcopy(state)
        self.selected = frozenset(selected)
        self.game = game
        self.notices = []
        self.changed = False

    def read_state(self, owner, game):
        return self.current

    def elapsed(self, active, game, *, stage=False):
        field, lunar = (
            ("ww_stage_tick", "stage_moon") if stage else ("ww_started_tick", "started")
        )
        tick = active.get(field, active[lunar] * 4)
        clock = Calendar.load(
            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
        )
        if (
            type(tick) is not int
            or tick < 0
            or tick > clock.tick
            or tick // 4 != active[lunar]
        ):
            raise StateError("The journey phase date needs review")
        return (clock.tick - tick) // 4

    def save(self, owner, game, state):
        if state is not self.current:
            raise StateError("The journey state changed during the action")
        self.changed = True

    def notice(
        self, owner, game, state, text, cats=(), kind="prophecy", *, private_to=None
    ):
        cats = [cat for cat in cats if cat]
        row = dict(
            moon=int(game.clan.age),
            text=text,
            kind=kind,
            ids=[str(cat.ID) for cat in cats],
            names={str(cat.ID): str(cat.name) for cat in cats},
        )
        if private_to is not None:
            row["private_to"] = str(private_to)
        active = state.get("active")
        if active:
            active.setdefault("journal", []).append(row)
            for cat in cats:
                active.setdefault("names", {}).setdefault(str(cat.ID), str(cat.name))
        self.notices.append(deepcopy(row))

    def home_herb(self, herb, amount):

        supply = self.game.clan.herb_supply
        group = journey_group(self.game.clan, self.current["active"])
        home = supply.PLAYER_CLAN_KEY
        if group != clan_relations.FOUNDING_GROUP:
            from wilder_worlds_core.residence_resources import clan_store_key

            home = clan_store_key(group)
        if type(amount) is not int or amount <= 0 or herb not in supply.base_herb_list:
            raise StateError("The prophecy herb reward needs review")
        groups = supply._collected_groups
        if not isinstance(groups, dict) or not isinstance(groups.get(home, {}), dict):
            raise StateError("The home herb store needs review")
        collected = groups.setdefault(home, {})
        value = collected.get(herb, 0)
        if type(value) not in (int, float) or not isfinite(value) or value < 0:
            raise StateError("The home herb quantity needs review")
        collected[herb] = value + amount

    def gift(self, cat, owner, game, kind):
        if "beneath-silverpelt" not in self.selected or cat is None:
            return None
        if owner.all_cats.get(cat.ID) is not cat or owner.fetch_cat(cat.ID) is not cat:
            raise StateError("The gift bearer identity needs review")
        state = self.read_state(owner, game)
        active = (state or {}).get("active") or {}
        if not active:
            return None
        gift_record(active.get("gift"), active["started"], int(game.clan.age))
        gift = active.get("gift") or {}
        if (
            cat.dead
            or getattr(cat, "faded", False)
            or (cat.history.beginning or {}).get("brook_soul_lost")
        ):
            return None
        return (
            gift
            if gift.get("kind") == kind
            and gift.get("cat") == str(cat.ID)
            and (gift.get("ended") is None)
            else None
        )

    def blocked(self, owner, game):
        state = self.read_state(owner, game)
        return bool(((state or {}).get("active") or {}).get("contact_blocked"))

    def away(self, cat, owner, game):
        active = (self.read_state(owner, game) or {}).get("active") or {}
        return traveling(cat, game.clan, active)

    def remaining_party(self, owner, active):
        cats = (owner.fetch_cat(identifier) for identifier in active["party"])
        return [cat for cat in cats if remains_with_party(cat, self.game.clan, active)]

    def receivers(self, owner, game, rng):
        group = journey_group(game.clan, self.current["active"])
        pool = [
            cat
            for cat in owner.all_cats_list
            if member(cat, group) and pp_receiver_valid(cat, group)
        ]
        if not pool:
            return None
        return rng.choices(pool, weights=[pp_receiver_weight(c) for c in pool], k=1)[0]

    def party(self, owner, game, state, requested=None):
        active = state["active"]
        receiver = owner.fetch_cat(active["receiver"])
        pool, _ = party_roster(owner, game.clan, active)
        adults = [c for c in pool if c.moons >= 12]
        if requested is not None:
            party = [c for c in pool if str(c.ID) in {str(i) for i in requested}]
            if party_problem(party):
                return []
        else:
            chosen = [owner.fetch_cat(i) for i in active.get("chosen", [])]
            party = [c for c in chosen if c in pool]
            if receiver in pool and receiver not in party:
                party.append(receiver)
            for c in sorted(adults, key=lambda c: float(c.experience), reverse=True):
                if c not in party:
                    party.append(c)
                if len(party) >= 3:
                    break
        return party if len(party) >= 2 and any((c.moons >= 12 for c in party)) else []

    def choose(self, owner, game, action, rng, party_ids=None):
        state = self.read_state(owner, game)
        active = (state or {}).get("active")
        if not active:
            return False
        receiver = owner.fetch_cat(active["receiver"])
        moon = int(game.clan.age)
        group = journey_group(game.clan, active)
        if active["stage"] == "calling" and group is None:
            return False
        if active.get("role_choice") and action in ("healer", "warrior"):
            if not career_receiver_available(receiver, owner, group):
                return False
            participants = [receiver]
            if action == "healer":
                mentor, why = medicine_training(receiver, owner, game, group)
                if why:
                    return False
                from scripts.cat.enums import CatRank

                original_update = receiver.update_mentor
                had_override = "update_mentor" in vars(receiver)
                override = vars(receiver).get("update_mentor")
                receiver.update_mentor = lambda *args, **kwargs: original_update(
                    new_mentor=mentor.ID
                )
                try:
                    receiver.rank_change(CatRank.MEDICINE_APPRENTICE)
                finally:
                    if had_override:
                        receiver.update_mentor = override
                    else:
                        del receiver.update_mentor
                if pp_rank(receiver) != "medicine cat apprentice":
                    raise TrainingUnavailable(
                        "Medicine training did not start. Review the current training and teacher before trying again."
                    )
                if receiver.mentor != mentor.ID or receiver.ID not in mentor.apprentice:
                    raise TrainingUnavailable(
                        "The medicine mentor assignment did not complete. Review the available teacher before trying again."
                    )
                from wilder_worlds_core.specialist_roles import studies, STUDY

                progress = studies(receiver)
                course = progress["courses"].setdefault(
                    "medicine",
                    dict(
                        qualified=False,
                        teachers=[],
                        admitted_tick=Calendar.load(
                            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                        ).tick,
                        group=str(group),
                    ),
                )
                if mentor.ID not in course["teachers"]:
                    course["teachers"].append(mentor.ID)
                pp_history(receiver)[STUDY] = progress
                participants.append(mentor)
                line = (
                    str(receiver.name)
                    + " chooses to learn medicine, with "
                    + str(mentor.name)
                    + " as a mentor. The dream did not decide their calling for them."
                )
            else:
                path = (
                    " continues as a warrior."
                    if pp_rank(receiver) == "warrior"
                    else " keeps training as a warrior."
                )
                line = (
                    str(receiver.name)
                    + path
                    + " Their place in the prophecy does not require a medicine cat name."
                )
            active["role_choice"] = False
            self.notice(owner, game, state, line, participants)
            self.save(owner, game, state)
            return True
        if active.get("role_choice"):
            return False
        if action == "decline":
            return self.finish(
                owner,
                game,
                state,
                "declined",
                "The Clan leaves the call unanswered. The prophecy fades without being fulfilled; its story is closed, but the choices remain in memory.",
            )
        if action in ("accept", "cautious") and active["stage"] == "calling":
            party = self.party(owner, game, state, party_ids)
            if not party:
                return False
            active.update(
                stage="preparing",
                party=[str(c.ID) for c in party],
                stage_moon=moon,
                last_action=moon,
                caution=1 if action == "cautious" else 0,
            )
            active[JOURNEY_CLAN] = group
            self.notice(
                owner,
                game,
                state,
                str(receiver.name)
                + " explains the vision. "
                + ", ".join((str(c.name) for c in party))
                + " prepare for a journey to "
                + active["quest"]["destination"]
                + " to "
                + active["quest"]["objective"]
                + ". The medicine den gathers herbs and a route home is agreed.",
                [receiver, *party],
            )
            self.save(owner, game, state)
            return True
        if (
            action in ("press", "careful")
            and active["stage"] == "trial"
            and (not active.get("trial_choice"))
        ):
            party = self.remaining_party(owner, active)
            if not party:
                return False
            active["trial_choice"] = action
            if action == "careful":
                active["caution"] += 2
            self.notice(
                owner,
                game,
                state,
                "The quest party chooses "
                + (
                    "to watch, compare clues and wait for a safe opening."
                    if action == "careful"
                    else "to act on the clearest sign before the trail disappears."
                ),
                party,
            )
            self.save(owner, game, state)
            return True
        if action == "return" and active["stage"] == "preparing":
            return self.finish(
                owner,
                game,
                state,
                "withdrawn",
                "The Clan calls off the journey before the party leaves camp. The prophecy closes without an answer.",
            )
        if action == "return" and active["stage"] in ("outward", "trial"):
            party = self.remaining_party(owner, active)
            if not party:
                return False
            active.update(stage="returning", stage_moon=moon, aborted=True)
            self.notice(
                owner,
                game,
                state,
                "The quest party turns toward home. They will bring back what they learned, even though the task remains unfinished.",
                party,
            )
            self.save(owner, game, state)
            return True
        return False

    def finish(self, owner, game, state, outcome, text):
        active = state.get("active")
        if not active:
            return False
        keywords = {
            "vengeance": (
                "murder",
                "revenge",
                "vengeance",
                "exile",
                "assault",
                "occupation",
            ),
            "dark_war": ("dark forest", "battle", "war"),
            "diplomacy": (
                "mate",
                "cross-clan",
                "cross clan",
                "affair",
                "bond",
                "breakup",
            ),
            "healing": ("illness", "cough", "heal", "herb"),
            "water": ("water", "drought", "stream"),
            "exploration": ("fire", "flood", "camp"),
            "reunion": ("missing", "lost", "return"),
            "contact": ("starclan", "ceremony", "sacred"),
            "spirit_rescue": ("spirit", "dark forest", "starclan"),
            "mountain_aid": ("mountain", "tribe", "rescue"),
        }.get(active["quest"]["family"], ())
        seen = {
            row.get("key", row.get("text"))
            for row in active.setdefault("related_events", [])
        }
        for ident in (active.get("context") or {}).get("ids", []):
            cat = owner.fetch_cat(ident)
            if not cat:
                continue
            active.setdefault("names", {}).setdefault(str(cat.ID), str(cat.name))
            for row in (cat.history.beginning or {}).get("brook_life_events", []):
                key = row.get("key", row.get("text"))
                if key in seen or not active["started"] <= int(
                    row.get("moon", 0)
                ) <= int(game.clan.age):
                    continue
                if not any(
                    (
                        word
                        in (
                            str(row.get("kind", "")) + " " + str(row.get("text", ""))
                        ).lower()
                        for word in keywords
                    )
                ):
                    continue
                active["related_events"].append(dict(row))
                seen.add(key)
        participants = set(map(str, active.get("party", [])))
        if outcome == "fulfilled":
            participants.update(map(str, (active.get("context") or {}).get("ids", [])))
        for row in active["related_events"]:
            if int(row.get("moon", 0)) >= active["started"]:
                participants.update(map(str, row.get("involved", [])))
        active["participants"] = sorted(participants)
        gift = active.get("gift")
        if gift:
            gift["ended"] = int(game.clan.age)
        active["contact_blocked"] = False
        group = journey_group(game.clan, active)
        leader = official(owner, game.clan, group, "leader")
        from .ceremonies import restore

        if restore(leader, game):
            self.notice(
                owner,
                game,
                state,
                str(leader.name)
                + " finally hears the ancestors and receives nine lives at the restored sacred place.",
                [leader],
                kind="starclan_restored_ceremony",
            )
        receiver = owner.fetch_cat(active["receiver"])
        self.notice(owner, game, state, text, [receiver], kind="prophecy_conclusion")
        active.update(stage="concluded", concluded=int(game.clan.age), outcome=outcome)
        import copy

        state["completed"].append(copy.deepcopy(active))
        state["active"] = None
        self.save(owner, game, state)
        return True

    def effects(self, owner, game, state, rng, success):
        active = state["active"]
        q = active["quest"]
        family = q["family"]
        receiver = owner.fetch_cat(active["receiver"])
        if not success:
            return "The party returns with hard-won knowledge, but could not complete the task. The prophecy is concluded as an unfulfilled warning."
        if family == "contact":
            active["contact_blocked"] = False
            pp_history(receiver)["brook_starclan_contact_site"] = {
                "place": q["destination"],
                "moon": int(game.clan.age),
            }
            return (
                "The silence finally breaks at "
                + q["destination"]
                + ". A true ancestor answers the receiver; the new route to StarClan is remembered."
            )
        if family == "healing":
            for herb in ("catmint", "cobwebs", "marigold"):
                if herb in game.clan.herb_supply.base_herb_list:
                    self.home_herb(herb, rng.randint(3, 6))
            return "The medicine cats receive fresh herbs and record the route so the Clan can gather there again."
        if family == "diplomacy":
            target = diplomacy_target(active, owner, game)
            target_group = (
                clan_relations.FOUNDING_GROUP
                if target is game.clan
                else str(target.group_ID)
            )
            clan_relations.change(
                game, journey_group(game.clan, active), target_group, 5
            )
            return (
                "The delegates renew the agreement with "
                + str(target.name).removesuffix("Clan")
                + "Clan. The promise is recorded, and relations with that Clan improve."
            )
        if family == "reunion":
            target = owner.fetch_cat(active.get("rescue_target"))
            if target and (not target.dead) and target.status.is_outsider:
                group = journey_group(game.clan, active)
                target.status.add_to_group(group, age=target.age)
                from scripts.cat.enums import CatRank

                target.rank_change(
                    CatRank.WARRIOR if target.moons >= 12 else CatRank.APPRENTICE
                )
                target.clan = str(clan_relations.groups(game.clan)[group].name)
                game.clan.add_cat(target)
                if group == clan_relations.FOUNDING_GROUP:
                    owner.outside_cats.pop(target.ID, None)
                else:
                    owner.outside_cats[target.ID] = target
                return (
                    str(target.name)
                    + " accepts the offered route and rejoins the Clan. The party returns alongside them."
                )
            return "The party brings a reliable account of the missing cats. Those who chose another home are not forced to return."
        if family == "spirit_rescue":
            target = owner.fetch_cat(active.get("rescue_target"))
            if (
                target
                and target.dead
                and (not (target.history.beginning or {}).get("brook_soul_lost"))
            ):
                from scripts.cat.enums import CatGroup

                target.status.add_to_group(CatGroup.STARCLAN_ID)
                encounter = pp_history(game.clan.your_cat).get("brook_df_encounter", {})
                if str((encounter.get("pending") or {}).get("star")) == str(target.ID):
                    encounter.pop("pending", None)
                    encounter["last_resolved"] = int(game.clan.age)
                return (
                    str(target.name)
                    + " follows the verified ancestral path back to StarClan. The living witnesses carry the story home."
                )
        if family == "water":
            state.setdefault("landmarks", []).append(
                {"kind": "water", "place": q["destination"], "moon": int(game.clan.age)}
            )
            return "Clean water runs along the marked route. The Clan remembers the safe crossing and the cats who reopened it."
        if family == "exploration":
            state.setdefault("landmarks", []).append(
                {
                    "kind": "refuge",
                    "place": q["destination"],
                    "moon": int(game.clan.age),
                }
            )
            return "The party brings home a marked refuge route and new hunting knowledge. Their experience helps future journeys."
        if family == "mountain_aid":
            state.setdefault("alliances", []).append(
                {"place": q["destination"], "moon": int(game.clan.age)}
            )
            return "The mountain cats establish a shared watch and promise shelter to the Clan cats who helped them."
        return "The witnesses bring verified clues home. The prophecy is fulfilled through what they learned, rather than an invented battle or death."

    def encounter(self, observer, subjects, owner, game, rng):
        if not self.gift(observer, owner, game, "truthsense") or observer.dead:
            return False
        subjects = list(subjects)
        if any(
            c is None
            or owner.all_cats.get(c.ID) is not c
            or owner.fetch_cat(c.ID) is not c
            for c in subjects
        ):
            raise StateError("The encountered participant identity needs review")
        if len({str(c.ID) for c in subjects}) != len(subjects):
            raise StateError("The encounter contains duplicate participants")
        subjects = [
            c
            for c in subjects
            if c is not observer
            and not c.dead
            and not getattr(c, "faded", False)
            and not (c.history.beginning or {}).get("brook_soul_lost")
        ]
        state = self.read_state(owner, game)
        active = state["active"]
        moon = int(game.clan.age)
        for subject in subjects:
            history = subject.history.beginning or {}
            claims = []
            for key, pair in (
                history.get("brook_cross_pairs", {}).items()
                if INTERWOVEN in self.selected
                else []
            ):
                if pair.get("stage") == "secret_mates" and (not pair.get("revealed")):
                    if set(map(str, pair.get("cats", []))) <= {
                        str(c.ID) for c in subjects
                    }:
                        claims.append(
                            (
                                "mates|" + key,
                                "a concealed romantic bond between the two cats",
                                list(map(str, pair["cats"])),
                            )
                        )
            for key, plot in (
                history.get("brook_vengeance", {}).get("campaigns", {}).items()
                if EMBERS in self.selected
                else []
            ):
                if plot.get("stage") in (
                    "recruiting",
                    "infiltrating",
                    "occupation",
                    "seeking_asylum",
                    "foreign_leader",
                ):
                    claims.append(
                        (
                            "plot|" + str(subject.ID) + "|" + key,
                            "hostile intent beneath "
                            + str(subject.name)
                            + "'s account of their plans",
                            [str(subject.ID)],
                        )
                    )
            for index, scheme in enumerate(history.get("brook_symbolic_schemes", [])):
                if scheme.get("fabricated") and (not scheme.get("revealed_to_clan")):
                    claims.append(
                        (
                            "lie|" + str(subject.ID) + "|" + str(index),
                            "deceit behind "
                            + str(subject.name)
                            + "'s claim of a sign from StarClan",
                            [str(subject.ID)],
                        )
                    )
            for key, description, ids in claims:
                if any(
                    (
                        k["key"] == key and k["observer"] == str(observer.ID)
                        for k in active["knowledge"]
                    )
                ):
                    continue
                attempt = key + "|" + str(observer.ID) + "|" + str(moon)
                if attempt in active.setdefault("encounter_rolls", {}):
                    continue
                active["encounter_rolls"][attempt] = rng.random() < 0.75
                if not active["encounter_rolls"][attempt]:
                    continue
                clock = Calendar.load(
                    game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                )
                row = {
                    "key": key,
                    "observer": str(observer.ID),
                    "ids": ids,
                    "moon": moon,
                    "ww_tick": clock.tick,
                    "description": description,
                    "private": True,
                }
                active["knowledge"].append(row)
                pp_history(observer).setdefault("brook_prophecy_knowledge", []).append(
                    dict(row)
                )

                if observer is game.clan.your_cat:
                    self.notice(
                        owner,
                        game,
                        state,
                        str(observer.name)
                        + " catches "
                        + description
                        + " during this encounter. The knowledge is theirs; the Clan has not been told.",
                        [observer],
                        kind="gift_discovery",
                        private_to=observer.ID,
                    )
                self.save(owner, game, state)
                return True
        self.save(owner, game, state)
        return False

    def dream(self, owner, game, target_id, rng):

        active = (self.current or {}).get("active") or {}
        gift = active.get("gift") or {}
        dreamer = owner.fetch_cat(gift.get("cat"))
        if not dreamer or not self.gift(dreamer, owner, game, "dreamwalking"):
            return False
        moon = int(game.clan.age)
        if gift["used"].get("dream") == moon:
            return False
        if not isinstance(target_id, str) or not target_id:
            return False
        target = owner.fetch_cat(target_id) if target_id != "starclan" else None
        if target_id == "starclan":
            if active.get("contact_blocked"):
                text = (
                    str(dreamer.name)
                    + " reaches for StarClan, but the broken path turns them back. Dreamwalking cannot repair the silence by itself."
                )
            else:
                from scripts.cat.enums import CatGroup

                stars = [
                    cat
                    for cat in owner.all_cats_list
                    if cat.dead
                    and cat.status.group == CatGroup.STARCLAN
                    and not getattr(cat, "faded", False)
                    and not (cat.history.beginning or {}).get("brook_soul_lost")
                ]
                if not stars:
                    return False
                if any(owner.all_cats.get(cat.ID) is not cat for cat in stars):
                    raise StateError(
                        "The ancestral dream participant identity needs review"
                    )
                target = rng.choice(stars)
                text = (
                    str(dreamer.name)
                    + " walks beneath the stars with "
                    + str(target.name)
                    + ". The ancestor helps them distinguish a remembered fear from a reliable clue to "
                    + active["quest"]["title"]
                    + "."
                )
                active["caution"] += 1
        else:
            if (
                not target
                or target.dead
                or getattr(target, "faded", False)
                or target is dreamer
            ):
                return False
            if owner.all_cats.get(target.ID) is not target:
                raise StateError("The dream participant identity needs review")
            if (target.history.beginning or {}).get(
                "brook_soul_lost"
            ) or target.ID not in dreamer.relationships:
                return False
            text = (
                str(dreamer.name)
                + " enters "
                + str(target.name)
                + "'s dream. "
                + rng.choice(
                    [
                        "They share a memory of the journey and wake with a calmer understanding.",
                        "The dream is confused; it yields no reliable secret.",
                        "They find a fear they can soothe, without knowing everything that caused it.",
                    ]
                )
            )
            if dreamer.ID not in target.relationships:
                target.create_one_relationship(dreamer)
            target.relationships[dreamer.ID].trust += 3
        gift["used"]["dream"] = moon
        self.notice(
            owner, game, self.current, text, [dreamer, target], kind="dream_patrol"
        )
        self.save(owner, game, self.current)
        return True

    def month(self, owner, game, rng):
        state = self.read_state(owner, game)
        if state is None:
            return
        moon = int(game.clan.age)
        if state.get("processed_moon") == moon:
            return
        state["processed_moon"] = moon
        active = state.get("active")
        if not active:
            return
        if active["stage"] == "calling" and journey_group(game.clan, active) is None:
            self.save(owner, game, state)
            return
        receiver = owner.fetch_cat(active["receiver"])
        if active["quest"]["family"] == "spirit_rescue" and active.get("rescue_target"):
            spirit = owner.fetch_cat(active["rescue_target"])
            if not spirit or (spirit.history.beginning or {}).get("brook_soul_lost"):
                self.finish(
                    owner,
                    game,
                    state,
                    "lost",
                    "The ancestral cry has faded. The lost spirit can no longer be brought home, and the Clan records the prophecy as concluded in loss.",
                )
                return
        group = journey_group(game.clan, active)
        if not pp_receiver_valid(receiver, group):
            replacement = next(
                (
                    owner.fetch_cat(i)
                    for i in active.get("receivers", [])
                    if pp_receiver_valid(owner.fetch_cat(i), group)
                ),
                None,
            ) or self.receivers(owner, game, rng)
            if not replacement:
                self.finish(
                    owner,
                    game,
                    state,
                    "lost",
                    "No living receiver can carry the dream onward. The Clan mourns the unfinished prophecy and records its conclusion.",
                )
                return
            active["receiver"] = str(replacement.ID)
            active["role_choice"] = pp_rank(
                replacement
            ) == "apprentice" and pp_qualified(replacement)
            receiver = replacement
            if str(replacement.ID) not in active.get(
                "original_receivers", active.get("receivers", [])
            ):
                active.setdefault("inheritors", []).append(str(replacement.ID))
            active["receivers"] = [str(replacement.ID)] + [
                i
                for i in active.get("receivers", [])
                if i != str(replacement.ID)
                and pp_receiver_valid(owner.fetch_cat(i), group)
            ]
            active["receivers"] = active["receivers"][:2]
            self.notice(
                owner,
                game,
                state,
                str(receiver.name)
                + " inherits the unfinished warning from StarClan. This is the same prophecy, not a new one.",
                [receiver],
            )
        if active.get("role_choice") and pp_rank(receiver) not in (
            "apprentice",
            "warrior",
        ):
            active["role_choice"] = False
        stage = active["stage"]
        elapsed = self.elapsed(active, game)
        quest = active["quest"]
        if stage == "calling":
            if (
                active.get("role_choice")
                and receiver is not game.clan.your_cat
                and (elapsed >= 2)
            ):
                self.choose(
                    owner, game, "healer" if rng.random() < 0.65 else "warrior", rng
                )
                if active.get("role_choice"):
                    self.choose(owner, game, "warrior", rng)
            if elapsed == 3:
                self.notice(
                    owner,
                    game,
                    state,
                    str(receiver.name)
                    + " asks the Clan to consider the unfinished call. The journey can be prepared from Prophecies in the medicine den.",
                    [receiver],
                )
            self.save(owner, game, state)
            return
        party = self.remaining_party(owner, active)
        active["party"] = [str(c.ID) for c in party]
        if len(party) < 2:
            if stage in ("preparing", "watching"):
                text = "Too few companions remain to carry the prophecy through. The Clan records the unfinished warning."
            elif party:
                text = "The last companion returns to camp with the unfinished warning. The prophecy closes in loss."
            else:
                text = "The Clan waits for news, but no companion returns. The prophecy closes in loss."
            self.finish(owner, game, state, "lost", text)
            return
        if stage == "preparing" and self.elapsed(active, game, stage=True) >= 2:
            active.update(stage="outward", stage_moon=moon)
            if quest["family"] == "contact":
                active["contact_blocked"] = True
                self.notice(
                    owner,
                    game,
                    state,
                    "The familiar sacred place has fallen silent. Medicine cats receive no true ancestral visits while the party searches for another route.",
                    [receiver],
                )
            self.notice(
                owner,
                game,
                state,
                ", ".join((str(c.name) for c in party))
                + " leave camp for "
                + quest["destination"]
                + ". They will be unavailable for ordinary work while away.",
                party,
            )
        elif stage == "outward":
            active["progress"] += 1
            if rng.random() < 0.18:
                active["setbacks"] += 1
                victim = rng.choice(party)
                victim.get_injured("sprain", event_triggered=True)
                self.notice(
                    owner,
                    game,
                    state,
                    str(victim.name)
                    + " sprains a leg on the long route. The party rests together and loses time, refusing to abandon an exhausted companion.",
                    party,
                )
            elif active["progress"] % 3 == 0:
                self.notice(
                    owner,
                    game,
                    state,
                    rng.choice(
                        [
                            "The party shelters under roots while a storm erases their tracks. A remembered scent shows the safer route.",
                            "A stranger offers directions. The party compares the account with the vision before trusting it.",
                            "The journey stretches across another moon. Sharing prey and watch duties turns wary companions into trusted allies.",
                        ]
                    ),
                    party,
                )
            if (
                active["progress"]
                >= max(4, quest["min_moons"] // 3) + active["setbacks"]
            ):
                active.update(stage="trial", stage_moon=moon)
                self.notice(
                    owner,
                    game,
                    state,
                    "At "
                    + quest["destination"]
                    + ", "
                    + quest["obstacle"]
                    + ". The party must "
                    + quest["solution"]
                    + ". They can act quickly or investigate a safer approach.",
                    party,
                )
        elif stage == "trial":
            choice = active.get("trial_choice")
            if (
                not choice
                and self.elapsed(active, game, stage=True) >= 2
                and (str(game.clan.your_cat.ID) not in active["party"])
            ):
                self.choose(
                    owner,
                    game,
                    "careful"
                    if str(receiver.personality.trait).lower()
                    in ("careful", "patient", "wise", "gentle")
                    else "press",
                    rng,
                )
                choice = active.get("trial_choice")
            if choice and self.elapsed(active, game, stage=True) >= 2:
                experience = sum((min(150, float(c.experience)) for c in party)) / len(
                    party
                )
                route_bonus = min(
                    0.06,
                    0.02 * len(state.get("landmarks", []))
                    + 0.02 * len(state.get("alliances", [])),
                )
                chance = max(
                    0.25,
                    min(
                        0.9,
                        0.45
                        + route_bonus
                        + experience / 600
                        + 0.06 * active["caution"]
                        - 0.03 * min(4, active["setbacks"]),
                    ),
                )
                active["success"] = rng.random() < chance
                active["success_chance"] = chance
                if active["success"]:
                    text = (
                        "Working together, the party manages to "
                        + quest["solution"]
                        + "."
                    )
                else:
                    victim = rng.choice(party)
                    previous_injury = "broken bone" in victim.injuries
                    victim.get_injured("broken bone", event_triggered=True)
                    if not previous_injury and "broken bone" in victim.injuries:
                        text = "The attempt fails. One traveler is injured, and the party carries them home."
                    else:
                        text = "The attempt fails, and the party turns back to camp."
                active.update(stage="returning", stage_moon=moon)
                self.notice(
                    owner, game, state, text, party, kind="prophecy_trial_result"
                )
        elif stage == "returning" and self.elapsed(active, game, stage=True) >= 3:
            if active.get("aborted"):
                self.finish(
                    owner,
                    game,
                    state,
                    "withdrawn",
                    "The party reaches camp safely and admits the journey was left unfinished. The Clan closes this prophecy as an unanswered call.",
                )
                return
            active.update(stage="watching", stage_moon=moon)
            for cat in party:
                cat.experience += 5
                for other in party:
                    if cat is other:
                        continue
                    if other.ID not in cat.relationships:
                        cat.create_one_relationship(other)
                    cat.relationships[other.ID].trust += 4
            self.notice(
                owner,
                game,
                state,
                "The journey party reaches camp. The signs have not fully come to pass; the Clan must now watch what follows.",
                party,
            )
        elif stage == "watching" and elapsed >= quest["min_moons"]:
            threat = active.get("threat")
            if threat:
                villain = owner.fetch_cat(threat.get("villain"))
                if threat["kind"] == "vengeance":
                    plot = (
                        (villain.history.beginning or {})
                        .get("brook_vengeance", {})
                        .get("campaigns", {})
                        .get(threat["campaign"], {})
                        if villain
                        else {}
                    )
                    occurred = any(
                        (
                            int(b.get("moon", -1)) >= active["started"]
                            for b in plot.get("battles", [])
                        )
                    ) or any(
                        (
                            plot.get(key) is not None
                            and int(plot[key]) >= active["started"]
                            for key in (
                                "occupation_moon",
                                "war_declaration_moon",
                                "plot_attempt_moon",
                            )
                        )
                    )
                    if occurred:
                        victim = owner.fetch_cat(threat.get("victim"))
                        line = "The violence behind the returning-claw warning has come to pass. The witnesses compare what happened with the original dream, and the prophecy is concluded."
                        if victim:
                            murdered = victim.dead and any(
                                (
                                    str(row.get("involved")) == str(villain.ID)
                                    for row in victim.history.died_by
                                )
                            )
                            line += (
                                " "
                                + str(victim.name)
                                + (
                                    " was killed by the conspirator, as the warning feared."
                                    if murdered
                                    else " had died before the warning was concluded."
                                    if victim.dead
                                    else " survived the danger foretold around their leadership."
                                )
                            )
                        self.finish(owner, game, state, "fulfilled", line)
                        return
                    if (
                        villain
                        and (not villain.dead)
                        and (
                            plot.get("stage")
                            not in ("abandoned", "defeated", "liberated", "ended")
                        )
                    ):
                        if elapsed % 6 == 0:
                            self.notice(
                                owner,
                                game,
                                state,
                                "The returning-claw warning remains unresolved. The Clan watches the known threat instead of accepting another prophecy.",
                                [receiver, villain],
                            )
                        self.save(owner, game, state)
                        return
                else:
                    wars = [
                        (c.history.beginning or {}).get("brook_dark_war", {})
                        for c in owner.all_cats_list
                    ]
                    clan = clan_relations.groups(game.clan)[group]
                    wars = [w for w in wars if w.get("clan") == str(clan.name)]
                    war = max(wars, key=lambda w: w.get("revision", 0), default={})
                    if (
                        war.get("last_battle") is None
                        or war.get("last_battle", 0) < active["started"]
                    ):
                        commander = owner.fetch_cat(threat.get("commander"))
                        if commander and (
                            not (commander.history.beginning or {}).get(
                                "brook_soul_lost"
                            )
                        ):
                            self.save(owner, game, state)
                            return
            success = bool(active.get("success"))
            text = self.effects(owner, game, state, rng, success)
            self.finish(
                owner, game, state, "fulfilled" if success else "unfulfilled", text
            )
            return
        gift = active.get("gift") or {}
        observer = owner.fetch_cat(gift.get("cat"))
        if observer and gift.get("kind") == "truthsense":
            for event in list(game.cur_events_list):
                ids = {str(i) for i in getattr(event, "cats_involved", []) or []}
                if (
                    str(observer.ID) in ids
                    and len(ids) >= 2
                    and ("relation" in (getattr(event, "types", []) or []))
                    and ("gathering" not in str(event.text).lower())
                ):
                    self.encounter(
                        observer, [owner.fetch_cat(i) for i in ids], owner, game, rng
                    )
        self.save(owner, game, state)
