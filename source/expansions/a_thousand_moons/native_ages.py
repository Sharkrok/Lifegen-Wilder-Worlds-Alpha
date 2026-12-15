from types import SimpleNamespace
from .lifespan import (
    AGE_RANGES,
    POLICY_VERSION,
    generated_age as sample_age,
    retirement_due as should_retire,
)


def configure(constants, game):
    if "a-thousand-moons" not in game._wilder_worlds_build["expansions"]:
        raise RuntimeError(
            "Extended age configuration requires explicit expansion selection."
        )
    if getattr(game, "cat_class", None) is not None:
        raise RuntimeError(
            "Extended ages must be selected before Cat tables initialize."
        )
    current = constants.CONFIG.get("cat_ages")
    if not isinstance(current, dict) or set(current) != set(AGE_RANGES):
        raise ValueError("Native age configuration needs review before extension.")
    if getattr(constants, "_ww_extended_age_configuration", None):
        raise RuntimeError("Extended age configuration was initialized twice.")
    constants._ww_base_age_configuration = {
        key: list(value) for key, value in current.items()
    }
    constants.CONFIG["cat_ages"] = {
        key: list(value) for key, value in AGE_RANGES.items()
    }
    constants._ww_extended_age_configuration = POLICY_VERSION


def generated_age(age, randint, random):
    return sample_age(age, SimpleNamespace(randint=randint, random=random))


def retirement_due(cat, rng):
    return should_retire(
        cat.moons,
        cat.status.rank,
        rng,
        has_apprentices=bool(cat.apprentice),
        no_retire=cat.no_retire,
        dead=cat.dead,
    )
