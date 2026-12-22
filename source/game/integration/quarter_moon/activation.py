"""Validated weekly activation plans, separate from diagnostic opt-in."""
from copy import deepcopy
from dataclasses import dataclass
import re
from types import SimpleNamespace
from .clock import Calendar
from . import native_health, cooldowns, pregnancy

@dataclass(frozen=True)
class ReleaseContract:
    revision: str
    legacy_proof_sha256: str

def configure(game, value):
    if not isinstance(value, dict) or set(value) != {'schema', 'mode', 'revision', 'legacy_proof_sha256', 'excluded_inventory_items'} or value['schema'] != 1 or (type(value['schema']) is not int) or (value['mode'] != 'weekly') or (not isinstance(value['revision'], str)) or (not value['revision']) or (not isinstance(value['legacy_proof_sha256'], str)) or (re.fullmatch('[0-9a-f]{64}', value['legacy_proof_sha256']) is None) or (value['excluded_inventory_items'] != [8, 9]):
        raise ValueError('Unsupported installed weekly release contract')
    contract = ReleaseContract(value['revision'], value['legacy_proof_sha256'])
    previous = getattr(game, '_ww_weekly_release', None)
    if previous is not None and previous != contract:
        raise ValueError('A different weekly release is already configured')
    game._ww_weekly_release = contract
    game._ww_quarter_moon_diagnostic = False
    return contract

def authorized(game):
    return getattr(game, '_ww_quarter_moon_diagnostic', False) is True or isinstance(getattr(game, '_ww_weekly_release', None), ReleaseContract)

def validate_native_catalog():
    from scripts.cat import cats as native
    native_health.validate_catalog(native.ILLNESSES, native.INJURIES, native.PERMANENT)

@dataclass
class Change:
    owner: object
    field: str
    item: bool
    existed: bool
    original: object
    expected: object
    value: object

    def current(self):
        exists = self.field in self.owner if self.item else hasattr(self.owner, self.field)
        value = self.owner.get(self.field) if self.item else getattr(self.owner, self.field, None)
        return (exists, value)

    def write(self, value):
        if self.item:
            self.owner[self.field] = value
        else:
            setattr(self.owner, self.field, value)

    def undo(self):
        if self.existed:
            self.write(self.original)
        elif self.item:
            self.owner.pop(self.field, None)
        elif hasattr(self.owner, self.field):
            delattr(self.owner, self.field)

class Plan:

    def __init__(self, game, actors):
        self.game, self.clan = (game, game.clan)
        self.actors = actors
        self.identities = {key: id(cat) for key, cat in actors.items()}
        self.changes = []
        self.applied = []
        self.stats = dict(cats=len(actors), conditions=0, pregnancies=0, expedition_timing_migrated=False)

    def add(self, owner, field, value, *, item=False):
        exists = field in owner if item else hasattr(owner, field)
        old = owner.get(field) if item else getattr(owner, field, None)
        if not exists or old != value:
            self.changes.append(Change(owner, field, item, exists, old, deepcopy(old), deepcopy(value)))

    def commit(self):
        if not authorized(self.game):
            raise ValueError('Weekly activation requires an installed release or isolated diagnostic')
        if self.applied:
            raise ValueError('This activation plan has already been committed')
        if self.game.clan is not self.clan or self.identities != {key: id(cat) for key, cat in self.actors.items()}:
            raise ValueError('The loaded Clan changed after weekly preflight')
        for change in self.changes:
            exists, value = change.current()
            if exists != change.existed or value != change.expected:
                raise ValueError('Save data changed after weekly preflight')
        try:
            for change in self.changes:
                self.applied.append(change)
                change.write(deepcopy(change.value))
        except BaseException:
            self.rollback()
            raise
        return dict(self.stats)

    def rollback(self):
        for change in reversed(self.applied):
            change.undo()
        self.applied.clear()

def prepare(game, actors):
    """Preflight every supported record without changing native values or RNG."""
    validate_native_catalog()
    plan = Plan(game, actors)
    clock = Calendar.load(game.clan.age, getattr(game.clan, '_ww_weekly_clock', None))
    view = SimpleNamespace(clan=SimpleNamespace(age=game.clan.age, _ww_weekly_clock=clock.encode()))
    plan.add(game.clan, '_ww_weekly_clock', clock.encode())
    for cat in actors.values():
        if not cat.dead and (not cat.faded) and (cat.moons >= 0):
            age = Calendar.load(cat.moons, getattr(cat, '_ww_weekly_age', None))
            plan.add(cat, '_ww_weekly_age', age.encode())
        for kind, rows in (('illness', cat.illnesses), ('injury', cat.injuries)):
            for name, row in rows.items():
                if native_health.KEY in row:
                    metadata = native_health.metadata(row)
                    course = native_health.Recovery.load(metadata['recovery'])
                    if course.kind != kind or course.name != name or course.severity != row['severity'] or (course.last_tick > clock.tick):
                        raise ValueError('The saved condition disagrees with its weekly recovery state')
                    continue
                detached = deepcopy(row)
                native_health.attach(view, cat, kind, name, detached, legacy=True)
                plan.add(row, native_health.KEY, detached[native_health.KEY], item=True)
                plan.stats['conditions'] += 1
        for row in cat.permanent_condition.values():
            if native_health.PERMANENT_KEY in row:
                native_health.permanent_metadata(row,current=clock.tick)
        remaining, value = cooldowns.next_birth(view, cat)
        if remaining != cat.birth_cooldown:
            raise ValueError('The saved reproductive cooldown needs recovery before activation')
        plan.add(cat, '_ww_weekly_birth_cooldown', value)
    for identifier, row in game.clan.pregnancy_data.items():
        if identifier not in actors:
            raise ValueError('A saved pregnancy has no matching native cat')
        value = pregnancy.state(row, clock.tick)
        plan.add(row, pregnancy.KEY, value, item=True)
        plan.stats['pregnancies'] += 1
    from integration.core_weekly_boundary import require_core_save
    require_core_save(game)
    plan.add(game, '_ww_weekly_health_enabled', True)
    plan.add(game, '_ww_weekly_loop_enabled', True)
    plan.add(game, '_ww_weekly_active_clan_id', id(game.clan))
    return plan
