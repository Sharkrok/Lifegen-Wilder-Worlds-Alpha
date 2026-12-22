
from functools import wraps


def decorate(original):
    if getattr(original, '_ww_mentor_assessment_dialogue', False):
        return original

    @wraps(original)
    def assess(cat, game, owner, rng, *args, **kwargs):
        before = len((cat.history.beginning or {}).get('brook_warrior_assessment', {}).get('attempts', []))
        result = original(cat, game, owner, rng, *args, **kwargs)
        attempts = (cat.history.beginning or {}).get('brook_warrior_assessment', {}).get('attempts', [])
        if kwargs.get('visible', True) and len(attempts) > before:
            attempt = attempts[-1]
            mentor = owner.fetch_cat(attempt['mentor'])
            try:
                from .lesson_dialogue import assessment_text

                text = assessment_text(game, cat, mentor, attempt) if mentor is not None else None
            except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError):
                text = None
            if text:
                game.cur_events_list.append(kwargs['event_factory'](text, ['misc'], [mentor.ID, cat.ID]))
        return result

    assess._ww_mentor_assessment_dialogue = True
    return assess
