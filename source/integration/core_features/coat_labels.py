"""Readable coat labels; never rewrite the colour identifiers stored on a cat."""
LABELS = {
    'PALEGINGER_MODERN': 'Soft pale ginger',
    'PALEGINGER': 'Pale ginger', 'DARKGINGER': 'Dark ginger',
    'PALEGREY': 'Pale gray', 'DARKGREY': 'Dark gray',
    'LIGHTBROWN': 'Light brown', 'DARKBROWN': 'Dark brown',
    'GOLDENBROWN': 'Golden brown',
}


def colour_label(value):
    return LABELS.get(str(value), str(value).replace('_', ' ').capitalize())


def install(screen_class):
    """Refresh labels after the retained native editor builds its colour widgets."""
    from functools import wraps
    original=screen_class.update_custom_cat_pages
    if getattr(original,'_ww_readable_coat_labels',False):return
    @wraps(original)
    def update(self,*args,**kwargs):
        result=original(self,*args,**kwargs)
        for name in ('pelt_colour_names','tortie_colour_names'):
            for key,widget in getattr(self,name,{}).items():
                if widget is not None and widget.alive():widget.set_text(colour_label(key))
        return result
    update._ww_readable_coat_labels=True
    screen_class.update_custom_cat_pages=update
