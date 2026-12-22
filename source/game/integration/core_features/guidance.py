"""Read-only interpretations of public native skills, not eligibility formulas."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SkillInfo:
    slot: str
    path: str
    label: str
    tier: int
    points: int
    interest: bool
    influences: tuple[str, ...]


@dataclass(frozen=True)
class RoleIdea:
    role: str
    tier: int
    reason: str
    skills: tuple[SkillInfo, ...]

    @property
    def fit(self):
        return ('Interest / future potential', 'Developing skill match',
                'Strong skill match', 'Advanced skill match')[self.tier]


ROLE_RULES = (
    ('Warrior / hunter', ('HUNTER', 'FIGHTER', 'RUNNER', 'CLIMBER', 'SWIMMER', 'TRACKER',
                          'FISHER', 'STEALTH', 'BRAWLER', 'AMBUSHER'),
     'Hunting, fighting, movement and tracking suggest tasks to explore.'),
    ('Medicine cat', ('HEALER', 'SENSE', 'CLEVER'),
     'Healing is a direct skill fit; observation and problem solving suggest related interests.'),
    ('Mediator', ('MEDIATOR', 'SPEAKER', 'INSIGHTFUL', 'MATCHMAKER'),
     'Communication and understanding others suggest mediation work.'),
    ('Mentor', ('TEACHER',),
     'Teaching shares native training influences with non-supernatural skill families.'),
    ('Queen / caretaker', ('KIT', 'COMFORTER'),
     'Kitsitting is a direct fit; comforting suggests a caretaking interest.'),
    ('Deputy / leader', ('SPEAKER', 'INSIGHTFUL', 'CAMP', 'GUARDIAN', 'COOPERATIVE', 'NAVIGATOR'),
     'Communication, organization and guarding suggest leadership interests, not promotion eligibility.'),
    ('Camp support', ('CAMP', 'CLEAN', 'GARDENER', 'ARTISTAN', 'INNOVATOR', 'STORY', 'LORE',
                      'SONG', 'SCHOLAR', 'TIME'),
     'These specialties suggest campkeeping, creativity or knowledge sharing.'),
)


def skill_info(cat):
    rows = []
    for slot in ('primary', 'secondary'):
        skill = getattr(cat.skills, slot)
        if skill is None:
            continue
        flags = cat.skills.influence_flags.get(skill.path)
        influences = tuple(flag.name.replace('_', ' ').lower() for flag in flags) if flags else ()
        rows.append(SkillInfo(slot, skill.path.name, skill.skill, skill.tier, skill.points,
                              skill.interest_only, influences))
    return tuple(rows)


def role_ideas(skills):
    rows = []
    for role, paths, reason in ROLE_RULES:
        matches = tuple(skill for skill in skills if skill.path in paths)
        if matches:
            rows.append(RoleIdea(role, max(skill.tier for skill in matches), reason, matches))
    return tuple(sorted(rows, key=lambda row: (-row.tier, row.role)))


def health_context(cat):
    """Expose the native health decision and its recorded non-minor conditions."""
    blocked = cat.not_working()
    conditions = tuple((name, entry['severity']) for collection in (cat.illnesses, cat.injuries)
                       for name, entry in collection.items() if entry['severity'] != 'minor')
    return bool(blocked), conditions
