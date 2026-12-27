"""What reaches the nursery when a patrol returns. Leave the source record intact."""
import re

from .hearing_jurisdiction import current_group
from .patrol_accounts import names, rescue, text
from .patrol_evidence import can_share, review

FIELD = "nursery_listeners"
OUTINGS = {"hunting", "training", "border", "med", "territory"}
# Older journal rows lost the weekly activity ID when the event was archived.
OLD_SUMMARY = re.compile(
    r"^[^.!?\n]+ leads (?:the (?:dawn|daytime|dusk|night) "
    r"(?:hunting (?:trip|practice)|border patrol|herb gathering|training)\b"
    r"|[^.!?\n]+ through [^.!?\n]+ at the training hollow\.)"
)


def _view_age(cat, age, when):
    """Six is the full report view. An early ceremony can unlock it sooner."""
    if not 4 <= age < 6:
        return age
    from integration.quarter_moon.apprenticeship import KEY

    history = getattr(getattr(cat, "history", None), "beginning", None)
    state = history.get(KEY) if isinstance(history, dict) else None
    row = state.get("appointment") if isinstance(state, dict) else None
    if not isinstance(row, dict) or not row.get("early") or row.get("role") != "warrior":
        return age
    if when is None:
        from .services import rank

        return 6 if rank(cat) == "apprentice" else age
    ceremony = row.get("requested_tick")
    return 6 if type(ceremony) is int and 0 <= ceremony <= when else age


def young(cat):
    return _view_age(cat, getattr(cat, "moons", 6), None) < 6


def remember(metadata, audience, owner):
    """Record age at delivery. A returning crew can reach more listeners next week."""
    for uid in audience:
        cat = owner.all_cats.get(uid)
        if cat is not None and young(cat):
            metadata.setdefault(FIELD, {}).setdefault(uid, cat.moons)


def listener_age(viewer, record):
    audience = record.get("patrol", {}).get("hub_report", {})
    ages = audience.get(FIELD, {}) if isinstance(audience, dict) else {}
    age = ages.get(str(viewer.ID)) if isinstance(ages, dict) else None
    # A negative age marks a kit who had not been born when the patrol left.
    if type(age) is int and age < 6:
        return _view_age(viewer, age, report_week(record)) if age >= 4 else age
    return _view_age(viewer, getattr(viewer, "moons", 6), None)


def duplicate(types, metadata, words):
    if "patrol" in types or metadata.get("ww_outing_kind") in OUTINGS:
        return True
    return ("misc" in types and "relation" in types and isinstance(words, str)
            and bool(OLD_SUMMARY.match(words)))


def danger(report):
    from .patrol_predators import PATROL_THREATS, DRIVEN_OFF, KILLED

    findings = PATROL_THREATS.get((report["patrol_id"], report["source_contract"]), ())
    if "public_outcome" in report:
        return None
    for animal, state in findings:
        if animal in ("fox", "badger", "dog", "wolf", "hawk", "eagle", "owl", "snake"):
            return animal, "gone" if state == KILLED else "chased" if state == DRIVEN_OFF else "nearby"
    return None


def subject(report):
    from .coastal_patrols import body_report

    if body_report(report) or report.get("fallen"):
        return "loss"
    if rescue(text(report)):
        return "newcomer"
    if danger(report):
        return "warning"
    gathered = report["effects"].get("gathered", {})
    if gathered.get("herbs"):
        return "leaves"
    if gathered.get("prey"):
        return "food"
    if report["patrol_id"].startswith("ww_mentor_"):
        return "training"
    for kind in ("training", "herb_gathering", "med", "border", "hunting"):
        if kind in report.get("patrol_types", ()):
            return "med" if kind == "herb_gathering" else kind
    return "patrol"


