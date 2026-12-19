from contextlib import contextmanager
from .availability import _care, physical_away
from .event_presence import pool


@contextmanager
def presence(population):
    token = _care.set(tuple(population))
    try:
        yield
    finally:
        _care.reset(token)


def install(owner, game):
    names = (
        "_ww_medical_population_filter",
        "_ww_medical_presence_scope",
        "_ww_medical_store_admission",
    )
    if any(hasattr(game, name) for name in names):
        raise ValueError("Physical medical routing is already installed")
    game._ww_medical_population_filter = lambda patient, residents: pool(
        residents, patient, owner, game
    )
    game._ww_medical_presence_scope = presence

    game._ww_medical_store_admission = lambda patient: (
        not physical_away(patient, owner, game)
        or bool(
            getattr(game, "_ww_journey_store_bound", lambda patient: False)(patient)
        )
    )
