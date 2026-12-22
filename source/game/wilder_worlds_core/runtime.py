from dataclasses import dataclass
import re
from types import MappingProxyType

from . import services

CORE_ID = "wilder-worlds-core"
CORE_API = 1
_ID = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
_CAPABILITY = re.compile(r"^[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+$")


def _requirements(values):
    if isinstance(values, str):
        raise CoreError("Requirements must be a collection of capability names")
    values = tuple(values)
    if not all(
        isinstance(value, str) and _CAPABILITY.fullmatch(value) for value in values
    ):
        raise CoreError("Requirements must contain valid capability names")
    return frozenset(values)


class CoreError(ValueError):
    pass


class HookError(RuntimeError):
    pass


@dataclass(frozen=True)
class Expansion:
    id: str
    core_api: int = CORE_API
    requires: tuple = (CORE_ID,)


@dataclass(frozen=True)
class _Hook:
    owner: str
    name: str
    topic: str
    callback: object
    requires: frozenset
    priority: int


@dataclass(frozen=True)
class StoryDecision:
    status: str
    missing_capabilities: tuple
    reason: str


class Runtime:
    def __init__(self, selected, manifests):
        manifests = tuple(manifests)
        by_id = {}
        for manifest in manifests:
            if (
                not _ID.fullmatch(manifest.id)
                or manifest.id == CORE_ID
                or manifest.id in by_id
            ):
                raise CoreError(f"Invalid or duplicate expansion ID: {manifest.id}")
            if tuple(manifest.requires) != (CORE_ID,):
                raise CoreError(f"{manifest.id} may require only Core")
            by_id[manifest.id] = manifest
        self._selected = frozenset(selected)
        for key in sorted(self._selected):
            if key not in by_id:
                raise CoreError(f"Selected expansion is unavailable: {key}")
            if by_id[key].core_api != CORE_API:
                raise CoreError(f"Incompatible Core API for {key}")
        self._manifests = MappingProxyType(by_id)
        self._providers = {
            "core.rank": services.rank,
            "core.history": services.history_beginning,
            "core.skill-paths": services.skill_paths,
            "core.foreign-population": services.foreign_population,
        }
        self._hooks = {}
        self._sealed = False

    @property
    def selected(self):
        return self._selected

    @property
    def capabilities(self):
        return frozenset(self._providers)

    def _registering(self, owner):
        if self._sealed:
            raise CoreError("Runtime registration is complete")
        if owner not in self._selected:
            raise CoreError(f"Cannot register an absent or disabled expansion: {owner}")

    def provide(self, owner, capability, provider):
        self._registering(owner)
        if (
            not isinstance(capability, str)
            or not _CAPABILITY.fullmatch(capability)
            or not capability.startswith(owner + ".")
            or capability in self._providers
        ):
            raise CoreError(f"Invalid or duplicate capability: {capability}")
        if not callable(provider):
            raise CoreError("A capability needs an implemented callable provider")
        self._providers[capability] = provider

    def register_hook(self, owner, name, topic, callback, *, requires=(), priority=0):
        self._registering(owner)
        key = (owner, name)
        if not name or not topic or key in self._hooks or not callable(callback):
            raise CoreError(f"Invalid or duplicate hook: {key}")
        required = _requirements(requires)
        self._hooks[key] = _Hook(owner, name, topic, callback, required, int(priority))

    def seal(self):
        self._sealed = True
        return self

    def eligible(self, requires):
        return _requirements(requires).issubset(self._providers)

    def get(self, capability):
        if not self._sealed:
            raise CoreError("Build the runtime before using its providers")
        try:
            return self._providers[capability]
        except KeyError as error:
            raise CoreError(f"Capability unavailable: {capability}") from error

    def hook_status(self):
        return tuple(
            {
                "owner": hook.owner,
                "name": hook.name,
                "topic": hook.topic,
                "enabled": self.eligible(hook.requires),
                "missing": sorted(hook.requires - self.capabilities),
            }
            for hook in sorted(
                self._hooks.values(), key=lambda h: (h.priority, h.owner, h.name)
            )
        )

    def dispatch(self, topic, context):
        if not self._sealed:
            raise CoreError("Build the runtime before dispatching hooks")
        results = []
        hooks = sorted(
            self._hooks.values(), key=lambda h: (h.priority, h.owner, h.name)
        )
        for hook in hooks:
            if hook.topic != topic or not self.eligible(hook.requires):
                continue
            try:
                results.append(hook.callback(context))
            except Exception as error:
                # Fail visibly, with attribution. Never swallow a progression or
                # save error and continue applying the remaining monthly hooks.
                raise HookError(
                    f"Hook failed: {hook.owner}/{hook.name} on {topic}"
                ) from error
        return tuple(results)

    def story_gate(self, requires, *, participants_valid):

        if not self._sealed:
            raise CoreError("Build the runtime before evaluating stories")
        missing = tuple(sorted(_requirements(requires) - self.capabilities))
        if missing:
            return StoryDecision(
                "suspended", missing, "Required expansion capability is unavailable"
            )
        if not participants_valid:
            return StoryDecision(
                "needs_review", (), "Story participants must be revalidated"
            )
        return StoryDecision("ready", (), "")


def build_runtime(selected, manifests, factories):

    runtime = Runtime(selected, manifests)
    if any(
        key not in factories or not callable(factories[key]) for key in runtime.selected
    ):
        raise CoreError(
            "Every selected expansion needs an implemented registration factory"
        )
    for key in sorted(runtime.selected):
        factories[key](runtime)
    return runtime.seal()
