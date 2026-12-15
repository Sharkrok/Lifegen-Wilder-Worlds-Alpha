
from html import escape


def practice(path, *, warrior_training=False):

    name = getattr(path, 'name', str(path).split('.')[-1]).upper()
    lesson = {'FIGHTER': 'Sparring', 'RUNNER': 'Footwork', 'AMBUSHER': 'Ambush',
              'BRAWLER': 'Brawling', 'CLIMBER': 'Climbing'}.get(name)
    if lesson and warrior_training:
        method = (lesson + ' with your mentor builds practice in this skill. '
                  'A difficult attempt or demonstration still gives progress until the relevant cap is reached. '
                  'If this is not one of your trained specialties, lesson practice is recorded separately; '
                  'it does not replace a specialty or automatically turn an interest into a trained skill.')
    elif name == 'HEALER':
        method = ('Remedy study, prepared treatments and patient rounds build Healer practice. '
            'Successful treatment and active examination give more practice; a treatment that fails still gives some. '
            'Clinical work shares a weekly allowance of 12 experience and 4 practice points, within the normal total caps. '
            'Practice improves an existing Healer specialty or interest; otherwise it is recorded separately. '
            'Trained expertise or recorded practice can help the care provided by an available medicine cat. '
            'It does not replace a specialty or automatically qualify a cat for a medicine-cat role. '
            'Medicine-cat mentoring, growth, promotion and healing-related event rewards also contribute.')
    elif name == 'KIT':
        method = ('Complete Nursery Activities as a nursery caregiver to build Kit Care practice and experience. '
            'Successful activities give more practice, but an unsuccessful activity still teaches the caregiver. '
            'A nursery apprentice needs their actual trained mentor present; that mentor also practises by teaching. '
            'Only one nursery activity can be completed each week, within the normal skill and experience caps. '
            'Practice improves an existing specialty or interest; otherwise it is recorded separately. '
            'It does not replace a specialty or automatically qualify a cat for the queen career.')
    elif name in ('HUNTER', 'TRACKER', 'SWIMMER', 'CLIMBER'):
        method = 'Develop through a mentor with this specialty, growing older, promotion and matching patrol or event rewards.'
    else:
        method = 'Develop through a mentor with this specialty, growing older, promotion and matching event rewards. No repeatable lesson is available for this path.'
    return method + ' Interests can become trained skills as the cat grows and progresses through Clan ranks.'


def stages(path, current=None, *, html=True):
    values = [escape(str(label)) if html else str(label) for label in path.value]
    if current is not None:
        values[current] = ('<b>' + values[current] + '</b>') if html else '[' + values[current] + ']'
    return (' -&gt; ' if html else ' -> ').join(values)


def progression(skill, *, html=True):
    from scripts.cat.skills import Skill
    text = stages(skill.path, skill.tier, html=html)
    join = '<br>' if html else '\n'
    if skill.interest_only:
        detail = 'Interest: can become a trained skill as the cat grows or changes rank; points alone do not unlock it.'
    elif skill.tier < 3:
        boundary = Skill.tier_ranges[skill.tier][0]
        detail = f'{skill.points} / {Skill.point_range[1]} points; next stage at {boundary} ({boundary - skill.points} to go).'
    else:
        detail = f'{skill.points} / {Skill.point_range[1]} points; highest stage reached.'
    return text + join + detail


def matching(cats, path):

    return sorted((cat for cat in cats if not getattr(cat, 'faded', False)
        and getattr(cat, 'moons', -1) >= 0 and any(
            skill is not None and skill.path == path for skill in (
                getattr(getattr(cat, 'skills', None), 'primary', None),
                getattr(getattr(cat, 'skills', None), 'secondary', None)))),
        key=lambda cat: (str(cat.name).casefold(), str(cat.ID)))
