import re

from .social_residence import MOVING_ON


_ARGUMENT = re.compile(
    r'(?P<mates>[^<.!?,:“”"\n]+? and [^<.!?,:“”"\n]+?) have been arguing with each other [^<.!?\n]+\. '
    r"[^<.!?\n]+Clan is secretly relieved when they announce that they(?:'|’|&#x27;)re no longer mates\."
    r"(?=$|<br>|\s+-\s+)"
)
_LETTING_GO = re.compile(r"[^<.!?\n]+ will always love (?P<mate>[^<.!?\n]+), but has decided to move on\.")


def decision_owner(types, text, roles):
    if MOVING_ON not in types and not (
        "relation" in types and isinstance(text, str) and _LETTING_GO.fullmatch(text)
    ):
        return None
    first, second = roles.get("m_c"), roles.get("r_c")
    actor = getattr(first, "ID", first)
    partner = getattr(second, "ID", second)
    if not actor or not partner or actor == partner:
        return ""
    return str(actor)


# Only change the displayed account. The original names and wording identify
# shared history entries and determine who can see private thoughts.
_ACTIONS = {
    "is": "are", "was": "were", "has": "have", "does": "do", "doesn’t": "don’t",
    "doesn't": "don't", "tries": "try", "watches": "watch", "catches": "catch",
    "goes": "go", "offers": "offer", "notices": "notice", "thinks": "think",
    "starts": "start", "guides": "guide", "checks": "check", "helps": "help",
    "sees": "see", "compliments": "compliment", "reassures": "reassure",
    "finds": "find", "digs": "dig", "asks": "ask", "tells": "tell", "says": "say",
    "takes": "take", "picks": "pick", "makes": "make", "shares": "share",
    "feels": "feel", "laughs": "laugh", "sits": "sit", "gives": "give",
    "brings": "bring", "spends": "spend", "visits": "visit", "smiles": "smile",
    "walks": "walk", "chats": "chat", "wants": "want", "decides": "decide",
    "vents": "vent", "praises": "praise", "thanks": "thank", "greets": "greet",
    "looks": "look", "hears": "hear", "learns": "learn", "remembers": "remember",
    "carries": "carry", "worries": "worry", "cries": "cry", "quizzes": "quiz",
    "isn't": "aren't", "isn’t": "aren’t", "wasn't": "weren't", "wasn’t": "weren’t",
}
# Restrict inflections to actions used by the interaction templates. For
# instance, the word following the player's name can also be a noun.
_ACTIONS.update({verb + "es": verb for verb in (
    "brush confess crash discuss fix flinch guess hiss mess punish relax snitch "
    "squash teach wish witness"
).split()})
_ACTIONS.update({verb + "s": verb for verb in (
    "accuse acknowledge act admire admit agree answer apologize appoint appreciate argue associate "
    "assume avoid back bask bat beg believe bestow bicker blackmail blurt bristle bump call calm "
    "challenge charm cheer chomp chuckle claim clear come comfort complain confide confuse consider "
    "convince cower daydream debate decorate defend depend destroy dispel distract divide doubt draw "
    "dream drop eat enforce enlist enjoy ensnare explain fall follow forget get giggle grind grin "
    "growl grumble hate heckle hide hope hum hurt ignore imagine include insist insult interrupt "
    "invite join jump keep know leave let lift like listen lose meow mention mew mimic misinterpret "
    "mock motivate move nod nudge nuzzle observe offend overhear overthink panic plan play plead "
    "point pose pray preen pretend prevent promise protect puff purr put quiet race realize reconsider "
    "recruit refuse reject remind respect reveal roll run save scoff scold seem seethe send settle "
    "shift shiver shoo show shudder side sigh skip smack smell snap snarl sneak snicker soothe stand "
    "stare stay stick stiffen stop strive strut struggle stumble sulk surprise suspect swap swear "
    "talk tease tend threaten train trip trust turn urge use value volunteer wail wake warn wave "
    "whine win wonder work yawn"
).split()})


