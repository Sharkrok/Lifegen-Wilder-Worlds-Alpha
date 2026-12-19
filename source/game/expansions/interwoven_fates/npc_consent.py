from copy import deepcopy
from . import joining_state, joining_trials

KEY = "ww_npc_final_consent"


def choice(pair, moon, rng):
    trial = joining_state._trial(pair, moon)
    if trial.get("complete"):
        return dict(status="complete")
    if not trial.get("approved"):
        return dict(status="approval_required")
    if type(trial.get("passes")) is not int or trial["passes"] != sum(
        task["passed"] for task in trial["tasks"]
    ):
        raise ValueError("Saved NPC joining approval needs review")
    existing = trial.get(KEY)
    if KEY in trial:
        if (
            not isinstance(existing, dict)
            or set(existing) != {"schema", "moon", "decline"}
            or type(existing["schema"]) is not int
            or existing["schema"] != 1
            or type(existing["moon"]) is not int
            or not trial["started"] <= existing["moon"] <= moon
            or type(existing["decline"]) is not bool
        ):
            raise ValueError("Saved NPC final consent needs review")
        return dict(
            status="chosen", pair=deepcopy(pair), decline=existing["decline"], new=False
        )
    decline = joining_trials._draw(rng) < 0.05
    updated = deepcopy(pair)
    updated["trials"][KEY] = dict(schema=1, moon=moon, decline=decline)
    return dict(status="chosen", pair=updated, decline=decline, new=True)
