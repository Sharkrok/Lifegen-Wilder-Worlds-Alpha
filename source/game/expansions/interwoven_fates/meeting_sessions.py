from copy import deepcopy
from hashlib import sha256
from html import escape
import random

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.services import optional_callback
from . import courtship, weekly_meetings as meetings, meeting_scenes, cross_clan_records as records
from .courtship_controller import _opinions, _apply
from .joining_native import _event, _credit_exchange
from .transfer_transaction import moving
from . import visit_evening as evening

KEY = "meeting_session"
POWER_TRAITS = frozenset(
    (
        "sneaky",
        "cunning",
        "ambitious",
        "arrogant",
        "cold",
        "insecure",
        "bloodthirsty",
        "vengeful",
        "impulsive",
        "bold",
        "daring",
        "bossy",
    )
)


def session(row):
    saved = row.get(KEY)
    if saved is None:
        return None
    if (
        not isinstance(saved, dict)
        or saved.get("schema") != 1
        or saved.get("phase") not in ("approach", "conversation", "completed")
        or type(saved.get("revision")) is not int
        or saved["revision"] < 0
        or not isinstance(saved.get("context"), dict)
        or not isinstance(saved.get("log"), list)
    ):
        raise ValueError(
            "The saved meeting needs review. Its original record was preserved."
        )
    return saved


def place(game, row, first, second, plan=None):
    runtime = game._wilder_worlds_runtime
    if "beyond-the-borders.patrol-sites" in runtime.capabilities:
        sites = runtime.get("beyond-the-borders.patrol-sites")("life")
        shared = [
            site
            for site in sites
            if site.get("category") == "border"
            and site.get("kind") == "clan"
            and site.get("neighbor") == current_group(second, game.clan)
        ]
        if shared:
            site = next((site for site in shared if plan and site["id"] == plan.get("site")), None)
            if site is None:
                site = sorted(shared, key=lambda site: site["id"])[0]
            return dict(id=site["id"], name=site["name"], border=True)
    clan = groups(game.clan)[row["group"]]
    return dict(
        id="territory_edge|" + row["group"],
        name="the edge of " + str(clan.name).removesuffix("Clan") + "Clan territory",
        border=False,
    )


