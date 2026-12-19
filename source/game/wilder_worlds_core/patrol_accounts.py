from copy import deepcopy
from hashlib import sha256
import json
import re

FIELD = "reported_account"
SECOND_PERSON = re.compile(r"\b(?:you|your|yours|yourself|yourselves)\b", re.I)


def seal(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def define(raw, text, participants, actors):

    value = dict(
        schema=1,
        source_contract=sha256(raw.encode()).hexdigest(),
        text=text,
        participants=list(participants),
        actors=list(actors),
    )
    value["contract"] = seal(value)
    if not valid(value):
        raise ValueError("The authored patrol account needs review.")
    return value


def valid(value):
    if (
        not isinstance(value, dict)
        or set(value)
        != {"schema", "source_contract", "text", "participants", "actors", "contract"}
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("source_contract"), str)
        or re.fullmatch("[0-9a-f]{64}", value["source_contract"]) is None
        or not isinstance(value.get("text"), str)
        or not value["text"].strip()
    ):
        return False
    for key in ("participants", "actors"):
        rows = value.get(key)
        if (
            not isinstance(rows, list)
            or not rows
            or any(not isinstance(i, str) or not i for i in rows)
            or len(rows) != len(set(rows))
        ):
            return False
    return set(value["actors"]) <= set(value["participants"]) and value.get(
        "contract"
    ) == seal({key: item for key, item in value.items() if key != "contract"})


def matches(account, report):
    return (
        valid(account)
        and account["source_contract"] == report.get("source_contract")
        and account["participants"]
        == [cat["id"] for cat in report.get("participants", ())]
    )


def project(patrol, report):
    definitions = getattr(patrol.patrol_event, "_ww_public_accounts", None)
    if definitions is None:
        return
    if not isinstance(definitions, dict):
        raise ValueError("The patrol accounts need review.")
    account = definitions.get(report["source_contract"])
    if not matches(account, report):
        raise ValueError(
            "The public account does not match the witnessed patrol and its participants."
        )
    report[FIELD] = deepcopy(account)


def names(party):
    values = [cat["name"] for cat in party]
    return (
        values[0] if len(values) == 1 else ", ".join(values[:-1]) + " and " + values[-1]
    )


def text(report):
    from . import border_accounts

    border = border_accounts.account(report)
    if border:
        return border[1]
    if report.get("public_outcome"):
        return report["public_outcome"]
    account = report.get(FIELD)
    if account is not None:
        if not matches(account, report):
            raise ValueError("The saved public patrol account needs review.")
        return account["text"]
    original = report["outcome"]
    if SECOND_PERSON.search(original) is None:
        return original

    kinds = report.get("patrol_types", ())
    purpose = (
        "herb-gathering"
        if any(kind in ("med", "herb_gathering") for kind in kinds)
        else "training"
        if "training" in kinds
        else "hunting"
        if "hunting" in kinds
        else "border"
        if "border" in kinds
        else "Clan"
    )
    summary = (
        "The "
        + purpose
        + " outing at "
        + report["territory"]
        + " involved "
        + names(report["participants"])
        + "."
    )
    if report["path"] == "decline":
        summary += " The group chose not to attempt the encounter."
    elif report["success"] is True:
        summary += " The patrol reported a successful outcome."
    elif report["success"] is False:
        summary += " The patrol reported that the attempt did not go as planned."
    return summary


_RESCUE = re.compile(
    r"([^.]+?) carries the kit back to camp\. The medicine den nurses the kit back "
    r"to health, and the Clan makes room in the nursery\. Their name is ([^.]+)\."
)


def rescue(account):
    match = _RESCUE.match(account)
    return match.groups() if match else None


def spoken(fact, speaker, listener, owner=None):
    """Give the story and a separate answer to a question about its source."""
    from dialogue.voices import disposition, temperament, upbringing

    account = fact["account"]
    chain = fact.get("chain", ())
    source = fact.get("source_text", "")
    direct = fact.get("firsthand") and not chain
    bond = disposition(speaker, listener)
    close = bond in ("close", "devoted")
    guarded = bond in ("guarded", "hostile")
    voice = temperament(speaker)
    home = upbringing(speaker)
    if chain:
        teller = getattr(owner, "all_cats", {}).get(chain[-1])
        if teller is not None:
            name = str(teller.name)
        else:
            name, sep, _ = fact["statement"].partition(" told me what happened. ")
            if not sep:
                name = ""
        lead = "Word gets around." if guarded else "I wasn’t out there myself."
        question = "Who told you?"
        answer = (f"{name} did." if name else source)
        if name and source == f"{name} was on that patrol.":
            answer = f"{name} did. They went along."
    elif direct:
        lead = ("You’ll want to hear this." if close and voice == "blunt" else
                "I’ve been looking for you." if close else
                "All right. Once." if guarded else "Just got back from patrol.")
        question = "Where did you go?"
        prefix = "I was on that patrol in "
        answer = source.removeprefix(prefix)
        if not source.startswith(prefix):
            question, answer = "Did anyone see it happen?", source
    else:
        lead = ("I kept an ear out for you." if close else
                "I’ll tell you what I heard." if not guarded else "Only heard a little.")
        question = "Were you there?"
        answer = "No. I heard it from the patrol when they got back."
    if source.startswith("The death was reported"):
        return account, "Did anyone see who did it?", "No one’s been able to say who did it."

    found = rescue(account)
    if found:
        rescuer, kit = found
        if direct:
            brought = ("We brought the little one home from patrol." if str(getattr(speaker, "name", "")) == rescuer
                       else f"{rescuer} carried the little one back with us.")
        elif chain:
            brought = f"I heard {rescuer} carried the little one home."
        else:
            brought = f"The patrol said {rescuer} carried the little one home."
            answer = "No. I heard about it when they got back."
        if guarded:
            ending = "Give the little one room."
        elif close and home == "kittypet":
            ending = "If I had my old blanket, I’d tuck you both into it." if getattr(listener, "moons", 12) < 6 else "I wish I still had my old blanket. It’d make a lovely nest."
        elif close and home in ("loner", "rogue"):
            ending = "I remember my first night with a roof of thorns over my head. I hardly slept."
        elif close and voice == "wry" and getattr(listener, "moons", 12) < 6:
            ending = "Think you can teach our new denmate to pounce on a tail? Somebody else’s, please."
        else:
            ending = "The medicine cats got the little one back on their paws."
        return f"The new kit’s called {kit}. {brought} {ending}", question, answer
    return f"{lead} {account}", question, answer


