
from functools import wraps
from hashlib import sha256
import logging
from .dialogue_integrity import active_enemy,group_by_id
from .dialogue_saved_context import clock,member,away
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.clan_relations import FOUNDING_GROUP
from copy import deepcopy

logger=logging.getLogger(__name__)
FIELD='shared_recent_enemy_border_fight_with_player'
EVENT='gen_bord_dislike2'
TEXT="Right in the middle of another argument, the two are attacked along the border by a o_c_n patrol, despite the two hating each other, they fight back to back to fight off the patrol, sending the other patrol fleeing back to their territory."
FINGERPRINT=sha256(TEXT.encode()).hexdigest()
PATCHES = ({'block': 'war_app_H1', 'path': ['relationships', 1, 'relationship'], 'old': ['app/mentor'], 'new': ['mentor/app']}, {'block': 'neurotic_warfocus_SQ123', 'path': ['intro', 0], 'old': "[It's midday, but you find y_c curled up in {PRONOUN/t_c/poss} nest. {PRONOUN/t_c/subject/CAP} {VERB/t_c/don't/doesn't} open {PRONOUN/t_c/poss} eyes when you approach.]", 'new': "[It's midday, but you find t_c curled up in {PRONOUN/t_c/poss} nest. {PRONOUN/t_c/subject/CAP} {VERB/t_c/don't/doesn't} open {PRONOUN/t_c/poss} eyes when you approach.]"}, {'block': 'war_focus_AJ12', 'path': ['intro', 4], 'old': "[The other warriors laugh and jostle r_c:0's shoulders, teasing that {PRONOUN/t_c/subject} should've left t_c to die if {PRONOUN/t_c/subject} knew what was good for {PRONOUN/t_c/object}.]", 'new': "[The other warriors laugh and jostle r_c:0's shoulders, teasing that {PRONOUN/r_c:0/subject} should've left t_c to die if {PRONOUN/r_c:0/subject} knew what was good for {PRONOUN/r_c:0/object}.]"}, {'block': 'war_focus_J3', 'path': ['war_apprentice_skippatrol_yes', 1], 'old': "Really? Oh, thank you, t_c! I've just been fighting so much lately...", 'new': "Really? Oh, thank you, y_c! I've just been fighting so much lately..."}, {'block': 'war_focus_J3', 'path': ['war_apprentice_skippatrol_yes', 2], 'old': "[{PRONOUN/t_c/poss/CAP} {VERB/t_c/wobble/wobbles} back towards the apprentice's den and you see {PRONOUN/t_c/object} collapse into {PRONOUN/t_c/poss} nest. {PRONOUN/t_c/subject/CAP} {VERB/t_c/were/was} right-- {PRONOUN/t_c/subject} should get some sleep.]", 'new': "[{PRONOUN/t_c/subject/CAP} {VERB/t_c/wobble/wobbles} back towards the apprentice's den and you see {PRONOUN/t_c/object} collapse into {PRONOUN/t_c/poss} nest. {PRONOUN/t_c/subject/CAP} {VERB/t_c/were/was} right-- {PRONOUN/t_c/subject} should get some sleep.]"}, {'block': 'war_focus_assertive2_AJ', 'path': ['cats', 't_c', 'condition'], 'old': ['blind:any:false'], 'new': ['blind:any:false', 'injury:any']}, {'block': 'war_focus_AJ28', 'path': ['cats', 'y_c', 'condition'], 'old': ['blind:any:false'], 'new': ['blind:any:false', ['whitecough']]}, {'block': 'neurotic_warfocus_SQ16', 'path': ['cats', 'r_c:0'], 'old': {'rank': ['kitten']}, 'new': {'rank': ['kitten'], 'condition': ['injury:any']}}, {'block': 'war_focus_sh_J2', 'path': ['cats', 't_c', 'condition'], 'old': ['blind:any:false'], 'new': ['blind:any:false', 'injury:any']}, {'block': 'war_focus_sh_J5', 'path': ['cats', 't_c', 'condition'], 'old': ['blind:any:false'], 'new': ['blind:any:false', 'injury:any']}, {'block': 'war_focus_J2', 'path': ['cats', 't_c', 'shared_recent_enemy_border_fight_with_player'], 'new': True, 'absent': True}, {'block': 'war_focus_J2', 'path': ['intro', 0], 'old': "[You and t_c hobble back into camp after a skirmish on the border. You're not badly injured, just sore.]", 'new': '[After the border skirmish, you and t_c rest together in camp. Neither of you is badly injured.]'})
SOURCES={
    (EVENT,FINGERPRINT,True):('duo',2,2,False),
    ('gen_bord_otherclan_hostile1','067309c295d166362d761b80a17711385fab651225f6c604785aad450ea4a401',False):('party',1,1,True),
    ('gen_bord_otherclan_hostile2','067309c295d166362d761b80a17711385fab651225f6c604785aad450ea4a401',False):('party',2,6,True),
    ('gen_bord_scent_hostile_dislikelocked1','b06ab4347e866fae66cc6507d697d96f71875ac1fbd1646727f79455b78329cc',True):('duo',2,6,False),
}


