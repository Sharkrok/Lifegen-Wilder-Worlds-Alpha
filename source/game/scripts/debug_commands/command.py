from abc import ABC, abstractmethod
from typing import List


class Command(ABC):
    @property
    @abstractmethod
    def name(self):
        pass

    @property
    @abstractmethod
    def description(self):
        pass

    @property
    def usage(self):

        return ""

    def help(self):

        return self.description

    @property
    def aliases(self):

        return []

    @property
    def sub_commands(self):

        return []

    @property
    def bypass_conjoined_strings(self):

        return False

    @property
    def _aliases(self):
        return [self.name] + self.aliases

    @abstractmethod
    def callback(self, args: List[str]):
        pass
