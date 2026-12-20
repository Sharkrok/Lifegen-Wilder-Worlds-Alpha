from functools import cached_property
from random import choice

from dialogue.voices import disposition, temperament, upbringing

from .hearing_jurisdiction import current_group, official, shunned
from .kit_care import capable
from .monthly_flavor_resources import fingerprint
from .nursery_camp import Guest
from .recovery_moments import contagious, meal, present
from .services import rank
from .shunned_stories import ORIGINAL, STORIES


def story(key, event, directory, player):
    if not key.startswith("shunned") or directory != "events/lifegen_events/moon_events/living/":
        return None
    source = "general" if key in ORIGINAL["general"] else rank(player)
    expected = ORIGINAL.get(source, {}).get(key)
    if expected and fingerprint(event) == expected:
        return STORIES[source][int(key[7:])]
    return None


def published_death(player, owner, game, group):
    from integration.core_features.murders import cases

    reports = getattr(player.history, "murder", None)
    for case in cases({player.ID: reports}, group=group):
        if (case.killer != player.ID or case.victim == player.ID or case.clan_knows is not True
                or case.moon is None or case.moon > game.clan.age):
            continue
        victim = owner.all_cats.get(case.victim)
        if victim is not None and victim.dead and not victim.faded:
            return victim
    return None


def spoke_before(player, cat):
    bond = player.relationships.get(cat.ID)
    return bool(bond and bond.like >= 20 and bond.log)


def pupil_of(pupil, mentor):
    return (rank(pupil).endswith("apprentice") and pupil.mentor == mentor.ID
            and pupil.ID in mentor.apprentice)


class Camp:
    def __init__(self, owner, game):
        self.owner = owner
        self.game = game
        self.player = game.clan.your_cat
        self.group = current_group(self.player, game.clan)

    @cached_property
    def victim(self):
        return published_death(self.player, self.owner, self.game, self.group)

    @cached_property
    def hungry(self):
        return meal(self.owner, self.game, self.player)

    def here(self, cat):
        return (cat is not None and not getattr(cat, "example", False)
                and current_group(cat, self.game.clan) == self.group
                and present(cat, self.owner, self.game))

    @cached_property
    def neighbors(self):
        return tuple(cat for cat in self.owner.all_cats.values()
                     if cat is not self.player and cat.moons > 0 and self.here(cat)
                     and not shunned(cat, self.group) and capable(cat)
                     and not (cat.illnesses and contagious(cat)))

    def fits(self, cat, role):
        player = self.player
        if role.startswith("unfriendly "):
            if disposition(cat, player) not in ("guarded", "hostile"):
                return False
            role = role.removeprefix("unfriendly ")
        if role == "friend":
            return spoke_before(player, cat)
        if role == "mentor":
            return pupil_of(player, cat)
        if role == "pupil":
            return pupil_of(cat, player)
        if role == "adult":
            return cat.moons >= 12
        if role == "accuser":
            return cat.moons >= 12 and disposition(cat, player) == "hostile"
        if role == "kitten":
            return rank(cat) == role and cat.moons < 6
        if role in ("leader", "deputy") and official(
                self.owner, self.game.clan, self.group, role) is not cat:
            return False
        return rank(cat) == role and cat.moons >= (6 if role == "apprentice" else 12)

    def draw(self, scene, chosen):
        player = self.player
        if (not self.group or chosen.get("y_c") is not player or player.moons < 1
                or not shunned(player, self.group) or not self.here(player)):
            return None
        if player.moons < 6:
            if rank(player) != "kitten" or not scene.kit:
                return None
            text = scene.kit
        else:
            text = scene.text
        if scene.need == "food" and not self.hungry:
            return None
        if not scene.role:
            return chosen, text, []
        if scene.role == "victim":
            if self.victim is None:
                return None
            return {**chosen, "r_c:0": self.victim}, text, []
        if scene.role == "accuser" and self.victim is None:
            return None
        if not capable(player) or (player.illnesses and contagious(player)):
            return None
        fixed = chosen.get("r_c:0")
        options = [cat for cat in self.neighbors if (fixed is None or fixed is cat)
                   and self.fits(cat, scene.role)]
        if not options:
            return None
        other = choice(options)
        cast = {**chosen, "r_c:0": other}
        if not scene.log:
            return cast, text, []
        text, entry = response(scene, player, other)
        return cast, text, [(entry, player, other)]


def response(scene, player, other):
    stance = disposition(other, player)
    if not scene.warm:
        return scene.text, Guest(scene.role, scene.log, ({"comfort": -2}, {}))
    if stance in ("guarded", "hostile"):
        words = scene.cold
        effects = ({"comfort": -2}, {})
    elif stance in ("friendly", "close", "devoted"):
        words = scene.warm
        effects = ({"comfort": 2}, {"trust": 1})
    else:
        words = scene.text
        effects = ({"comfort": 1}, {})
    if scene.role == "friend" and rank(player) == "kitten":
        if stance in ("guarded", "hostile"):
            words = ("“I kept your spot warm,” you tell r_c:0. “I didn’t ask you to.” "
                     "You spread your tail over the empty patch of moss.")
        elif stance in ("friendly", "close", "devoted"):
            words = ("“There’s still room,” you whisper. r_c:0 squeezes in beside you. "
                     "“Good. My paws were getting cold.”")
        else:
            words = scene.kit
    elif scene.role == "friend" and rank(player) != "elder":
        if stance in ("close", "devoted") and upbringing(other) == "kittypet":
            words = ("“I used to squeeze onto a windowsill with two other cats,” r_c:0 tells you. "
                     "“I think we can manage one patch of moss.”")
        elif stance == "guarded" and temperament(other) == "quiet":
            words = ("You offer r_c:0 a place beside you. “I can’t. Not yet.” "
                     "The last word is so quiet you almost miss it.")
        elif stance == "hostile" and temperament(other) == "blunt":
            words = "“I’d rather sleep in a bramble patch.” r_c:0 kicks the moss back at you."
    return words, Guest(scene.role, scene.log, effects)
