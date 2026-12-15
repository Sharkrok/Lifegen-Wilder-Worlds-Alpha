
from functools import wraps

FIELD='spirit_contact_with'


def current(cat,registry):
    if cat is None or registry.get(str(cat.ID)) is not cat or cat.faded:return False
    beginning=cat.history.beginning
    return (beginning is None or isinstance(beginning,dict)) and not (beginning or {}).get('brook_soul_lost')


def permitted(spirit,witnesses,player,speaker,game,registry):

    try:
        if (not isinstance(witnesses,list) or not witnesses or len(witnesses)!=len(set(witnesses))
                or any(w not in ('y_c','t_c') for w in witnesses)
                or game.clan is None or player is not game.clan.your_cat
                or player is speaker or not current(player,registry) or not current(speaker,registry)
                or player.dead or speaker.dead or not current(spirit,registry) or not spirit.dead
                or spirit is player or spirit is speaker):return False
        from scripts.screens.ProfileScreen import ProfileScreen
        actors={'y_c':player,'t_c':speaker}
        return all(ProfileScreen.validate_talk(None,spirit,actors[w])
            and ProfileScreen.validate_talk(None,actors[w],spirit) for w in witnesses)
    except (AttributeError,KeyError,TypeError,ValueError,OSError,ImportError):return False


def install(module):
    if getattr(module,'_ww_current_spirit_witness',False):return
    native=module._validate_cat
    @wraps(native)
    def validate(role,blocks,possible,your_cat,the_cat):
        result=native(role,blocks,possible,your_cat,the_cat);spec=blocks.get(role,{})
        if FIELD not in spec:return result
        if not role.startswith('r_c:') or not role[4:].isdigit():return []
        from scripts.game_structure import game
        return [cat for cat in result if permitted(cat,spec[FIELD],your_cat,the_cat,game,module.Cat.all_cats)]
    module._validate_cat=validate
    module._ww_current_spirit_witness=True
