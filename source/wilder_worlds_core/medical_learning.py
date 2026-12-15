from copy import deepcopy
from functools import wraps

from .medicine_recipes import RECIPES
from .personal_knowledge import learn


def professional_topics(cat):
    status = cat.status
    qualified = str(status.rank) == "medicine cat" or any(
        isinstance(row, dict) and str(row.get("rank")) == "medicine cat"
        for row in status.group_history
    )
    if not qualified:
        return ()
    return tuple(
        sorted(
            {"illness:" + name for name in RECIPES}
            | {
                "herb:" + herb
                for recipe in RECIPES.values()
                for herb in recipe["ingredients"]
            }
        )
    )


def retain_profession(cat, topics=None):
    topics = professional_topics(cat) if topics is None else topics
    if not topics:
        return False

    return learn(
        cat,
        topics,
        None,
        "profession:medicine_cat",
        dict(method="recorded medicine-cat qualification"),
        preserve_history=True,
    )


def install_rank(cls):
    if cls.__dict__.get("_ww_medical_learning", False):
        return
    original = cls.rank_change

    @wraps(original)
    def change(cat, *args, **kwargs):
        previous = cat.status.rank
        topics = professional_topics(cat)
        result = original(cat, *args, **kwargs)
        if cat.status.rank != previous:
            retain_profession(cat, topics or professional_topics(cat))
        return result

    cls.rank_change = change
    cls._ww_medical_learning = True


def install_gathering(cls, game):
    if cls.__dict__.get("_ww_gathering_knowledge", False):
        return
    original = cls._gather_herbs

    @wraps(original)
    def gather(supply, collector, *args, **kwargs):
        from scripts.cat.cats import Cat as owner

        before, origin = dict(supply.entire_supply), supply.active_key
        result = original(supply, collector, *args, **kwargs)
        if (
            owner.all_cats.get(collector.ID) is not collector
            or collector.dead
            or collector.faded
            or supply.active_key != origin
        ):
            return result
        found = {
            herb: amount - before.get(herb, 0)
            for herb, amount in supply.entire_supply.items()
            if amount > before.get(herb, 0)
        }
        if found:
            from .medicine_knowledge import stamp

            clock = stamp(game)
            learn(
                collector,
                ["herb:" + herb for herb in found],
                clock.moon,
                f"gather:{clock.tick}:{origin}:{collector.ID}",
                dict(
                    method="routine medical gathering",
                    tick=clock.tick,
                    collector_id=collector.ID,
                    residence=origin,
                    season=str(game.clan.current_season),
                    herbs_returned=deepcopy(found),
                ),
                preserve_history=True,
            )
        return result

    cls._gather_herbs = gather
    cls._ww_gathering_knowledge = True