def for_kit(fact, speaker, listener, owner=None):
    """A kit can hear a small part of the story. Never read the patrol log aloud."""
    from dialogue.voices import disposition, temperament, upbringing

    bond = disposition(speaker, listener)
    close = bond in ("close", "devoted")
    guarded = bond in ("guarded", "hostile")
    voice = temperament(speaker)
    direct = fact.get("firsthand") and not fact.get("chain")
    account = fact.get("account", "")
    if rescue(account):
        words, _, _ = spoken(fact, speaker, listener, owner)
        return words, "Can we play together?", (
            "Let the little one sleep." if guarded else
            "When you’re both ready. And no pouncing on sleeping kits. That goes for me, too." if close
            else "Give our new denmate a little time to settle in first."
        )
    if fact.get("source_text", "").startswith("The death was reported"):
        return ("They found a cat who’d died. That’s why it’s so quiet.",
                "Can I sit with you?", "Of course. Come here." if not guarded else "There’s room beside me.")
    party = "We" if direct else "The patrol"
    if fact.get("topic") == "border_report":
        return ("A rabbit can hop over the border whenever it likes. We can’t.",
                "Why can’t we follow it?",
                "Because the cats on the other side need to eat too. Their kits get hungry just like you.")
    if fact.get("nursery_topic") == "loss":
        return ("Someone died out there. That’s why the grown cats are so quiet.",
                "Can I stay here?", "Of course. Tuck your paws under mine." if close else "You can sit here.")
    warning = fact.get("warning_animal")
    if warning:
        animal, state = warning
        if state == "chased":
            words = f"{party} chased a {animal} away."
        elif state == "gone":
            words = f"There was a {animal} out there. It can’t hurt anyone now."
        else:
            words = f"The patrol brought back a warning about a {animal}."
        if animal in ("hawk", "owl", "eagle"):
            words = words.replace("a eagle", "an eagle").replace("a owl", "an owl")
            return (words, "Can it see me in here?", "The roof hides you. Stay under cover and call for a grown cat.")
        return (words, "What if it comes here?" if state != "gone" else "What if there’s another one?",
                "Stay in the nursery. I’ll come and find you." if close else "Call out and stay inside. Let the warriors look.")
    if fact.get("nursery_topic") == "food":
        return (f"{party} brought home fresh-kill. I can hear your belly all the way over here.",
                "Was I that loud?", "Louder than a monster on the road!" if close and voice == "wry" else "Only a little. Come and have a bite.")
    if fact.get("nursery_topic") == "leaves":
        return (f"{party} brought some leaves home for the medicine den.",
                "Can I help?", "You can help by keeping those little paws off the piles. It takes ages to sort them.")

    if re.search(r"\bfox(?:es)?\b", account, re.I):
        if re.search(r"\b(?:drove|chased) (?:a |the )?fox (?:away|off)\b", account, re.I):
            lead = f"{party} chased a fox away."
        else:
            lead = "Let me tell you about foxes."
        return (lead + " Picture a warrior with every hair standing on end. A fox can be bigger than that.",
                "Even bigger than you?", "Even bigger than me. If one ever comes near camp, stay in the nursery.")
    kinds = fact.get("outing", ())
    if "training" in kinds:
        return (f"{party} went out to practice. Even warriors miss a pounce sometimes.",
                "Can I try?", "Try landing without waking the whole den." if guarded else
                "Crouch down. Tuck your tail in. Now see if you can catch mine!")
    if "med" in kinds or "herb_gathering" in kinds:
        return (f"{party} went looking for herbs. Some leaves can help a sore paw feel better.",
                "Can I pick some?", "Ask a medicine cat to show you first. Two leaves can look alike and one can make you sick.")
    if "border" in kinds:
        return (f"{party} went to check the edge of our territory. That’s where our land ends.",
                "Is there a wall?", "No fence like the one round my old garden. Cats leave their scent there." if upbringing(speaker) == "kittypet"
                else "No. We leave our scent there so the other Clans know where to stop.")
    if "hunting" in kinds:
        return (f"{party} went hunting. It takes a lot of little mice to feed a whole Clan.",
                "Could I catch one?", "Let’s see you creep up on my tail first." if close else "When you’re an apprentice, you’ll learn how.")
    if guarded:
        return "They’re back. Keep out from under their paws.", "Why?", "They need room to get through."
    if close and voice == "wry":
        return "Want to know what a patrol does? First we check our tails for kits.", "What if you find one?", "Then I have to do this. Got you!"
    return ("A patrol’s a few cats who go out together. It’s easier to look after each other that way.",
            "Can I go too?", "When you’re six moons old. For now, will you keep watch over this nest for me?")
