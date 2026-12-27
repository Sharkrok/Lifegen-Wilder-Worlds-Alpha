"""The shared agreement made when this world was founded, separate from local customs."""

KEY = "ww_warrior_code"
RULES = {
    "loyalty": ("Clan loyalty", "Keep friends across the border, but defend your Clan and keep its secrets.", 3),
    "trespass": ("Hunting rights", "Ask leave to cross a border. Never steal another Clan’s prey.", 2),
    "feed": ("First share", "Feed those in the nursery, elders and sick or injured cats first. Apprentices hunt for elders before eating.", 1),
    "prey": ("Respect for prey", "Hunt to eat, waste no prey and give thanks to StarClan for the catch.", 1),
    "six": ("The nursery", "Wait until a kit has lived six moons before naming an apprentice.", 2),
    "vigil": ("The silent watch", "On your first night as a warrior, stand guard without speaking.", 1),
    "mentor": ("A deputy’s training", "Choose a warrior who has guided an apprentice before giving them the deputy’s place.", 2),
    "successor": ("Succession", "When a leader dies, steps down or is exiled, the deputy takes the lead.", 3),
    "moonhigh": ("An empty place", "Name the next deputy before the moon reaches its height.", 1),
    "truce": ("The full moon", "Meet in peace at the Gathering. A quarrel can wait until the truce ends.", 3),
    "border": ("The boundary", "Walk and mark the borders each day and challenge intruders.", 2),
    "kits": ("Every kit", "Shelter a kit in danger, even an enemy’s. Never take one from its family.", 4),
    "orders": ("The leader’s word", "Carry out your leader’s orders and stand by the Clan’s decisions.", 2),
    "mercy": ("Mercy in battle", "Let a beaten foe go. Take a life only when there is no other way to defend a life.", 4),
    "twoleg": ("A warrior’s life", "Don’t trade your duties for food and shelter in a Twoleg nest.", 1),
    "aid": ("Clans in peril", "Help another Clan survive a disaster, even after a bitter quarrel.", 2),
    "challenge": ("A leader who harms the Clan", "Bring evidence before the Clan. A leader may lose their place if the Clan turns against them.", 4),
    "transfer": ("A new allegiance", "A warrior or medicine cat can change Clans by completing three tasks chosen by the new Clan.", 2),
}
CLASSIC = tuple(RULES)[:15]
# The later book combines loyalty with aid, and timing with qualifications.
# It retains border checks, but no separate trespass or leader's-word clause.
REVISED = tuple(key for key in RULES if key not in ("trespass", "orders"))
PRESETS = {"classic": CLASSIC, "revised": REVISED, "all": tuple(RULES), "clear": ()}


def selection(clan):
    saved = getattr(clan, KEY, None)
    return [key for key in RULES if saved is None or key in saved]


def keeps(clan, rule):
    saved = getattr(clan, KEY, None)
    return saved is None or rule in saved


def restore(clan, data):
    entries = data.get(KEY)
    if entries is not None and (not isinstance(entries, list) or any(
            not isinstance(key, str) or key not in RULES for key in entries)):
        raise ValueError("Unrecognized Warrior Code selection in the Clan save.")
    setattr(clan, KEY, list(RULES) if entries is None else list(dict.fromkeys(entries)))


