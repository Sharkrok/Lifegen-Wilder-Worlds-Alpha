from dataclasses import dataclass, replace
from fractions import Fraction
from .clock import integer
from .health import ILLNESSES, INJURIES, SEVERITIES

ORDINARY_MINOR_ILLNESSES = frozenset(
    ("running nose", "whitecough", "stomachache", "diarrhea")
)


@dataclass(frozen=True)
class Recovery:
    kind: str
    name: str
    severity: str
    onset: int
    last_tick: int
    quantile: int
    progress: Fraction = Fraction(0)

    def __post_init__(self):
        if self.kind not in ("illness", "injury"):
            raise ValueError("Unknown condition kind")
        if self.name not in self.catalog:
            raise ValueError("Unreviewed condition: " + self.name)
        if self.severity not in SEVERITIES:
            raise ValueError("Unknown condition severity")
        integer(self.onset, "onset tick")
        integer(self.last_tick, "last processed tick")
        integer(self.quantile, "recorded duration quantile")
        if self.last_tick < self.onset or self.quantile > 65535:
            raise ValueError("Invalid recovery ordering or quantile")
        if not isinstance(self.progress, Fraction) or not 0 <= self.progress <= 1:
            raise ValueError("Invalid recovery progress")

    @property
    def catalog(self):
        return ILLNESSES if self.kind == "illness" else INJURIES

    def duration(self, supported):
        bounds = self.catalog[self.name].weeks(self.severity, supported=supported)
        if bounds is None:
            return None
        low, high = bounds
        return low + min(high - low, (self.quantile * (high - low + 1)) // 65536)

    def advance(self, tick, *, supported, complication=False, care_units=0):
        integer(tick, "health tick")
        integer(care_units, "weekly recovery care")
        if tick != self.last_tick + 1:
            raise ValueError("Health must advance exactly once per weekly step")
        if type(complication) is not bool:
            raise ValueError("Invalid complication state")
        duration = self.duration(supported)
        progress = self.progress
        gestation = self.catalog[self.name].mode == "gestation"
        if duration is not None and (gestation or not complication):
            bonus = 0 if gestation else care_units
            progress = min(Fraction(1), progress + Fraction(10 + bonus, 10 * duration))

            if (
                not complication
                and self.kind == "illness"
                and self.severity == "minor"
                and self.name in ORDINARY_MINOR_ILLNESSES
                and care_units >= 2
            ):
                progress = Fraction(1)
        return replace(self, last_tick=tick, progress=progress)

    @property
    def complete(self):
        return self.progress == 1

    @property
    def recovered(self):
        return (
            self.complete
            and self.catalog[self.name].mode != "gestation"
            and (self.duration(True) is not None or self.duration(False) is not None)
        )

    def encode(self):
        return dict(
            schema=1,
            kind=self.kind,
            name=self.name,
            severity=self.severity,
            onset=self.onset,
            last_tick=self.last_tick,
            quantile=self.quantile,
            progress=[self.progress.numerator, self.progress.denominator],
        )

    @classmethod
    def load(cls, data):
        keys = {
            "schema",
            "kind",
            "name",
            "severity",
            "onset",
            "last_tick",
            "quantile",
            "progress",
        }
        if (
            not isinstance(data, dict)
            or set(data) != keys
            or type(data["schema"]) is not int
            or data["schema"] != 1
        ):
            raise ValueError("Unknown weekly condition schema")
        value = data["progress"]
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError("Invalid recovery fraction")
        integer(value[0], "healing numerator")
        integer(value[1], "healing denominator", 1)
        return cls(
            *(
                data[k]
                for k in ("kind", "name", "severity", "onset", "last_tick", "quantile")
            ),
            Fraction(*value),
        )
