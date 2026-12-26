"""Things you can notice and do while the Clans share the clearing."""
from random import Random

from dialogue.voices import temperament
from wilder_worlds_core.services import rank, history_beginning


# A glimpse, two ways into the exchange, and the response to each.
GLIMPSES = {
    "feathers": (
        "Two feathers cling to {cat}’s cheek. You hear a whisper about someone eating before the elders.",
        "Ask about the feathers", "“I lined an elder’s nest before we left.” {cat} plucks a feather loose and blows it at you.",
        "Question the whisper", "You ask whether anyone’s ever heard of lining a nest. The whispering stops. {cat} gives you a grateful blink."),
    "count": (
        "{cat} keeps counting the cats beneath the speakers. “There were more of them last time,” someone mutters.",
        "Ask who’s missing", "“I’m looking for a friend,” {cat} says. “I just hope they’ve been left on guard duty.”",
        "Ask what the count proves", "“Nothing,” {cat} admits. “It’s what the others will make of it that worries me.”"),
    "yawn": (
        "“Up all night again.” You turn just in time to see {cat} smother an enormous yawn.",
        "Make room to rest", "{cat} sinks down beside you. “If I start snoring, give me a prod before the leaders hear.”",
        "Ask what kept them up", "“Every time the wind shook the den, I thought I heard a kit crying.” {cat} gives a tired blink. “Just the wind.”"),
    "thorns": (
        "You hear a low complaint about thorns. {cat} has a row of tiny scratches across the bridge of their nose.",
        "Ask about the scratches", "“Try backing out of a bramble with a thrush in your jaws.” {cat} wrinkles their nose. “I lost the thrush too.”",
        "Suggest a different way", "You explain how to pin a trailing stem under one paw. {cat} tries it on a twig and looks surprised when it works."),
    "rain": (
        "A ripple of laughter travels through the crowd. {cat} is telling someone how to keep a leaking den dry.",
        "Listen for the trick", "“Watch where the first drop lands. Then move your nest.” You have to bite your tongue to keep from laughing.",
        "Offer a real solution", "You sketch overlapping layers of rushes in the dust. {cat} smooths the drawing away when curious paws crowd round."),
    "late": (
        "“Ask who kept us waiting.” {cat} goes very still as the words reach you.",
        "Give them a way out", "You call out that you’ve been saving a place. {cat} slips into the gap beside you.",
        "Ask why they were late", "“Someone needed to stop on the way here. If they wanted everyone to know why, they’d say so.”"),
    "names": (
        "Two voices nearby try out different warrior names. {cat} flicks an ear each time one ends in ‘claw’.",
        "Suggest a ridiculous name", "By the time you get to Pigeonwhisker, {cat} is shaking with silent laughter. “What would a pigeon do with whiskers?”",
        "Ask which name they like", "“One that makes you think of the cat straight away.” {cat} studies you. “What would you call me?”"),
    "scent": (
        "You catch the scent of fish. Somebody behind {cat} whispers, “I thought they never went near the water.”",
        "Ask about the scent", "“I sat beside a cat who’d just eaten.” {cat} sniffs one shoulder. “Is it really that strong?”",
        "Wait and listen", "The whisper passes from mouth to mouth. By the time it reaches you again, someone has supposedly stolen a fish. You saw no such thing."),
    "truce": (
        "A tail lashes beside {cat}. “Say that again when the moon’s gone,” a voice growls.",
        "Step between them", "You squeeze into the narrow gap. {cat} stiffens, then looks up at the full moon and lets out a breath.",
        "Draw them aside", "You ask {cat} to help you find a better view. A few paces away, they whisper, “I nearly forgot where I was.”"),
    "path": (
        "“All the way around?” {cat} breaks off as you come within earshot. A paw rubs out a line in the earth.",
        "Ask what they were drawing", "“The way we came.” {cat} covers the last mark. “You don’t need to know every turn.”",
        "Change the subject", "You ask whose paws ache most after the walk. {cat} lifts one forepaw. “This one. The others seem to have managed.”"),
    "prey": (
        "“All bones under that fur.” You follow the speaker’s glance towards {cat}.",
        "Check in quietly", "“I can hear them, you know.” {cat} lifts their chin. “I’d rather talk about something besides my ribs.”",
        "Stop the speculation", "You ask how anyone can judge a whole Clan’s hunting by looking at one cat. {cat} moves a little closer."),
    "voices": (
        "You hear {cat} say, “If the other Clans find out…” A burst of cheering swallows the rest.",
        "Ask what you missed", "“The end of a story.” {cat} looks past you. “And I’d rather leave it there.”",
        "Keep listening", "By the time the noise dies down, {cat} is talking about nest moss. You still don’t know what the first remark meant."),
    "beetle": (
        "A beetle crawls towards a speaker’s tail. You follow {cat}’s gaze as it inches closer.",
        "Nudge it to safety", "You stretch out a paw. The beetle climbs aboard and {cat} nearly gives you both away with a squeak.",
        "Guess where it’ll go", "You pick the nearest paw. {cat} picks the tail. The beetle takes wing and lands on your nose."),
    "guard": (
        "“Another watch?” You see {cat} flatten both ears. “I only just finished the last one.”",
        "Ask about watch duty", "“It isn’t the cold. It’s hearing everyone settling down behind you.” {cat} stares across the clearing.",
        "Share a way to stay awake", "You suggest counting the sounds no one else can hear. {cat} begins with a mouse beneath the roots and ends with your rumbling belly."),
    "song": (
        "The leader draws breath to finish the announcement, but {cat} has already started the cheer. The first syllable trails off into a cough.",
        "Help cover the mistake", "You cough too. Soon half the cats around you are clearing their throats and {cat} can hardly keep a straight face.",
        "Wait for the right moment", "You watch the speaker’s tail together. When it drops, you and {cat} lift your voices at exactly the same instant."),
    "wager": (
        "“Three heartbeats at most.” {cat} is guessing how long the clearing can stay quiet.",
        "Take the wager", "You count two heartbeats before someone sneezes. “Does that count?” {cat} whispers. It does now.",
        "Try to make them laugh", "You lift your chin and puff out your chest in your best imitation of a leader. {cat} lasts just long enough to see you start laughing first."),
}

