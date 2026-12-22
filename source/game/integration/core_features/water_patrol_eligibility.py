
from types import SimpleNamespace
from functools import cache, lru_cache, wraps
from copy import copy
import re
from .water_event_eligibility import kind,fits
from wilder_worlds_core.river_events import APPRENTICE_SWIM, swimming_site
from wilder_worlds_core.water_locations import facts, supports

FLOOD = re.compile(r'\b(?:flash ?flood|flood(?:s|ed|waters?)?|overflow(?:s|ing)?)\b', re.I)
RIVER = re.compile(r'\b(?:river|riverbank|rapids|shallows)\b', re.I)
STORY_OPENING = re.compile(r'^\s*(?:once upon a time|long ago)\b', re.I)
REVIEWED = {
    'gen_med_herbsdandelion1': None,
    'fst_med_herbsdandelion_greenleaf1': None,
    'pln_train_stargazing1': None,
    'fst_bord_soloneutral1': 'stream',
    'fst_bord_solohostile1': 'stream',
    'fst_hunt_greenleaf_solorat1': 'stream',
    'fst_hunt_random_leaffallsolowarrior1': 'stream',
    'lifegen_kit12': 'stream',
    'pond_encounter': 'pond',
    'bch_hunt_eagleswim1': 'sea',
    'dst_nllf_med_dwindleherbsgathering1': 'flood',
    'dst_med_dwindleherbsgathering_leafbare1': 'flood',
}


def texts(event):
    output=[event.intro_text]
    for field in ('success_outcomes','fail_outcomes','antag_success_outcomes','antag_fail_outcomes'):

        output.extend(out.text for out in getattr(event,field,())
                      if out.text and not STORY_OPENING.match(out.text))
    return output


def required(event):
    if event.patrol_id in REVIEWED:
        return REVIEWED[event.patrol_id]
    return _required(tuple(texts(event)))


@lru_cache(maxsize=2048)
def _required(lines):
    intro=lines[0].lower()
    if re.search(r'begins? a story|tells? a tale|recalls? a legend',intro):return None
    for text in lines:
        if FLOOD.search(text) and RIVER.search(text):return 'river'
        value=kind(SimpleNamespace(text=text))
        if value:return value

    if RIVER.search(intro):return 'river'
    if re.search(r'\b(?:sea|ocean|tide|surf|shore|waves)\b',intro):return 'sea'
    if re.search(r'\blake\b',intro):return 'lake'
    return 'any' if any('flash flood' in t.lower() or 'flashflood' in t.lower() for t in lines) else None


def accident_actors(event,patrol):
    actors=[]
    for text in texts(event):
        if kind(SimpleNamespace(text=text)) is None:continue
        for role in re.findall(r'\b(p_l|r_c|app[1-6])\b(?:(?!\b(?:p_l|r_c|app[1-6])\b).){0,75}?(?:falls? into|fell into|slips? into|tumbles? into|drown(?:s|ed|ing)?)',text):
            if role=='p_l':cat=patrol.patrol_leader
            elif role=='r_c':cat=patrol.random_cat
            else:
                index=int(role[-1])-1;cat=patrol.patrol_apprentices[index] if index<len(patrol.patrol_apprentices) else None
            if cat is not None and cat not in actors:actors.append(cat)
    return actors


def allowed(event,patrol,game,*,water_facts=None):
    if patrol.patrol_leader is not None and patrol.patrol_leader.dead:return True
    if any(tag in ('df','df_lifegen','sc_lifegen','ur_lifegen') for tag in getattr(event,'tags',())):return True
    if getattr(event, 'patrol_id', None) == APPRENTICE_SWIM:
        route = getattr(patrol, '_ww_territory_route', None)
        if route is not None:
            return swimming_site(route['site'])
        body = 'stream'
    else:
        body=required(event)
    if body is None:return True
    leader = patrol.patrol_leader
    if leader is None:return False
    water = water_facts() if water_facts is not None else facts(game, leader)
    if not supports(body, water):return False
    return all(fits(cat) for cat in accident_actors(event,patrol))


def install(cls):
    if cls.__dict__.get('_ww_water_patrols',False):return
    original=cls._filter_patrols
    @wraps(original)
    def filtered(self,possible_patrols,*args,**kwargs):
        from scripts.game_structure import game
        from scripts.game_structure.game.switches import Switch, switch_get_value
        from scripts.cat.cats import Cat
        from wilder_worlds_core import winter_patrols
        from . import patrol_choices

        if switch_get_value(Switch.patrol_category) == 'df':
            return original(self,possible_patrols,*args,**kwargs)

        @cache
        def water_facts():


            return facts(game, self.patrol_leader)

        kept=[event for event in possible_patrols if allowed(event,self,game,water_facts=water_facts)
              and winter_patrols.allowed(event,self,Cat,game,patrol_choices)]
        if not kept:return [],[]
        normal,romantic=original(self,kept,*args,**kwargs)
        def weighted(rows):
            output=[]
            for event in rows:
                if not allowed(event,self,game,water_facts=water_facts):continue
                if not winter_patrols.allowed(event,self,Cat,game,patrol_choices,cast_ready=True):continue
                actors=accident_actors(event,self)
                if any(str(getattr(c.status.rank,'value',c.status.rank))=='apprentice' for c in actors):
                    event=copy(event);event.weight*=1.15
                output.append(event)
            return output
        return weighted(normal),weighted(romantic)
    cls._filter_patrols=filtered;cls._ww_water_patrols=True
