from copy import deepcopy
import json
from . import migration, coat
from .births import KEY
from .genetics import GeneticsError, validate as validate_legacy


def registry(cats):
    result = {str(c.ID): c for c in cats}
    if len(result) != len(cats):
        raise GeneticsError("Duplicate cat identities")
    return result


def identity(cat):
    data = {k: v for k, v in migration.snapshot(cat).items() if k != "beginning"}

    data["pelt"] = {
        k: v
        for k, v in data["pelt"].items()
        if k not in ("rebuild_sprite", "screen_scale")
    }
    return json.loads(json.dumps(data, allow_nan=False))


def review(cats, save_id, tick):
    cats = list(cats)
    mapping = registry(cats)
    plan = migration.plan(cats)
    changed = {
        key: value
        for key, value in plan["records"].items()
        if (mapping[key].history.beginning or {}).get(KEY) != value
    }
    plan["records"] = changed
    plan["before"] = {key: plan["before"][key] for key in changed}
    return dict(
        schema=1,
        save_id=save_id,
        tick=tick,
        plan=plan,
        scope={key: migration.snapshot(cat) for key, cat in mapping.items()},
    )


def check(preview, cats, save_id, tick):
    mapping = registry(list(cats))
    if (
        preview.get("schema") != 1
        or preview.get("save_id") != save_id
        or preview.get("tick") != tick
        or set(mapping) != set(preview["scope"])
        or any(
            migration.snapshot(cat) != preview["scope"][key]
            for key, cat in mapping.items()
        )
    ):
        raise GeneticsError("The cats or week changed. Review this family plan again.")
    return mapping


def apply(preview, cats, save_id, tick, persist):

    cats = list(cats)
    mapping = check(preview, cats, save_id, tick)
    plan = preview["plan"]
    if not plan["records"]:
        return None
    recovery = dict(
        schema=1,
        save_id=save_id,
        tick=tick,
        status="prepared",
        scope=sorted(mapping),
        before={
            key: deepcopy((mapping[key].history.beginning or {}).get(KEY))
            for key in plan["records"]
        },
        after=deepcopy(plan["records"]),
        identity={key: identity(mapping[key]) for key in plan["records"]},
    )
    persist(deepcopy(recovery))

    mapping = check(preview, cats, save_id, tick)
    original = {
        key: deepcopy(mapping[key].history.beginning) for key in plan["records"]
    }
    try:
        migration.apply(plan, cats)
        recovery["status"] = "applied"
        persist(deepcopy(recovery))
    except BaseException:
        for key, value in original.items():
            mapping[key].history.beginning = value
        recovery["status"] = "failed"
        try:
            persist(deepcopy(recovery))
        except Exception:
            pass
        raise
    return recovery


def validate_recovery(record):

    if (
        not isinstance(record, dict)
        or type(record.get("schema")) is not int
        or record["schema"] != 1
        or not isinstance(record.get("save_id"), str)
        or not record["save_id"]
        or type(record.get("tick")) is not int
        or record["tick"] < 0
        or record.get("status") not in ("prepared", "applied", "failed", "restored")
    ):
        raise GeneticsError("Unsupported family-gene recovery record")
    scope = record.get("scope")
    if (
        not isinstance(scope, list)
        or any(not isinstance(key, str) for key in scope)
        or len(set(scope)) != len(scope)
    ):
        raise GeneticsError("Malformed family-gene recovery scope")
    fields = [record.get(key) for key in ("before", "after", "identity")]
    if (
        any(not isinstance(value, dict) for value in fields)
        or not fields[1]
        or any(set(value) != set(fields[1]) for value in fields)
        or not set(fields[1]) <= set(scope)
    ):
        raise GeneticsError(
            "Family-gene recovery must cover the same cats before and after"
        )
    for key, after in record["after"].items():
        if not isinstance(after, dict) or type(after.get("schema")) is not int:
            raise GeneticsError("Malformed initialized gene record")
        coat.validate(after)
        before = record["before"][key]
        if before is not None:
            if not isinstance(before, dict) or type(before.get("schema")) is not int:
                raise GeneticsError("Malformed prior gene record")
            (coat.validate if before["schema"] in (2, 3, 4) else validate_legacy)(
                before
            )
        identity = record["identity"][key]
        if (
            not isinstance(identity, dict)
            or not isinstance(identity.get("pelt"), dict)
            or not isinstance(identity.get("parents"), list)
            or len(identity["parents"]) != 2
        ):
            raise GeneticsError("Malformed family-gene recovery identity")
    return record


def recovery_ready(record, cats, save_id):
    try:
        validate_recovery(record)
    except (GeneticsError, TypeError, KeyError):
        return False
    cats = list(cats)
    mapping = registry(cats)
    if (
        record.get("save_id") != save_id
        or record.get("status") != "applied"
        or sorted(mapping) != record.get("scope")
    ):
        return False
    for key, after in record.get("after", {}).items():
        if (
            key not in mapping
            or (mapping[key].history.beginning or {}).get(KEY) != after
        ):
            return False
        current = identity(mapping[key])
        if current != record["identity"].get(key):
            return False
    return bool(record.get("after"))


def restore(record, cats, save_id, persist):

    cats = list(cats)
    if not recovery_ready(record, cats, save_id):
        raise GeneticsError(
            "This recovery copy no longer matches the current family. No genes were changed."
        )
    mapping = registry(cats)
    original = {
        key: deepcopy(mapping[key].history.beginning) for key in record["after"]
    }
    result = deepcopy(record)
    try:
        for key, before in record["before"].items():
            beginning = deepcopy(mapping[key].history.beginning) or {}
            if before is None:
                beginning.pop(KEY, None)
            else:
                beginning[KEY] = deepcopy(before)
            mapping[key].history.beginning = beginning
        result["status"] = "restored"
        persist(deepcopy(result))
    except BaseException:
        for key, value in original.items():
            mapping[key].history.beginning = value
        raise
    return result
