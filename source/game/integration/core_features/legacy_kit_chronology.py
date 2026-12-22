"""Preserve moon-only source dates while tracking new weekly age from review."""
from dataclasses import dataclass
from integration.quarter_moon.clock import Calendar

KEY='ww_legacy_kit_chronology'


@dataclass(frozen=True)
class LegacyChronology:
    birth_moon: int
    conception_moon: int
    anchor_tick: int
    anchor_age_ticks: int

    def __post_init__(self):
        if any(type(value) is not int for value in (self.birth_moon,self.conception_moon,self.anchor_tick,self.anchor_age_ticks)):
            raise ValueError('Legacy kit dates and age must be whole numbers.')
        if self.anchor_tick<0 or not 0<=self.anchor_age_ticks<24 or self.anchor_age_ticks%4:
            raise ValueError('The initial legacy kit age must be zero to five whole moons.')
        if self.conception_moon!=self.birth_moon-2 or self.anchor_tick//4-self.birth_moon!=self.anchor_age_ticks//4:
            raise ValueError('The legacy birth, conception and reviewed age disagree.')

    @classmethod
    def start(cls,birth_moon,conception_moon,clock):
        if not isinstance(clock,Calendar):raise ValueError('A validated Clan clock is required.')
        if type(birth_moon) is not int or type(conception_moon) is not int:
            raise ValueError('The original request needs whole-moon dates.')
        return cls(birth_moon,conception_moon,clock.tick,(clock.moon-birth_moon)*4)

    def age(self,tick,*,for_creation=False):
        if type(tick) is not int or tick<self.anchor_tick:
            raise ValueError('The legacy proposal belongs to a later saved week.')
        if type(for_creation) is not bool:raise ValueError('Invalid creation age check.')
        value=self.anchor_age_ticks+tick-self.anchor_tick
        if for_creation and value>=24:
            raise ValueError('This proposal is outside the zero-to-five-moon creation range.')
        return Calendar(*divmod(value,4))

    def encode(self):
        return dict(schema=1,precision='moon',birth_moon=self.birth_moon,conception_moon=self.conception_moon,
            anchor_tick=self.anchor_tick,anchor_age_ticks=self.anchor_age_ticks)

    @classmethod
    def load(cls,data):
        if (not isinstance(data,dict) or set(data)!={'schema','precision','birth_moon','conception_moon','anchor_tick','anchor_age_ticks'}
                or type(data['schema']) is not int or data['schema']!=1 or data['precision']!='moon'):
            raise ValueError('Unsupported legacy kit chronology.')
        return cls(*(data[key] for key in ('birth_moon','conception_moon','anchor_tick','anchor_age_ticks')))

    def matches(self,operation):
        return (isinstance(operation,dict) and type(operation.get('birth_moon')) is int
            and type(operation.get('conception_moon')) is int
            and operation['birth_moon']==self.birth_moon and operation['conception_moon']==self.conception_moon)

    def dates(self):
        return f'Birth: Moon {self.birth_moon}. Conception: Moon {self.conception_moon}. Weeks unrecorded.'
