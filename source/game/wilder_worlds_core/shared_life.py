from functools import cached_property

from dialogue.voices import confiding, disposition, temperament, upbringing

from . import camp_conflicts, kit_care, player_crushes, social_news, weekly_weather
from .hearing_jurisdiction import current_group, official, shunned
from .monthly_flavor_resources import fingerprint
from .nursery_camp import Guest
from .recovery_moments import contagious, present
from .services import optional_callback, rank
from .shared_stories import LOGS, ORIGINAL, RANK_SCENES, REBUFF, STORIES, WARRIOR_OUTINGS


LIVING = "events/lifegen_events/moon_events/living/"
WEATHER = {1: "fair", 6: "rain", 7: "rain", 37: "cloud", 38: "fair", 39: "cloud",
           52: "fair", 53: "fair", 92: "fair", 93: "fair", 101: "fair"}
ACTIVE = {2, 4, 5, 9, 12, 16, 27, 31, 41, 44, 49, 51, 104}
COLD = {"hostile", "guarded"}
SPOKEN_TO = {8: (1,), 34: (0,), 42: (0,), 43: (1,), 44: (0,)}
TENSE = {37, 42, 58}


RANK_INDEX = {}
for tag, (digest, _, _) in RANK_SCENES.items():
    RANK_INDEX.setdefault(tag.split(".")[1], {})[digest] = tag


def scene(key, row, directory):
    if directory == LIVING and key in RANK_INDEX:
        tag = RANK_INDEX[key].get(fingerprint(row))
        if tag:
            return tag
    if directory == LIVING and key in WARRIOR_OUTINGS and fingerprint(row) == WARRIOR_OUTINGS[key][0]:
        return key
    if directory != LIVING or key not in ORIGINAL:
        return None
    number, signature = ORIGINAL[key]
    if key in player_crushes.NAMED_SCENES:
        cats = row.get("cats", {})
        part = cats.get("r_c:0", {})
        if player_crushes.CAST_KEY in part:
            clean = {k: v for k, v in part.items() if k != player_crushes.CAST_KEY}
            row = dict(row, cats={**cats, "r_c:0": clean})
    if fingerprint(row) == signature:
        return number
    return None


