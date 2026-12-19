"""Keep the short account and its optional explanation together.

The caller prepares both strings from the same preview or committed result.
Choosing the longer account only changes what is displayed; it does not run
the action again. UI builders remain responsible for escaping character names
and excluding facts the player has not learned.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Feedback:
    summary: str
    details: str

    def text(self, *, expanded=False):
        """Select a display layer without changing the result behind it."""
        return self.details if expanded else self.summary