# The nursery can hear about a warning without learning who reported it or
# the identity of cats met in secret. Only name cats confirmed to be back.
# These are impressions, not additional events. Keep one per occasion and
# leave full reports on the original records for the cats who were there.
NEST_RETURNS = {
    "food": (
        "A mew comes from the entrance, muffled by a mouthful of something. A moment later, you smell warm blood.",
        "Something lands in the moss with a soft thump. Whiskers tickle your ear as a cat leans over you to eat.",
        "A feather sticks to your nose. You shake your head, and it sticks to the other side.",
        "A rich, warm smell fills the nest. Your belly gives a little squeeze and you nose about for milk.",
    ),
    "leaves": (
        "A bitter scent prickles your nose. You sneeze so hard you roll onto your back.",
        "A leaf brushes your cheek. For a moment you can smell it on the paw that tucks you back in.",
        "Stems rustle just outside the den. You sniff, sneeze, then sniff again.",
        "A cat ducks inside smelling of crushed leaves. You bury your nose in the moss until they go.",
    ),
    "warning": (
        "Paws pound across the clearing. The purr beneath your ear stops.",
        "A sharp yowl cuts through the den. A tail curls tight around you before you can squeak.",
        "Someone hisses at the entrance. You wriggle beneath a warm chin and stay very still.",
        "Voices rise outside. A tongue rasps over your head again and again, all the fur the wrong way.",
    ),
    "loss": (
        "A long, low cry reaches you through the brambles. You mew back. Nobody answers.",
        "The den goes still. You can feel a heartbeat fluttering fast against your cheek.",
        "Someone settles beside the nest. Each breath catches a little on the way out.",
        "A cat wails outside. The paws kneading the moss beside you go still.",
    ),
    "newcomer": (
        "A thin squeak comes from the entrance. You open your mouth to answer it.",
        "The nest dips. A little bundle of cold fur shivers against your side.",
        "There's a strange scent in the moss. You nudge it with your nose and something nudges back.",
        "A tiny paw presses into your belly. You squirm over to make room.",
    ),
    "training": (
        "A burst of laughter wakes you. Someone shushes the noisy cats outside.",
        "There's a scuffle, a thump, then two breathless voices talking over one another.",
        "A puff of dust drifts in on a warm breeze. Your nose wrinkles.",
        "Paws skid to a stop outside the den. A panting voice whispers, “Did I wake them?”",
    ),
    "patrol": (
        "The moss trembles under your chin. Lots of paws, then just one set, padding away.",
        "A draught slips through the brambles. You tuck your nose under the nearest warm paw.",
        "Voices drift past the nest. One sounds familiar enough to make you lift your head.",
        "The brambles rustle. For a moment the whole nest smells of damp earth and the world outside.",
    ),
}


def nest_words(topic, when):
    lines = NEST_RETURNS.get(topic, NEST_RETURNS["patrol"])
    return lines[when % len(lines)]


def report_week(record):
    for prefix in ("observed_", ""):
        moon, week = record.get(prefix + "moon"), record.get(prefix + "week")
        if type(moon) is int and type(week) is int and 0 <= week < 4:
            return moon * 4 + week
    tick = record["patrol"].get("hub_report", {}).get("delivered_tick")
    return max(0, tick - 1) if type(tick) is int else 0


GATHERING = (
    "The camp has been quiet for so long. Now it fills with voices, all at once. You squirm deeper into the nest.",
    "A tumble of voices wakes you. The cats who went to the Gathering are back. You try to pick out a voice you know.",
    "“All the Clans? Together?” you ask. “Just for tonight,” comes the sleepy answer. “At the full moon we put our claws away.”",
    "Everyone’s back from the Gathering. You want to know whether the other Clans have kits your age. How come they never get to come along?",
    "The cats coming back from the Gathering smell of so many strangers. You try to sort out where one scent ends and the next begins.",
    "You listen to the cats who went to the Gathering talking over one another. Next time, you might get to see it for yourself.",
)
RETURN_PREFIX = "The delegates return from the full-moon Gathering."


def age_at(viewer, clan, when):
    """Choose the nursery or full report view as of the news, even across a moon skip."""
    from integration.quarter_moon.clock import Calendar, WEEKS_PER_MOON

    moons = getattr(viewer, "moons", None)
    if type(moons) is int and moons < 0:
        return -1
    if type(moons) is not int or getattr(viewer, "dead", False):
        return 6
    if type(when) is not int or when < 0 or type(getattr(clan, "age", None)) is not int:
        return _view_age(viewer, moons, None)
    now = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)).tick
    age = Calendar.load(moons, getattr(viewer, "_ww_weekly_age", None)).tick
    then = (age - max(0, now - when)) // WEEKS_PER_MOON
    return _view_age(viewer, then, when)


def event_tick(event):
    from .event_records import ORIGIN, valid_origin

    meta = getattr(event, "_ww_event_unknown_fields", {}) or {}
    origin = getattr(event, "_ww_event_origin", meta.get(ORIGIN))
    if valid_origin(origin):
        return origin["tick"]
    return None