class Pool:
    def __init__(self, directory):
        self.directory = directory
        self.loaded = {}
        self.shared = {}

    def update(self, rows):
        for key, row in rows.items():
            old = self.loaded.get(key)
            if old is not None and old != row and scene(key, old, self.directory):
                self.shared[key] = old
            self.loaded[key] = row

    def items(self):
        yield from self.loaded.items()
        for key, row in self.shared.items():
            if self.loaded[key] != row:
                yield key, row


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
        return weekly_weather.current(self.game, self.group) or {}

    @cached_property
    def prey(self):
        from .medical_care import patient_scope

        with patient_scope(self.owner, self.game, self.player):
            pile = self.game.clan.freshkill_pile
            return pile.total_amount if pile is not None else 0

    @cached_property
    def reports(self):
        now = social_news.tick(self.game)
        return [fact for fact in social_news.report_facts(self.player, self.owner, self.game)
                if fact["origin"]["group"] == self.group and 0 <= now - fact["tick"] <= 1
                and fact["firsthand"] and self.player.ID in fact["witnesses"]]

    @cached_property
    def hunts(self):
        return [r for r in self.reports if r["firsthand"] and "hunting" in r["outing"]]

    @cached_property
    def arguments(self):
        sources = (social_news.history(self.player) or {}).get(camp_conflicts.ACCOUNTS)
        if not isinstance(sources, dict):
            return set()
        return {frozenset(row["participants"][1:]) for uid, row in sources.items()
                if camp_conflicts.confirmed(uid, row, self.owner, self.game)
                and social_news.tick(self.game) - row["tick"] <= 3}

    def here(self, cat):
        return (cat is not None and not getattr(cat, "example", False)
                and current_group(cat, self.game.clan) == self.group
                and present(cat, self.owner, self.game)
                and not (cat.illnesses and contagious(cat)))

    @cached_property
    def kits(self):
        return [c for c in self.owner.all_cats.values()
                if 0 < c.moons < 6 and self.here(c) and not shunned(c, self.group)]

    @cached_property
    def carers(self):
        return {c.ID for kit in self.kits for c in kit_care.direct_carers(kit, self.owner)}

    @cached_property
    def crushes(self):
        return set(player_crushes.selected(self.player, self.owner.all_cats))

    @cached_property
    def outings(self):
        journal = getattr(self.game.clan, "_ww_journal", None)
        result = []
        for fact in self.reports:
            if not fact["firsthand"]:
                continue
            entry = getattr(journal, "records", {}).get(fact["origin"].get("record"), {})
            report = entry.get("patrol", {}).get("public_report")
            if (report and self.player.ID in report["witnesses"]
                    and report.get("patrol_types") and report["path"] == "proceed"
                    and not report.get("fallen") and not report.get("coastal_body_recovery")
                    and not report["effects"].get("dead_cats") and not report["effects"].get("lost_cats")):
                result.append(report)
        return result

    def matches_outing(self, scene, companion=None):
        for report in self.outings:
            if companion and companion.ID not in report["witnesses"]:
                continue
            kinds = report["patrol_types"]
            gathered = report["effects"].get("gathered") or {}
            if scene in ("general7", "general8"):
                if "hunting" not in kinds or report.get("leader_id") != self.player.ID:
                    continue
                if scene == "general7":
                    if report.get("success") is not True or not gathered.get("prey"):
                        continue
                elif report.get("success") is not False:
                    continue
            if scene == "general13" and ("herb_gathering" not in kinds or not gathered.get("herbs")):
                continue
            if scene in ("general9", "general22", "brooding38", "stable58") and "border" not in kinds:
                continue
            if scene in ("general19", "general24", "general25", "general31", "general33", "rare68"):
                if len(report["witnesses"]) < 2:
                    continue
            return True
        return False

    @cached_property
    def departures(self):
        callback = optional_callback(self.game, "native.witnessed.departures")
        return tuple(callback(self.game)) if callback else ()

    @cached_property
    def speakers(self):
        from .personal_feed import conversations

        now = social_news.tick(self.game)
        return {row["cats"][0] for row in conversations(self.game, self.owner, now - 1, now - 1)
                if row["patrol"]}

    @cached_property
    def delegates(self):
        attendance = optional_callback(self.game, "gathering.flavor_attendance")
        if attendance is None:
            return {}
        rows = attendance().get(self.group, ())
        return {row["id"]: row["role"] for row in rows}

    def rank_scene(self, tag, cast):
        role, key = tag.split(".")
        actor = self.player
        if rank(actor) != role:
            return False
        if role in ("leader", "deputy") and official(
                self.owner, self.game.clan, self.group, role) is not actor:
            return False
        if role.endswith("apprentice"):
            mentor_slot = None
            if (key in ("general5", "general6", "general7", "general29", "assertive38")
                    or tag in ("apprentice.assertive35", "mediator apprentice.rare20")):
                mentor_slot = 0
            if key in ("upstanding57", "neurotic79", "neurotic14", "neurotic16", "neurotic28", "unabashed117"):
                mentor_slot = 1
            if mentor_slot in cast and cast[mentor_slot].ID != getattr(actor, "mentor", None):
                return False
        if tag in ("queen.general10", "queen.general13", "queen.general20"):
            return len(self.kits) >= 2
        if tag == "deputy.general1" and self.prey > 1:
            return False
        mode = RANK_SCENES[tag][1]
        if mode == "gathering":
            if self.delegates.get(actor.ID) != role:
                return False
            if tag == "mediator apprentice.rare20":
                return self.delegates.get(getattr(actor, "mentor", None)) == "mediator"
            return True
        if tag == "apprentice.general32" and 0 in cast and cast[0].moons < 2:
            return False
        if mode == "camp":
            return True
        if mode == "told":
            return cast[0].ID in self.speakers if 0 in cast else bool(self.speakers)
        if mode in ("dawn", "lead_dawn", "night", "sent_hunt", "sent_dusk", "watched_hunt"):
            return any(self.saw_departure(tag, row, cast) for row in self.departures)
        if mode in ("led_catch", "led_miss"):
            return self.matches_outing("general7" if mode == "led_catch" else "general8")
        companions = {cat.ID for cat in cast.values()}
        if tag in ("deputy.general13", "warrior.neurotic52"):
            companions.clear()
        if tag == "apprentice.upstanding57" and 0 in cast:
            companions.discard(cast[0].ID)
        for report in self.outings:
            crew = set(report["witnesses"])
            if actor.ID not in crew or not companions <= crew:
                continue
            kinds = report["patrol_types"]
            if mode == "company" and len(crew) > 1:
                return True
            if tag == "medicine cat apprentice.general12" and len(crew) < 2:
                continue
            if mode == "herbs" and "herb_gathering" in kinds:
                return True
            if mode == "fox_border" and "border" in kinds:
                from .nursery_patrols import danger

                if danger(report) == ("fox", "nearby"):
                    return True
            if mode == "border" and "border" in kinds:
                return True
            if mode == "deputy_led" and "border" in kinds:
                deputy = official(self.owner, self.game.clan, self.group, "deputy")
                if deputy and deputy.ID == report.get("leader_id") and deputy.ID in crew:
                    return True
            if "hunting" not in kinds:
                continue
            if mode == "lesson" and getattr(actor, "mentor", None) in crew:
                return True
            if mode == "hunt" or mode == "solo_hunt" and len(crew) == 1:
                return True
            if mode not in ("caught", "missed"):
                continue
            prey = (report.get("effects", {}).get("gathered") or {}).get("prey")
            if mode == "caught" and report.get("success") is True and prey:
                return True
            if mode == "missed" and report.get("success") is False and not prey:
                return True
        return False

    def saw_departure(self, tag, row, cast):
        mode = RANK_SCENES[tag][1]
        actor = self.player.ID
        crew = row["participants"]
        if mode in ("sent_hunt", "sent_dusk", "watched_hunt"):
            if actor in crew:
                return False
            if mode == "sent_dusk":
                if row["period"] != "dusk" or len(crew) < 2:
                    return False
            elif row["kind"] != "hunting":
                return False
            if 0 in cast and row["leader"] != cast[0].ID:
                return False
        else:
            if actor not in crew or row["period"] != ("night" if mode == "night" else "dawn"):
                return False
            if mode == "lead_dawn" and row["leader"] != actor:
                return False
            if tag in ("warrior.general2", "warrior.silly54"):
                return True
            if tag == "apprentice.general5" and (
                    not getattr(self.player, "mentor", None) or row["mentors"].get(actor) != self.player.mentor):
                return False
        return all(cat.ID in crew for cat in cast.values())

    def possible(self, n):
        actor = self.player
        if not self.group or actor.moons < 6 or not self.here(actor):
            return False
        if n in RANK_SCENES:
            return self.rank_scene(n, {})
        if n in WARRIOR_OUTINGS:
            if rank(actor) != "warrior" or not self.matches_outing(n):
                return False
            if n == "general19":
                return self.weather.get("kind") == "rain"
            if n in ("general24", "general33"):
                return self.weather.get("kind") == "fair"
            return True
        if n in ACTIVE and not kit_care.capable(actor):
            return False
        if n in WEATHER and self.weather.get("kind") != WEATHER[n]:
            return False
        if n == 51:
            return self.weather.get("wind") == "gusts"
        if n == 52:
            return self.weather.get("wind") == "breeze"
        if n in (36, 53, 92):
            return str(self.game.clan.current_season).lower() in ("newleaf", "greenleaf")
        if n == 50:
            return bool(getattr(getattr(actor, "pelt", None), "scars", ()))
        if n in (57, 98):
            return self.prey > 0
        if n == 58:
            return 0 < self.prey <= 1
        if n == 100:
            return bool(self.kits)
        if n in (10, 46):
            return any(r["warning_animal"] and r["warning_animal"][1] == "nearby"
                       and (n != 46 or r["warning_animal"][0] == "dog") for r in self.reports)
        if n == 102:
            return bool(self.hunts)
        return True

    def allowed(self, n, cat, slot):
        player = self.player
        if cat is player or not self.here(cat) or shunned(cat, self.group):
            return False
        if rank(cat) in ("leader", "deputy") and official(
                self.owner, self.game.clan, self.group, rank(cat)) is not cat:
            return False
        if n in RANK_SCENES:
            return self.rank_scene(n, {slot: cat})
        if n in WARRIOR_OUTINGS:
            if n in ("general13", "general24", "general31") and not self.matches_outing(n, cat):
                return False
            if n in ("general24", "general31", "general34"):
                return disposition(player, cat) not in COLD and disposition(cat, player) not in COLD
            return True
        if n in ACTIVE and not kit_care.capable(cat):
            return False
        if n in (4, 16) and cat.ID not in self.carers:
            return False
        if n == 4 and disposition(cat, player) not in ("friendly", "close", "devoted"):
            return False
        if n == 6 and not any(cat.ID in r["witnesses"] for r in self.reports):
            return False
        if n in (8, 43) and slot == 0:
            return frozenset((cat.ID, player.ID)) in self.arguments
        if n == 20 and not confiding(player, cat):
            return False
        if n == 42:
            if slot == 0:
                return disposition(cat, player) in COLD
            if slot == 1:
                return confiding(cat, player)
        if n >= 91:
            if (cat.ID not in self.crushes or cat.ID in player.mate or player.ID in cat.mate
                    or getattr(player.relationships.get(cat.ID), "romance", 0) < 15
                    or not player.is_potential_mate(cat, for_love_interest=True)):
                return False
            if n == 96 and not any(cat.ID in r["witnesses"] for r in self.hunts):
                return False
            if n == 99 and not confiding(player, cat):
                return False
        if n in (3, 14, 17, 18, 21, 22, 26, 33, 47):
            return True
        if n in (15, 25, 34, 40, 48, 56, 58, 91, 93, 97, 100, 102, 103):
            return True
        return not (disposition(player, cat) in COLD or disposition(cat, player) in COLD)

    def candidates(self, n):
        def eligible(cat, alias):
            return self.allowed(n, cat, int(alias[4:]))
        return eligible

    def draw(self, n, cast, specs):
        player = self.player
        if cast.get("y_c") is not player or not self.possible(n):
            return None
        parts = []
        for slot in range(len(specs) - 1):
            key = f"r_c:{slot}"
            cat = cast.get(key)
            if (not self.allowed(n, cat, slot)
                    or any(c.ID == cat.ID for c in parts)
                    or "rank" in specs[key] and rank(cat) not in specs[key]["rank"]):
                return None
            parts.append(cat)
        if n in RANK_SCENES:
            if not self.rank_scene(n, dict(enumerate(parts))):
                return None
            return rank_words(n, player, parts), []
        if n in WARRIOR_OUTINGS:
            return WARRIOR_OUTINGS[n][1], []
        if n == 6 and not any(all(c.ID in r["witnesses"] for c in parts) for r in self.reports):
            return None
        if n == 15 and (not confiding(parts[0], parts[1])
                        or disposition(parts[0], parts[2]) not in COLD):
            return None
        if n == 40 and frozenset(c.ID for c in parts) not in self.arguments:
            return None
        text = STORIES[n]
        if not parts:
            return text, []
        contact = parts[0]
        text, log = conversation(n, player, contact, text, LOGS.get(n))
        pairs = []
        if log:
            for i in SPOKEN_TO.get(n, range(len(parts))):
                guest = Guest("camp", log, ({}, {"like": -1}) if n in TENSE else ({"like": 1}, {"like": 1}))
                pairs.append((guest, player, parts[i]))
        return text, pairs


