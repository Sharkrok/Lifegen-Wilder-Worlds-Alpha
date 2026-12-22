import json
from contextvars import ContextVar
from pathlib import Path

from . import manual_save, save_transaction


LABEL = "new-clan-save:"
_creating = ContextVar("new_clan_save", default=None)


def is_creating(directory):
    return _creating.get() == Path(directory).resolve()


def locations(root, name):
    root = Path(root).absolute()
    values, _ = manual_save.locations(root, name)
    for filename in ("currentclan.txt", "currentclan.txt.tmp", "clanlist.txt"):
        values.append(
            dict(
                name=filename.replace(".", "_"),
                path=save_transaction.checked(root, filename),
                directory=False,
            )
        )
    return values, recovery_parent(root)


def recovery_parent(root):
    return save_transaction.checked(Path(root).absolute().parent, "new-clan-recovery")


def recover(root):
    parent = recovery_parent(root)
    if not parent.exists():
        return
    with save_transaction.locked(parent):
        for manifest in manual_save.pending(parent):
            label = json.loads(manifest.read_bytes()).get("label")
            if not isinstance(label, str) or not label.startswith(LABEL):
                raise ValueError(
                    "An unfinished Clan save has an unknown recovery label."
                )
            values, _ = locations(root, label.removeprefix(LABEL))
            save_transaction.restore(
                manifest, values, reason="interrupted first Clan save"
            )


def write(root, name, writer):
    values, parent = locations(root, name)

    def reserve_slot():
        if manual_save.pending(parent):
            raise ValueError(
                "An unfinished Clan save needs recovery before creating another Clan."
            )
        if save_transaction.inventory(save_transaction.scopes(values[:4])):
            raise ValueError(
                "The new Clan save already has files. Choose a different Clan name."
            )

    def create():
        token = _creating.set((Path(root) / name).resolve())
        try:
            return writer()
        finally:
            _creating.reset(token)

    save_transaction.run(
        values,
        parent,
        create,
        label=LABEL + name,
        before_write=reserve_slot,
        retain_committed=False,
    )
