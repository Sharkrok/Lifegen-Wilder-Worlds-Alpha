"""Integer weekly clocks, independent biological ages and explicit cadences."""
from dataclasses import dataclass
from math import expm1,log1p,ceil

WEEKS_PER_MOON=4
KEY='ww_quarter_moon_clock'


def integer(value,label,minimum=0):
    if type(value) is not int or value<minimum:raise ValueError('Invalid '+label)
    return value


@dataclass(frozen=True)
class Calendar:
    moon: int
    week: int=0

    def __post_init__(self):
        integer(self.moon,'Clan moon');integer(self.week,'week within moon')
        if self.week>=WEEKS_PER_MOON:raise ValueError('Week within moon must be zero through three')

    @property
    def tick(self):return self.moon*WEEKS_PER_MOON+self.week

    def advance(self):
        moon,week=divmod(self.tick+1,WEEKS_PER_MOON)
        return Calendar(moon,week)

    @property
    def moon_boundary(self):return self.week==0

    @property
    def half_moon_boundary(self):return self.week in (0,2)

    def encode(self):return dict(schema=1,moon=self.moon,week=self.week)

    @classmethod
    def load(cls,native_moon,data=None):
        integer(native_moon,'saved Clan moon')
        if data is None:return cls(native_moon) # Preserve legacy ages, never divide them.
        if not isinstance(data,dict) or set(data)!={'schema','moon','week'} or type(data['schema']) is not int or data['schema']!=1:
            raise ValueError('Quarter-moon clock schema needs review')
        clock=cls(data['moon'],data['week'])
        if clock.moon!=native_moon:raise ValueError('Native moon and weekly clock disagree')
        return clock


def age_step(moons,week):
    """A cat born between Clan boundaries still ages after four own weeks."""
    return divmod(Calendar(moons,week).tick+1,WEEKS_PER_MOON)


def monthly_probability(value):
    """Equal four-week survival, not four independent full monthly risks."""
    if type(value) not in (int,float) or not 0<=value<=1:raise ValueError('Invalid monthly probability')
    if value==1:return 1.0
    return -expm1(log1p(-value)/WEEKS_PER_MOON)


def lunar_cooldown(moons):
    """Use only for an audited cooldown whose original unit really is moons."""
    return integer(moons,'lunar cooldown')*WEEKS_PER_MOON


def retime_remaining(remaining,elapsed,new_total):
    """Explicit migration preserving recovery fraction, with no random re-roll."""
    integer(remaining,'remaining duration');integer(elapsed,'elapsed duration')
    integer(new_total,'new total duration',1)
    if remaining==0:return 0
    return max(1,ceil(new_total*remaining/(remaining+elapsed)))