def rank_words(tag, player, parts):
    text = RANK_SCENES[tag][2]
    if not parts:
        return text
    speaker = parts[0]
    cold = disposition(speaker, player) in COLD
    if tag == "apprentice.general2":
        if cold:
            return "“I’ll hunt over there,” r_c:0 says when you suggest a contest. “You stay on this side.”"
        if disposition(player, speaker) in COLD:
            return "“Want to see who catches more?” r_c:0 whispers. You flick an ear. “I’d rather hunt.”"
    if tag == "apprentice.general4" and cold:
        return "“You can take the credit,” r_c:0 says as you head back with the catch. “You always do.”"
    if tag == "apprentice.assertive35":
        if cold:
            return "“Birds?” r_c:0 looks you over. “Try getting across the clearing without scaring one first.”"
        if confiding(speaker, player):
            return "“I’ll show you how I catch birds,” r_c:0 promises. “First, swear you’ll never tell anyone how long it took me to learn.”"
    if tag == "mediator apprentice.rare20":
        if cold:
            return "“Next time, let me do the talking.” r_c:0 strides ahead. You spend the walk back from the Gathering wishing you’d held your tongue."
        if confiding(speaker, player):
            return "“I made a worse mess of my first argument,” r_c:0 murmurs on the way back from the Gathering. “Want to hear?” You nod, relieved."
    if tag == "leader.neurotic23" and cold:
        return "“We could have finished that stretch of border in half the time,” r_c:0 mutters. You bite back the first answer that comes to mind."
    if tag == "warrior.general16" and cold:
        return "“I heard it the first time,” r_c:0 mutters. You let the apprentice stalk ahead on the hunt."
    if tag == "warrior.general28":
        if cold:
            return "“Spare me the one about the rabbit,” r_c:0 grumbles as you settle down. “I’ve heard it.”"
        if upbringing(speaker) == "kittypet":
            return "“My housefolk used to squeal when I brought a mouse to bed,” r_c:0 tells you. “So pleased with me, they were.”"
        if confiding(speaker, player):
            return "“That first mouse I caught?” r_c:0 leans closer. “I sat on it. Don’t tell the kits. They like the bit where I leap off the rock.”"
    if tag == "apprentice.general5":
        if cold:
            return "“Last again.” r_c:0 turns away before you can explain. “Keep up.”"
        if upbringing(speaker) == "kittypet":
            return "“Even my housefolk got up earlier than this,” r_c:0 tells you. “And they needed a little box to screech at them first.”"
    if tag == "apprentice.general29":
        if cold:
            text += " “Do you want to warn the birds too?”"
        elif temperament(speaker) == "quiet":
            text += " Without a word, r_c:0 shows you where to put your paw."
        else:
            text += " “You should’ve heard the branch I broke on my first hunt.”"
    if tag == "apprentice.assertive38" and cold:
        return "“I could drive it toward you,” you whisper. “Or you could stay where I put you,” r_c:0 whispers back."
    if tag == "deputy.general6" and cold:
        return "“About that patrol you told me about…” r_c:0 cuts you off. “I’ve told you all I know.”"
    if tag == "deputy.general15" and cold:
        return "“I’ll see to the evening patrols if you can’t manage it,” r_c:0 offers. You know better than to take the bait."
    return text


