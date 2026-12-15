
from dataclasses import asdict, dataclass, replace
from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups


KEY = 'ww_camp_work'
ACTIONS = {
    'gather': 'Gather camp materials',
    'inspect_den': 'Check the shared den',
    'patch_den': 'Patch the draft',
    'refresh_bedding': 'Lay fresh moss bedding',
}
MATERIAL_ROUTES = {
    'mixed': 'Bring back 2 moss bundles and 1 branch',
    'moss': 'Bring back 3 moss bundles',
}
POOL_KEY = 'ww_camp_pool'
POOL_ACTIONS = {
    'explore_water': 'Look for a calm pool',
    'skip_stones': 'Skip stones at the pool',
}
OUTDOOR_ACTIONS = {'short_walk': 'Take a short walk', **POOL_ACTIONS, 'mouse_hunt': 'Hunt for a mouse together'}
MOUSE_HABITATS = {'forest', 'wetlands', 'plains'}
WALK_ROUTES = {'fern_bank': 'Stop by the fern bank', 'camp_path': 'Follow the camp path'}
WOODED_BIOMES = {'forest', 'wetlands', 'mountainous'}
POOL_SEARCH_ROUTES = {'water': 'Follow the sound of water', 'trail': 'Take the trail through the brush'}
STONES = {'flat': 'Pick the flat pebble', 'round': 'Pick the round pebble'}
THROWS = {'low': 'Skim it low across the water', 'high': 'Toss it in a high arc'}
FRESH_WATER = {'river', 'lake', 'large_pool', 'channel'}


def storage_key(key, group):
    return key if group == FOUNDING_GROUP else f'{key}:{group}'


def mapped_camp(game, group):
    runtime = game._wilder_worlds_runtime
    capability = 'beyond-the-borders.territory-read'
    if capability not in runtime.capabilities:
        return {}
    snapshot = runtime.get(capability)()
    return snapshot if snapshot.get('residence_scope', {}).get('group') == group else {}


def biome(game, invitation):
    group = invitation.group
    camp = groups(invitation.clan).get(group)
    name = getattr(camp, 'biome', None)
    if not name and group != FOUNDING_GROUP:
        name = mapped_camp(game, group).get('ecology', {}).get('biome')
    return str(name or '').casefold()


@dataclass(frozen=True)
class ShortWalk:
    invitation: object
    route: str | None = None

    def choose(self, route):
        if self.route is not None or route not in WALK_ROUTES:
            raise ValueError('Choose an available path for the walk.')
        return replace(self, route=route)

    def outcome(self):
        one, two = self.invitation.actor, self.invitation.target
        names = f'{one.name} and {two.name}'
        if self.route == 'fern_bank':
            return True, 1, {'comfort': 8}, f'{names} rest beside the ferns before walking back to camp.'
        if self.route == 'camp_path':
            return True, 1, {'like': 8}, f'{names} chat as they follow the path back around to camp.'
        return False, 0, {}, f'{names} turn back before starting their walk.'


@dataclass(frozen=True)
class PoolSearch:
    invitation: object
    route: str | None = None

    def choose(self, route):
        if self.route is not None or route not in POOL_SEARCH_ROUTES:
            raise ValueError('Choose an available path to look for the pool.')
        return replace(self, route=route)


@dataclass(frozen=True)
class StoneSkipping:
    invitation: object
    stone: str | None = None
    throw: str | None = None

    @property
    def complete(self):
        return self.throw is not None

    def choose(self, choice):
        if self.stone is None and choice in STONES:
            return replace(self, stone=choice)
        if self.stone is not None and not self.complete and choice in THROWS:
            return replace(self, throw=choice)
        raise ValueError('Choose an available way to skip a stone.')


