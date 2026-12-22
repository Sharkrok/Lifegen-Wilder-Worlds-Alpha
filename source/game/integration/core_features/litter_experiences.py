




from functools import wraps
import hashlib
import re

KEY = 'ww_litter_experiences'
BEGINNING_KEY = 'ww_litter_experience'

THEMED_NAMING_PERCENT = 35
THEMES = {
    'storm': ('Storm', 'Thunder', 'Lightning', 'Rain', 'Cloud', 'Gale', 'Hail', 'Flash', 'Rumble', 'Wind', 'Tempest', 'Ripple'),
    'winter_journey': ('Snow', 'Blizzard', 'Frost', 'Ice', 'Flurry', 'Sleet', 'Drift', 'Rime', 'Hail', 'Winter', 'Freeze', 'North'),
    'snow': ('Snow', 'Frost', 'Ice', 'Flurry', 'Sleet', 'Drift', 'Rime', 'Winter', 'Hail', 'Cold', 'White', 'Feather'),
    'flood': ('River', 'Wave', 'Flood', 'Ripple', 'Reed', 'Brook', 'Splash', 'Stream', 'Rain', 'Rush', 'Pool', 'Mist'),
    'fire': ('Ember', 'Flame', 'Ash', 'Smoke', 'Spark', 'Blaze', 'Cinder', 'Fire', 'Soot', 'Flare', 'Glow', 'Scorch'),
}
LABELS = {'storm': 'a storm', 'winter_journey': 'a harsh winter journey',
          'snow': 'snow and bitter cold', 'flood': 'a flood', 'fire': 'a wildfire'}


def theme_for(text):

    text = re.sub('<[^>]+>', ' ', str(text)).casefold()

    if re.search(r'\b(dream\w*|remember\w*|imagin\w*|wish\w*|would|might)\b', text):
        return None
    winter = re.search(r'\b(blizzard|snowstorm|snowstorms|blizzards)\b|\b(bitter|freezing|heavy|deep) (cold|snow)\b', text)
    journey = re.search(r'\b(trek\w*|travel\w*|journey\w*|trudg\w*|cross\w*|migrat\w*)\b', text)
    if winter:
        return 'winter_journey' if journey else 'snow'
    if re.search(r'\b(thunderstorm|thunderstorms|lightning)\b|\b(raging|violent|fierce|terrible) storm\b|\bthunder (rumbles|crashes|roars)\b', text):
        return 'storm'
    if re.search(r'\b(flood|floodwaters|flooding|flooded)\b', text):
        return 'flood'
    if re.search(r'\b(wildfire|forest fire|forest fires|wildfires)\b', text):
        return 'fire'
    return None


def observe(game, clan=None):

    clan = getattr(game, 'clan', None) if clan is None else clan
    if clan is None:
        return
    for event in getattr(game, 'cur_events_list', ()):
        theme = theme_for(event.text)
        if theme is None:
            continue
        involved = {str(i) for i in getattr(event, 'cats_involved', ())}
        for identifier, pregnancy in getattr(clan, 'pregnancy_data', {}).items():
            if str(identifier) not in involved:
                continue
            evidence = pregnancy.setdefault(KEY, [])
            if not isinstance(evidence, list):
                continue
            record = dict(theme=theme, moon=clan.age)
            if record not in evidence:
                evidence.append(record)


def valid_records(pregnancy, moon):

    elapsed = pregnancy.get('moons', 0)
    if type(elapsed) is not int or elapsed < 0:
        return []
    onset = pregnancy.get('ww_naming_onset', max(0, moon - elapsed))
    if type(onset) is not int or not 0 <= onset <= moon:
        return []
    evidence = pregnancy.get(KEY, ())
    if not isinstance(evidence, (list, tuple)):
        return []
    return [r for r in evidence if isinstance(r, dict)
            and r.get('theme') in THEMES and type(r.get('moon')) is int
            and onset <= r['moon'] <= moon]


def chooses_theme(queen, pregnancy, moon):

    onset = pregnancy.get('ww_naming_onset', moon - pregnancy.get('moons', 0))
    key = f'litter-theme-choice:{queen.ID}:{onset}:{moon}'
    roll = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], 'big')
    return roll < (2 ** 64 * THEMED_NAMING_PERCENT // 100)


def name_litter(queen, kits, pregnancy, moon, cats):

    records = valid_records(pregnancy, moon)
    if not records or not kits or not chooses_theme(queen, pregnancy, moon):
        return

    record = max(records, key=lambda r: (r['theme'] == 'winter_journey', r['moon']))
    theme = record['theme']
    pool = THEMES[theme]
    seed = hashlib.sha256(f'{queen.ID}:{moon}:{theme}'.encode()).digest()[0]
    pool = pool[seed % len(pool):] + pool[:seed % len(pool)]
    used = {str(c.name).casefold() for c in cats.values()}
    for kit in kits:
        if kit.moons != 0:
            continue
        prefix = next((p for p in pool if (p + 'kit').casefold() not in used), None)
        if prefix is None:
            continue
        kit.name.prefix = prefix
        used.add((prefix + 'kit').casefold())
        kit.history.beginning[BEGINNING_KEY] = dict(schema=1, theme=theme, moon=record['moon'])


def ideas(cat, hidden):
    if str(cat.ID) in hidden:
        return []

    history = getattr(cat, '_history', None)
    record = (getattr(history, 'beginning', None) or {}).get(BEGINNING_KEY, {})
    if record.get('schema') != 1 or record.get('theme') not in THEMES:
        return []
    theme = record['theme']
    return [(p, f'Inspired by {LABELS[theme]} during this litter’s pregnancy or birth.') for p in THEMES[theme]]


def install(owner, game, cat_class):
    if getattr(owner, '_ww_experience_names', False):
        return
    conceive = owner.handle_zero_moon_pregnant
    @wraps(conceive)
    def conception(cat, other_cat=None, clan=None):
        clan = game.clan if clan is None else clan
        before = set(clan.pregnancy_data)
        result = conceive(cat, other_cat, clan)
        for identifier in set(clan.pregnancy_data) - before:
            clan.pregnancy_data[identifier]['ww_naming_onset'] = clan.age
        return result
    birth = owner.get_kits
    @wraps(birth)
    def get_kits(kits_amount, cat=None, other_cat=None, clan=None, adoptive_parents=None, **kwargs):
        clan = game.clan if clan is None else clan
        observe(game, clan)
        pregnancy = clan.pregnancy_data.get(cat.ID) if cat is not None else None
        kits = birth(kits_amount, cat, other_cat, clan, adoptive_parents, **kwargs)

        if pregnancy is not None:
            name_litter(cat, kits, pregnancy, clan.age, cat_class.all_cats)
        return kits
    owner.handle_zero_moon_pregnant = staticmethod(conception)
    owner.get_kits = staticmethod(get_kits)
    owner._ww_experience_names = True


def install_journal(module):

    original = module.capture
    if getattr(original, '_ww_litter_observation', False):
        return
    @wraps(original)
    def capture(game):
        observe(game)
        return original(game)
    capture._ww_litter_observation = True
    module.capture = capture
