import logging
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import optional_callback

from . import courtship, cross_clan_records as records, cross_clan_witnesses as rules
from .cross_clan_witness_native import record_discovery
from .event_visibility import courtship_log_line
from .joining_native import _event, _relation
from .transfer_transaction import moving


SUSPICION = "cross_clan_gathering_suspicion"


def candidates(game, owner):

    from scripts.clan_package.settings import get_clan_setting

    attendance = optional_callback(game, "gathering.flavor_attendance")
    if attendance is None or not get_clan_setting("affair"):
        return []
    world = game.clan
    player = world.your_cat
    home = current_group(player, world)
    if home is None:
        return []
    delegates = {
        group: {row["id"] for row in rows} for group, rows in attendance().items()
    }
    local_delegates = delegates.get(home, set())
    if player.ID not in local_delegates:
        return []
    known = rules.mapping(player)
    result = []
    for identifier in dict.fromkeys(player.mate):
        mate = owner.all_cats.get(identifier)
        if (
            identifier not in local_delegates
            or current_group(mate, world) != home
            or player.ID not in mate.mate
        ):
            continue
        relation = player.relationships.get(identifier)
        if relation is None or relation.trust > 30:
            continue
        try:
            entries = records.mapping(mate)
        except records.PairError as error:
            logging.getLogger(__name__).warning(
                "Gathering witness history retained for review: %s", error
            )
            continue
        for key, entry in entries.items():
            if (
                key in known
                or not isinstance(entry, dict)
                or entry.get("stage") not in ("secret_meetings", "secret_mates")
            ):
                continue
            identities = entry.get("cats", ())
            if (
                not isinstance(identities, list)
                or len(identities) != 2
                or identifier not in identities
            ):
                continue
            other_id = identities[1 - identities.index(identifier)]
            if (
                not isinstance(other_id, str)
                or other_id == player.ID
                or other_id in player.mate
            ):
                continue
            partner = owner.all_cats.get(other_id)
            foreign = current_group(partner, world)
            if foreign is None or other_id not in delegates.get(foreign, ()):
                continue
            if not courtship.valid(mate, partner, romance=True):
                continue
            try:
                if key != records.pair_key(mate, partner):
                    continue
                pair = records.find(mate, partner)
            except records.PairError as error:
                logging.getLogger(__name__).warning(
                    "Gathering witness bond retained for review: %s", error
                )
                continue
            if (
                pair
                and not pair["revealed"]
                and pair["stage"] in ("secret_meetings", "secret_mates")
                and set(pair["groups"]) == {home, foreign}
                and player.ID not in pair.get("witnesses", {})
            ):
                result.append((mate, partner))
    return result


def witness(game, owner, mate, partner, scene, rng):

    if scene not in ("affair133", "affair137"):
        raise ValueError("Unknown Gathering witness scene")
    if not any(mate is a and partner is b for a, b in candidates(game, owner)):
        return False
    player = game.clan.your_cat
    mate_name, partner_name = str(mate.name), str(partner.name)
    with moving(game, owner, rng=rng):
        pair = records.find(mate, partner)
        if scene == "affair133":
            previous = (player.history.beginning or {}).get("brook_life_events", ())
            if any(
                isinstance(row, dict)
                and row.get("moon") == game.clan.age
                and row.get("kind") == SUSPICION
                and row.get("details", {}).get("pair_key") == pair["key"]
                for row in previous
            ):
                return False
            text = (
                f"Twice during the Gathering, you catch {mate_name} looking past you. "
                f"You follow your mate’s gaze to {partner_name}. What’s caught their eye?"
            )
            _event(
                game,
                [mate, partner, player],
                SUSPICION,
                text,
                dict(pair_key=pair["key"]),
            )
            return True

        first, second = (owner.all_cats[identifier] for identifier in pair["cats"])
        story = f"{mate_name} and {partner_name} slip behind the trees at the Gathering and brush whiskers."
        changes = {}
        for actor, other in ((first, second), (second, first)):
            rel = _relation(actor, other)
            before = rel.comfort
            rel.comfort = min(100, before + 2)
            changes[actor.ID] = (
                {"comfort": rel.comfort - before} if rel.comfort != before else {}
            )
            rel.log.append(courtship_log_line(story, changes[actor.ID]))
        _event(
            game,
            [first, second],
            "cross_clan_secret_meeting",
            story + " Their meeting remains secret.",
            dict(
                pair_key=pair["key"], known_to_clans=False, relationship_changes=changes
            ),
        )
        text = (
            f"You lose sight of {mate_name} in the crowd at the Gathering. "
            f"Then you spot your mate behind the trees, brushing whiskers with {partner_name}. "
            "Do you tell the Clans what you saw?"
        )
        updated, _ = record_discovery(pair, first, second, player, game, text, owner=owner)
        records.store(updated, first, second, expected_revision=pair["revision"])
        return True