def guide(clan):
    active = selection(clan)
    yield "Select Classic code or Revised code to compare the presets. The list below shows your Clan’s rules."
    yield f"{len(active)} of {len(RULES)} rules apply to all Clans in this game. Choose them in Play settings when creating a Clan. A leader’s local customs are separate."
    yield "Classic selects the original fifteen rules. Revised splits the fourteen later entries into sixteen choices. All rules combines both versions."
    yield "After a quarrel, listen for the same cats speaking again. Whether a cat makes amends or digs in can affect a related decision for the next three moons."
    yield "A witness can tell a mentor or leader. A first mistake may earn a warning. Repeated or serious breaches can cost trust, bring extra work or count against a leader. Keeping a secret matters until someone learns the truth."
    yield "How your Clan lives"
    if keeps(clan, "feed"):
        yield "When prey runs short, the nursery and elders have first claim on automatic meals. Sick and injured Clanmates also get priority. Hunters can go hungry."
    else:
        yield "In a shortage, hunters usually eat first. The hungriest cats work their way forward, but kits and elders can starve before the pile recovers."
    if not keeps(clan, "prey"):
        yield "Leftovers may spoil before the next meal."
    if not keeps(clan, "twoleg"):
        yield "A hungry patrol may bring back scraps from a Twoleg nest."
    if keeps(clan, "mercy"):
        yield "Most everyday border fights end in retreat or injury. A death can still leave a witness eager for revenge."
    else:
        yield "Even a quarrel over a mouse can turn deadly. Patrols take more lives in skirmishes and raids. A witness may seek revenge for up to three moons."
    if not keeps(clan, "border"):
        yield "Only the dawn watch is expected. Fewer patrols leave time for other work, but clashes become more likely, especially without hunting rights."
    if not keeps(clan, "orders"):
        yield "A cat who resents the leader or deputy may refuse an ordinary patrol that cat organizes."
    if not keeps(clan, "six"):
        yield ("From four moons, a kit can earn an early warrior apprenticeship. The leader weighs the kit’s skills, family concerns and the need for warriors. You can wait until six moons. " +
               ("Their first lesson is gentle." if keeps(clan, "kits") else
                "A harder first lesson can teach them more, but they may get hurt."))
    if not keeps(clan, "successor"):
        yield "When the leader’s place opens, adults can back a trusted warrior over the deputy. The chosen cat still needs a medicine cat for the journey."
    if not keeps(clan, "moonhigh"):
        yield "A leader can take a week to hear the Clan before naming a deputy automatically."
    if not keeps(clan, "mentor"):
        yield "Warriors who have never trained an apprentice can be considered for deputy alongside experienced mentors."
    yield "When cats are coughing, envoys can ask another Clan for bedding. Supplies help recovery for a week. Only the best delivery counts, including herb patrols."
    if active:
        yield "Rules in force"
    for key in active:
        title, words, _ = RULES[key]
        yield f"{title} — {words}"
    if len(active) < len(RULES):
        yield "Set aside in this game"
        for key, (title, words, _) in RULES.items():
            if key not in active:
                yield f"{title} — {words}"

def incident(cat, group, rule, text, game, witnesses, *, public=False):
    """A witness can remember an act without the entire Clan knowing about it."""
    from .services import history_beginning
    from .warrior_vigils import tick

    if not keeps(game.clan, rule) or not witnesses:
        return None
    known = list(dict.fromkeys(str(c.ID) for c in witnesses if c is not cat))
    if not known:
        return None
    records = history_beginning(cat).setdefault("brook_code_incidents", [])
    now = tick(game)
    key = f"code|{group}|{cat.ID}|{rule}|{now}"
    if any(row.get("key") == key for row in records):
        return None
    repeat = any(row.get("rule") == rule and row.get("clan_group") == group
                 and 0 < now - row.get("tick", -100) <= 12 for row in records)
    severity = min(4, RULES[rule][2] + int(repeat))
    entry = dict(key=key, responsible_id=str(cat.ID), clan_group=group, confirmed=True,
                 rule=rule, severity=severity, public=public, known_ids=known, tick=now,
                 moon=game.clan.age, text=text)
    records.append(entry)
    return entry


