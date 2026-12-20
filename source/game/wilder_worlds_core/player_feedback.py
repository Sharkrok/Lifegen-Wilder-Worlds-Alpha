from dataclasses import dataclass


@dataclass(frozen=True)
class Feedback:
    summary: str
    details: str

    def text(self, *, expanded=False):

        return self.details if expanded else self.summary
