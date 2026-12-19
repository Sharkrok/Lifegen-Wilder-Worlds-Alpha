def meeting(owner, game, report):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None:
        return
    name = "echoes-and-embers.gathering-reveal"
    if name in runtime.capabilities:
        runtime.get(name)(report["id"])
    name = "echoes-and-embers.occupation-disclosures"
    if name in runtime.capabilities:
        runtime.get(name)("resolve", report)
