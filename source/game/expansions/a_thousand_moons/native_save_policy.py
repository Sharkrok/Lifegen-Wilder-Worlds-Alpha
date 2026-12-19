from wilder_worlds_core.optional_save_policies import lifespan_locations
from . import save_policy


def register(core, *, game, owner):
    def recover(values):
        root, metadata, backup, extra = lifespan_locations(values)
        save_policy.recover_pending(root, metadata, backup, extra_scopes=extra)
        save_policy.read_policy(root / save_policy.FILENAME)
        game._ww_lifespan_active_clan_id = None

    def validate(values):
        root, _, _, _ = lifespan_locations(values)
        return save_policy.read_policy(root / save_policy.FILENAME)

    def activate(values, writer):
        if getattr(game, "_ww_lifespan_active_clan_id", None) == id(game.clan):
            return None
        root, metadata, backup, extra = lifespan_locations(values)
        previous = save_policy.read_policy(root / save_policy.FILENAME)
        if previous is None:
            receipt = save_policy.activate(
                root,
                metadata,
                backup,
                owner.all_cats.values(),
                writer,
                extra_scopes=extra,
            )
        else:
            receipt = dict(status="already_active", policy=previous)
        game._ww_lifespan_policy_receipt = receipt
        game._ww_lifespan_active_clan_id = id(game.clan)
        return receipt

    for name, provider in (
        ("recover-save", recover),
        ("validate-save", validate),
        ("activate-save", activate),
    ):
        core.provide("a-thousand-moons", "a-thousand-moons." + name, provider)