@dataclass(frozen=True)
class CampWork:
    moss: int = 0
    branches: int = 0
    gathered_tick: int | None = None
    den: str = 'unchecked'
    bedding_moon: int | None = None

    @classmethod
    def load(cls, saved, stamp, group=FOUNDING_GROUP):
        key = storage_key(KEY, group)
        raw = saved.extra.get(key, {})
        expected = set(cls.__dataclass_fields__)
        if not isinstance(raw, dict) or (key in saved.extra and raw.keys() != expected):
            raise ValueError('The saved camp supplies need review.')
        work = cls(**raw)
        if (any(type(value) is not int or value < 0 for value in (work.moss, work.branches))
                or work.den not in ('unchecked', 'drafty', 'patched')
                or not valid_date(work.gathered_tick, stamp.tick)
                or not valid_date(work.bedding_moon, stamp.moon)
                or (work.bedding_moon is not None and work.den != 'patched')):
            raise ValueError('The saved camp supplies need review.')
        return work

    def fresh_bedding(self, stamp):
        return self.bedding_moon == stamp.moon

    def summary(self, stamp):
        den = {'unchecked': 'The shared den needs checking.', 'drafty': 'The shared den has a draft.',
               'patched': 'The shared den is patched.'}[self.den]
        bedding = ' Fresh moss is ready for resting cats.' if self.fresh_bedding(stamp) else ''
        return f'Shared supplies - moss: {self.moss}, branches: {self.branches}\n{den}{bedding}'

    def reason(self, action, stamp):
        if action == 'gather' and self.gathered_tick == stamp.tick:
            return 'The nearby material patch has already been gathered this week.'
        if action == 'inspect_den' and self.den != 'unchecked':
            return 'The den has already been checked.'
        if action == 'patch_den':
            if self.den != 'drafty':
                return 'Check the shared den for drafts first.' if self.den == 'unchecked' else 'The den is already patched.'
            if not self.moss or not self.branches:
                return 'The patch needs one moss bundle and one branch.'
        if action == 'refresh_bedding':
            if self.den != 'patched':
                return 'Patch the draft before laying fresh bedding.'
            if self.fresh_bedding(stamp):
                return 'The den already has fresh moss this moon.'
            if not self.moss:
                return 'The bedding needs one moss bundle.'
        return ''

    def apply(self, invitation, action, *, material_route=None):
        stamp = invitation.stamp
        reason = self.reason(action, stamp)
        if reason:
            raise ValueError(reason)
        effects = {}
        if action == 'gather':
            if material_route == 'mixed':
                work = replace(self, moss=self.moss + 2, branches=self.branches + 1, gathered_tick=stamp.tick)
                text = 'bring back two bundles of moss and one branch for the camp.'
            elif material_route == 'moss':
                work = replace(self, moss=self.moss + 3, gathered_tick=stamp.tick)
                text = 'bring back three bundles of moss for fresh bedding and den repairs.'
            else:
                raise ValueError('Choose which materials to bring back.')
        elif action == 'inspect_den':
            work = replace(self, den='drafty')
            text = 'find a gap letting cold air into the shared den.'
        elif action == 'patch_den':
            work = replace(self, moss=self.moss - 1, branches=self.branches - 1, den='patched')
            effects['trust'] = 4
            text = 'brace the gap with a branch and pack moss around it until the draft stops.'
        elif action == 'refresh_bedding':
            work = replace(self, moss=self.moss - 1, bedding_moon=stamp.moon)
            effects['comfort'] = 4
            text = 'lay fresh moss for resting cats. It will make comfort visits more effective this moon.'
        else:
            raise ValueError('Choose an available camp chore.')
        return work, effects, f'{invitation.actor.name} and {invitation.target.name} {text}'

    def encode(self):
        return asdict(self)


def valid_date(value, current):
    return value is None or type(value) is int and 0 <= value <= current


def pool_home(clan):
    biome = str(getattr(clan, 'biome', None) or '').casefold()
    camp = str(getattr(clan, 'camp_bg', None) or '')
    override = getattr(clan, 'override_biome', None)
    if override and str(override).lower() != biome:
        return None

    if (biome, camp) == ('forest', 'camp3') or any(
        isinstance(source, dict) and source.get('significant') is True
        and source.get('kind') in FRESH_WATER
        for source in (getattr(clan, 'significant_water', ()) or ())
    ):
        return [biome or 'unknown', camp or 'camp']
    return None


