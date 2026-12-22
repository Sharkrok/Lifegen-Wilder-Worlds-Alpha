from functools import cached_property

from dialogue.voices import confiding, disposition, temperament, upbringing

from . import camp_conflicts, social_news, weekly_weather
from .hearing_jurisdiction import current_group, shunned
from .home_stories import ORIGINAL, STORIES
from .kit_care import capable
from .monthly_flavor_resources import fingerprint
from .personal_history import witnesses
from .recovery_moments import contagious, meal, present


WEATHER = {107: "rain", 112: "cloud", 113: "fair", 124: "rain", 126: "fair"}
PRIVATE = (106, 116, 125, 131)
INTIMATE = (108, 114, 121, 122, 127, 130)
GAMES = (105, 111, 120, 124, 126, 129)


def scene(key, event, directory):
    if directory != "events/lifegen_events/moon_events/living/" or not key.startswith("crush"):
        return None
    number = key[5:]
    if number.isdecimal() and len(number) == 3:
        number = int(number)
        if number in ORIGINAL and fingerprint(event) == ORIGINAL[number]:
            return number
    return None


def reactions(player, moon):
    rows = (social_news.history(player) or {}).get("brook_life_events")
    if not isinstance(rows, list):
        return
    for row in reversed(rows):
        if not isinstance(row, dict) or row.get("kind") not in (
            "cross_clan_mate_reaction", "private_mate_reaction"
        ):
            continue
        when = row.get("moon")
        ids = row.get("involved")
        details = row.get("details")
        if (type(when) is not int or not 0 <= moon - when <= 1
                or not isinstance(ids, list) or len(ids) != 3 or player.ID not in ids[:2]
                or not isinstance(details, dict) or details.get("affair") is not True
                or not all(isinstance(i, str) for i in ids) or not set(ids[:2]).issubset(witnesses(row))):
            continue
        hurt, partner, _ = ids
        yield partner if hurt == player.ID else hurt, row


def aftermath(number, mate, hurt, outcome):
    if outcome == "welcome":
        if number != 123:
            return None
        if mate.ID == hurt:
            return "r_c:0 lifts a paw to let you into the nest. “I meant what I said. Just tell me next time. I’d rather hear it from you.”"
        return "“I thought you’d send me away,” r_c:0 murmurs. Your mate settles beside you, leaving you room to turn around."
    if number == 123:
        if mate.ID == hurt:
            if temperament(mate) == "blunt":
                return "“I said I wanted to sleep alone.” r_c:0 pushes your moss back across the den. “Did you think I’d forgotten already?”"
            return "You start to tuck fresh moss into the old nest. “Please don’t.” r_c:0 keeps looking down. “I can still smell the two of us in it.”"
        return "r_c:0 comes in with a mouthful of moss. For a heartbeat you expect it to land at your paws. Your mate starts a nest on the far side of the den."
    if number == 132:
        if mate.ID != hurt:
            return "“I should’ve told you about my other mate.” r_c:0 stops a tail-length away. “I know. I’m late saying it.”"
        if temperament(mate) == "quiet":
            return "“When you leave camp now, I wonder if you’re going to see your other mate.” r_c:0 swallows. “I never used to wonder.”"
        return "“How often did you go to see them while I was waiting up for you?” r_c:0 asks. “I want the truth this time.”"
    return None


class Month:
    def __init__(self, owner, game):
        self.owner = owner
        self.game = game
        self.player = game.clan.your_cat

    @cached_property
    def group(self):
        return current_group(self.player, self.game.clan)

    @cached_property
    def weather(self):
        return (weekly_weather.current(self.game, self.group) or {}).get("kind")

    @cached_property
    def hungry(self):
        return meal(self.owner, self.game, self.player)

    def here(self, cat):
        return (present(cat, self.owner, self.game) and not getattr(cat, "example", False)
                and current_group(cat, self.game.clan) == self.group
                and not (cat.illnesses and contagious(cat)))

    @cached_property
    def recent(self):
        known = {}
        for identifier, row in reactions(self.player, self.game.clan.age):
            if identifier not in self.partners or identifier in known:
                continue
            cat = self.owner.all_cats.get(identifier)
            records = (social_news.history(cat) or {}).get("brook_life_events")
            if isinstance(records, list) and row in records:
                known[identifier] = row
        return known

    @cached_property
    def arguments(self):
        accounts = (social_news.history(self.player) or {}).get(camp_conflicts.ACCOUNTS)
        if not isinstance(accounts, dict):
            return set()
        result = set()
        for uid, source in accounts.items():
            if camp_conflicts.confirmed(uid, source, self.owner, self.game):
                pair = source["participants"][1:]
                if self.player.ID in pair and social_news.tick(self.game) - source["tick"] <= 3:
                    result.update(pair)
        return result

    @cached_property
    def partners(self):
        player = self.player
        if not self.group or player.moons < 12 or not player.mate or not self.here(player):
            return {}
        partners = {}
        for identifier in player.mate:
            cat = self.owner.all_cats.get(identifier)
            if (cat is None or cat is player or cat.moons < 12 or player.ID not in cat.mate
                    or not self.here(cat) or shunned(cat, self.group)):
                continue
            partners[identifier] = cat
        return partners

    def line(self, number, cat):
        player = self.player
        if cat is None or self.partners.get(cat.ID) is not cat:
            return None
        recent = self.recent.get(cat.ID)
        cold = any(disposition(one, two) in ("hostile", "guarded")
                   for one, two in ((cat, player), (player, cat)))
        if recent:
            kind = recent["details"].get("reaction")
            if kind == "argument" or (kind == "welcome" and not cold and number == 123):
                return aftermath(number, cat, recent["involved"][0], kind)
        if cold:
            if number == 123:
                if disposition(cat, player) in ("hostile", "guarded"):
                    return "“I’d like to sit here by myself.” r_c:0’s tail curls tight around four paws."
                return "“Want company?” r_c:0 asks. You keep your eyes on the entrance until the pawsteps fade."
            return None
        if number == 132:
            if cat.ID in self.arguments:
                return "“I’m still cross with you,” r_c:0 says. “But I hate going to sleep mad. Can we talk about it?”"
            return None
        if number in PRIVATE and not confiding(cat, player):
            return None
        if number in INTIMATE and not (confiding(cat, player) and confiding(player, cat)):
            return None
        if number in WEATHER and self.weather != WEATHER[number]:
            return None
        if number in GAMES and not (capable(player) and capable(cat)):
            return None
        if number == 119 and not self.hungry:
            return None
        if number == 125 and upbringing(cat) == "kittypet":
            return "“My housefolk used to call me for supper by tapping my bowl.” r_c:0 flicks an ear. “I still wake up hungry if two stones knock together.”"
        if number == 109 and temperament(cat) == "wry":
            return "“Wait, wait.” r_c:0 lifts a paw. “If I wash this ear, will I miss the best part?”"
        return STORIES[number]

    def candidates(self, number):
        available = {identifier for identifier, cat in self.partners.items() if self.line(number, cat)}
        return lambda cat, alias: alias != "r_c:0" or cat.ID in available
