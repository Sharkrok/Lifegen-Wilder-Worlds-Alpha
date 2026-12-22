from .receivers import pp_receiver_weight


def register_rules(core):
    core.provide(
        "beneath-silverpelt", "beneath-silverpelt.receiver-weight", pp_receiver_weight
    )