def minor_only(cat):
    return isinstance(cat.injuries,dict) and all(isinstance(row,dict) and row.get('severity')=='minor' for row in cat.injuries.values())


def eligible(cat,game,registry):
    group=current_group(game.clan.your_cat,game.clan)
    return registry.get(str(cat.ID)) is cat and member(cat,group) and not away(game,cat) and minor_only(cat)


def clan_id(clan,game):
    return FOUNDING_GROUP if clan is game.clan else str(getattr(clan,'group_ID',None))


def capture(outcome,patrol,game,registry):
    event=getattr(patrol,'patrol_event',None);enemy=active_enemy(game);opponent=getattr(patrol,'other_clan',None)
    if (event is None or not any(k[0]==event.patrol_id for k in SOURCES) or not isinstance(outcome.text,str)
            or type(outcome.success) is not bool or outcome.antagonize is not False
            or any(getattr(outcome,k,None) for k in ('dead_cats','lost_cats','murder'))
            or enemy is None or opponent is None or group_by_id(game,clan_id(opponent,game)) is not opponent):return None
    fingerprint=sha256(outcome.text.encode()).hexdigest();spec=SOURCES.get((event.patrol_id,fingerprint,outcome.success))
    if spec is None or not spec[3] and getattr(outcome,'injury',None):return None
    party=tuple(patrol.patrol_cats)
    if not spec[1]<=len(party)<=spec[2] or len({str(c.ID) for c in party})!=len(party) or any(registry.get(str(c.ID)) is not c for c in party):return None
    fighters=(patrol.patrol_leader,patrol.random_cat) if spec[0]=='duo' else party
    if len({str(c.ID) for c in fighters})!=len(fighters) or any(not any(c is fighter for c in party) for fighter in fighters):return None
    group=current_group(game.clan.your_cat,game.clan)
    if group is None or any(not member(cat,group) for cat in party):return None
    return dict(clan=game.clan,group_id=group,clock=clock(game),enemy_id=clan_id(enemy,game),opponent_id=clan_id(opponent,game),party=party,
        combatants=[str(c.ID) for c in fighters],scope=spec[0],event_id=event.patrol_id,outcome_sha256=fingerprint,
        success=outcome.success,before_injuries={str(c.ID):set(c.injuries) for c in party})


def shared(player,speaker,game,registry):
    if player is speaker or player is not game.clan.your_cat or not eligible(player,game,registry) or not eligible(speaker,game,registry):return False
    enemy=active_enemy(game);state=getattr(game.clan,'_ww_journal',None)
    if enemy is None or state is None or state.error:return False
    group=current_group(player,game.clan)
    now=clock(game)
    for uid,row in tuple(state.records.items()):
        if (not isinstance(row,dict) or row.get('uid')!=uid or not isinstance(row.get('types'),list) or 'patrol_result' not in row['types']
                or type(row.get('moon')) is not int or row['moon']!=game.clan.age
                or type(row.get('observed_moon')) is not int or row['observed_moon']!=game.clan.age):continue
        patrol=row.get('patrol',{})
        if not isinstance(patrol,dict):continue
        data=patrol.get('border_fight')
        if (not isinstance(patrol.get('id'),str) or patrol.get('path')!='proceed' or type(patrol.get('success')) is not bool
                or not isinstance(data,dict) or type(data.get('schema')) is not int or data['schema'] not in (1,2,3)
                or not isinstance(data.get('outcome_sha256'),str)
                or data.get('uid')!=uid or data.get('clan')!=str(game.clan.name) or data.get('clock')!=now
                or not isinstance(data.get('clock'),list) or len(data['clock'])!=2 or type(data['clock'][1]) is not int
                or data.get('enemy_id')!=clan_id(enemy,game) or data.get('opponent_id')!=clan_id(enemy,game)):continue
        if data['schema']==3:
            if data.get('group_id')!=group:continue
        elif group!=FOUNDING_GROUP:continue
        spec=SOURCES.get((patrol['id'],data['outcome_sha256'],patrol['success']))
        if spec is None:continue
        if data['schema']==1 and (patrol['id']!=EVENT or data['outcome_sha256']!=FINGERPRINT or patrol['success'] is not True):continue
        if data['schema']>=2 and data.get('scope')!=spec[0]:continue
        party=data.get('participants')
        if (not isinstance(party,list) or not all(isinstance(i,str) for i in party) or len(set(party))!=len(party)
                or not isinstance(row.get('cats'),list) or not all(isinstance(i,str) for i in row['cats']) or not set(party)<=set(row['cats'])
                or not spec[1]<=len(party)<=spec[2]):continue
        fighters=data.get('combatants')
        if (not isinstance(fighters,list) or not all(isinstance(i,str) for i in fighters)
                or len(set(fighters))!=len(fighters) or not set(fighters)<=set(party)
                or spec[0]=='duo' and len(fighters)!=2 or spec[0]=='party' and set(fighters)!=set(party)):continue
        if data['schema']>=2:
            returned=data.get('returned')
            if (not isinstance(returned,list) or not all(isinstance(i,str) for i in returned)
                    or len(set(returned))!=len(returned) or set(returned)!=set(party)):continue
        if {str(player.ID),str(speaker.ID)}<=set(fighters):return True
    return False