def preview(owner, game, row):
    first, second = (owner.all_cats.get(row.get(key)) for key in ("leader", "partner"))
    if first is not game.clan.your_cat or second is None:
        raise ValueError("The meeting participants changed.")
    saved = session(row)
    if saved is not None:
        return deepcopy(saved)
    pair = meetings.bond(first, second, game)
    if pair is None:
        raise ValueError("There is no available private visit with this cat this week.")
    watch = optional_callback(game, "weekly.meeting.guard")
    guard = watch(row) if watch is not None else None
    if guard is not None and (
        owner.all_cats.get(guard.ID) is not guard
        or current_group(guard, game.clan) != row["group"]
    ):
        raise ValueError("The current camp watch changed.")
    from wilder_worlds_core.ground_conditions import snapshot

    ground = snapshot(game, row["group"], first)
    context = dict(
        actor=first.ID,
        partner=second.ID,
        group=row["group"],
        tick=row["tick"],
        period=row["period"],
        names={
            cat.ID: str(cat.name) for cat in (first, second, guard) if cat is not None
        },
        guard=guard.ID if guard is not None else None,
        place=place(game, row, first, second, meetings.next_visit(pair)),
        wet=ground["wet"],
        cold=ground["frozen"] or ground["snow"],
        night=row["period"] == "night",
        healer=str(second.status.rank) in ("medicine cat", "medicine cat apprentice"),
        apprentice="apprentice" in str(second.status.rank),
        official=str(second.status.rank) in ("leader", "deputy"),
        mates=pair["ww_meeting_kind"] == "mates",
        courting=pair["ww_meeting_kind"] == "courtship",
        romance_open=meetings.romance_open(first, second),
        comfortable=all(getattr(cat.relationships.get(other.ID), "comfort", 0) >= 25
                        for cat, other in ((first, second), (second, first))),
        strained=getattr(first.relationships.get(second.ID), "trust", 0) < 0,
        border=False,
        can_dismiss=False,
    )
    context["neighbor"] = current_group(second, game.clan)
    context["public_bond"] = bool(pair.get("revealed"))
    context["mate_proposal_available"] = (context["courting"] and context["romance_open"]
                                          and min(first.moons, second.moons) >= 14 and pair.get("trials") is None)
    context["can_promise"] = context["mate_proposal_available"] and courtship.can_promise(pair, first, second)
    previous_proposal = (pair.get(meetings.KEY) or {}).get("mate_proposal_tick", -8)
    opinion = second.relationships.get(first.ID)
    context["npc_proposal"] = (context["can_promise"] and pair.get("meetings", 0) >= 2
                               and type(previous_proposal) is int and row["tick"] - previous_proposal >= 4
                               and opinion.romance >= 55 and opinion.trust >= 35 and opinion.comfort >= 25)
    from wilder_worlds_core.clan_wars import at_war_with, duration

    context["war"] = at_war_with(game.clan, row["group"], context["neighbor"])
    context["war_duration"] = duration(game.clan, row["group"]) if context["war"] else 0
    since = pair.get("mates_since")
    context["anniversary"] = (context["mates"] and type(since) is int
                              and game.clan.age - since >= 12
                              and (game.clan.age - since) % 12 == 0
                              and pair.get("ww_mate_anniversary") != game.clan.age)
    neighbor = groups(game.clan).get(context["neighbor"])
    if neighbor is not None and not context["public_bond"]:
        from .bond_announcements import reaction

        leader = official(owner, game.clan, context["neighbor"], "leader")
        context["reception"] = reaction(neighbor, leader)
        label = str(neighbor.name)
        context["neighbor_name"] = label if label.endswith("Clan") else label + "Clan"
    context["border"] = context["place"]["border"]
    role = str(first.status.rank)
    context["can_dismiss"] = bool(
        guard is not None
        and row["period"] == "night"
        and role in ("leader", "deputy")
        and official(owner, game.clan, row["group"], role) is first
        and first.personality.trait in POWER_TRAITS
    )
    return dict(schema=1, phase="approach", revision=0, context=context, log=[])


def start(owner, game, row):
    if session(row) is not None:
        return deepcopy(session(row))
    if not meetings.available(owner, game, row):
        raise ValueError(
            "This meeting is unavailable. Review your plans before leaving."
        )
    row[KEY] = preview(owner, game, row)
    row["status"] = "active"
    return deepcopy(row[KEY])


def _people(owner, game, row):
    saved = session(row)
    if saved is None or saved["phase"] == "completed":
        raise ValueError("This meeting already has a result.")
    context = saved["context"]
    first = owner.all_cats.get(context["actor"])
    second = owner.all_cats.get(context["partner"])
    if (
        first is not game.clan.your_cat
        or second is None
        or context["tick"] != meetings.tick(game)
        or context["group"] != current_group(first, game.clan)
        or row["leader"] != first.ID
        or row["partner"] != second.ID
    ):
        raise ValueError(
            "The active character, Clan or week changed. End this meeting before arranging another."
        )
    return saved, context, first, second