# Each scene starts with a choice a witness could actually see. Keep the
# consequences local unless it is serious enough for the witness to report.
CHOICES = {
    "feed": ("{a} takes the plumpest mouse. Before {b} can say a word, {a} drops it beside {c}. “I saved you the soft bits.”",
             "{a} has eaten most of a vole before {b} spots {c} still waiting for a first share."),
    "prey": ("“Don’t bury it yet.” {a} parts the leaves to show {b} a thrush the ants haven’t reached. “There’s a whole meal here.”",
             "{b} catches {a} batting a dead mouse into the brambles for sport."),
    "border": ("Rain has washed the scent off the boundary oak. {a} and {b} go back over the whole stretch before reporting in.",
               "{a} admits to {b} that the last stretch of the border went unmarked. “I thought the old scent would hold.”"),
    "orders": ("{a} is halfway out of camp when {b} calls after them. At the sound of {c}’s orders, {a} turns back to help mend the entrance.",
               "{b} finds {a} basking in the sun after {c} ordered them to help mend the entrance."),
    "kits": ("A squeak comes from the thorns. {a} lies flat and lets {c} climb up over one shoulder. “Easy,” {b} murmurs. “Mind the ears.”",
             "{b} has to pull {c} out of the thorns alone. {a} heard the kit crying and walked away."),
    "six": ("“Can I come with you?” {c} has followed {a} to the entrance again. “At six moons,” {a} promises. “For now, show {b} your best crouch.”",
            "{b} blocks the entrance. {a} was taking {c} out for battle practice before the kit was old enough to be apprenticed."),
    "mercy": ("“And if your enemy rolls over?” {b} asks. {a} draws in their claws. “Let them run. I want them off our land, not dead.”",
              "{b} has to pull {a} off a Clanmate during practice. The other cat had already yielded."),
    "loyalty": ("“I told my friend how to find the ford,” {a} tells {b}. “I didn’t tell them when we leave it unguarded.”",
                "{a} admits to {b} that a friend across the border now knows exactly when the dawn patrol leaves camp."),
    "trespass": ("{a} tells {b} about the rabbit that got away. “One more leap and I’d have had it. One more leap and I’d have been across the border, too.”",
                 "{a} lets slip to {b} that the squirrel in the fresh-kill pile came from {c}’s side of the border."),
    "transfer": ("“What if they ask you to stay?” {b} asks. {a} looks away. “Then I’ll speak to both leaders. I won’t just disappear.”",
                 "{a} confides in {b} that they’ve been promising a mate across the border they’ll move in without asking either leader."),
    "mentor": ("{a} wants the deputy’s place one day. “Then start by teaching someone else what you know,” {b} suggests.",
               "“An apprentice would slow me down,” {a} boasts. {b} bristles. “And you expect to be put in charge of every warrior here?”"),
    "successor": ("{a} asks {b} whether {c} would make a good leader. “I’d follow those pawsteps anywhere.”",
                  "{a} tries to win {b}’s support for taking the lead over {c}’s head. “And what’s a deputy for, then?”"),
    "moonhigh": ("“We’ll need a deputy before moonhigh.” {b} and {a} quietly go over the names of warriors who could take the empty place.",
                 "{a} begs {b} to delay the choice of deputy until dawn. “You want the Clan to wait all night while you gather support?”"),
    "vigil": ("“The hardest part was the moth on my nose,” {a} whispers to {b} after the silent vigil. “I nearly sneezed it into next moon.”",
              "{a} admits to {b} that halfway through the vigil they started whispering to a friend just inside the entrance."),
    "truce": ("{a} tells {b} about {c} at Fourtrees. “I had my claws out. Then I looked up at the moon and sat on my paws.”",
              "{a} admits to {b} that they struck {c} under the full moon. “In front of all the Clans?”"),
    "twoleg": ("{a} tells {b} about the smell of meat at a Twoleg nest. “I was tempted. Then I thought of you hunting for two.”",
               "“I spent the night in a Twoleg nest,” {a} admits to {b}. “You left me to hunt alone for that?”"),
    "aid": ("{a} and {b} meet the patrol from {c} with fresh bedding. “They’d do as much for us. I hope.”",
            "{a} refuses to help when {c} asks for supplies. “What if it were our Clan?” {b} asks."),
    "challenge": ("{a} stops {b} outside the leader’s den. “If we ever have to speak against {c}, the medicine cats must hear us first.”",
                  "{a} asks {b} to claim the medicine cats have already agreed to remove {c}. “You can’t put words in their mouths!”"),
}

# Without a shared rule, neighbours, mentors and kin still have their own opinions.
CUSTOM = {
    "loyalty": "“My friend across the border knows a better way through the reeds.” {a} shows {b} the route in the dirt.",
    "trespass": "“That squirrel ran straight into {c}’s hunting grounds,” {a} says. {b} sniffs the catch. “I thought I smelled another Clan on it.”",
    "feed": "{a} reaches for a mouse at the same time as {b}. They split it and take half to {c} without being asked.",
    "prey": "{a} and {b} disagree about thanking StarClan for a catch. In the end {a} waits quietly while {b} finishes.",
    "six": "“Can I train yet?” {c} demands. {a} looks to {b}. “Let’s see how long you can stay still first.”",
    "vigil": "“Did you sleep in your new nest?” {b} asks. “Hardly,” {a} yawns. “I stayed up talking half the night.”",
    "mentor": "“You’d make a fine deputy,” {a} tells {b}. “I’ve seen you lead a patrol. That tells me more than an apprentice could.”",
    "successor": "“Would you choose {c} as our next leader?” {a} asks. {b} takes a long time to answer.",
    "moonhigh": "“Sleep on it,” {a} urges {b}. “A night without a deputy won’t hurt us. A poor choice might.”",
    "truce": "“I kept my back to a tree when {c} came over,” {a} tells {b}. “I didn’t fancy trusting a full moon to keep me safe.”",
    "border": "{a} and {b} leave the old marks to fade along a quiet stretch of the boundary and spend the time hunting instead.",
    "kits": "“I heard a kit crying.” {a} looks up as {b} carries {c} home. “I’m glad you went back.”",
    "orders": "“I told {c} I’d rather hunt.” {a} takes {b}’s place on the hunting patrol so {b} can rest.",
    "mercy": "“I’d let a beaten enemy run,” {a} says. “Even if they came back tomorrow?” {b} asks.",
    "twoleg": "{a} smells of a Twoleg nest. “Warm, was it?” {b} asks. “Very. But I missed the sound of you snoring.”",
    "aid": "“If we help {c}, will there be enough for us?” {a} asks. {b} nudges a bundle of moss aside to keep for the nursery.",
    "challenge": "“Where could we even take a complaint about {c}?” {a} asks. {b} flicks an ear toward the leader’s den. “Quietly, please.”",
    "transfer": "“We’ve agreed to stay in our own Clans,” {a} tells {b}. “It’s the walk home alone I can’t bear.”",
}


