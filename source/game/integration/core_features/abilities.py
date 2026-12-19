"""Explicit personality ability tradeoffs; native training and saves remain raw.

A tagged integer carries the raw training amount through native += / -= writes.
All comparisons, division, multiplication and serialization of a *save dict* use
ordinary integers. No extra RNG draws, cat generation or skill tier changes are introduced.
"""
from functools import wraps
from contextvars import ContextVar
from numbers import Real
STATS = ('courage', 'compassion', 'intelligence', 'empathy')
AMOUNT = 2
_GROUPS = (('courage', 'empathy', 'bloodthirsty fierce daring bold fearless shameless bullying arrogant competitive smug'), ('courage', 'intelligence', 'adventurous impulsive spontaneous unruly rebellious troublesome bouncy energetic noisy'), ('courage', 'compassion', 'ambitious bossy leader-like confident'), ('compassion', 'courage', 'compassionate loving sweet gentle humble polite meek trusting nervous insecure self-conscious'), ('compassion', 'intelligence', 'childish playful emotional passionate oblivious daydreamer'), ('compassion', 'empathy', 'loyal faithful responsible righteous justified honest sincere'), ('intelligence', 'courage', 'careful methodical thoughtful wise patient calm mellow shy cowardly skittish'), ('intelligence', 'compassion', 'cunning witty know-it-all cold secretive manipulative sneaky vengeful strict obsessive disciplined'), ('intelligence', 'empathy', 'reserved stoic aloof quiet lonesome strange gloomy'), ('empathy', 'intelligence', 'charismatic flamboyant charming attention-seeker sociable'), ('empathy', 'courage', 'flexible'), ('courage', 'empathy', 'grumpy'))
MODIFIERS = {}
for up, down, names in _GROUPS:
    for name in names.split():
        if name in MODIFIERS:
            raise ValueError('Duplicate personality: ' + name)
        MODIFIERS[name] = {up: AMOUNT, down: -AMOUNT}
DESCRIPTIONS = {'courage': 'Nursery mossball, play-fighting, stories and scavenger hunts can raise it; unsuccessful activities can lower it. Later event effects and personality also change it. Fighting skill progresses separately.', 'compassion': 'Kind nursery play, cleaning, lessons and stories can raise it; failed activities and some choices can lower it. Personality also affects the total. Helps positive mediation gains.', 'intelligence': 'Nursery cleaning, lessons, play-fighting and scavenger hunts can raise it; failed activities and some choices can lower it. Personality also affects the total. Helps medicine training and planning.', 'empathy': 'Considerate nursery play, cleaning and stories can raise it; failed activities and some choices can lower it. Personality also affects the total. Helps mediation and leadership.'}
FACETS = {'lawfulness': 'Respect for rules and duty; helps determine personality and existing compatibility checks.', 'sociability': 'Preference for company and social interaction; helps determine personality and compatibility.', 'aggression': 'Assertiveness and readiness for conflict; helps determine personality and compatibility.', 'stability': 'Emotional steadiness; helps determine personality and compatibility.'}

def adjustments(cat):
    trait = str(getattr(getattr(cat, 'personality', None), 'trait', '')).lower()
    return dict(MODIFIERS.get(trait, {}))

def base_value(cat, stat):
    if stat not in STATS:
        raise KeyError(stat)
    return cat.__dict__.get(stat, 0)

def rows(cat):
    changes = adjustments(cat)
    return tuple(((stat, base_value(cat, stat), changes.get(stat, 0), base_value(cat, stat) + changes.get(stat, 0)) for stat in STATS))

class AbilityValue(int):
    """An effective read with provenance for a native training assignment.

    Arithmetic used as a new training total retains its raw counterpart. A
    conversion to int intentionally discards provenance, as ordinary arithmetic
    consumers and probabilities should see the effective value.
    """

    def __new__(cls, effective, raw):
        value = super().__new__(cls, effective)
        value.raw = raw
        return value

    def __reduce__(self):
        return (type(self), (int(self), self.raw))

    def __add__(self, other):
        if isinstance(other, Real) and (not isinstance(other, AbilityValue)):
            return AbilityValue(int(self) + other, self.raw + other) if isinstance(other, int) else int(self) + other
        return int(self) + other
    __radd__ = __add__

    def __sub__(self, other):
        if isinstance(other, int) and (not isinstance(other, AbilityValue)):
            return AbilityValue(int(self) - other, self.raw - other)
        return int(self) - other

def install(cls):
    if cls.__dict__.get('_ww_abilities_installed', False):
        return
    for stat in STATS:
        if isinstance(cls.__dict__.get(stat), property):
            raise ValueError('Ability already has a native descriptor: ' + stat)

        def read(cat, name=stat):
            raw = base_value(cat, name)
            return AbilityValue(raw + adjustments(cat).get(name, 0), raw)

        def write(cat, value, name=stat):
            raw = value.raw if isinstance(value, AbilityValue) else value
            cat.__dict__[name] = raw
        setattr(cls, stat, property(read, write))
    original = cls.get_save_dict

    @wraps(original)
    def save(cat, *args, **kwargs):
        data = original(cat, *args, **kwargs)
        for stat in STATS:
            if stat in data:
                data[stat] = base_value(cat, stat)
        return data
    cls.get_save_dict = save
    mediate = cls.mediate_relationship if hasattr(cls, 'mediate_relationship') else None
    if mediate is not None:

        @wraps(mediate)
        def support(mediator, one, two, allow_romantic, sabotage=False):
            from scripts.cat_relations.relationship import Relationship
            install_support(Relationship)
            factor = 1 if sabotage else 1 + max(-20, min(20, int(mediator.compassion))) / 100
            token = _support.set(({(one.ID, two.ID), (two.ID, one.ID)}, factor))
            try:
                return mediate(mediator, one, two, allow_romantic, sabotage)
            finally:
                _support.reset(token)
        cls.mediate_relationship = staticmethod(support)
    cls._ww_abilities_installed = True
_support = ContextVar('ww_compassion_mediation', default=None)

def mediation_delta(actor, field, value):
    """Adjust this action's care gain before adding it to a weekly budget."""
    context = _support.get()
    if context is not None and field in ('like', 'trust', 'comfort', 'respect') and ((getattr(getattr(actor, 'cat_from', None), 'ID', None), getattr(getattr(actor, 'cat_to', None), 'ID', None)) in context[0]) and (value > 0):
        return value * context[1]
    return value

def install_support(cls):
    """Scale the proposed native care delta before existing clamps/multipliers.

    The context is limited to the two participants and cleared on every return,
    including errors. Weekly cumulative budgets still use their native setter.
    No second relationship assignment, random roll or romance gain is introduced.
    """
    if cls.__dict__.get('_ww_compassion_installed', False):
        return
    for field in ('like', 'trust', 'comfort', 'respect'):
        prop = getattr(cls, field)

        def write(rel, value, name=field, native=prop):
            context = _support.get()
            if context is not None and (not getattr(rel, '_ww_weekly_social_applying', False)) and ((rel.cat_from.ID, rel.cat_to.ID) in context[0]) and hasattr(rel, '_' + name):
                current = native.fget(rel)
                if value > current:
                    value = current + (value - current) * context[1]
            return native.fset(rel, value)
        setattr(cls, field, property(prop.fget, write, prop.fdel, prop.__doc__))
    cls._ww_compassion_installed = True