def _finish(owner, game, row, *, met, text, effects=None, shared_text=None, waited=False):
    saved, context, first, second = _people(owner, game, row)
    if met:
        from . import family_plans
        family_plans.finish(first, second, game)
    pair = meetings.bond(first, second, game)
    receipt = dict(
        tick=meetings.tick(game), activity=row["id"], period=row["period"], met=met
    )
    if (pair is not None and pair.get("revision", 0) == row["bond_revision"]
            and context.get("neighbor", current_group(second, game.clan)) == current_group(second, game.clan)
            and context["mates"] == (pair["ww_meeting_kind"] == "mates")):
        revision = pair.get("revision", 0)
        updated = deepcopy(pair)
        updated.pop("ww_meeting_kind", None)
        if met and effects and saved["log"]:
            last = saved["log"][-1]
            memory = meeting_scenes.recollection(last.get("scene"), last.get("choice"))
            if memory:
                receipt.update(memory=memory, speaker=first.ID, mates=context["mates"])
        if waited:
            receipt["waited"] = first.ID
            if "the-warriors-path" in getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ()):
                from expansions.the_warriors_path.activities import assigned

                duty = assigned(second, game, row["period"])
                if duty and duty["status"] in ("active", "completed"):
                    receipt["on_duty"] = True
        previous = pair.get(meetings.KEY) or {}
        if isinstance(previous.get("war_conversation"), dict):
            receipt["war_conversation"] = deepcopy(previous["war_conversation"])
        if type(previous.get("mate_proposal_tick")) is int:
            receipt["mate_proposal_tick"] = previous["mate_proposal_tick"]
        plan = meetings.next_visit(pair)
        updated.pop(meetings.BORDER_INVITATION, None)
        if plan and (not met or context["tick"] < plan["due"]):
            receipt["next_visit"] = deepcopy(plan)
            if context["tick"] == plan["due"] and not met:
                receipt["next_visit"]["attempted"] = True
        recent = previous.get("recent_topics", [])
        topics = [topic for topic in recent if isinstance(topic, str)] if isinstance(recent, list) else []
        if met:
            opening = next((entry["scene"] for entry in saved["log"] if "scene" in entry),
                           saved["scene"]["id"])
            if any(scene["id"] == opening for scene in meeting_scenes.SCENES):
                topics.append(opening)
        if topics:
            receipt["recent_topics"] = topics[-3:]
        if not pair["revealed"] and previous.get("keep_private") == first.ID:
            receipt["keep_private"] = first.ID
        if previous.get("broken_by") == first.ID:
            receipt["broken_by"] = first.ID
        if met:
            for exchange in saved["log"]:
                key = exchange.get("scene"), exchange.get("choice")
                if key == ("risk", "private") and not pair["revealed"]:
                    receipt["keep_private"] = first.ID
                elif key in (("risk", "together"), ("standing_by_you", "stand"), ("our_secret", "agree")):
                    receipt.pop("keep_private", None)
                if key[0] == "broken_confidence":
                    receipt.pop("broken_by", None)
                if key == ("passing_voices", "hold_back"):
                    receipt.update(memory="held_back", speaker=first.ID, mates=True)
                if key[0] in meeting_scenes.WAR_SCENES:
                    receipt["war_conversation"] = dict(scene=key[0], choice=key[1], tick=context["tick"],
                                                        duration=context.get("war_duration", 0))
                if key[0] in ("mate_proposal", "mate_proposal_declined"):
                    receipt["mate_proposal_tick"] = context["tick"]
                if key[0] == "make_plans" and key[1] in ("dusk", "night"):
                    receipt["next_visit"] = dict(due=context["tick"] + 1, period=key[1])
                elif key in (("planned_reunion", "again"), ("separate_nests", "plan")):
                    receipt["next_visit"] = dict(due=context["tick"] + 1, period=context["period"])
        updated[meetings.KEY] = receipt
        if met:
            updated.update(
                last_meeting_moon=game.clan.age, meetings=updated.get("meetings", 0) + 1
            )
        if met and saved.get("romance_declared") and pair["stage"] == "friends":
            updated["stage"] = "secret_meetings"
            updated.pop("ww_platonic_meetings", None)
        elif pair["stage"] == "friends" and not context["mates"]:
            updated["ww_platonic_meetings"] = True
        if met and saved.get("mate_promise"):
            from .courtship_native import apply_promise

            proposer, recipient = (second, first) if saved["mate_promise"] == "partner" else (first, second)
            receipt.update(memory="became_mates", speaker=first.ID, mates=True)
            updated = apply_promise(updated, proposer, recipient, game)
            updated.pop("ww_platonic_meetings", None)
        if met:
            anniversary = next((exchange for exchange in saved["log"] if exchange.get("scene") == "anniversary"), None)
            if anniversary:
                updated["ww_mate_anniversary"] = game.clan.age
                if anniversary.get("choice") in ("memory", "vows"):
                    updated["ww_mate_tradition"] = anniversary["choice"]
        records.store(updated, first, second, expected_revision=revision)
    details = dict(
        activity=row["id"],
        ww_tick=context["tick"],
        period=row["period"],
        private=True,
        known_to_clans=False,
        planned_partner=second.ID,
        meeting_succeeded=met,
        place=deepcopy(context["place"]),
        choices=deepcopy(
            [entry for entry in saved["log"] if not met or "scene" in entry]
        ),
        relationship_changes=effects or {},
        relationship_story=f"{first.name} and {second.name} share a private conversation.",
    )
    if met and saved["scene"]["id"] == "news_from_home":
        details["home_news"] = saved["scene"]["home_news"]
    participants = [first, second] if met else [first]
    _event(
        game,
        participants,
        "weekly_private_meeting",
        escape(shared_text or text),
        details,
        clan_group=row["group"],
        key=row["id"] + "|private-result",
    )
    row.update(
        status="completed",
        summary=escape(text),
        meeting=receipt,
        relationship_changes=effects or {},
        attended=[cat.ID for cat in participants],
        effects={
            cat.ID: dict(relationships={other.ID: (effects or {}).get(cat.ID, {})})
            for cat, other in ((first, second), (second, first))
        }
        if met
        else {},
    )
    saved.update(phase="completed", revision=saved["revision"] + 1, result=text)
    return deepcopy(saved)