def settle(owner, game, group, actor, witness, key, scene):
    from types import SimpleNamespace
    from .hearing_jurisdiction import official
    from .services import rank

    ruler = official(owner, game.clan, group, "leader")
    row = incident(actor, group, key, scene, game, [witness])
    if not row:
        return ""
    from .services import history_beginning
    history_beginning(actor)["ww_code_followup"] = dict(group=group, witness=witness.ID,
                                                        tick=row["tick"], rule=key)
    level = row["severity"]
    link = witness.relationships.get(actor.ID) or witness.create_one_relationship(actor)
    strict = getattr(getattr(ruler, "personality", None), "lawfulness", 8) >= 11
    report = level >= 3 or (level == 2 and (strict or link.trust < 40))
    link.trust = max(-100, link.trust - (2, 5, 12, 20)[level - 1])
    link.respect = max(-100, link.respect - 2 * level)
    link.log.append(scene)
    if not report:
        return (" “Try explaining that to your mentor next time,” comes the warning."
                if "apprentice" in rank(actor) else " “I’ll keep quiet this once. Don’t do it again.”")
    row["public"] = True
    reply = f" {witness.name} tells the Clan what happened."
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    service = "the-warriors-path.duty-assign"
    if (rank(actor) in ("warrior", "apprentice") and service in getattr(runtime, "capabilities", ())
            and not actor.not_working()):
        event = SimpleNamespace(event_id="ww_witnessed_code", text_template="",
                                text=scene, code_reason=RULES[key][0].lower(), code_level=level)
        duty = runtime.get(service)(event, actor, None, game, include_reason=False)
        if duty:
            return reply + " " + duty
    return reply



# A second meeting belongs to the same pair. A change in one custom can
# change who risks speaking up for the offender.
RECKONING = {
    "loyalty": ("transfer", "Let your friend ask for a place here. I’ll speak for them.", "Your friend can stay a friend without knowing our patrols."),
    "trespass": ("border", "Walk the scent line with me. Show me where you crossed.", "I’ll come hunting with you. We can turn back at the stream."),
    "feed": ("kits", "Let’s carry the next catch to the nursery together.", "Share mine tonight. Tomorrow, wait your turn."),
    "prey": ("feed", "Tell the elders why there was one mouse less to go round.", "Next time you feel like playing, find a pinecone."),
    "six": ("kits", "Help me mend the nursery wall before another kit slips out.", "Teach the little one a crouch here in camp."),
    "vigil": ("orders", "I’ll sit the next watch with you. No talking this time.", "All night without a word? I’d have struggled too."),
    "mentor": ("six", "Show a new apprentice the territory before you ask to lead a patrol.", "I’ll judge you by the cats you bring home safe."),
    "successor": ("orders", "Put your quarrel to the leader. Stop whispering about it in the den.", "You can disagree with the deputy. Just say it to their face."),
    "moonhigh": ("successor", "What if our leader had died that night? Who would we have followed?", "I understand why you wanted more time."),
    "truce": ("mercy", "Next time, sit beside me. I’ll get between you before the claws come out.", "Keep your quarrel away from Fourtrees."),
    "border": ("orders", "We’re going back. You can explain the gap to the patrol yourself.", "I covered the gap for you. I won’t do it twice."),
    "kits": ("aid", "A kit’s a kit. I’d have gone into those thorns for an enemy’s too.", "If you’re afraid to go in after a kit, fetch someone who isn’t."),
    "orders": ("loyalty", "Every cat who stayed to mend that wall had somewhere else to be.", "Say what you think of the orders before you walk away."),
    "mercy": ("truce", "At the next Gathering, try sitting beside a cat you’ve fought.", "A Clanmate should feel safe training with you."),
    "twoleg": ("loyalty", "I need to know you’ll be here when I wake up for the dawn patrol.", "I’d rather you told me you were hungry."),
    "aid": ("kits", "What if that cough reaches their nursery? They need dry nests.", "We might need their help ourselves one day."),
    "challenge": ("successor", "Even if the Clan agrees, you know who would take the leader’s place.", "I’ll hear you out, but only if the medicine cats do too."),
    "transfer": ("loyalty", "If you’re ready to change Clans, you’re ready to see the trials through.", "A border is a lonely place to make a home."),
}