def install_outcome(cls):
    if getattr(cls,'_ww_border_dialogue_capture',False):return
    native=cls.execute_outcome
    @wraps(native)
    def execute(self,patrol,*args,**kwargs):
        from scripts.game_structure import game
        from scripts.cat.cats import Cat
        patrol._ww_border_dialogue_capture=None
        try:evidence=capture(self,patrol,game,Cat.all_cats)
        except (AttributeError,TypeError,ValueError,KeyError):evidence=None
        result=native(self,patrol,*args,**kwargs)
        if evidence is not None:
            evidence['result']=result;patrol._ww_border_dialogue_capture=evidence
        return result
    cls.execute_outcome=execute;cls._ww_border_dialogue_capture=True


def install_results(module):
    if getattr(module,'_ww_border_dialogue_results',False):return
    native=module.append_result
    @wraps(native)
    def append(game,patrol,path,result,participants,roll):
        uid=native(game,patrol,path,result,participants,roll)
        evidence=getattr(patrol,'_ww_border_dialogue_capture',None);patrol._ww_border_dialogue_capture=None
        if uid is None or evidence is None:return uid
        try:
            from scripts.cat.cats import Cat
            party=tuple(participants)
            if (evidence['result'] is not result or path!='proceed' or roll is not evidence['success'] or game.clan is not evidence['clan']
                    or clock(game)!=evidence['clock'] or current_group(game.clan.your_cat,game.clan)!=evidence['group_id']
                    or len(party)!=len(evidence['party'])
                    or any(a is not b for a,b in zip(party,evidence['party']))
                    or any(Cat.all_cats.get(str(c.ID)) is not c for c in party)):return uid
            state=game.clan._ww_journal
            with state.lock:
                row=state.records.get(uid)
                if not isinstance(row,dict) or row.get('uid')!=uid or row.get('patrol',{}).get('id')!=evidence['event_id']:return uid
                row['patrol']['border_fight']=dict(schema=3,uid=uid,clan=str(game.clan.name),group_id=evidence['group_id'],clock=evidence['clock'],
                    enemy_id=evidence['enemy_id'],opponent_id=evidence['opponent_id'],
                    participants=[str(c.ID) for c in party],combatants=evidence['combatants'],scope=evidence['scope'],
                    returned=[str(c.ID) for c in party if member(c,evidence['group_id'])],outcome_sha256=evidence['outcome_sha256'],
                    new_injuries={str(c.ID):sorted(set(c.injuries)-evidence['before_injuries'][str(c.ID)]) for c in party})
                state.dirty=True
        except (AttributeError,KeyError,ValueError,TypeError):logger.exception('Border-fight dialogue context unavailable')
        return uid
    module.append_result=append;module._ww_border_dialogue_results=True


def install_selector(module):
    if getattr(module,'_ww_border_dialogue_selector',False):return
    native=module._validate_cat
    @wraps(native)
    def validate(abbrev,blocks,possible,your_cat,the_cat):
        result=native(abbrev,blocks,possible,your_cat,the_cat);spec=blocks.get(abbrev,{})
        if FIELD not in spec:return result
        if spec[FIELD] is not True:return []
        from scripts.game_structure import game
        if abbrev=='t_c':result=[c for c in result if c is the_cat]
        return [c for c in result if shared(your_cat,c,game,module.Cat.all_cats)]
    module._validate_cat=validate;module._ww_border_dialogue_selector=True


def revised(data):

    batches={}
    for change in PATCHES:batches.setdefault(change['block'],[]).append(change)
    result=dict(data)
    missing,unavailable=object(),object()
    for key,changes in batches.items():
        block=data.get(key)
        if not isinstance(block,dict):continue
        def value(path):
            current=block
            try:
                for part in path[:-1]:current=current[part]
            except (KeyError,IndexError,TypeError):return unavailable
            try:return current[path[-1]]
            except (KeyError,IndexError):return missing
            except TypeError:return unavailable
        def matches(row):
            actual=value(row['path'])
            return (actual==row['new'] or actual is missing if row.get('absent') is True
                    else actual in (row['old'],row['new']))
        if any(not matches(row) for row in changes):continue
        updated=deepcopy(block)
        for row in changes:
            current=updated
            for part in row['path'][:-1]:current=current[part]
            current[row['path'][-1]]=deepcopy(row['new'])
        result[key]=updated
    return result


def install_dialogue(owner):
    if getattr(owner,'_ww_reviewed_war_dialogue',False):return
    native=owner.load_texts
    @wraps(native)
    def load(self):return revised(native(self))
    owner.load_texts=load;owner._ww_reviewed_war_dialogue=True