def watch_dialogue(guard, actor, approach, approved):
    from dialogue.voices import disposition, temperament, upbringing

    feeling = disposition(guard, actor)
    wary = feeling in ("hostile", "guarded")
    close = feeling in ("close", "devoted")
    blunt = temperament(guard) == "blunt"
    if approach == "dismiss":
        if not approved:
            return f"“And leave the entrance wide open?” {guard.name} plants both forepaws in your path. “I’m staying. So are you.”"
        return f"“Get some sleep,” you tell {guard.name}. “I’ll see to things.” You wait until their tail vanishes into the den. No one’s watching the entrance when you slip out."
    if approach == "quiet":
        question = ("“Where do you think you’re going?”" if wary else
                    "“Are you all right? Want me to wake someone?”" if close else "“Where are you off to?”")
        return f"{guard.name} lifts their head. {question} You duck through the entrance without answering."
    if not approved:
        refusal = ("“You expect me to take your word for it?”" if wary else
                   "“Please. I’d be worrying about you till dawn.”" if close else "“You can go when the sun’s up.”")
        return f"{guard.name} blocks the entrance. {refusal} You turn back to your nest."
    if wary:
        line = "“Fine. But if anyone asks, I’ll tell them I saw you leave.”"
    elif close:
        line = ("“I’ll be listening for you. Don’t make me come looking.”" if blunt else
                "“Come and touch noses with me when you get back. Just so I know you’re safe.”")
    elif upbringing(guard) == "kittypet":
        line = "“If a dog starts barking, find a fence. Most of them haven’t a clue how to climb.”"
    else:
        line = "“Mind the thorns on your way out. One caught me right across the nose.”"
    return f"“I need a little air,” you tell {guard.name}. They shift aside. {line}"


