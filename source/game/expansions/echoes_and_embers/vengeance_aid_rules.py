from . import vengeance_clans as vclans
from .vengeance_rules import vengeance_battle
from .vengeance_assault_rules import brook_vengeance_snapshot


def brook_vengeance_casualty(cat, outcome, killer, game, action_id, record):
    from scripts.cat.cats import Cat
    from .vengeance_casualties import apply

    return apply(cat, outcome, killer, Cat, game, action_id, record)


def brook_vengeance_aid(state, owner, game, rng, record, *, selected=None):
    from . import vengeance_aid_travel as travel, vengeance_relief_travel as force
    from wilder_worlds_core.services import optional_callback

    away = optional_callback(game, "native.camp.away_on_journey")
    for request in state.setdefault("aid_requests", []):
        if (
            request["stage"] != "pending"
            or selected is not None
            and request is not selected
        ):
            continue
        petitioner = owner.fetch_cat(request["petitioner_id"])
        destination = next(
            (
                c
                for c in vclans.destinations(state, game)
                if vclans.group(c, game) == request["destination_group"]
            ),
            None,
        )
        villain = owner.fetch_cat(state["villain_id"])
        if (
            petitioner is None
            or petitioner.dead
            or destination is None
            or villain is None
            or villain.dead
        ):
            request["stage"] = "cancelled"
            force.returning(state, request, game, reason="petition_unavailable")
            continue
        official = vclans.officer(
            dict(home_group=request["destination_group"]), owner, game
        )
        if "accepted" not in request:
            if (
                official is None
                or not travel.audience(state, request, owner, game)
                or not official.in_camp
                or official.not_working()
                or (away and away(official))
            ):
                continue
            from .vengeance_secrecy import tell

            tell(state, petitioner, [official], owner, game, source="petition")
            if official is game.clan.your_cat:
                from .vengeance_player_aid import propose

                propose(
                    state,
                    official,
                    "response",
                    destination,
                    game,
                    petitioner=petitioner,
                    request=request,
                )
                return
            trust = getattr(official.relationships.get(petitioner.ID), "trust", 0)
            request["accepted"] = rng.random() < max(0.1, min(0.85, 0.4 + trust / 200))
        if not request["accepted"]:
            if not travel.audience(state, request, owner, game):
                continue
            from .vengeance_aid_social import response

            response(request, petitioner, official)
            request["stage"] = "refused"
            record(
                [petitioner, official],
                game.clan.age,
                vclans.name(state, game),
                "vengeance_aid_refused",
                f"{official.name} refuses {petitioner.name}'s plea for help against the usurper.",
                {
                    "destination_group": vclans.group(destination, game),
                    "private_to_conspirators": True,
                },
            )
            travel.answered(state, request, official, owner, game, record)
            continue
        if "reply_by" not in request:
            if official is None:
                continue
            request["reply_by"] = official.ID
        from .vengeance_aid_social import response

        if travel.audience(state, request, owner, game):
            response(request, petitioner, owner.fetch_cat(request["reply_by"]))

        issuer = owner.fetch_cat(request["reply_by"])
        force.prepare(state, request, destination, owner, game, record)
        if force.read(state, request, game)["stage"] == "ended":
            request["stage"] = "cancelled"
            continue
        if travel.audience(state, request, owner, game):
            travel.answered(state, request, issuer or official, owner, game, record)
            continue
        if not travel.home(state, request, game) or not force.ready(
            state, request, game
        ):
            continue
        from .vengeance_player_aid import parties

        loyal, occupiers = parties(state, owner, destination, game, request=request)
        if (
            not loyal
            or not occupiers
            or not force.fighters(state, request, owner, game)
        ):
            request["stage"] = "cancelled"
            force.returning(state, request, game, reason="forces_unavailable")
            continue
        if game.clan.your_cat in loyal:
            from .vengeance_player_aid import propose

            propose(
                state,
                game.clan.your_cat,
                "battle",
                destination,
                game,
                petitioner=petitioner,
                request=request,
                loyal=loyal,
                occupiers=occupiers,
            )
            return
        resolve_battle(
            state,
            request,
            loyal,
            occupiers,
            petitioner,
            destination,
            issuer or official,
            villain,
            owner,
            game,
            rng,
            record,
        )
        if state["stage"] == "liberated":
            break


def resolve_battle(
    state,
    request,
    loyal,
    occupiers,
    petitioner,
    destination,
    official,
    villain,
    owner,
    game,
    rng,
    record,
):
    from scripts.cat.enums import CatRank
    from . import vengeance_relief_travel as force

    commander = force.commander(state, request, owner, game, allowed=loyal)
    from .mentorship import require

    require(
        commander is not None and force.ready(state, request, game),
        "The relief commander has not arrived",
    )
    if "battle" not in request:
        request["battle"] = vengeance_battle(
            [brook_vengeance_snapshot(c) for c in loyal],
            [brook_vengeance_snapshot(c) for c in occupiers],
            rng,
            commander.ID,
            villain.ID,
        )
    from .vengeance_aid_travel import identity

    battle = request["battle"]
    key = (
        "aid:" + identity(state, request)
        if request.get("trip")
        else f"aid:{state['trial_key']}:{request['moon']}:{vclans.group(destination, game)}"
    )
    from .vengeance_aid import begin_native

    begin_native(state, request, loyal, occupiers, official, owner, game)
    from .vengeance_aid_social import battle as battle_contact

    battle_contact(state, request, loyal, occupiers, game)
    champion = max(loyal, key=lambda c: c.experience)
    for item in battle["casualties"]:
        cat = owner.fetch_cat(item["id"])
        brook_vengeance_casualty(
            cat,
            item["outcome"],
            villain if item["side"] == "attacker" else champion,
            game,
            key + ":" + item["id"],
            record,
        )
    successor = None
    if battle["attacker_won"]:
        leader, incumbent = vclans.offices(state, owner, game)
        for cat in (leader, incumbent):
            if (
                cat
                and str(cat.ID) in {state["villain_id"], *state["recruit_ids"]}
                and not cat.dead
            ):
                cat.rank_change(CatRank.WARRIOR)
                cat.exile()
        survivors = [c for c in loyal if vclans.local(c, state) and c.moons >= 12]
        survivors.sort(key=lambda c: c.experience, reverse=True)
        successor = vclans.liberation_successor(state, survivors, game, incumbent)
        state["stage"] = "liberated"
        request["stage"] = "liberated"
    else:
        request["stage"] = "defeated"
    force.returning(state, request, game, reason="battle_finished")
    if not battle["attacker_won"]:
        outcome = f"{villain.name} holds the camp. The relief party has to turn back."
    elif successor is not None:
        outcome = (
            f"{villain.name} has lost the camp. {successor.name} takes charge until "
            "a medicine cat can escort the new leader to meet the ancestors."
        )
    else:
        outcome = f"{villain.name} has lost the camp. The Clan has yet to choose a successor."
    people = [petitioner, commander, villain]
    if successor is not None and all(cat is not successor for cat in people):
        people.append(successor)
    record(
        people,
        game.clan.age,
        vclans.name(state, game),
        "vengeance_liberation",
        f"{commander.name} leads a patrol to answer {petitioner.name}’s plea for help. " + outcome,
        {"battle": battle},
    )
