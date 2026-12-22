from pathlib import Path
import json
from . import save_transaction as transaction

POLICY_FILES = {"wilder-worlds-lifespan.json": "a-thousand-moons"}


def require_selected(save_directory, selected):
    root = Path(save_directory)
    for filename, feature in POLICY_FILES.items():
        if (root / filename).exists() and feature not in selected:
            raise ValueError(
                "This save uses A Thousand Moons. Its data has been kept; enable the matching expansion before continuing."
            )


def lifespan_locations(values):
    values = transaction.scopes(values)
    clan = next(row for row in values if row["name"] == "clan")
    metadata = next(row for row in values if row["name"] == "metadata")
    root = Path(clan["path"])
    return (
        root,
        Path(metadata["path"]),
        root.parent.parent / "lifespan-policy-backups",
        [r for r in values if r["name"] not in ("clan", "metadata")],
    )


def pending_lifespan(values):
    root, _, parent, _ = lifespan_locations(values)
    if not parent.exists():
        return False
    label = "lifespan-policy:" + transaction.plain_name(root.name)
    for candidate in parent.glob("*/migration.json"):
        path = transaction.checked(parent, candidate.relative_to(parent).as_posix())
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("label") == label and record.get("status") in (
            "writing",
            "rolling_back",
        ):
            return True
    return False


def _route(game, action):
    runtime = game._wilder_worlds_runtime
    if "a-thousand-moons" not in runtime.selected:
        return None
    key = "a-thousand-moons." + action
    if key not in runtime.capabilities:
        raise ValueError(
            "The selected A Thousand Moons build is missing its save-policy integration"
        )
    return runtime.get(key)


def before_load(game, values):
    root, _, _, _ = lifespan_locations(values)
    require_selected(root, game._wilder_worlds_runtime.selected)
    recover = _route(game, "recover-save")
    if recover:
        recover(values)
    elif pending_lifespan(values):
        raise ValueError(
            "An interrupted A Thousand Moons update needs the matching expansion to recover before loading."
        )


def validate_loaded(game, values):
    root, _, _, _ = lifespan_locations(values)
    require_selected(root, game._wilder_worlds_runtime.selected)
    if pending_lifespan(values):
        raise ValueError(
            "Reload this save to recover its interrupted lifespan update before continuing."
        )
    validate = _route(game, "validate-save")
    if validate:
        validate(values)


def after_activation(game, values, writer):
    activate = _route(game, "activate-save")
    from .first_save import is_creating

    if is_creating(next(row["path"] for row in values if row["name"] == "clan")):
        # Initial creation saves all activated policies together at the end.
        writer = lambda: None
    return activate(values, writer) if activate else None