ROLES = {
    "apprentice": ("Ask about training", "“How many times do you reckon a mentor can say ‘once more’ before it counts as a lie?”",
                   "Demonstrate a silent turn", "You pivot on the spot. {cat} copies you, missing a tail by a whisker.",
                   "Compare mistakes", "You mime landing nose first in the dirt. “You too?” {cat} sounds wonderfully relieved."),
    "leader": ("Ask about addressing the Clans", "“When every Clan is listening, even a pause can start a rumour.”",
               "Ask how they decide what to say", "“I imagine the youngest cat here repeating my words on the way home.” {cat} looks out over the crowd.",
               "Ask what goes unsaid", "“A great deal.” {cat} glances towards the other leaders. “You heard what I said about the hunting. Did you hear me say where?”"),
    "deputy": ("Watch the delegations", "“Look how they group together when the leaders start disagreeing.”",
               "Look for friendships", "You notice the cats who stay beside friends from other Clans. “Those are the ones I’d send to talk,” {cat} murmurs.",
               "Look for trouble", "You point out a twitching tail. “Or a horsefly,” {cat} says. You look again. A tiny speck lifts away."),
    "medicine cat": ("Trade observations", "“Listen. You can hear a cough all the way across the clearing once the leaders start.”",
                     "Ask how to tell who’s ill", "“You ask them somewhere quiet.” {cat} gives you a pointed look. “Somewhere very quiet.”",
                     "Offer a moment’s peace", "You steer the talk towards the stars. {cat} sighs. “For once I’d like to look up without having to explain anything.”"),
    "elder": ("Hear an old story", "“In my day we could tell which Clan was coming without opening our eyes.”",
              "Try it together", "You shut your eyes. “Pawsteps?” you guess. “Complaining,” {cat} purrs.",
              "Ask what has changed", "“I used to know every face here.” You stay while {cat} points out the ones that are still familiar."),
    "mediator": ("Untangle a rumour", "“I’ve heard three versions of the same quarrel since I sat down.”",
                 "Ask which one is true", "“The bit they all agree on is that someone trod on a tail.” {cat} twitches theirs out of reach.",
                 "Offer to listen", "Together you work out which cats actually saw the quarrel. It’s a much shorter list than you expected."),
    "warrior": ("Test each other’s ears", "“Shut your eyes. See if you can pick out a single voice in all this.”",
                "Listen for a friend", "For a moment the voices blur. Then one familiar laugh rings clear. You flick an ear towards it and {cat} nods.",
                "Let them try first", "You creep away and whisper a greeting. {cat} turns straight towards you. “Your paws gave you away.”"),
}