def journal_tick(row):
    moon, week = row.get("observed_moon"), row.get("observed_week")
    if type(moon) is int and type(week) is int and 0 <= week < 4:
        return moon * 4 + week
    return None


HERB_SCENTS = (
    "A sharp, leafy smell makes your nose twitch. You turn your face into the moss.",
    "A cat brushes past your nest. Something bitter clings to their fur. You sneeze.",
    "Someone’s chewing leaves nearby. You wriggle closer to the warm belly beside you.",
    "A paw, cool and smelling of crushed stems, slips past your ear. You twitch it away.",
)


def _impression(age, types, cats, viewer, text, *, gathering=False, when=None):
    """None keeps the original, an empty string means the kit wasn't there."""
    if age >= 6:
        return None
    if age < 0:
        return ""
    if str(viewer.ID) in cats or "alert" in types or "faith" in types:
        return None
    if gathering:
        return GATHERING[age]
    if "interaction" in types or "observed_change" in types:
        return ""
    if not cats:
        # Keep Clan-wide resource warnings and controls.
        return None
    if "ceremony" in types:
        if isinstance(text, str) and "final warrior assessment" in text:
            return ""
        if age == 0:
            return "A single voice carries across the clearing. Then the whole Clan calls out together. You feel it through the floor of the nest."
        if age == 1:
            return "The Clan is calling out a new name. You try to join in, but all that comes out is a squeak."
        return None
    if age == 0:
        if "birth_death" in types:
            return "A low murmur runs through the den. For a little while, every cat who passes your nest steps very softly."
        if "health" in types:
            return HERB_SCENTS[(when or 0) % len(HERB_SCENTS)]
        return ""
    return None


def event_view(event, game, seen, *, gathering=False):
    from copy import copy
    from .personal_feed import ATTENDANCE

    viewer = game.clan.your_cat
    when = event_tick(event)
    age = age_at(viewer, game.clan, when)
    fields = getattr(event, "_ww_event_unknown_fields", None) or {}
    if age < 6 and duplicate(event.types, fields, event.text):
        return None
    audience = fields.get(ATTENDANCE, event.cats_involved)
    words = _impression(age, event.types, audience, viewer, event.text,
                        gathering=gathering, when=when)
    if words is None:
        return event
    source = getattr(event, "_ww_returning_delegate", None) if gathering else None
    if source and words and 2 <= age < 6:
        name = source[1]
        words = {
            2: f"“All the Clans? Together?” you ask {name}. “Just for tonight. At the full moon we put our claws away.”",
            3: f"“Do the other Clans have kits my age?” you ask {name}. “They do. And I bet they’re asking why they can’t go to the Gathering, too.”",
            4: f"You sniff the strange scents clinging to {name}. “Did you sit next to all the Clans?” “It felt like it. I barely had room for my tail!”",
            5: f"“Could I sit with you at the Gathering when I’m an apprentice?” you ask {name}. “If we both get picked, save me a spot.”",
        }[age]
    if not words or (when, words) in seen:
        return None
    seen.add((when, words))
    view = copy(event)
    view.text, view.cat_dict = words, {}
    view.cats_involved = [source[0]] if source and 2 <= age < 6 else []
    # The Gathering tab retains the read key, but a kit cannot inspect the
    # attendance list or open patrol reports through a second set of controls.
    view._ww_event_unknown_fields = {}
    if hasattr(view, "gathering_report_id"):
        del view.gathering_report_id
    return view