def invitation_pool(game, invitation):
    if invitation.group == FOUNDING_GROUP:
        return pool_home(invitation.clan)
    camp = groups(invitation.clan).get(invitation.group)
    if (home := pool_home(camp)) is not None:
        return home
    for identifier, site in mapped_camp(game, invitation.group).get('sites', {}).items():
        if (site.get('discovered') and site.get('available') and site.get('significant_water') is True
                and site.get('water_body') in FRESH_WATER):
            return [str(site['biome']), identifier]
    return None


def pool_knowledge(saved, home, key):
    if key not in saved.extra:
        return []
    pool = saved.extra[key]
    if (not isinstance(pool, dict) or set(pool) != {'home', 'known_by'}
            or not isinstance(pool['home'], list) or len(pool['home']) != 2
            or not all(isinstance(value, str) and value for value in pool['home'])
            or not isinstance(pool['known_by'], list)
            or not all(isinstance(cat, str) and cat for cat in pool['known_by'])):
        raise ValueError('The saved pool location needs review.')
    return pool['known_by'] if pool['home'] == home else []


def pool_reason(game, saved, invitation, action):
    home = invitation_pool(game, invitation)
    if home is None:
        return 'Your Clan needs accessible fresh water near camp.'
    known = pool_knowledge(saved, home, storage_key(POOL_KEY, invitation.group))
    has_guide = str(invitation.actor.ID) in known or str(invitation.target.ID) in known
    if action == 'explore_water' and has_guide:
        return 'One of you already knows where to find the pool.'
    if action == 'skip_stones' and not has_guide:
        return 'One of you needs to find the pool first.'
    return ''


def pool_outcome(game, invitation, action, extra, *, search=None, stones=None):
    one, two = invitation.actor, invitation.target
    home = invitation_pool(game, invitation)
    if home is None:
        raise ValueError('Your Clan needs accessible fresh water near camp.')
    if action == 'explore_water':
        if search is None:
            raise ValueError('Start looking for the pool before recording the outing.')
        if search.route is None:
            text = f'{one.name} and {two.name} head back to camp before looking for the pool.'
            return text, {}, {'home': home, 'outcome': 'ended_early'}
        if search.route == 'trail':
            text = (f'{one.name} and {two.name} follow the trail until it disappears into the brush. '
                    'They head back without finding the pool.')
            return text, {}, {'home': home, 'outcome': 'lost_trail', 'route': search.route}
        if search.route != 'water':
            raise ValueError('Choose an available path to look for the pool.')
    else:
        if stones is None:
            raise ValueError('Start skipping stones before recording the outing.')
        if not stones.complete:
            text = f'{one.name} and {two.name} head back to camp before skipping a stone.'
            return text, {}, {'home': home, 'outcome': 'ended_early'}
    key = storage_key(POOL_KEY, invitation.group)
    existing = extra.get(key)
    known = existing['known_by'] if existing and existing['home'] == home else []
    extra[key] = {'home': home, 'known_by': list(dict.fromkeys([*known, str(one.ID), str(two.ID)]))}
    if action == 'explore_water':
        text = f'{one.name} and {two.name} find a calm pool with a low, dry bank. Both remember the way back.'
        return text, {'like': 4}, {'home': home, 'outcome': 'found', 'route': search.route}
    skipped = stones.stone == 'flat' and stones.throw == 'low'
    if skipped:
        result = 'Your pebble skips across the water, and your companion tries the same throw.'
    elif stones.throw == 'high':
        result = 'Your pebble lands with a splash, and your companion laughs as the ripples spread.'
    else:
        result = 'Your round pebble dips beneath the surface, and your companion laughs at the little plop.'
    text = f'{one.name} and {two.name} take turns at the pool. {result}'
    return text, {'like': 8 if skipped else 4, 'comfort': 4}, {
        'home': home, 'outcome': 'played', 'stone_skipped': skipped,
        'stone': stones.stone, 'throw': stones.throw,
    }
