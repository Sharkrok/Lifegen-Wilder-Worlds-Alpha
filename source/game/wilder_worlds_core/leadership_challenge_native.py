from contextlib import contextmanager
import random

from .hearing_jurisdiction import FOUNDING_GROUP, current_group
from .leadership_journey import savepoint, tick
from .life_events import brook_record_life


@contextmanager
def changing(owner, game):
    from .leadership_challenge import journal

    with journal(game).lock, savepoint(owner, game, random):
        yield


def notice(row, game, owner, text):
    from scripts.event_class import Single_Event

    reviewed = [item["cat"] for review in row["reviews"] for item in review["ballots"]]
    cats = [
        owner.all_cats[key]
        for key in dict.fromkeys(
            (
                row["proposer"],
                row["leader"],
                row["deputy"],
                *row["tally"]["medicine_cats"],
                *reviewed,
            )
        )
        if key in owner.all_cats
    ]
    brook_record_life(
        cats,
        game.clan.age,
        row["clan_name"],
        "leadership_challenge",
        text,
        dict(
            clan_group=row["group"],
            challenge=row["id"],
            stage=row["stage"],
            ww_tick=tick(game),
        ),
    )
    if current_group(game.clan.your_cat, game.clan) == row["group"]:
        game.cur_events_list.append(
            Single_Event(text, ["ceremony"], [cat.ID for cat in cats])
        )


def availability_notice(actor, leader, owner, game):
    from scripts.event_class import Single_Event

    game.cur_events_list.append(
        Single_Event(
            f"Opposition to {leader.name} has spread through the Clan. You may bring a formal leadership challenge in the leader’s den, under Hearings.",
            ["ceremony"],
            [game.clan.your_cat.ID, leader.ID],
        )
    )


def review_relationships(presenter, leaders, ballots):
    from .leadership_journey import change

    for leader, ballot in zip(leaders, ballots, strict=True):
        text = f"{presenter.name} presents their Clan’s leadership challenge to {leader.name}; "
        text += (
            "they agree that removal is justified."
            if ballot.supports
            else "they disagree about removing the leader."
        )
        amounts = (
            (("trust", 1), ("respect", 1))
            if ballot.supports
            else (("trust", -1), ("respect", -1))
        )
        change(presenter, leader, amounts, text)
        change(leader, presenter, amounts, text)


def handover(row, owner, game, panel):
    from scripts.cat.enums import CatRank
    from .leader_lives import counter

    leader, deputy = owner.all_cats[row["leader"]], owner.all_cats[row["deputy"]]
    lives = counter(leader, game)
    remaining = lives.remaining
    if type(remaining) is not int or not 1 <= remaining <= 9:
        raise ValueError(
            "The challenged leader’s remaining lives must be established before a transfer."
        )
    lives.remaining = 0
    if leader.rank_change(CatRank.WARRIOR, new_thought=False) is False:
        raise ValueError("The former leader could not return to warrior duties.")
    if deputy.rank_change(CatRank.LEADER, new_thought=False) is False:
        raise ValueError("The current deputy could not take the leadership office.")
    if row["group"] == FOUNDING_GROUP:
        game.clan.leader = deputy
        game.clan.deputy = None
    counter(deputy, game).remaining = remaining
    deputy.history.lead_ceremony = (
        f"At the medicine cats’ petition, StarClan transfers {row['names'][row['leader']]}'s "
        f"{remaining} remaining lives to {deputy.name}, following the Clan vote and the agreement of the other leaders."
    )
    if not deputy.history.beginning:
        deputy.history.beginning = {}
    deputy.history.beginning["ww_challenge_appointment"] = dict(
        challenge=row["id"],
        group=row["group"],
        previous_leader=row["leader"],
        lives=remaining,
        medicine_cats=[str(cat.ID) for cat in panel],
        tick=tick(game),
    )
    return remaining
