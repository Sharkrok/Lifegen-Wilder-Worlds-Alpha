
from copy import deepcopy
from functools import wraps

PENDING='_ww_prior_flirt_contact'

def _install_prior_contact(profile_owner, dialogue_owner, game, cat_owner):
    if getattr(profile_owner,'_ww_prior_flirt_contact_installed',False):return
    native_action=profile_owner.affect_relationship
    native_choose=dialogue_owner.choose_dialogue
    @wraps(native_action)
    def action(self,talk_type=''):
        setattr(game,PENDING,None)
        player=getattr(getattr(game,'clan',None),'your_cat',None);speaker=getattr(self,'the_cat',None);registry=cat_owner.all_cats
        valid=(talk_type in ('talk','flirt') and player is not None and speaker is not None and player is not speaker
               and registry.get(str(player.ID)) is player and registry.get(str(speaker.ID)) is speaker)
        before=None
        if valid:
            before=dict(action=talk_type,player=player,speaker=speaker,stamp=_contact_clock(game),
                        groups=(player.status.group_ID,speaker.status.group_ID),
                        strangers={('t_c','y_c'):speaker.ID not in player.relationships,
                                   ('y_c','t_c'):player.ID not in speaker.relationships})
        result=native_action(self,talk_type)
        if before is not None:
            before['records']=(player.relationships.get(speaker.ID),speaker.relationships.get(player.ID))
            setattr(game,PENDING,before)
        return result
    @wraps(native_choose)
    def choose(self,possible_dialogue,flirt=False):
        pending=getattr(game,PENDING,None);setattr(game,PENDING,None)
        registry=cat_owner.all_cats;player=getattr(self,'you',None);speaker=getattr(self,'cat',None)
        matching_action=isinstance(pending,dict) and ((flirt is True and pending.get('action')=='flirt')
                                                    or (flirt is False and pending.get('action')=='talk'))
        if matching_action and pending['action']=='talk':
            from scripts.game_structure.game.switches import Switch,switch_get_value
            matching_action=switch_get_value(Switch.talk_category)=='talk'
        valid=(matching_action and player is not None and speaker is not None and player is pending.get('player') and speaker is pending.get('speaker')
               and player is getattr(getattr(game,'clan',None),'your_cat',None)
               and registry.get(str(player.ID)) is player and registry.get(str(speaker.ID)) is speaker
               and _contact_clock(game)==pending['stamp'] and (player.status.group_ID,speaker.status.group_ID)==pending['groups']
               and all(a is b for a,b in zip(pending['records'],(player.relationships.get(speaker.ID),speaker.relationships.get(player.ID)))))
        prepared=possible_dialogue
        if valid:
            for key,block in possible_dialogue.items():
                replacement=None
                for index,edge in enumerate(block.get('relationships',[])):
                    sources,targets=edge.get('cats_from',[]),edge.get('cats_to',[])
                    if (len(sources)==len(targets)==1 and pending['strangers'].get((sources[0],targets[0])) is True
                            and 'strangers' in edge.get('relationship',[])):
                        if replacement is None:replacement=deepcopy(block);replacement['_ww_prior_flirt_strangers']=True
                        replacement['relationships'][index]['relationship']=[t for t in edge['relationship'] if t!='strangers']
                if replacement is not None:
                    if prepared is possible_dialogue:prepared=dict(possible_dialogue)
                    prepared[key]=replacement
        return native_choose(self,prepared,flirt)
    profile_owner.affect_relationship=action;dialogue_owner.choose_dialogue=choose
    profile_owner._ww_prior_flirt_contact_installed=True


def _contact_clock(game):
    from .dialogue_saved_context import clock
    return clock(game)


def install(profile_owner, dialogue_owner, game, cat_owner):
    _install_prior_contact(profile_owner, dialogue_owner, game, cat_owner)
    if getattr(dialogue_owner, '_ww_flirt_result_filter', False):
        return
    native_filter = getattr(dialogue_owner, 'filter_dialogue', None)
    if native_filter is None:
        return

    @wraps(native_filter)
    def filtered(self, possible_texts, flirt):
        if not flirt:
            return native_filter(self, possible_texts, flirt)
        accepted = self.get_flirt_success()
        permitted = {}
        for key, block in possible_texts.items():
            tags = block.get('tags', ())
            if ('reject' in tags and accepted or 'accept' in tags and not accepted
                    or 'tags' not in block and not accepted):
                continue
            permitted[key] = block
        return native_filter(self, permitted, flirt)

    dialogue_owner.filter_dialogue = filtered
    dialogue_owner._ww_flirt_result_filter = True
