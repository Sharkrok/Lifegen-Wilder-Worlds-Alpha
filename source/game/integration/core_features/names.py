"""Read-only name ideas from native cat objects. No random draws or save access."""
from dataclasses import dataclass
from itertools import zip_longest
import re


@dataclass(frozen=True)
class NameIdea:
    prefix: str
    suffix: str
    reason: str

    @property
    def name(self):
        return self.prefix + self.suffix


TRIBUTES = {
    'osprey': ('Kestrel', 'Heron'), 'rime': ('Frost', 'Snow'),
    'brook': ('Ripple', 'Reed'), 'fire': ('Ember', 'Flame'),
    'meadow': ('Clover', 'Heather'), 'willow': ('Birch', 'Reed'),
    'valley': ('Heather', 'Hollow'), 'ocean': ('Wave', 'Shell'),
    'night': ('Dusk', 'Shade'), 'sun': ('Dawn', 'Golden'),
    'raven': ('Crow', 'Rook'), 'storm': ('Rain', 'Cloud'),
}

CATEGORIES = ('Appearance', 'Family', 'Personality', 'Skills', 'Litter story')

# Creative associations with the recorded trait, not new personality scores.
PERSONALITY_THEMES = (
    ('kind|compassionate|loving|sweet|trusting|sincere|honest|polite|humble', ('Dove', 'Bloom', 'Clover', 'Honey', 'Willow', 'Soft')),
    ('fierce|bloodthirsty|bold|daring|fearless|bullying|vengeful|competitive', ('Flame', 'Thorn', 'Hawk', 'Blaze', 'Storm', 'Lion')),
    ('playful|childish|bouncy|energetic|spontaneous|impulsive|unruly|troublesome|noisy', ('Spark', 'Bounce', 'Merry', 'Ripple', 'Sunny', 'Leap')),
    ('charismatic|charming|flamboyant|attention-seeker|shameless|passionate|emotional', ('Bright', 'Gleam', 'Song', 'Dawn', 'Sun', 'Rose')),
    ('calm|mellow|patient|stoic|reserved|quiet|aloof|lonesome|cold|gloomy|grumpy', ('Still', 'Dusk', 'Mist', 'Shade', 'Moon', 'Rain')),
    ('wise|thoughtful|careful|methodical|disciplined|obsessive|know-it-all', ('Sage', 'Owl', 'Stone', 'Clear', 'Cedar', 'Reed')),
    ('loyal|faithful|responsible|righteous|justified|strict|bossy|leader-like', ('Oak', 'True', 'Steady', 'Lion', 'Flint', 'Cedar')),
    ('sneaky|secretive|cunning|manipulative|witty', ('Fox', 'Shadow', 'Sly', 'Dusk', 'Briar', 'Whisper')),
    ('nervous|insecure|meek|cowardly|shy|skittish|self-conscious', ('Fawn', 'Mouse', 'Willow', 'Feather', 'Quiet', 'Wren')),
    ('ambitious|confident|arrogant|smug', ('Aspen', 'High', 'Eagle', 'Proud', 'Summit', 'Sun')),
    ('adventurous|rebellious|flexible', ('Wild', 'Swift', 'Wind', 'River', 'Kestrel', 'Roam')),
    ('strange|oblivious|daydreamer', ('Dream', 'Moon', 'Cloud', 'Echo', 'Haze', 'Starling')),
)