def observation(report, age, *, when=0):
    topic = subject(report)
    party = [cat for cat in report["participants"] if cat["id"] in report["witnesses"]]
    if age < 1:
        return "In the nest", nest_words(topic, when), []
    if topic == "loss":
        return "Quiet voices", "The older cats stop talking as you come close. Someone has died.", []
    if not party:
        return None
    ids = [cat["id"] for cat in party]
    if age == 1:
        if topic == "food":
            return "A mouthful", "A delicious smell drifts in from the clearing. The hunters are back!", []
        if topic == "leaves":
            return "A ticklish nose", "The smell of crushed leaves tickles your nose. You sneeze into the moss.", []
        return "At the entrance", "You hear paws at the entrance. Every ear in the nursery turns that way.", []
    who = names(party)
    one = len(party) == 1
    back = "is" if one else "are"
    if topic == "newcomer":
        return "A new denmate", "A kit has come to live with you. You shuffle over to make room in the nest.", []
    if topic == "warning":
        animal, status = danger(report)
        warning = ("The patrol chased it away." if status == "chased" else
                   "That one can’t hurt a kit anymore." if status == "gone" else
                   "You decide to stay close to the nest.")
        return "A warning", f"You catch one word above the whispering. {animal.capitalize()}. {warning}", []
    if topic == "food":
        words = f"{who} {back} back with fresh-kill. Your belly rumbles before you can get a look at it."
    elif topic == "leaves":
        words = f"{who} brought back herbs. You wrinkle your nose. How can anything so bitter be good for you?"
    elif topic == "med":
        words = f"{who} went looking for herbs. You wonder which leaves go on sore paws."
    elif topic == "training":
        words = f"{who} went out to practice. You try a little pounce of your own on a scrap of moss."
    elif topic == "border":
        words = (
            f"{who} {back} back from the border. You put a paw in one of the tracks. "
            "You’ll have to grow a bit before it fits."
            if age < 4 else
            f"{who} {back} back from the border. You straighten your whiskers and walk "
            "across the clearing just the way you saw the patrol do it."
        )
    elif topic == "hunting":
        words = f"{who} went hunting. You keep an eye on the fresh-kill pile."
    else:
        words = f"{who} {back} back from patrol. You stretch up on tiptoe to see past the bigger cats."
    return "From the nursery", words, ids


def glimpse(record, viewer, clan):
    from .hub_reports import known

    age = listener_age(viewer, record)
    public = record.get("patrol", {}).get("public_report")
    if age < 0 or not isinstance(public, dict):
        return None
    try:
        review(public)
    except ValueError:
        return None
    if (not can_share(public) or not known(record, viewer)
            or str(public["group"]) != current_group(viewer, clan)):
        return None
    return observation(public, age, when=report_week(record))


DEPARTURES = "ww_nursery_departures"


def remember_departure(row, owner, game):
    from .childhood import present, young as in_nursery
    from .hearing_jurisdiction import official
    from .services import history_beginning

    kit = game.clan.your_cat
    if (not in_nursery(kit) or kit.moons < 2 or row.get("dispatch_viewer") != kit.ID
            or not row.get("week_end_crew") or row.get("status") != "completed"
            or row["kind"] not in ("border", "hunting")
            or row["group"] != current_group(kit, game.clan)):
        return
    crew = row["participants"]
    if not crew or kit.ID in crew or any(not row.get("names", {}).get(i) for i in crew):
        return
    history = history_beginning(kit)
    entries = history.setdefault(DEPARTURES, [])
    if not isinstance(entries, list) or any(
        not isinstance(item, dict) or item.get("tick") == row["tick"] for item in entries
    ):
        return
    party = {i: row["names"][i] for i in crew}
    who = names([{"name": name} for name in party.values()])
    deputy = official(owner, game.clan, row["group"], "deputy")
    if (deputy is not None and deputy.ID == row.get("decided_by")
            and deputy.ID not in party and present(deputy, owner, game)):
        party[deputy.ID] = str(deputy.name)
        words = (f"You listen for your name as {deputy.name} calls for {who}. "
                 "You know you’re too little to go. Still, you listen right to the end.")
    elif kit.moons == 2:
        words = f"You watch {who} leave camp. You can see the tip of a tail. Now even that’s gone."
    elif row["kind"] == "border":
        words = (f"You watch {who} head out to check the border. You try to follow, "
                 "but only as far as the entrance. You’ll have to imagine the rest.")
        if row.get("period") == "night":
            words = f"You watch {who} leave camp. How do you find the border in the dark?"
    else:
        words = (f"You creep after {who} on the way out to hunt. "
                 "You stop at the entrance. Someday you’ll get to take the next step.")
    entries.append(dict(tick=row["tick"], actor=kit.ID, activity=row["id"],
                        names=party, text=words))


def departures(viewer):
    history = getattr(getattr(viewer, "history", None), "beginning", None)
    entries = history.get(DEPARTURES) if isinstance(history, dict) else None
    if not isinstance(entries, list):
        return
    for item in entries:
        if (not isinstance(item, dict) or item.get("actor") != viewer.ID
                or type(item.get("tick")) is not int or item["tick"] < 0
                or not isinstance(item.get("activity"), str)
                or not isinstance(item.get("text"), str)
                or not isinstance(item.get("names"), dict)
                or not all(isinstance(i, str) and isinstance(name, str)
                           for i, name in item["names"].items())):
            continue
        yield dict(uid="departure|" + item["activity"], tick=item["tick"],
                   activity=item["activity"], title="Leaving camp", text=item["text"],
                   cats=list(item["names"]), names=dict(item["names"]), destination=None)


