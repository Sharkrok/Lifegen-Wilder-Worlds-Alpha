def review(row, current, *, allow_legacy=False):
    def need(value):
        if not value:
            raise ValueError("The saved probation progress needs review")

    need(type(current) is int and current >= 0)
    required = row.get("rehabilitation_moons")
    decision = row.get("decision_moon")
    until = row.get("probation_until")
    need(type(required) is int and required in (12, 24))
    opened = row.get("opened_moon")
    need(
        type(opened) is int
        and type(decision) is int
        and 0 <= opened <= decision <= current
    )
    need(type(until) is int and until == decision + required)
    status = row.get("probation_status")
    if "probation_status" not in row and allow_legacy:
        served = row.get("probation_served", 0)
        need(
            type(served) is int
            and served == 0
            and "probation_completed_moon" not in row
        )
        if "probation_last_moon" in row:
            need(
                type(row["probation_last_moon"]) is int
                and decision <= row["probation_last_moon"] <= current
            )
        return "legacy"
    need(status in ("active", "completed", "revoked", "interrupted"))
    served = row.get("probation_served")
    last = row.get("probation_last_moon")
    need(type(last) is int and decision <= last <= current)
    need(type(served) is int and 0 <= served <= required and served <= last - decision)
    if "probation_paused" in row:
        need(type(row["probation_paused"]) is bool)
    if served:
        need(
            isinstance(row.get("probation_supervisor_id"), str)
            and bool(row["probation_supervisor_id"])
        )
    if status == "completed":
        completed = row.get("probation_completed_moon")
        need(served == required and type(completed) is int and completed == last)
    else:
        need(served < required and "probation_completed_moon" not in row)
    return status
