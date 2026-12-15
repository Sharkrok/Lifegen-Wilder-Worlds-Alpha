
from contextvars import ContextVar
from functools import wraps

_LOADING=ContextVar('ww_dialogue_bank_identity',default=False)
BANK='lifegen_talk/general_no_kit.json'
ALIASES={key:'general_no_kit__'+key for key in ('campgrieving_avix3','campsgrieving_avix6')}
BANK_ALIASES={BANK:ALIASES,'lifegen_talk/general_no_newborn.json':{'campgrieving_avix4':'general_no_newborn__campgrieving_avix4'}}
for _bank,_keys in {
    'apprentice':('assertive_dislike1_3',),
    'deputy':('broodingapp_toqueenapp_2','assertive_parent4_2','assertive_parent4_3','assertive_1_2','assertivewarrior_mediatorapp_3'),
    'leader':('assertivewarrior_mediatorapp1_2','assertive_app29_2'),
}.items():BANK_ALIASES['lifegen_talk/'+_bank+'.json']={key:_bank+'__'+key for key in _keys}

def qualify(name,result):
    aliases=BANK_ALIASES.get(name)
    if not _LOADING.get() or not aliases:return result
    if any(alias in result for alias in aliases.values()):raise ValueError('Conflicting qualified dialogue identity')
    return {aliases.get(key,key):value for key,value in result.items()}

def install(module):
    if getattr(module,'_ww_scene_identity_installed',False):return
    native_load=module.Dialogue.load_texts;native_resource=module.load_lang_resource
    @wraps(native_resource)
    def resource(name,*args,**kwargs):
        return qualify(name,native_resource(name,*args,**kwargs))
    @wraps(native_load)
    def load(self,*args,**kwargs):
        token=_LOADING.set(True)
        try:return native_load(self,*args,**kwargs)
        finally:_LOADING.reset(token)
    module.load_lang_resource=resource;module.Dialogue.load_texts=load;module._ww_scene_identity_installed=True