def hub(rows, game, *, memories=False):
    viewer = game.clan.your_cat
    records = game.clan._ww_journal.records
    result = list(departures(viewer)) if memories else []
    watched = {row["tick"] for row in result}
    seen = set()
    for row in rows:
        record = records.get(row["uid"], {})
        age = listener_age(viewer, record) if record else age_at(viewer, game.clan, row["tick"])
        if age >= 6:
            if not memories:
                result.append(row)
            continue
        warning = row["uid"].startswith("border-announcement|")
        if age < 0 or (not memories and not warning):
            continue
        if row["tick"] in watched and not record and row["uid"].startswith(("departure|", "weekly|")):
            continue
        if record:
            view = glimpse(record, viewer, game.clan)
        elif warning:
            voice, found, _ = row["text"].partition(" addresses the cats currently gathered in camp.")
            words = ("You hear the word ‘border’ over and over again." if age < 2 else
                     "Even if a rabbit runs across the border, you have to stop.")
            view = ("A warning", f"{voice} calls the Clan together. {words}" if found else words,
                    row["cats"][:1] if found else [])
        elif row["uid"].startswith("departure|") and age >= 2:
            # The departure note is already limited to the witnessed assignment.
            view = ("Leaving camp", row["text"], row["cats"])
        elif row["uid"].startswith("weekly|") and age >= 2:
            view = ("From the nursery", "You hear the older cats talking about an outing. You prick up your ears.", [])
        else:
            view = None
        if not view:
            continue
        title, words, ids = view
        key = (row["tick"], title, words)
        if key in seen:
            continue
        seen.add(key)
        item = dict(row, title=title, text=words, cats=ids, destination=None)
        if record and ids:
            party = record["patrol"]["public_report"]["participants"]
            item["names"] = {cat["id"]: cat["name"] for cat in party if cat["id"] in ids}
        result.append(item)
    result.sort(key=lambda row: row["tick"], reverse=True)
    return result


def journal(rows, game):
    """Keep the same perspective in the Journal, even after a change of MC."""
    viewer = game.clan.your_cat
    seen = set()
    from .social_news import journal_conversations
    from .relationship_accounts import account

    for row in journal_conversations(rows, game):
        types = row.get("types", ())
        if "relation" in types and row.get("category") == "Event":
            words = account(row.get("text"))
            if words != row.get("text"):
                row = dict(row, text=words)
        action = row.get("social_action")
        if isinstance(action, dict) and "ww_visit_actor" in action:
            if viewer is None or str(viewer.ID) != action["ww_visit_actor"]:
                continue
        if "faith" in types:
            reader = row.get("ww_faith_viewer", row.get("roles", {}).get("y_c"))
            if reader is None or str(reader) != str(getattr(viewer, "ID", None)):
                continue
        if "patrol_result" in types and viewer is not None:
            from .hub_reports import known, participated

            if not participated(row, viewer):
                continue
            patrol = row.get("patrol", {})
            if ("hub_report" in patrol or "public_report" in patrol) and not known(row, viewer):
                continue
            if listener_age(viewer, row) < 6:
                continue
        elif (young(viewer) or row.get("ww_nursery_viewer") is not None) and duplicate(
                types, row, row.get("text")):
            continue
        elif viewer is not None and (row.get("category") == "Event" or "observed_change" in types):
            when = journal_tick(row)
            age = age_at(viewer, game.clan, when)
            words = row.get("text")
            gathering = isinstance(words, str) and words.startswith(RETURN_PREFIX)
            if gathering and row.get("roles", {}).get("y_c") not in (None, str(viewer.ID)):
                continue
            if age < 6 and duplicate(types, row, words):
                continue
            audience = row.get("cats", ())
            if "ceremony" in types or "misc" in types:
                audience = row.get("ww_event_readers", audience)
            impression = _impression(age, types, audience, viewer, words,
                                     gathering=gathering, when=when)
            if impression is not None:
                if not impression or (when, impression) in seen:
                    continue
                seen.add((when, impression))
                row = dict(row, text=impression, cats=[], roles={}, actors={})
        yield row