def family_farewell(saved, first, second, row, *, interrupted=False):
    """Only narrate intimacy after the cat has actually agreed to try for kits."""
    context = saved["context"]
    exchanges = [(entry.get("scene"), entry.get("choice")) for entry in saved["log"]]
    if not any(scene in ("family_future", "family_future_reply") for scene, _ in exchanges):
        return ""
    if min(first.moons, second.moons) < 14:
        return ""
    from dialogue.voices import disposition, private_farewell

    if interrupted:
        # Ending a pending reply never implies consent or an extended visit.
        outcome = "interrupted"
    elif exchanges[-1] == ("family_future_reply", "together"):
        outcome = "agreed"
    elif ("family_future", "ask_kits") in exchanges and saved["scene"]["id"] == "family_future":
        edge = second.relationships.get(first.ID)
        refused = (context.get("war") or getattr(edge, "trust", 0) < 20
                   or disposition(second, first) in ("hostile", "guarded")
                   or any(getattr(cat, "no_kits", False) for cat in (first, second)))
        outcome = "declined" if refused else "wait"
    else:
        outcome = "wait"
    return private_farewell(
        first, second, outcome, row["id"] + "|family farewell|" + str(exchanges),
        period=context["period"], border=True,
        discussed_border=("family_future_reply", "border") in exchanges,
        war=context.get("war", False),
    )


def _home(owner, game, row, saved, first, second, rng, *, farewell="", parted=False):
    lines = list(saved.get("exchange", []))
    if not saved.get("answered"):
        if not saved.get("prompt_logged"):
            lines.append(saved["scene"]["prompt"].format(partner=str(second.name)))
        farewell = family_farewell(saved, first, second, row, interrupted=True)
    last_exchange = max(0, len(lines) - 1)
    if farewell:
        lines.append(farewell)
    elif not parted and evening.hour(saved) == 8:
        lines.append(f"A bird calls. In the grey light you can see every whisker on {second.name}’s face. "
                     "“It’s dawn!” You hurry home, your paws heavy with lost sleep.")
    elif not parted and evening.over(saved):
        lines.append("The last light fades. You part before the night’s duties begin.")
    elif not parted:
        lines.append(f"You say goodnight to {second.name} and head home.")
    shared = "\n\n".join(lines)
    if saved.get("elapsed"):
        lines.extend(evening.return_home(saved, owner, game, first, second, row, rng))
    saved["goodbye"] = "\n\n".join(lines[last_exchange:])
    return _finish(owner, game, row, met=True, text="\n\n".join([saved["departure"], *lines]),
                   shared_text=shared, effects=saved.get("visit_changes"))