def conversation(n, player, cat, text, log):
    stance = disposition(cat, player)
    style = temperament(cat)
    if stance in COLD:
        if n in (3, 14, 17, 18, 21, 22, 26, 33, 47):
            return REBUFF[n], None
        if n == 103:
            return "You smile at r_c:0 across the clearing. Your crush looks straight through you.", None
    if n == 3 and style == "wry":
        text = "“Back for another story?” r_c:0 makes room. “Good. I’ve remembered a much better ending.”"
    if n == 14 and not confiding(cat, player):
        return "“Have I heard anything interesting?” r_c:0 glances at you. “Of course I have.” That’s all you get.", None
    if n == 17:
        if upbringing(player) == "kittypet":
            text = "“Did you really sleep with your Twolegs?” r_c:0 asks. “Sometimes. They took up most of the bed.”"
        elif upbringing(cat) == "kittypet":
            text = "“My housefolk let me sleep on the bed,” r_c:0 tells you. “I had a pillow all to myself.”"
    if n == 22:
        if not confiding(cat, player):
            text += " “Maybe another time.”"
        elif style == "blunt":
            text += " “I’m meant to know what to do. Half the time I’m guessing.”"
        else:
            text += " “Some nights I miss sharing a den. It’s so quiet in mine.”"
    if n == 33 and style == "quiet":
        text = "“Sorry.” r_c:0 nudges you awake. “You were kicking me in your sleep.”"
    if n == 104 and stance not in ("friendly", "close", "devoted"):
        return "“Want to walk with me?” you ask r_c:0. “Maybe later.” You wait a moment, hoping for a little more.", None
    return text, log
