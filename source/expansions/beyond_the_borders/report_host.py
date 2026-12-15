from copy import deepcopy
from math import isfinite
from html import escape
from . import report_expeditions as rules

KEY = "ww_report_expeditions"


def _render(report, proof, result):
    report["expedition_discussion"] = deepcopy(result["discussion"])
    if report.get("expedition_review_id") != proof["id"]:
        lines = []
        for row in result["discussion"]:
            lines.append(escape(row["text"]))
            lines.extend(escape(text) for text in row["responses"])
        if lines:
            report["summary"] = (
                report.get("summary", "")
                + "<br><br>Expedition reports:<br>"
                + "<br><br>".join(lines)
            )
        report["expedition_review_id"] = proof["id"]
    if not result["replay"]:
        report["expedition_relations"] = deepcopy(result["effects"])


def state(store, save_id, player_clan):
    value = store.get(KEY)
    if KEY not in store:
        return rules.new_state(save_id, player_clan)
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or value.get("save_id") != save_id
        or value.get("player_clan") != player_clan
    ):
        raise ValueError(
            "Saved expeditions belong to another save or Clan, or have an unsupported schema"
        )
    rules._context(value, value.get("tick"))
    if any(
        not isinstance(value.get(key), dict) for key in ("leads", "receipts", "effects")
    ):
        raise ValueError("Invalid saved expedition ledger")
    return deepcopy(value)


def receive(context):

    store = context["store"]
    proof = context["receipt"]
    report = context["report"]
    current = state(store, proof["save_id"], context["player_clan"])
    result = rules.gathering(current, proof)
    if not isinstance(report, dict) or not isinstance(report.get("summary", ""), str):
        raise ValueError("The actual Gathering report and summary are required")
    if result["replay"]:
        _render(report, proof, result)
        return result
    planned = {}
    for effect in result["effects"]:
        clan = context["clans"].get(effect["clan"])
        actual = getattr(clan, "relations", None)
        before = planned[effect["clan"]][2] if effect["clan"] in planned else actual
        if (
            type(before) not in (int, float)
            or not isfinite(before)
            or not 0 <= before <= 30
        ):
            raise ValueError(
                "The actual reporting Clan and its native relations are required"
            )
        after = max(0, min(30, before + effect["delta"]))
        planned[effect["clan"]] = (clan, actual, after)
        effect.update(before=before, after=after, applied_delta=after - before)
        result["state"]["effects"][effect["id"]] = deepcopy(effect)

    old_store = deepcopy(store)
    old_report = deepcopy(report)
    try:
        for clan, before, after in planned.values():
            clan.relations = after
        _render(report, proof, result)
        store[KEY] = deepcopy(result["state"])
    except Exception:
        for clan, before, after in reversed(list(planned.values())):
            clan.relations = before
        store.clear()
        store.update(old_store)
        report.clear()
        report.update(old_report)
        raise
    return result


def options(context):
    return rules.available(
        state(context["store"], context["save_id"], context["player_clan"]),
        context["tick"],
    )


def transition(context, operation):
    proof = context["receipt"]
    store = context["store"]
    current = state(store, proof["save_id"], context["player_clan"])
    if "expedition" in context:
        atlas = context.get("atlas_adapter")
        if atlas is None:
            raise ValueError(
                "An explicit atlas adapter is required for this expedition context"
            )
        if operation == "start":
            adapted = atlas.begin_report_expedition(
                context["atlas"], context["expedition"], current, proof
            )
        else:
            adapted = atlas.conclude_report_expedition(
                context["expedition"], current, proof
            )
        result = dict(state=adapted["ledger"], replay=adapted["replay"])
        if "assignment" in adapted:
            result["assignment"] = adapted["assignment"]
        if not result["replay"]:
            context["expedition"].clear()
            context["expedition"].update(adapted["state"])
    else:
        result = getattr(rules, operation)(current, proof)
    if not result["replay"]:
        store[KEY] = deepcopy(result["state"])
    return result


def dispatch(context):
    return transition(context, "start")


def conclude(context):
    return transition(context, "resolve")


def register(core):
    owner = "beyond-the-borders"
    required = (owner + ".report-expeditions",)
    for name, topic, callback in (
        ("gathering-expeditions", "gathering.received", receive),
        ("expedition-dispatch", "expedition.started", dispatch),
        ("expedition-result", "expedition.resolved", conclude),
    ):
        core.register_hook(owner, name, topic, callback, requires=required)
    core.provide(owner, owner + ".expedition-options", options)
