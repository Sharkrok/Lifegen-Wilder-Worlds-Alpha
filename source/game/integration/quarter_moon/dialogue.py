"""Reviewed English dialogue revisions for the weekly campaign clock.

Past memories, ages, Gatherings and explicit lunar plans remain in moons.
Only these exact scene lines change; filters, choices and effects are retained.
"""
from copy import deepcopy
from functools import wraps

EDITS=(
 ('brooding_loveAJ2','intro',0,"You're looking well this moon, y_c.","You're looking well today, y_c."),
 ('frommate_neg_shunned_H5','intro',2,'[This moon is no different.]','[Today is no different.]'),
 ('grieving_2','intro',0,'[t_c smiles for the first time this moon, watching you.]','[t_c smiles for the first time in days, watching you.]'),
 ('hasmate_success_H6','intro',0,'Oh, r_c:0 beat you to it! Maybe next moon *wink*.','Oh, r_c:0 beat you to it! Maybe another time *wink*.'),
 ('neurotic_choices_siblingname_SQ16~1','fine',2,"...But next moon, you'll be one for sure. I'll save a spot for your nest in the den, okay?","...I hope you'll get your name soon. I'll save a spot for your nest in the den, okay?"),
 ('neurotic_choices_siblingname_SQ16~1','disappointed',2,"...But next moon, you'll be one for sure. I'll save a spot for your nest in the den, okay?","...I hope you'll get your name soon. I'll save a spot for your nest in the den, okay?"),
 ('neurotic_choices_siblingname_SQ16~1','complain',3,"But everycat else sees that you're really impressive. I'm sure r_c:0 will give you your name next moon!","But everycat else sees that you're really impressive. I hope r_c:0 gives you your name soon!"),
 ('valen_introspective_H3','intro',1,"Welllll, r_c:0 has been looking really mad this moon. Are you <i>sure</i> you didn't forget anything?","Welllll, r_c:0 has been looking really mad lately. Are you <i>sure</i> you didn't forget anything?"),
)


def rewrite(data):
    result = None
    for key, scene, index, before, after in EDITS:
        row = data.get(key)
        lines = row.get(scene) if isinstance(row, dict) else None
        if not isinstance(lines, list) or index >= len(lines) or lines[index] != before:
            continue
        if result is None:
            result = deepcopy(data)
        result[key][scene][index] = after
    return data if result is None else result


def install(owner,game):
    original=owner.load_texts
    @wraps(original)
    def load(dialogue):
        data=original(dialogue)
        import i18n
        return rewrite(data) if getattr(game,'_ww_weekly_loop_enabled',False) and i18n.config.get('locale')=='en' else data
    owner.load_texts=load