# The second cat remembers what set the argument off even if the player
# has skipped over the first exchange. Keep both responses in that context.
ANSWERS = {
    "loyalty": ("the patrol times that slipped across the border",
                "Next time we meet, I’ll let my friend do the talking.", "I trust my friend. Why can’t you trust me?"),
    "trespass": ("the squirrel taken over the border",
                 "I’ll show you where the squirrel doubled back. I should’ve stopped there.", "Would you really have let a meal like that go?"),
    "feed": ("the vole that never made it past the fresh-kill pile",
             "Here. Take this one. I can wait.", "I’d been hunting since dawn. Was I supposed to go hungry?"),
    "prey": ("the mouse lost in the brambles",
             "I went back to look for it. All I found was a trail of ants.", "You act as if I’d emptied the whole pile."),
    "six": ("taking a kit out for battle practice",
            "I’ll stick to moss balls in the nursery for now.", "When I was that age, I knew how to duck a blow."),
    "vigil": ("the whispering on that first night on guard",
              "I wanted my friend to know I was all right. A nod would have done.", "One little whisper! I could still hear every leaf turn."),
    "mentor": ("wanting to be deputy without training an apprentice",
               "I suppose I could start by showing someone how to stalk a thrush.", "I want to lead warriors. I never said I was good with kits."),
    "successor": ("trying to push past the deputy and become leader",
                  "I’ll tell the deputy what I said. Better they hear it from me.", "If you won’t back me, I’ll find someone who will."),
    "moonhigh": ("asking the Clan to wait until dawn to name a deputy",
                 "I should have spoken up sooner.", "And rushing into it would have helped?"),
    "truce": ("the blow struck at Fourtrees",
              "I’ll keep my claws to myself. Will you come with me when I make peace?", "I’m tired of being baited under a full moon."),
    "border": ("the stretch of border left unmarked",
               "I’ll go right to the end this time. You can check my work.", "There wasn’t a strange scent anywhere along it!"),
    "kits": ("the kit left crying in the thorns",
             "I froze. Next time I’ll call for help straight away.", "You were closer. What did you need me for?"),
    "orders": ("leaving the others to mend the entrance",
               "I’ll fetch the next load of brambles myself.", "There were more paws than gaps in that wall."),
    "mercy": ("the practice bout that went too far",
              "I owe my denmate an apology. Will you come with me?", "An enemy wouldn’t have stopped either."),
    "twoleg": ("the night spent in a Twoleg nest",
               "I thought no one would miss me. I was wrong.", "A warm nest and a full belly. Can you blame me?"),
    "aid": ("the patrol turned away without bedding",
            "I’ll gather moss in case they come back.", "And who’d have brought us more if the cough came here?"),
    "challenge": ("the attempt to speak for the medicine cats",
                  "I’ll ask them myself and listen this time.", "How long do you expect me to wait while our leader hurts the Clan?"),
    "transfer": ("the promise to slip away to another Clan",
                 "I’ll ask for a meeting at the border. Will you stand with me?", "I’m tired of saying goodbye at the border."),
}


