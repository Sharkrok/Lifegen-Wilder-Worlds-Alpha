from copy import deepcopy

from . import arrival_accounts as arrivals, social_news
from .personal_knowledge import learn
from .parentage_visibility import display_blood


def current(row, child, game):
    return (
        arrivals.valid(row)
        and row["source"]["world"] == str(game.clan.name)
        and child.ID in row["source"]["members"]
        and 0 <= row["source"]["tick"] <= social_news.tick(game)
    )


def arrival(child, game):
    value = (child.history.beginning or {}).get("ww_litter_news")
    row = value.get(arrivals.SOURCE) if isinstance(value, dict) else None
    return row if current(row, child, game) else None


def recollection(guardian, child, owner, game):

    if any(owner.all_cats.get(cat.ID) is not cat for cat in (guardian, child)):
        raise ValueError("The family conversation needs its actual participants.")
    now = social_news.tick(game)
    source = dict(
        world=str(game.clan.name), tick=now, guardian=guardian.ID, child=child.ID
    )
    value = arrivals.book(guardian)
    candidates = []
    direct = arrival(child, game)
    rows = [direct] if direct is not None else []
    if value is not None:
        rows += [row for row in value["accounts"] if current(row, child, game)]
    for row in rows:
        original = row["source"]
        if guardian.ID not in original["witnesses"]:
            continue
        text = (
            str(guardian.name)
            + " remembers being there when "
            + str(child.name)
            + " arrived in "
            + original["clan_name"]
            + ". That memory does not explain everything from before the arrival."
        )
        candidates.append(
            (
                original["tick"],
                dict(
                    source,
                    kind="witnessed_arrival",
                    record=row["id"],
                    original_tick=original["tick"],
                    place=original["clan_name"],
                ),
                text,
            )
        )
    if value is not None:
        for receipt in value["talks"]:
            if not arrivals.valid_talk(receipt):
                continue
            report = receipt["source"]
            row = report["account"]
            if (
                not current(row, child, game)
                or report["choice"] != "account"
                or report["recipient"] != guardian.ID
                or not report["tick"] <= now
            ):
                continue
            reporter = owner.all_cats.get(report["reporter"])
            if reporter is None:
                continue
            other = arrivals.book(reporter)
            if other is None or receipt not in other["talks"]:
                continue
            text = (
                str(guardian.name)
                + " recalls what "
                + str(reporter.name)
                + " told them about "
                + str(child.name)
                + " arriving in "
                + row["source"]["clan_name"]
                + ". They make clear whose account this is, rather than claiming to have witnessed it themselves."
            )
            candidates.append(
                (
                    row["source"]["tick"],
                    dict(
                        source,
                        kind="heard_arrival",
                        record=row["id"],
                        conversation=receipt["id"],
                        reporter=reporter.ID,
                        original_tick=row["source"]["tick"],
                        heard_tick=report["tick"],
                    ),
                    text,
                )
            )
    if candidates:
        _, source, text = min(
            candidates,
            key=lambda item: (item[1]["kind"] != "witnessed_arrival", item[0]),
        )
    else:
        known = set(display_blood(child, guardian)) & set(display_blood(child, child))
        parents = [
            owner.all_cats[identifier]
            for identifier in (child.parent1, child.parent2)
            if identifier in known and identifier in owner.all_cats
        ]
        if parents:
            from .litter_news import joined_names

            names = joined_names([str(parent.name) for parent in parents])
            source.update(
                kind="shared_family_fact", parents=[parent.ID for parent in parents]
            )
            text = (
                str(guardian.name)
                + " talks about "
                + names
                + ", already known to both cats as part of "
                + str(child.name)
                + "’s birth family. Knowing those names does not fill every gap in their early life."
            )
        else:
            source["kind"] = "unestablished"
            text = (
                str(guardian.name)
                + " avoids guessing about the time before they met "
                + str(child.name)
                + ". They can begin with what the other cat remembers, "
                + "and leave other questions for someone who was there."
            )
    row = dict(schema=1, source=source, text=text)
    row["uid"] = social_news.seal(row)
    return row


def remember(child, row, game):

    if (
        row["source"]["child"] != child.ID
        or row["source"]["world"] != str(game.clan.name)
        or row["uid"]
        != social_news.seal({key: value for key, value in row.items() if key != "uid"})
    ):
        raise ValueError("The family recollection lost its source.")
    if row["source"]["kind"] == "unestablished":
        return
    if not learn(
        child,
        ("family-recollection:" + row["uid"],),
        game.clan.age,
        "family-recollection:" + row["uid"],
        dict(
            method="heard family recollection",
            speaker=row["source"]["guardian"],
            listener=child.ID,
            firsthand=False,
            description=row["text"],
            source=deepcopy(row["source"]),
        ),
    ):
        raise ValueError("The family recollection could not be kept for its listener.")