def step(owner, game, row, choice, *, revision=None, rng=random):
    saved, context, first, second = _people(owner, game, row)
    if revision is not None and revision != saved["revision"]:
        raise ValueError("That response belongs to an earlier part of the meeting.")
    scope = evening.topic_participants(owner, row, choice)
    with moving(game, owner, rng=rng, participants=scope):
        if choice == "end" and saved["phase"] == "conversation":
            if saved.pop("question", None):
                evening.advance(saved)
            return _home(owner, game, row, saved, first, second, rng)
        if choice == "end":
            return _finish(
                owner,
                game,
                row,
                met=False,
                text=f"You turn back before meeting {second.name}. By the time you reach your nest, the chance has passed.",
            )
        from . import border_friends

        neighbor = current_group(second, game.clan)
        pair = meetings.bond(first, second, game)
        if (not neighbor or context.get("neighbor", neighbor) != neighbor or pair is None
                or pair.get("revision", 0) != row["bond_revision"]
                or context["mates"] != (pair["ww_meeting_kind"] == "mates")):
            raise ValueError("This friendship has changed. End the visit and review your plans.")
        if saved["phase"] == "approach":
            if choice not in ("quiet", "ask", "dismiss"):
                raise ValueError("Choose a departure approach.")
            if choice == "dismiss" and not context["can_dismiss"]:
                raise ValueError(
                    "This character cannot dismiss the camp watch for a private visit."
                )
            guard = owner.all_cats.get(context["guard"])
            if context["guard"] is not None and (
                guard is None or not meetings.present(guard, owner, game)
            ):
                raise ValueError(
                    "The camp guard is no longer available. End the attempt and review the plans."
                )
            place_name = context["place"]["name"]
            border, _, neighbor_name = place_name.partition(" - ")
            if border.lower().endswith(" border") and neighbor_name.endswith("Clan"):
                place_name = f"the {border.lower()} with {neighbor_name}"
            account = f"You slip out of camp and follow the trail to {place_name}."
            if choice in ("ask", "dismiss"):
                if guard is None:
                    raise ValueError("There is no assigned guard to address.")
                opinion = guard.relationships.get(first.ID)
                trust = getattr(opinion, "trust", 0)
                respect = getattr(opinion, "respect", 0)
                chance = max(0.15, min(0.95, 0.6 + trust / 400 + respect / 500))
                if choice == "dismiss":
                    chance -= (
                        0.2
                        if guard.personality.trait
                        in ("strict", "careful", "responsible", "loyal")
                        else 0
                    )
                approved = rng.random() < chance
                saved["log"].append(
                    dict(choice=choice, guard=guard.ID, approved=approved)
                )
                if not approved:
                    return _finish(
                        owner,
                        game,
                        row,
                        met=False,
                        text=watch_dialogue(guard, first, choice, False),
                    )
                if choice == "dismiss":
                    dismiss = optional_callback(game, "weekly.meeting.dismiss-watch")
                    if dismiss is None or not dismiss(row, first, guard):
                        raise ValueError("The guard’s actual watch assignment changed.")
                    account = watch_dialogue(guard, first, choice, True)
                    witness_account = f"{first.name} orders {guard.name} to go to bed early. {guard.name} obeys, leaving the night watch uncovered."
                    _credit_exchange(
                        first, guard, witness_account, {}, dict(respect=-2)
                    )
                else:
                    account = watch_dialogue(guard, first, choice, True)
                    witness_account = f"{first.name} tells {guard.name} about leaving camp, without naming a companion. {guard.name} lets {first.name} pass and stays on watch."
                _event(
                    game,
                    [first, guard],
                    "weekly_private_departure",
                    escape(witness_account),
                    dict(
                        private=True,
                        known_to_clans=False,
                        ww_tick=context["tick"],
                        guard=guard.ID,
                        approach=choice,
                        watch_left_uncovered=choice == "dismiss",
                    ),
                    clan_group=row["group"],
                    key=row["id"] + "|departure",
                )
            else:
                noticed = guard is not None and rng.random() < 0.15
                saved["log"].append(
                    dict(
                        choice=choice, guard=context["guard"], departure_noticed=noticed
                    )
                )
                if noticed:
                    account = watch_dialogue(guard, first, choice, True)
                    witness_account = f"{guard.name} notices {first.name} leaving camp. {first.name} gives no name or destination."
                    _credit_exchange(first, guard, witness_account, {}, dict(trust=-2))
                    _event(
                        game,
                        [first, guard],
                        "weekly_private_departure",
                        escape(witness_account),
                        dict(
                            private=True,
                            known_to_clans=False,
                            ww_tick=context["tick"],
                            guard=guard.ID,
                            approach=choice,
                            departure_noticed=True,
                        ),
                        clan_group=row["group"],
                        key=row["id"] + "|departure",
                    )
            saved["departure"] = account
            if not meetings.present(second, owner, game):
                return _finish(
                    owner,
                    game,
                    row,
                    met=False,
                    waited=True,
                    text=account
                    + f" You wait until your paws go numb. Still no sign of {second.name}. You take the long way back to camp.",
                )
            edge = second.relationships.get(first.ID)
            chance = max(
                0.25,
                min(
                    0.95,
                    0.75
                    + getattr(edge, "trust", 0) / 600
                    + getattr(edge, "like", 0) / 800,
                ),
            )
            plan = meetings.next_visit(pair)
            if plan and plan["due"] == context["tick"] and plan["period"] == context["period"]:
                chance = min(.99, chance + .12)
            roll = rng.random()
            saved["arrival"] = dict(chance=chance, roll=roll)
            if roll >= chance:
                return _finish(
                    owner,
                    game,
                    row,
                    met=False,
                    waited=True,
                    text=account
                    + f" Every rustle makes you lift your head. By the time you turn for home, there’s still no sign of {second.name}.",
                )
            choices = meeting_scenes.eligible(context, pair.get(meetings.KEY))
            seed = sha256((row["id"] + "|conversation").encode()).digest()
            from . import family_plans
            selected = family_plans.opening(first, second, game)
            if selected is None:
                selected = meeting_scenes.broken_confidence(pair, context, second, first)
            if selected is None and context["mates"]:
                selected = meeting_scenes.after_disclosure(first, second, pair, owner, game)
            if selected is None and context.get("anniversary") and not meeting_scenes.strained(context, second, first):
                selected = meeting_scenes.anniversary(pair)
            if selected is None:
                selected = meeting_scenes.war_conversation(pair.get(meetings.KEY), context, second, first)
            if (selected is None and context.get("npc_proposal") and not context.get("war")
                    and not meeting_scenes.strained(context, second, first)
                    and int.from_bytes(seed[:2], "big") % 3 == 0):
                selected = meeting_scenes.mate_proposal(context, second, first, initiated_by="partner")
            if selected is None:
                selected = meeting_scenes.after_waiting(pair.get(meetings.KEY), context, second, first)
            if selected is None:
                selected = meeting_scenes.planned_reunion(plan, context, second, first)
            if selected is None:
                selected = border_friends.reunion(first, second, game)
            last = pair.get(meetings.KEY) or {}
            if selected is None and (last.get("memory") == "held_back" or seed[4] % 6 == 0):
                selected = meeting_scenes.passing_voices(last, context, second, first)
            if selected is None:
                selected = meeting_scenes.recall(pair.get(meetings.KEY), context, second, first)
                if selected is None:
                    selected = choices[int.from_bytes(seed[:4], "big") % len(choices)]
                selected = meeting_scenes.opening(selected, context, second, first)
            from wilder_worlds_core.bond_bars import values
            saved["starting_opinion"] = values(second, first)
            if not context["night"]:
                saved["return_by_night"] = evening.night_booking(game, first, second)
            saved.update(
                phase="conversation",
                scene=deepcopy(selected),
                revision=saved["revision"] + 1,
            )
            return deepcopy(saved)
        scene = saved["scene"]
        other_away = any(
            callback(second)
            for name, callback in getattr(game, "_ww_optional_callbacks", {}).items()
            if name
            not in (
                "native.camp.absence.weekly_activities",
                "native.camp.absence.private_visits",
            )
            and (
                name == "native.camp.away_on_journey"
                or name.startswith("native.camp.absence.")
            )
        )
        group = current_group(second, game.clan)
        if (
            not meetings.fit(second, game)
            or group is None
            or not second.in_camp
            or second.status.is_lost(group)
            or second.status.is_exiled(group)
            or other_away
        ):
            raise ValueError("Your companion cannot continue. End the meeting instead.")
        if choice.startswith("topic:") or choice in ("ask_more", "topic_listen"):
            evening.topic_turn(saved, choice, first, second)
            if evening.over(saved):
                return _home(owner, game, row, saved, first, second, rng)
            return deepcopy(saved)
        extended = choice.startswith("stay:") or bool(saved.get("topics"))
        choice = choice.removeprefix("stay:")
        answer = next((item for item in scene["replies"] if item["id"] == choice), None)
        if answer is None or saved.get("answered") or saved.get("question"):
            raise ValueError("Choose one of the current conversation responses.")
        if extended:
            saved.pop("latest", None)
            evening.advance(saved)
        if scene["id"] in ("border_friend", "border_apology"):
            if scene != border_friends.reunion(first, second, game):
                raise ValueError("That conversation has changed. End the visit and try again.")
            border_friends.remember(first, second, game, scene["id"], choice)
        if scene["id"] == "romance_confession" and choice == "reciprocate":
            if not meetings.romance_open(first, second):
                raise ValueError("This cat is no longer available for courtship.")
            saved["romance_declared"] = True
        if scene["id"] == "mate_proposal" and choice == "become_mates":
            if not meetings.romance_open(first, second) or not courtship.can_promise(pair, first, second):
                raise ValueError("This cat is no longer available to become your mate.")
            saved["mate_promise"] = scene["initiated_by"]
        intimate = (scene["id"], choice) in (
            ("mates", "affection"), ("together", "tender"), ("family_future_reply", "together")
        )
        if (intimate or (scene["id"], choice) == ("home", "miss")) and meeting_scenes.strained(context, second, first):
            follow = meeting_scenes.pause()
        elif scene.get("personal_question") and answer["text"]:
            follow = meeting_scenes.visit_moment(scene, answer, context, second, first)
        elif scene["id"] == "news_from_home":
            if scene != meeting_scenes.after_disclosure(first, second, pair, owner, game):
                raise ValueError("Things have changed at home. End the visit and talk again next time.")
            follow = None
        elif scene["id"].startswith("family_"):
            from . import family_plans
            follow = family_plans.advance(first, second, game, scene["id"], answer)
        else:
            follow = meeting_scenes.continue_talk(choice, context, second, first)
        prompt = "" if saved.pop("prompt_logged", False) else scene["prompt"].format(partner=str(second.name))
        if follow is not None:
            if prompt:
                saved.setdefault("exchange", []).append(prompt)
            saved["log"].append(dict(scene=scene["id"], choice=choice))
            saved.update(scene=follow, revision=saved["revision"] + 1)
            if extended and evening.over(saved):
                return _home(owner, game, row, saved, first, second, rng)
            return deepcopy(saved)
        reply = answer["text"].format(partner=str(second.name))
        conversation = prompt + "\n\n" + reply if prompt else reply
        if extended:
            saved.setdefault("exchange", []).append(conversation)
            saved.update(answered=True, latest=reply)
        conversation = "\n\n".join(saved["exchange"] if extended else [*saved.get("exchange", []), conversation])
        text = saved["departure"] + "\n\n" + conversation
        opinions = _opinions(first, second)
        for index, values in enumerate(opinions):
            relation = (
                first.relationships[second.ID]
                if index == 0
                else second.relationships[first.ID]
            )
            for field, amount in answer["effects"].items():
                values[field] = max(
                    0 if field == "romance" else -100,
                    min(100, values.get(field, getattr(relation, field, 0)) + amount),
                )
        effects = _apply(first, second, opinions, "share a private conversation")
        saved["log"].append(dict(scene=scene["id"], choice=choice))
        farewell = family_farewell(saved, first, second, row)
        if farewell:
            conversation += "\n\n" + farewell
            text = saved["departure"] + "\n\n" + conversation
        courtship_attempt = (context["courting"] and (scene["id"], choice) == ("family_future_reply", "together"))
        if ((context["mates"] and intimate or courtship_attempt)
                and {getattr(first, "gender", None), getattr(second, "gender", None)} == {"male", "female"}):
            from .cross_clan_pregnancy import private_visit
            private_visit(pair, first, second, owner, game, rng, courtship_attempt=courtship_attempt)
        if extended:
            evening.record_changes(saved, effects)
            parted = (choice in ("go", "stay_friends") or scene["id"] in ("pause", "broken_confidence")
                      or choice == "space" and scene["id"] == "romance_declined")
            if farewell or parted or evening.over(saved) or (choice == "space" and scene["id"] in meeting_scenes.WAR_SCENES):
                return _home(owner, game, row, saved, first, second, rng, farewell=farewell, parted=parted)
            saved["revision"] += 1
            return deepcopy(saved)
        return _finish(
            owner,
            game,
            row,
            met=True,
            text=text,
            effects=effects,
            shared_text=f"At {context['period']}, you meet {second.name} at {context['place']['name']}. "
            + conversation,
        )