def follow_up(world, group, present, now):
    from .services import history_beginning
    by_id = {cat.ID: cat for cat in present}
    for a in present:
        row = (a.history.beginning or {}).get("ww_code_followup")
        if not row or row["group"] != group or now <= row["tick"]:
            continue
        if now > row["tick"] + 4:
            history_beginning(a).pop("ww_code_followup")
            continue
        b = by_id.get(row["witness"])
        if b is None:
            continue
        history_beginning(a).pop("ww_code_followup")
        key = row["rule"]
        related, firm, soft = RECKONING[key]
        strict = keeps(world, related)
        bond = b.relationships.get(a.ID) or b.create_one_relationship(a)
        accepts = a.personality.lawfulness >= 7 or bond.trust > 35
        reminder, amends, refusal = ANSWERS[key]
        text = (f"{b.name} draws {a.name} aside to talk about {reminder}. “{firm if strict else soft}” "
                f"{a.name} {'nods' if accepts else 'flattens their ears'}. “{amends if accepts else refusal}”")
        history_beginning(a)["ww_code_lesson"] = dict(group=group, rule=key, tick=now, accepts=accepts)
        delta = (2 if strict else 1) * (1 if accepts else -1)
        bond.trust = max(-100, min(100, bond.trust + delta))
        bond.log.append(text)
        return text, [a.ID, b.ID]
    return None


def encounter(owner, game, group, a, b, key, rng, c=None, *, neighbor=None):
    """Personality, precedent and competing obligations shape the same decision."""
    from .warrior_vigils import tick
    from .services import history_beginning

    world = game.clan
    active = keeps(world, key)
    level = RULES[key][2]
    risk = max(0, 14 - a.personality.lawfulness) * (.008 if level > 2 else .03)
    record = history_beginning(a)
    if any(r.get("rule") == key and world.age - r["moon"] < 4
           for r in record.get("brook_code_incidents", ())):
        risk *= .35
    if key in ("truce", "mercy"):
        risk *= 1.7 if a.personality.aggression >= 12 else .6
    # A cat who made amends may think twice when a related test comes up.
    # Defiance instead increases the risk, even with a different witness.
    lesson = record.get("ww_code_lesson")
    if lesson and lesson["group"] == group and 0 <= tick(game) - lesson["tick"] <= 12:
        earlier = lesson["rule"]
        if key in (earlier, RECKONING[earlier][0]) or RECKONING[key][0] == earlier:
            risk *= .5 if lesson["accepts"] else 1.75
    companion = keeps(world, RECKONING[key][0])
    broken = active and rng.random() < risk * (.8 if companion else 1.6)
    scene = CHOICES[key][int(broken)] if active else CUSTOM[key]
    text = scene.format(a=a.name, b=b.name, c=getattr(c, "name", c))
    if broken:
        text += settle(owner, game, group, a, b, key, text)
    else:
        link = b.relationships.get(a.ID) or b.create_one_relationship(a)
        if active or b.personality.lawfulness < 10:
            link.respect = min(100, link.respect + (2 if active and companion else 1))
        elif key in ("trespass", "border", "twoleg", "truce", "orders"):
            link.trust = max(-100, link.trust - 1)
            text += f" {b.name} glances away. “I know it’s allowed. I still don’t like it.”"
        link.log.append(text)
    if key == "aid" and neighbor is not None and not broken:
        from . import clan_relations, recovery_care
        if active:
            recovery_care.record_supplies(world, neighbor, tick(game), 3)
        elif clan_relations.score(world, group, neighbor) >= 17:
            text += f" “We can spare the rest.” {a.name} helps the visitors carry a little moss back."
            recovery_care.record_supplies(world, neighbor, tick(game), 1)
        else:
            text += f" {a.name} shakes their head. The patrol goes home empty-pawed."
    if key in ("trespass", "aid", "truce") and (broken or key == "aid" and active):
        from .clan_relations import change
        if neighbor is not None:
            change(game, group, neighbor, (-2 if companion else -4) if broken else 1)
    return text