# Alternate a cat’s topic each full moon. Keep the key stable for saved choices.
OTHER_TOPICS = {
    "apprentice": ("Talk about the journey", "“Did you have to run to keep up on the way here? I thought my paws would fall off.”",
                   "Share a trick for the walk home", "You suggest starting near the front. “Then I can fall behind all the way home!” {cat} sounds delighted.",
                   "Ask what made the trip worth it", "“Someone I met on patrol called me over by name.” {cat} peers past you. “Now I have to find out what they’re called.”"),
    "leader": ("Talk about the truce", "“When I was younger I used to sit right where you are. You hear more down here.”",
               "Ask what the leaders miss", "“That little growl just now, for one thing.” You realize {cat} has one ear turned towards the cats behind you.",
               "Offer to trade places", "“Gladly. You can explain to the others why they have to wait their turn.” You both glance up. Two voices are already competing for the last word."),
    "deputy": ("Talk about choosing who comes", "“I had two cats ask to stay behind tonight. Usually they’re the first to beg me to bring them.”",
               "Ask if something happened", "“They fell out over a squirrel. Each wanted to avoid the other.” {cat} sighs. “Guess who’s on guard duty together.”",
               "Suggest giving them different duties", "“I did. One’s guarding the entrance, the other’s watching the far side of camp. I hope they’re talking by dawn.”"),
    "medicine cat": ("Ask about meeting other healers", "“I’ve been waiting half a moon to ask about a leaf. Now I’m here, I can’t remember its name.”",
                     "Ask what it looks like", "As {cat} traces a long, jagged edge in the dust, a voice behind you supplies the name. “There! That’s the one!”",
                     "Try talking about something else", "You get halfway through a story about a scrawny mouse before {cat} blurts out, “Yarrow!”"),
    "elder": ("Ask about old friends", "“See that old cat over there? We haven’t spoken in seasons.”",
              "Offer to go over together", "You lead the way. Before you can say a word, two noses touch beside your ear. “You’ve gone grey,” they both say at once.",
              "Ask if they quarrelled", "“Often. Usually over who caught the bigger fish.” {cat} gives you a sly look. “I’ve never caught a fish in my life.”"),
    "mediator": ("Listen to a disagreement", "“Each of those two wants the other to apologize first. I’ve been here since moonrise.”",
                 "Ask who started it", "“I did. I asked if they’d made up yet.” {cat} winces as the voices rise again.",
                 "Suggest letting them miss each other", "You draw {cat} a few steps away. By the time you look back, the pair are sitting together in offended silence, tails neatly crossed."),
    "warrior": ("Talk about border patrols", "“I know half the cats here better by scent than by sight.”",
                "Ask if they recognized you", "“I knew you were close. Mind you, the cat next to me’s been rolling in wild garlic, so I had my doubts.”",
                "Put their nose to the test", "You cover a scrap of moss with your paw. {cat} sniffs it gravely. “Moss. With just a hint of paw.”"),
}


def glimpse(report, cat):
    roster = [i for group in report["delegations"].values() for i in group]
    index = roster.index(str(cat.ID))
    # The same incident stays put if you close and reopen a profile.
    key = tuple(GLIMPSES)[(index + 5 * report["moon"]) % len(GLIMPSES)]
    return key, GLIMPSES[key]


def moments(report, player, other):
    from .conversation import available

    if not available(report, player, other, "moment"):
        return {}
    key, story = glimpse(report, other)
    options = {key: ("See what’s happening", *story)}
    role = rank(other)
    if "apprentice" in role:
        role = "apprentice"
    edge = other.relationships.get(player.ID)
    if role in ROLES and getattr(edge, "trust", 0) >= 0:
        alternate = (report["moon"] + sum(map(ord, str(other.ID)))) % 2
        options[role] = OTHER_TOPICS[role] if alternate else ROLES[role]
    return options


def play(report, player, other, action):
    _, key, side = action.split("|")
    story = moments(report, player, other)[key]
    name = str(other.name)
    start = story[1].format(cat=name)
    if key in ROLES:
        start = f"{name} turns to you. " + start
    choice = story[2 if side == "a" else 4]
    if choice.startswith("Ask "):
        start += " You ask " + choice[4:] + "."
    finish = story[3 if side == "a" else 5].format(cat=name)
    return start + " " + finish, ({"like": 2, "comfort": 1} if side == "a" else {"respect": 2, "trust": 1})


def around_you(report, owner, player):
    from html import escape

    from .gathering_evening import evening

    seat = evening(player, report)
    if seat:
        return "<br><br>".join(escape(s) for s in seat["heard"])
    lines = []
    for group in report["delegations"].values():
        for ident in group:
            cat = owner.all_cats.get(ident)
            if cat is None or cat is player or cat.dead:
                continue
            key, story = glimpse(report, cat)
            if moments(report, player, cat):
                lines.append(escape(story[0].format(cat=cat.name)))
                break
    return "<br><br>".join(lines)


SEATING = "ww_gathering_seats"


