"""What reaches the nursery when a patrol returns. Leave the source record intact."""
import re

from .hearing_jurisdiction import current_group
from .patrol_accounts import names, rescue, text
from .patrol_evidence import can_share, review

FIELD = "nursery_listeners"
OUTINGS = {"hunting", "training", "border", "med", "territory"}
OLD_SUMMARY = re.compile(
    r"^[^.!?\n]+ leads (?:the (?:dawn|daytime|dusk|night) "
    r"(?:hunting (?:trip|practice)|border patrol|herb gathering|training)\b"
    r"|[^.!?\n]+ through [^.!?\n]+ at the training hollow\.)"
)


def young(cat):
    return getattr(cat, "moons", 6) < 6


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
    return age if type(age) is int and 0 <= age < 6 else getattr(viewer, "moons", 6)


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
        words = f"{who} went to check the border. You try to picture how far you’d have to walk to get there."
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


def hub(rows, game):
    viewer = game.clan.your_cat
    records = game.clan._ww_journal.records
    result, seen = [], set()
    for row in rows:
        record = records.get(row["uid"], {})
        age = listener_age(viewer, record)
        if age >= 6:
            result.append(row)
            continue
        if age < 0:
            continue
        if record:
            view = glimpse(record, viewer, game.clan)
        elif row["uid"].startswith("border-announcement|") and age >= 2:
            view = ("A warning", "You hear a warning about the border. Even if a rabbit runs across it, you have to stop.", [])
        elif row["uid"].startswith("departure|") and age >= 2:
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
        result.append(dict(row, title=title, text=words, cats=ids, destination=None))
    return result


def journal(rows, game):
    """Keep the same perspective in the Journal, even after a change of MC."""
    viewer = game.clan.your_cat
    seen = set()
    for row in rows:
        types = row.get("types", ())
        if "faith" in types:
            reader = row.get("ww_faith_viewer", row.get("roles", {}).get("y_c"))
            if reader is None or str(reader) != str(getattr(viewer, "ID", None)):
                continue
        if "patrol_result" in types and viewer is not None:
            from .hub_reports import known

            patrol = row.get("patrol", {})
            if ("hub_report" in patrol or "public_report" in patrol) and not known(row, viewer):
                continue
            if listener_age(viewer, row) < 6:
                view = glimpse(row, viewer, game.clan)
                if not view:
                    continue
                title, words, ids = view
                key = (row.get("moon"), row.get("week"), title, words)
                if key in seen:
                    continue
                seen.add(key)
                row = dict(row, category=title, text=words, cats=ids,
                           actors={uid: row.get("actors", {})[uid] for uid in ids if uid in row.get("actors", {})},
                           roles={})
        elif (young(viewer) or row.get("ww_nursery_viewer") is not None) and duplicate(
                types, row, row.get("text")):
            continue
        yield row