def early_lesson(game, factory, group, present, now):
    """An older kit may get a head start without losing nursery care or kit protections."""
    from html import escape
    from random import Random
    from .hearing_jurisdiction import current_group
    from .services import rank, history_beginning

    world = game.clan
    if keeps(world, "six"):
        return
    actor = world.your_cat
    local = current_group(actor, world) == group and actor.in_camp
    pupils = [cat for cat in [*present, *([actor] if local else [])]
              if rank(cat) == "kitten" and 4 <= cat.moons < 6 and not cat.not_working()
              and not (cat.history.beginning or {}).get("ww_nursery_lesson")]
    if not pupils:
        return
    teachers = [cat for cat in present if rank(cat) == "warrior" and not cat.not_working()
                and (cat.history.beginning or {}).get("brook_tick_duty", {}).get("status") != "active"]
    if not teachers:
        return
    rng = Random(f"first-stalk|{world.name}|{group}|{now}")
    kit = rng.choice(pupils)
    def affinity(cat):
        link = cat.relationships.get(kit.ID)
        return (link.like + link.trust if link else 0) + rng.randrange(30)
    teacher = max(teachers, key=affinity)
    a, b = escape(str(teacher.name)), "you" if kit is actor else escape(str(kit.name))
    guard = keeps(world, "kits")
    if guard:
        scenes = (
            f"“Watch my tail.” {a} drags the tip through the dust for {b} to stalk. “Try again. This time, keep your shadow behind you.”",
            f"{a} takes {b} to the edge of the nursery. “Shut your eyes. How many cats can you hear walking across camp?”",
            f"“A mouse would have felt that.” {a} shows {b} how to put one paw down at a time without shaking the ground.",
            f"“See where the grass bends?” {a} parts the stems for {b}. A narrow run winds away from the roots. “Mice use the same paths over and over.”",
            f"{a} drops a tuft of down beside {b}. “Which way would you creep up on a vole?” The down lifts and drifts across the clearing.",
            f"“I’ll be the owl.” {a} turns away to give {b} time to hide. “Remember, I can see a tail sticking out from under a leaf.”",
        )
    else:
        scenes = (
            f"“I won’t wait another moon to teach you to land on your paws.” {a} coaxes {b} up onto a fallen branch.",
            f"“You wanted to train with the apprentices.” {a} beckons {b} into a mock battle in the clearing. “Show me how you’d get past me.”",
            f"“Try to knock me off balance.” {a} braces for a flying leap from {b}. “Aim for my shoulder, mind. I like my ears where they are.”",
            f"{a} lines up a row of stones for {b} to jump across. “Pretend the ground between them is deep water.”",
            f"“A badger won’t stand still for you.” {a} lunges at {b} with sheathed claws. “Jump sideways!”",
            f"“First one to the stump gets to be leader.” {a} gives {b} a head start, then springs clean over the roots.",
        )
    # Remember the story on the pupil, so littermates get different lessons even after a reload.
    recent = [(cat.history.beginning or {}).get("ww_nursery_lesson", {}) for cat in present]
    if local:
        recent.append((actor.history.beginning or {}).get("ww_nursery_lesson", {}))
    used = {row.get("scene") for row in recent if now - row.get("tick", -10) < len(scenes)}
    variant = rng.choice([i for i in range(len(scenes)) if i not in used] or range(len(scenes)))
    text = scenes[variant]
    hurt = not guard and rng.random() < .14 and not kit.injuries
    if hurt:
        kit.get_injured("sprain", event_triggered=True, lethal=False, severity="minor")
        hurt = "sprain" in kit.injuries
    if hurt:
        text += (" You land badly and limp back to the nursery with a sprained paw." if kit is actor else
                 f" {b} lands awkwardly. {a} has to carry the limping kit back to the nursery.")
    gain = 1 if hurt else 4 if guard else 6
    kit.experience += gain
    history_beginning(kit)["ww_nursery_lesson"] = dict(tick=now, teacher=teacher.ID, experience=gain, scene=variant)
    link = kit.relationships.get(teacher.ID) or kit.create_one_relationship(teacher)
    link.trust = max(-100, min(100, link.trust + (-5 if hurt else 5)))
    link.log.append(text)
    if local:
        game.cur_events_list.append(factory(text, ["relation", "health"] if hurt else ["relation"],
                                            [teacher.ID, kit.ID]))