def interaction_view(text, event, viewer, owner):
    if not isinstance(text, str):
        return text
    name = str(getattr(viewer, "name", ""))
    if not name or name not in text or "<" in text or ">" in text:
        return text
    cast = {str(c.ID): c for c in (getattr(event, "cat_dict", {}) or {}).values()
            if hasattr(c, "ID")}
    for key in event.cats_involved or ():
        if str(key) not in cast:
            cast[str(key)] = getattr(owner, "all_cats", {}).get(key)
    if str(viewer.ID) not in cast or any(
        not cat or str(getattr(cat, "name", "")) == name
        for key, cat in cast.items() if key != str(viewer.ID)
    ):
        return text

    if any(c in text for c in '“”"'):
        # Leave quotations alone. This exchange has a fixed spoken opening
        # followed by narration from the point of view of either participant.
        if "interaction" in event.types and text.startswith("“Shh!” ") and len(cast) == 2:
            other = next(str(getattr(c, "name", "")) for key, c in cast.items() if key != str(viewer.ID))
            if not other:
                return text
            for lead, account in ((f"{name} nudges {other}", f"You nudge {other}"),
                                  (f"{other} nudges {name}", f"{other} nudges you")):
                line = f"“Shh!” {lead}. One look at each other and they’re both howling with laughter again."
                if text.startswith(line):
                    return (f"“Shh!” {account}. You catch each other’s eye and burst out laughing again."
                            + text[len(line):])
        return text

    if "interaction" not in event.types:
        if "ceremony" in event.types and text.startswith(f"At {name}'s "):
            gift = re.fullmatch(
                r"At .+?'s (warrior naming ceremony|Dark Forest graduation), (.+?) gives their former "
                r"apprentice (.+?), chosen to honor (.+?)\. The gift is placed in their inventory\.", text
            )
            if gift:
                occasion, mentor, item, reason = gift.groups()
                return (f"At your {occasion}, {mentor} gives you {item} to honor {reason}. "
                        "You can find it in your wardrobe.")
        if "relation" in event.types and text.startswith(name + " "):
            rest = text[len(name) + 1:]
            loss = re.fullmatch(r"always considered (.+?) a force for good in (.+?)\. What will their collective future look like without .+\?", rest)
            if loss and "birth_death" in event.types:
                return (f"You always thought {loss[1]} brought out the best in {loss[2]}. "
                        f"It’s hard to picture the Clan’s future without {loss[1]}.")
            rejection = re.fullmatch(r"confessed to (.+?)\. Everyone tiptoes around .+? processes the rejection\.", rest)
            if rejection:
                return (f"You told {rejection[1]} how you felt. They didn’t feel the same way. "
                        "Now every conversation seems to go quiet when you come near.")
        return text

    def address(match):
        start = match.start() == 0 or text[:match.start()].endswith((". ", "! ", "? "))
        if match["possessive"]:
            return "Your" if start else "your"
        word = match["next"]
        pronoun = "You" if start else "you"
        if not word:
            return pronoun
        if word in _ACTIONS:
            return pronoun + " " + (match["adverb"] or "") + _ACTIONS[word]
        if start and word.endswith("s") and word not in ("as", "always", "sometimes"):
            return match[0]
        return pronoun + " " + (match["adverb"] or "") + word

    pattern = (rf"(?<!\w){re.escape(name)}(?!\w)(?:(?P<possessive>['’]s\b)| "
               r"(?P<adverb>(?:always|often|sometimes|never|playfully|gently|hesitantly|guiltily|"
               r"accidentally|quickly|calmly|really|immediately|publicly|reluctantly) )?(?P<next>[\w’']+))?")
    scene = re.sub(pattern, address, text)
    if scene == text:
        return text
    scene = scene.replace("suggests that putting in more effort into your training would be beneficial for you.",
                          "thinks you could put a little more effort into your training.")
    scene = re.sub(r"(You always go to .+? first) when (?:he|she|they) needs? advice", r"\1 when you need advice", scene)
    scene = re.sub(r"stole your catch right out from under (?:his|her|their) claws\b",
                   "snatched your catch right out from under your claws", scene)
    scene = re.sub(r"You won't back down when defending (.+?) on something\.",
                   r"You stick up for \1, even when the others argue.", scene)
    scene = scene.replace("won't back down when defending you on something.",
                          "stands up for you and won’t back down.")
    scene = re.sub(r"^You wonder what (?:he|she|they) did to make (.+?) so rude towards (?:him|her|them) today\.",
                   r"You wonder what you did to put \1 in such a foul mood today.", scene)
    scene = scene.replace("tries to have a conversation with you but it ends up awkward when neither of them speak up",
                          "opens their mouth to speak, then looks away. You can’t think of anything to say either")
    scene = scene.replace("says something vulnerable to you", "draws you aside. It takes a few tries to get the words out, but at last they tell you what’s weighing on them")
    scene = scene.replace("You can't help but smile seeing ", "You find yourself smiling when you see ")
    scene = scene.replace("plan all their days together", "plan your days together")
    scene = scene.replace("share little secrets about themselves", "trade secrets in low voices")
    scene = scene.replace("talk about what they see in the clouds", "pick out shapes in the clouds")
    scene = re.sub(r"You are sharing the latest gossip (?:he|she|they) heard", "You share the latest gossip you heard", scene)
    scene = re.sub(r"(You notice that .+? brought) (?:him|her|them) a big piece of prey", r"\1 you a big piece of prey", scene)
    return scene


def account(text):
    if not isinstance(text, str):
        return text
    if "secretly relieved" in text:
        match = _ARGUMENT.match(text)
        if match:
            return f"After another argument, {match['mates']} tell the Clan they’re no longer mates." + text[match.end():]
    if text.endswith("decided to move on."):
        match = _LETTING_GO.fullmatch(text)
        if match:
            return f"You still love {match['mate']}. You’re ready to let go of the life you’d planned together."
    return text


def thought_owner(entry, roles):
    from .relationship_occasions import earlier_thought

    if not isinstance(entry, str):
        return None
    story = entry.partition(" - ")[0].partition(" (")[0]
    return earlier_thought(story, roles, shared_log=True)


def shared_history(first, second, *edges):
    roles = {"m_c": first, "r_c": second}
    return any(
        isinstance(line, str) and line.strip() and thought_owner(line, roles) is None
        for edge in edges for line in (getattr(edge, "log", None) or ())
    )


def _parting(entry, roles):
    if _ARGUMENT.match(entry):
        return True
    if "mates" not in entry:
        return False
    from html import escape
    from .social_replies import BREAKUP_STORIES, BORDER_STORIES

    names = [escape(str(getattr(cat, "name", ""))) for cat in roles.values()]
    return any(
        entry.startswith(template.format(one=one, two=two))
        for collection in (BREAKUP_STORIES, BORDER_STORIES)
        for template in collection.values()
        for one, two in (names, names[::-1])
    )


def visible_relationship_log(relationship, viewer, lines=None):
    roles = {"m_c": relationship.cat_from, "r_c": relationship.cat_to}
    reader = str(viewer.ID) if viewer is not None else None
    involved = reader in {str(cat.ID) for cat in roles.values()}
    result = []
    for entry in relationship.log if lines is None else lines:
        if not isinstance(entry, str):
            continue
        owner = thought_owner(entry, roles)
        if owner is not None and owner != reader:
            continue
        if not involved and _parting(entry, roles):
            continue
        result.append(account(entry))
    return result