def remember_seat(report, owner, player, other, week, *, nearby=None, touch=None):
    """Witnesses notice proximity. They do not learn either cat's private intentions."""
    home = str(player.status.group_ID)
    if home == str(other.status.group_ID):
        return ""
    data = history_beginning(player)
    seats = data.get(SEATING, [])
    if not isinstance(seats, list) or not all(isinstance(item, dict) for item in seats):
        return ""
    for prior in seats:
        if prior.get("friend") == other.ID and prior.get("meeting") == report["id"]:
            # A conversation before the speeches can lead to a closer moment.
            if not touch or prior.get("touch"):
                return ""
            seats = [s for s in seats if s is not prior]
            break
    same = [r for r in seats if r.get("friend") == other.ID and r.get("group") == home
            and type(r.get("week")) is int and 0 < week - r["week"] <= 20]
    rng = Random(f"{report['id']}|{player.ID}|{other.ID}")
    observers = []
    for i in report["delegations"].get(home, ()):
        if nearby is not None and i not in nearby:
            continue
        cat = owner.all_cats.get(i)
        if cat is None or cat is player or cat.dead or getattr(cat, "faded", False) or str(cat.status.group_ID) != home:
            continue
        edge = cat.relationships.get(player.ID)
        close = getattr(edge, "like", 0) >= 35 and getattr(edge, "trust", 0) >= 20
        strict = (rank(cat) in ("leader", "deputy") or
                  getattr(getattr(cat, "personality", None), "trait", "") in
                  ("strict", "loyal", "responsible", "suspicious", "righteous", "bossy", "insecure"))
        if close or strict:
            observers.append((cat, close))
    seat = dict(group=home, friend=other.ID, week=week, meeting=report["id"])
    if touch:
        seat["touch"] = touch
    data[SEATING] = (seats + [seat])[-24:]
    if not observers or rng.random() >= min(.9, (.5 if touch else .22) + .24 * len(same)):
        return ""
    cat, close = rng.choice(observers)
    seat.update(watcher=cat.ID, close=close, repeated=any(r.get("watcher") == cat.ID for r in same))
    if seat["repeated"]:
        return f" You catch {cat.name} watching you two again. This time, {cat.name} holds your gaze."
    if close:
        return f" {cat.name} catches your eye and mouths a question you can’t quite make out."
    return f" You catch {cat.name} watching the two of you. The fur along their spine is standing on end."


def question(player, watcher, owner, game, now):
    from wilder_worlds_core.social_news import history
    from wilder_worlds_core.hearing_jurisdiction import current_group

    seats = (history(player) or {}).get(SEATING)
    if not isinstance(seats, list):
        return None
    for seat in reversed(seats):
        if (not isinstance(seat, dict) or seat.get("watcher") != watcher.ID
                or type(seat.get("week")) is not int or not 1 <= now - seat["week"] <= 4
                or seat.get("group") != current_group(player, game.clan)
                or not isinstance(seat.get("friend"), str) or "reply" in seat):
            continue
        friend = owner.all_cats.get(seat["friend"])
        if friend is None or friend.dead or getattr(friend, "faded", False):
            continue
        return dict(kind="seat", speaker=watcher.ID, player=player.ID, tick=now, seat=dict(seat), name=str(friend.name))
    return None


def ask(ticket):
    row, name = ticket["seat"], ticket["name"]
    often = "again " if row.get("repeated") else ""
    if row.get("touch"):
        noticed = {"tail": "lay a tail over yours", "paw": "touch your paw", "fur": "press against you"}[row["touch"]]
        intro = (f"[t_c draws you aside.] I saw {name} {noticed} at the Gathering. Is there something you’d like to tell me?"
                 if row.get("close") else f"I saw {name} {noticed} at the Gathering! How many other cats do you think saw that?")
    elif row.get("close"):
        intro = f"[t_c waits until you’re alone.] I saw you sitting with {name} {often}at the Gathering. Do you want to tell me about it?"
    else:
        intro = f"You sat with {name} {often}in front of all the Clans! What are we supposed to think?"
    return intro, "I like their company. That’s all I want to say.", "Were you watching me all night?"


def answer(ticket, player, other, reply):
    row = next(item for item in history_beginning(player)[SEATING] if item == ticket["seat"])
    row["reply"] = reply
    friendly = row.get("close")
    if reply == "leave":
        return "[You turn away without answering.]"
    if reply == "ask":
        if friendly:
            return ("I won’t pry. Just be careful who sees you." if temperament(other) == "quiet" else
                    "I’m glad you’ve found a friend. You could have saved me a spot too, you know.")
        if row.get("repeated"):
            return "That’s what worries me. Every Gathering you go straight to the same cat. How long before the others notice?"
        return "I hope you remember which side of the border you’ll be standing on tomorrow."
    if friendly:
        if row.get("repeated"):
            return "I keep saving you a place. I suppose I can stop doing that now. [t_c looks down at their paws.]"
        return "I was looking for you. There’s a difference."
    return "You weren’t exactly hiding. [t_c stalks away, tail lashing.]"
