from copy import deepcopy
from hashlib import sha256
from html import escape
import random

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.services import optional_callback
from . import weekly_meetings as meetings, meeting_scenes, cross_clan_records as records
from .courtship_controller import _opinions, _apply
from .joining_native import _event, _credit_exchange
from .transfer_transaction import moving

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


def place(game, row, first, second):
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
        place=place(game, row, first, second),
        wet=ground["wet"],
        cold=ground["frozen"] or ground["snow"],
        night=row["period"] == "night",
        healer=str(second.status.rank) in ("medicine cat", "medicine cat apprentice"),
        apprentice="apprentice" in str(second.status.rank),
        official=str(second.status.rank) in ("leader", "deputy"),
        mates=pair["ww_meeting_kind"] == "mates",
        comfortable=getattr(first.relationships.get(second.ID), "comfort", 0) >= 25,
        strained=getattr(first.relationships.get(second.ID), "trust", 0) < 0,
        border=False,
        can_dismiss=False,
    )
    context["neighbor"] = current_group(second, game.clan)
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


def _finish(owner, game, row, *, met, text, effects=None, shared_text=None):
    saved, context, first, second = _people(owner, game, row)
    if met and context["mates"]:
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
        updated[meetings.KEY] = receipt
        if met:
            updated.update(
                last_meeting_moon=game.clan.age, meetings=updated.get("meetings", 0) + 1
            )
        if not context["mates"]:
            updated["ww_platonic_meetings"] = True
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


def step(owner, game, row, choice, *, revision=None, rng=random):
    saved, context, first, second = _people(owner, game, row)
    if revision is not None and revision != saved["revision"]:
        raise ValueError("That response belongs to an earlier part of the meeting.")
    with moving(game, owner, rng=rng):
        if choice == "end" and saved["phase"] == "conversation" and saved["scene"]["id"].startswith("family_"):
            text = " ".join([*saved.get("exchange", []), saved["scene"]["prompt"].format(partner=str(second.name)),
                             f"You say goodbye to {second.name} and head home."])
            return _finish(owner, game, row, met=True, text=saved["departure"] + " " + text, shared_text=text)
        if choice == "end" and saved["phase"] == "conversation" and saved.get("exchange"):
            text = " ".join(saved["exchange"]) + f" You say goodbye to {second.name} and head home."
            return _finish(owner, game, row, met=True, text=saved["departure"] + " " + text, shared_text=text)
        if choice == "end":
            return _finish(
                owner,
                game,
                row,
                met=False,
                text=f"You turn back before meeting {second.name}. This part of the week has been spent, but you can try again another week.",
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
            account = "You leave quietly for " + context["place"]["name"] + "."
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
                        text=f"{guard.name} refuses to leave the camp watch or approve an unexplained departure. You stay in camp instead of going to meet {second.name}.",
                    )
                if choice == "dismiss":
                    dismiss = optional_callback(game, "weekly.meeting.dismiss-watch")
                    if dismiss is None or not dismiss(row, first, guard):
                        raise ValueError("The guard’s actual watch assignment changed.")
                    account = (
                        f"You tell {guard.name} to go to bed early. {guard.name} glances back at the entrance before obeying your order. The watch is left uncovered while you go to "
                        + context["place"]["name"]
                        + "."
                    )
                    witness_account = f"{first.name} orders {guard.name} to go to bed early. {guard.name} obeys, leaving the night watch uncovered."
                    _credit_exchange(
                        first, guard, witness_account, {}, dict(respect=-2)
                    )
                else:
                    account = f"You tell {guard.name} that you are going out. {guard.name} lets you pass and stays on watch."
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
                    account += f" {guard.name} notices you leaving and asks where you are going. You give no name or destination."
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
                    text=account
                    + f" There is no sign of {second.name}. You return without learning why they could not come.",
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
            roll = rng.random()
            saved["arrival"] = dict(chance=chance, roll=roll)
            if roll >= chance:
                return _finish(
                    owner,
                    game,
                    row,
                    met=False,
                    text=account
                    + f" There is no sign of {second.name} before you need to return. You cannot tell whether they were delayed or decided to stay away.",
                )
            choices = meeting_scenes.eligible(context)
            seed = sha256((row["id"] + "|conversation").encode()).digest()
            from . import family_plans
            selected = family_plans.opening(first, second, game) if context["mates"] else None
            if selected is None:
                selected = border_friends.reunion(first, second, game)
            if selected is None:
                selected = choices[int.from_bytes(seed[:4], "big") % len(choices)]
                selected = meeting_scenes.opening(selected, context, second, first)
            saved.update(
                phase="conversation",
                scene=deepcopy(selected),
                revision=saved["revision"] + 1,
            )
            return deepcopy(saved)
        scene = saved["scene"]
        answer = next(
            (answer for answer in scene["replies"] if answer["id"] == choice), None
        )
        if answer is None:
            raise ValueError("Choose one of the current conversation responses.")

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
        if scene["id"] in ("border_friend", "border_apology"):
            if scene != border_friends.reunion(first, second, game):
                raise ValueError("That conversation has changed. End the visit and try again.")
            border_friends.remember(first, second, game, scene["id"], choice)
        if scene["id"].startswith("family_"):
            from . import family_plans
            follow = family_plans.advance(first, second, game, scene["id"], answer)
        else:
            follow = meeting_scenes.continue_talk(choice, context, second, first)
        if follow is not None:
            saved.setdefault("exchange", []).append(scene["prompt"].format(partner=str(second.name)))
            saved["log"].append(dict(scene=scene["id"], choice=choice))
            saved.update(scene=follow, revision=saved["revision"] + 1)
            return deepcopy(saved)
        conversation = (
            scene["prompt"].format(partner=str(second.name))
            + " "
            + answer["text"].format(partner=str(second.name))
        )
        conversation = " ".join([*saved.get("exchange", []), conversation])
        text = saved["departure"] + " " + conversation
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
        if (context["mates"] and (scene["id"], choice) in (("mates", "affection"), ("together", "tender"), ("family_future_reply", "together"))
                and getattr(first, "gender", None) in ("male", "female")
                and getattr(second, "gender", None) in ("male", "female")):
            from .cross_clan_pregnancy import private_visit
            private_visit(pair, first, second, owner, game, rng)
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