def camp_life(owner, game, factory):
    from random import Random
    from .clan_relations import groups
    from .hearing_jurisdiction import current_group, official
    from .relationship_knowledge import visible_mates
    from .services import rank, history_beginning
    from .warrior_vigils import tick

    world = game.clan
    if not hasattr(world, "_ww_weekly_clock") or not getattr(owner, "all_cats_list", None):
        return
    now = tick(game)
    clans = groups(world)
    residents = {g: [] for g in clans}
    for cat in owner.all_cats_list:
        if cat is not world.your_cat and not cat.dead and getattr(cat, "in_camp", False):
            group = str(cat.status.group_ID)
            if group in residents and current_group(cat, world) == group:
                residents[group].append(cat)
    from .border_conflict import borders
    borders(game, factory, clans, residents, now)
    for group, present in residents.items():
        present = [cat for cat in present if not cat.dead]
        early_lesson(game, factory, group, present, now)
        if not keeps(world, "six"):
            from .early_training import advance
            advance(owner, game, factory, group, present)
        rng = Random(f"code|{world.name}|{group}|{now}")
        scene_due = rng.random() < .16
        reply = follow_up(world, group, present, now)
        if reply and current_group(world.your_cat, world) == group and world.your_cat.in_camp:
            game.cur_events_list.append(factory(reply[0], ["relation"], reply[1]))
        if not scene_due or reply:
            continue
        active = [c for c in present if rank(c) in ("warrior", "apprentice", "deputy", "leader")
                  and not c.not_working()]
        if len(active) < 2:
            continue
        a, b = rng.sample(active, 2)
        kits = [c for c in present if rank(c) == "kitten" and 1 <= c.moons < 6]
        dependents = [c for c in present if c.moons >= 3 and (
            rank(c) in ("kitten", "elder", "queen") or c.not_working())]
        ruler = official(owner, world, group, "leader")
        deputy = official(owner, world, group, "deputy")
        choices = [k for k in CHOICES if k not in ("truce", "aid", "vigil")]
        recent = [cat for cat in active if rank(cat) == "warrior" and
                  (cat.history.beginning or {}).get("ww_first_watch_due") == now]
        if recent:
            a = rng.choice(recent)
            b = rng.choice([cat for cat in active if cat is not a])
            choices = ["vigil"]
        rng.shuffle(choices)
        if not deputy and not recent:
            choices.insert(0, "moonhigh")
        for key in choices:
            c = neighbor = None
            if key == "moonhigh" and deputy:
                continue
            if key in ("orders", "challenge", "successor"):
                c = deputy if key == "successor" else ruler
                if c not in present or c in (a, b) or (key == "challenge" and a is deputy):
                    continue
            if key == "mentor" and (rank(a) != "warrior" or rank(b) != "warrior"):
                continue
            if key in ("kits", "six", "feed"):
                pool = dependents if key == "feed" else kits
                if not pool or (key == "six" and rank(a) == "apprentice"):
                    continue
                c = rng.choice(pool)
            if key in ("loyalty", "transfer"):
                ids = visible_mates(a, game, owner) if key == "transfer" else a.relationships
                if not any(current_group(other, world) not in (None, group)
                           and (key == "transfer" or a.relationships[i].like >= 40)
                           for i in ids if (other := owner.all_cats.get(i)) is not None):
                    continue
            if key == "mercy" and len(active) < 3:
                continue
            if key == "trespass":
                others = [x for x in clans if x != group]
                if not others:
                    continue
                neighbor = rng.choice(others)
                c = str(clans[neighbor].name).removesuffix("Clan") + "Clan"
            break
        else:
            continue
        last = (a.history.beginning or {}).get("ww_last_code_scene", {})
        if key in ("moonhigh", "challenge", "successor") and rank(a) == "leader":
            continue
        if last.get("tick") == now or (last.get("key") == key and now - last["tick"] < 24):
            continue
        history_beginning(a)["ww_last_code_scene"] = dict(tick=now, key=key)
        text = encounter(owner, game, group, a, b, key, rng, c, neighbor=neighbor)
        if current_group(world.your_cat, world) == group and world.your_cat.in_camp:
            game.cur_events_list.append(factory(text, ["relation"], [x.ID for x in (a, b, c) if hasattr(x, "ID")]))

def at_gathering(owner, game, report):
    """Choose from the actual delegations. Never manufacture a fight for the MC."""
    from random import Random
    from .hearing_jurisdiction import member
    from .services import rank
    rng = Random("truce|" + str(report.get("id")))
    if rng.random() >= .25:
        return
    crews = {}
    for group, ids in report.get("delegations", {}).items():
        crew = [cat for i in ids if (cat := owner.all_cats.get(i)) is not None
                and cat is not game.clan.your_cat and member(cat, group)
                and rank(cat) in ("warrior", "apprentice")]
        if crew:
            crews[group] = crew
    possible = [g for g, crew in crews.items() if len(crew) >= 2]
    if len(crews) < 2 or not possible:
        return
    group = rng.choice(possible)
    rival = rng.choice([g for g in crews if g != group])
    a, b = rng.sample(crews[group], 2)
    c = rng.choice(crews[rival])
    from scripts.event_class import Single_Event
    text = encounter(owner, game, group, a, b, "truce", rng, c, neighbor=rival)
    game.cur_events_list.append(Single_Event("As the Clans leave Fourtrees, you overhear a conversation. " + text,
                                             ["relation", "other_clans"], [a.ID, b.ID, c.ID]))