SKILL_THEMES = {
    'TEACHER': ('Sage', 'Guide', 'Cedar'), 'HUNTER': ('Hawk', 'Kestrel', 'Falcon'),
    'FIGHTER': ('Flint', 'Thorn', 'Lion'), 'RUNNER': ('Swift', 'Hare', 'Wind'),
    'CLIMBER': ('Squirrel', 'Pine', 'Aspen'), 'SWIMMER': ('Otter', 'River', 'Wave'),
    'SPEAKER': ('Clear', 'Song', 'Echo'), 'MEDIATOR': ('Dove', 'Olive', 'Willow'),
    'CLEVER': ('Fox', 'Owl', 'Sage'), 'INSIGHTFUL': ('Clear', 'Sage', 'Owl'),
    'SENSE': ('Keen', 'Hawk', 'Eagle'), 'KIT': ('Soft', 'Wren', 'Clover'),
    'STORY': ('Echo', 'Fable', 'Song'), 'LORE': ('Ancient', 'Cedar', 'Sage'),
    'CAMP': ('Reed', 'Cedar', 'Briar'), 'HEALER': ('Yarrow', 'Sorrel', 'Mallow'),
    'STAR': ('Starling', 'Dawn', 'Silver'), 'OMEN': ('Raven', 'Moon', 'Echo'),
    'DREAM': ('Dream', 'Cloud', 'Moon'), 'CLAIRVOYANT': ('Clear', 'Moon', 'Owl'),
    'PROPHET': ('Dawn', 'Moon', 'Raven'), 'GHOST': ('Pale', 'Mist', 'Whisper'),
    'DARK': ('Shade', 'Night', 'Raven'), 'EXPLORER': ('Wild', 'Roam', 'Horizon'),
    'TRACKER': ('Hound', 'Keen', 'Heather'), 'ARTISTAN': ('Weaver', 'Reed', 'Pattern'),
    'GUARDIAN': ('Oak', 'Stone', 'Lion'), 'TUNNELER': ('Mole', 'Root', 'Hollow'),
    'NAVIGATOR': ('North', 'Compass', 'Starling'), 'SONG': ('Lark', 'Song', 'Thrush'),
    'GRACE': ('Swan', 'Feather', 'Willow'), 'CLEAN': ('Clear', 'Dew', 'Rain'),
    'INNOVATOR': ('Spark', 'Bright', 'Weaver'), 'COMFORTER': ('Soft', 'Dove', 'Bloom'),
    'MATCHMAKER': ('Rose', 'Dove', 'Clover'), 'THINKER': ('Owl', 'Sage', 'Deep'),
    'COOPERATIVE': ('Reed', 'Clover', 'True'), 'SCHOLAR': ('Owl', 'Sage', 'Cedar'),
    'TIME': ('Dawn', 'Dusk', 'Sun'), 'TREASURE': ('Pebble', 'Shell', 'Amber'),
    'FISHER': ('Heron', 'Otter', 'Ripple'), 'LANGUAGE': ('Echo', 'Clear', 'Song'),
    'SLEEPER': ('Dream', 'Drowsy', 'Cloud'), 'GARDENER': ('Bloom', 'Fern', 'Clover'),
    'TWOLEGCARE': ('Soft', 'Warm', 'Clover'), 'CHARMER': ('Honey', 'Gleam', 'Rose'),
    'SHOWCAT': ('Gleam', 'Bright', 'Swan'), 'WANDERER': ('Roam', 'Wild', 'Wind'),
    'SCAVENGER': ('Crow', 'Magpie', 'Rook'), 'SURVIVOR': ('Briar', 'Flint', 'Oak'),
    'BRAWLER': ('Badger', 'Thorn', 'Flint'), 'INTIMIDATOR': ('Lion', 'Storm', 'Thunder'),
    'AMBUSHER': ('Shadow', 'Fox', 'Night'),
}


def personality_prefixes(cat):
    trait = str(cat.personality.trait).lower()
    for pattern, values in PERSONALITY_THEMES:
        if re.fullmatch(pattern, trait):
            return [(part, f'Inspired by their {trait} personality.') for part in values]
    return []


def skill_prefixes(cat):
    # Native newborn naming shows ??? instead of skill labels before one moon.
    if getattr(cat, 'moons', 1) < 1:
        return []
    groups = []
    skills = getattr(cat, 'skills', None)
    for slot in ('primary', 'secondary'):
        skill = getattr(skills, slot, None)
        if skill is None:
            continue
        path = getattr(skill.path, 'name', str(skill.path))
        values = SKILL_THEMES.get(path, ())
        label = str(skill.skill)
        context = 'interest' if skill.interest_only else 'skill'
        groups.append([(part, f'Inspired by their {label} {context}.') for part in values])
    return [item for row in zip_longest(*groups) for item in row if item is not None]


def suffixes(cat, custom_suffix=False):
    from wilder_worlds_core.specialist_roles import naming_rank
    special = cat.name.names_dict['special_suffixes'].get(naming_rank(cat))
    if special is not None and not custom_suffix:
        return (special,)
    trait = str(cat.personality.trait).lower()
    for pattern, values in (
        ('bold|brave|fierce|bloodthirsty|rebellious|daring', ('claw', 'flame', 'strike', 'spark')),
        ('kind|gentle|loving|compassion|sweet|warm', ('heart', 'bloom', 'song', 'glow')),
        ('calm|quiet|reserved|patient|mellow|wise|thoughtful', ('pool', 'shade', 'mist', 'song')),
        ('playful|lively|cheerful|childish|adventurous', ('spring', 'skip', 'leap', 'spark')),
        ('strict|loyal|steadfast|responsible|confident', ('heart', 'guard', 'step', 'stone')),
        ('charismatic|charming|friendly|social|outgoing', ('song', 'heart', 'gleam', 'glow')),
    ):
        if re.search(pattern, trait):
            return values
    return ('fur', 'tail', 'leaf', 'step', 'glow', 'song')


