"""Starting interests for a custom kitten. Both use the normal skill save format."""

import random


def compatible(first, second):
    from scripts.cat.skills import SkillPath

    if first in ('None', 'Random') or second in ('None', 'Random'):
        return True
    return first != second and {first, second} != {SkillPath.STAR.value[0], SkillPath.DARK.value[0]}


def options(screen):
    if screen.current_selection == 'second_skill':
        return ['None', *screen.skills]
    return screen.skills


def available(screen):
    other = screen.skill if screen.current_selection == 'second_skill' else screen.second_skill
    return [choice for choice in options(screen) if compatible(choice, other)]


def select(screen, value):
    if screen.current_selection in ('skill', 'second_skill') and value in available(screen):
        setattr(screen, screen.current_selection, value)


def cycle(screen, step):
    choices = available(screen)
    current = getattr(screen, screen.current_selection)
    select(screen, choices[(choices.index(current) + step) % len(choices)])


def roll(screen):
    select(screen, random.choice([s for s in available(screen) if s not in ('None', 'Random')]))


def label(value):
    from scripts.cat.skills import Skill, SkillPath

    if value in ('None', 'Random'):
        return value
    path = next(path for path in SkillPath if path.value[0] == value)
    if path == SkillPath.DARK:
        return 'Dark Forest'
    return Skill.short_strings[path].capitalize() if path != SkillPath.STAR else 'StarClan'


def summary(screen):
    return f"First skill: {label(screen.skill)}<br>Second skill: {label(screen.second_skill)}"


def assign(screen):
    from scripts.cat.skills import Skill

    def resolve(choice, other):
        if choice == 'Random':
            return random.choice([s for s in screen.skills if s != 'Random' and compatible(s, other)])
        return choice

    first = resolve(screen.skill, screen.second_skill)
    second = resolve(screen.second_skill, first)
    skills = screen.your_cat.skills
    skills.primary = Skill.get_skill_from_string(Skill, first, interest=True)
    skills.secondary = None if second == 'None' else Skill.get_skill_from_string(Skill, second, interest=True)