def name_ideas(cat, cats, custom_suffix=False, limit=8, hidden=None, category=None):
    """Bounded ancestry walk; IDs, not names, determine relatives.

    Suggestions are creative associations, not inheritance claims. Missing
    ancestors are skipped; generating suggestions never loads or creates cats.
    """
    if limit <= 0:
        return ()
    if category is not None and category not in CATEGORIES:
        raise ValueError('Unknown name inspiration category')
    prefixes = []
    from .family_visibility import hidden_edges, blood_parents
    hidden = hidden_edges(cats) if hidden is None else hidden
    seen = {str(cat.ID)}
    queue = [(identifier, 1) for identifier in blood_parents(cat, hidden)]
    for ancestor_id, depth in queue:
        if ancestor_id is None or str(ancestor_id) in seen or depth > 3:
            continue
        seen.add(str(ancestor_id))
        ancestor = cats.get(str(ancestor_id))
        if ancestor is None:
            continue
        prefix = ancestor.name.prefix
        for part in TRIBUTES.get(prefix.lower(), (prefix,)):
            prefixes.append((part, f'Family tribute to {ancestor.name}, an ancestor.'))
        queue.extend((identifier, depth + 1) for identifier in blood_parents(ancestor, hidden))
    for parent_id in cat.adoptive_parents:
        parent = cats.get(str(parent_id))
        if parent is not None:
            prefixes.append((parent.name.prefix, f'Honors adoptive parent {parent.name}.'))
    family_end = len(prefixes)
    colour = str(cat.pelt.colour)
    coat = ('Fern', 'Reed', 'Clover', 'Moss', 'Briar', 'Leaf')
    for pattern, values in (
        ('GINGER|GOLD|CREAM|HONEY|SUNSHINE', ('Ember', 'Amber', 'Honey', 'Flame', 'Dawn', 'Sun')),
        ('BLACK|SOOT', ('Soot', 'Shade', 'Raven', 'Crow', 'Night', 'Dusk')),
        ('WHITE|GHOST', ('Snow', 'Frost', 'Pearl', 'Cloud', 'Birch', 'Swan')),
        ('GREY|GRAY|SILVER|BLUE|LILAC', ('Mist', 'Ash', 'Slate', 'Stone', 'Rain', 'Smoke')),
        ('BROWN|CHOCOLATE|CINNAMON|FAWN', ('Hazel', 'Acorn', 'Bark', 'Oak', 'Pine', 'Fawn')),
    ):
        if re.search(pattern, colour.upper()):
            coat = values
            break
    prefixes.extend((part, f'Inspired by a {colour.lower().replace("_", " ")} coat.') for part in coat)
    coat_end = len(prefixes)
    if re.search('tabby|stripe|sokoke|mackerel', str(cat.pelt.name), re.I):
        prefixes.extend((part, 'Inspired by striped markings.') for part in ('Tiger', 'Ripple'))
    if re.search('spot|speckle', str(cat.pelt.name), re.I):
        prefixes.extend((part, 'Inspired by spotted markings.') for part in ('Dapple', 'Freckle', 'Pebble'))
    markings_end = len(prefixes)
    eyes = str(cat.pelt.eye_colour)
    for pattern, values in (('BLUE|CYAN', ('Blue', 'Brook', 'Sky')),
                            ('GREEN|EMERALD', ('Jade', 'Moss', 'Fern')),
                            ('AMBER|GOLD|COPPER|YELLOW', ('Gold', 'Copper', 'Sun'))):
        if re.search(pattern, eyes.upper()):
            prefixes.extend((part, f'Inspired by {eyes.lower()} eyes.') for part in values)
            break
    # Cycle through inspirations so a six-button view does not hide every eye or
    # marking idea behind six coat ideas. Family is first when records exist.
    groups = (prefixes[:family_end], prefixes[family_end:coat_end],
              prefixes[coat_end:markings_end], prefixes[markings_end:])
    prefixes = [item for row in zip_longest(*groups) for item in row if item is not None]
    if category == 'Family':
        prefixes = groups[0]
    elif category == 'Appearance':
        prefixes = [item for row in zip_longest(*groups[1:]) for item in row if item is not None]
    elif category == 'Personality':
        prefixes = personality_prefixes(cat)
    elif category == 'Skills':
        prefixes = skill_prefixes(cat)
    elif category == 'Litter story':
        from .litter_experiences import ideas
        prefixes = ideas(cat, hidden)
    # All loaded records participate: a tribute must not accidentally impersonate
    # an existing relative or reuse the target's current name.
    used = {str(other.name).casefold() for other in cats.values()}
    seen_prefixes = set()
    themed = []
    for prefix, reason in prefixes:
        if not re.fullmatch('[A-Za-z0-9 ]+', prefix) or prefix.casefold() in seen_prefixes:
            continue
        seen_prefixes.add(prefix.casefold())
        themed.append((prefix, reason))
    ideas = []
    endings = suffixes(cat, custom_suffix)
    from wilder_worlds_core.specialist_roles import naming_rank
    special = cat.name.names_dict['special_suffixes'].get(naming_rank(cat))
    if category in ('Appearance', 'Family', 'Skills') and (special is None or custom_suffix):
        endings = ('fur', 'tail', 'leaf', 'step', 'glow', 'song')
    for suffix in endings:
        for prefix, reason in themed:
            name = (prefix + suffix).casefold()
            if prefix.casefold() == suffix.casefold() or name in used:
                continue
            used.add(name)
            ideas.append(NameIdea(prefix, suffix, reason))
            if len(ideas) >= limit:
                return tuple(ideas)
    return tuple(ideas)
