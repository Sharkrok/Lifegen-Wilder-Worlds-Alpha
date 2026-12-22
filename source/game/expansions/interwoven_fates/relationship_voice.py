from hashlib import sha256

from dialogue.voices import voice


PROPOSALS = {
    "shy": (
        "{partner} keeps glancing at you and looking away. “Would you mind if I called you my mate? Only if you'd like that too.”",
        "“There's something I've wanted to ask you for a while.” {partner} swallows. “Would you be my mate?”",
    ),
    "playful": (
        "{partner} flicks a leaf onto your paw. “That was my very impressive courting gift. Any chance you'd like to be my mate?”",
        "“I've been practicing the grandest speech any cat has ever heard.” {partner} grins, then grows serious. “Actually, all I want to know is if you'll be my mate.”",
    ),
    "proud": (
        "“I know what I want from my life.” {partner} sits a little taller. “And I'd like you to be part of it. Will you be my mate?”",
        "{partner} studies your face. “I'll say it first. I want to be your mate. I hope you want the same.”",
    ),
    "compassionate": (
        "{partner} brushes their muzzle against your cheek. “You make even the hard days feel a little softer. Could we be mates?”",
        "“I want to care for you properly, through everything.” {partner} purrs. “If you'll have me, I'd love to be your mate.”",
    ),
    "abrasive": (
        "“Oh, mouse dung.” {partner} lashes their tail, then looks right at you. “I've been putting this off. Would you be my mate?”",
        "{partner} snorts softly. “I'm terrible at saying things nicely. But I'd rather be your mate than keep dancing around it.”",
    ),
    "reserved": (
        "For a long while, {partner} says nothing. When they finally speak, their voice is low. “I don't let many cats this close. I'd like to be your mate.”",
        "{partner} settles beside you. “I feel at ease with you. That's rare for me. Would you call me your mate?”",
    ),
    "insecure": (
        "“I've wondered if I'm getting ahead of myself.” {partner} shifts their paws. “Would you really want me as your mate?”",
        "{partner} starts to speak twice before managing it. “I like the way you look at me. Do you think we could be mates?”",
    ),
    "wise": (
        "“We've had time to learn what we mean to each other.” {partner} watches you calmly. “I'd like to take the next step. What do you think?”",
        "“I didn't want to rush a decision that matters to us both.” {partner} dips their head. “I'm ready to call you my mate, if you are.”",
    ),
    "bloodthirsty": (
        "{partner} gives an unexpectedly soft rumble. “I've got no patience for most cats. You're different. I'd like you as my mate.”",
        "“I don't usually ask twice.” {partner} hesitates. “But this matters. Would you be my mate?”",
    ),
    "dark_minded": (
        "“You know parts of me I wouldn't show most cats.” {partner} tilts their head. “Are you willing to be my mate, knowing that?”",
        "{partner} watches you closely. “I don't give away promises lightly. I'd like to make one with you.”",
    ),
    "loyal": (
        "“My Clan is important to me. So are you.” {partner} takes a steady breath. “I want to be your mate, if we can make room for both.”",
        "{partner} straightens. “When I make a promise, I mean it. Would you like us to become mates?”",
    ),
    "bold": (
        "{partner} gives you a bright grin. “I've faced worse than a nervous heart. Would you be my mate?”",
        "“Let's stop wondering what the other one is thinking.” {partner} leans a fraction closer. “I want us to be mates.”",
    ),
    "clever": (
        "{partner} taps a claw against the ground. “I've considered a dozen clever ways of asking this. None are better than just asking whether you'll be my mate.”",
        "“I've reached a conclusion after extensive investigation.” {partner} smiles. “I'm rather fond of you. Mate-level fond, actually.”",
    ),
    "gentle": (
        "{partner} looks at you warmly. “I'd be happy to share whatever life we can find together. Would you like to be my mate?”",
        "“Take all the time you need to answer,” {partner} murmurs. “I've been hoping we could call each other mates.”",
    ),
    "honest": (
        "“I'll be straightforward.” {partner} meets your gaze. “I want to be your mate. Do you feel the same?”",
        "{partner} sighs with a small smile. “I don't want to hide how much you mean to me anymore. At least, from you. Would you be my mate?”",
    ),
    "disciplined": (
        "{partner} takes a measured breath. “I've thought this through. Even with our duties, I want to make time for you as your mate.”",
        "“I've made sure I really mean this before saying it.” {partner} meets your gaze. “Will you be my mate?”",
    ),
    "eccentric": (
        "{partner} gazes up for a moment. “I was wondering what I'd wish for if I could ask the stars for anything. It turns out I'd quite like you to be my mate.”",
        "“Every time I see something interesting, I think about telling you.” {partner} blinks dreamily. “I'd like that to keep happening. As mates, maybe?”",
    ),
    "sociable": (
        "“I talk to plenty of cats, you know.” {partner} gives you a crooked smile. “You're the one I look forward to meeting most. Would you be my mate?”",
        "{partner} makes a little flourish with their tail. “I have a question for my favorite cat on this side of the clearing. Would you be my mate?”",
    ),
    "gloomy": (
        "“I don't get happy about many things lately.” {partner} looks up. “But when I see you, I do. Would you be my mate?”",
        "{partner} watches the shadows for a while. “I keep thinking how much harder all this would be without you. I'd like us to be mates.”",
    ),
}


ACCEPTANCES = {
    "shy": "{partner} blushes beneath their fur. “Yes. I hoped you felt the same.”",
    "playful": "{partner} gives a delighted little hop. “Yes! Oh, finally!”",
    "proud": "{partner} lifts their chin, apparently trying to hide a grin. “Of course. I'm glad you asked.”",
    "compassionate": "{partner}'s eyes soften. “I'd love that. I'm so glad we've found each other.”",
    "abrasive": "{partner} flicks their ears. “Yes. Don't look so surprised. I've liked you for ages.”",
    "reserved": "{partner} holds your gaze, then offers a small, sincere smile. “Yes. I'd like that.”",
    "insecure": "{partner} blinks several times. “Really? With me?” They tentatively lean closer. “Yes.”",
    "wise": "{partner} nods thoughtfully. “Yes. I think we're ready for that.”",
    "bloodthirsty": "A rare warm smile breaks across {partner}'s face. “Yes. Most definitely.”",
    "dark_minded": "{partner} looks searchingly at you. “Then you know what you're asking. Yes.”",
    "loyal": "{partner} presses their forehead to yours. “Yes. You have my word.”",
    "bold": "{partner} purrs loudly. “Absolutely. I was about to ask you the same thing.”",
    "clever": "{partner} gives a small laugh. “Excellent. That saves me trying to work out how to ask you.”",
    "gentle": "{partner} gently touches your cheek. “Yes. That would make me very happy.”",
    "honest": "{partner} answers without hesitation. “Yes. I mean that with all my heart.”",
    "disciplined": "{partner} lets their carefully held composure slip into a smile. “Yes. I've been ready for a while.”",
    "eccentric": "{partner} seems almost too delighted to find words. “Yes. Oh, I'm going to remember this night.”",
    "sociable": "{partner} grins from ear to ear. “Yes! You have no idea how long I've wanted to hear that.”",
    "gloomy": "{partner} looks unexpectedly bright. “Yes. I didn't think I'd get something quite this good.”",
}


DEFERRALS = {
    "shy": "{partner} looks down. “Could you give me a little longer? It's a lot to think about.”",
    "playful": "{partner}'s grin fades. “Oh. I thought we were just enjoying ourselves for now. Can we keep doing that?”",
    "proud": "{partner} tilts their head. “I won't make a promise before I'm certain of it.”",
    "compassionate": "{partner} gives you an apologetic look. “I don't want to hurt you. I couldn't say yes when I'm not ready.”",
    "abrasive": "{partner} shakes their head. “You're getting ahead of yourself. Give me some time.”",
    "reserved": "{partner} is quiet before responding. “I'm not comfortable making that commitment yet.”",
    "insecure": "{partner} folds their ears. “What if I can't be what you want? I'd rather wait.”",
    "wise": "{partner} takes a thoughtful breath. “I think we'd be better off allowing things to develop a little further.”",
    "bloodthirsty": "{partner} looks away with a small huff. “I'm not ready to promise anyone that much.”",
    "dark_minded": "{partner} studies your expression. “I like having you in my life. That's as far as I'm willing to go right now.”",
    "loyal": "{partner} glances back toward their territory. “That's a serious promise. I need time to consider it properly.”",
    "bold": "{partner} meets your eyes. “I'd tell you if I were ready. Right now, I'm not.”",
    "clever": "{partner} taps the ground with a claw. “We're making a few assumptions here. I'd like to know one another a little better first.”",
    "gentle": "{partner} gives a small, sympathetic smile. “I'm fond of you. Please let me get there in my own time.”",
    "honest": "{partner} looks at you steadily. “I'd be lying if I said I was ready to be mates.”",
    "disciplined": "{partner} considers the question carefully. “I haven't worked out how I would manage a promise like that. I'd prefer to wait.”",
    "eccentric": "{partner} blinks, lost in thought. “Oh. I hadn't pictured anything quite so far ahead yet.”",
    "sociable": "{partner} offers a slightly awkward smile. “I really enjoy seeing you. I just haven't decided about becoming mates.”",
    "gloomy": "{partner} lets out a tired sigh. “I don't want to tell you yes and then disappoint you. Give me some time.”",
}


CRUSH_RECIPROCAL = {
    "shy": "{partner}'s ears warm. “I thought I was the only one feeling like this.”",
    "playful": "{partner} bursts into a delighted laugh. “Oh good! I was worried I was the only one getting all flustered around here.”",
    "proud": "{partner} looks quite pleased with themselves. “I was hoping you'd work up the courage to say that. I feel it too.”",
    "compassionate": "“I've been looking forward to seeing you more than I can explain.” {partner} purrs. “I feel the same.”",
    "abrasive": "{partner} ducks their head with a reluctant smile. “Well, that explains why it's so hard to stop thinking about you.”",
    "reserved": "{partner} takes a long breath. “I haven't told anyone. But yes, I have feelings for you too.”",
    "insecure": "{partner} blinks at you in disbelief. “You really do? I was scared I was imagining it.”",
    "wise": "“I've noticed how my feelings have changed as we've grown closer,” {partner} says. “I'm glad it's mutual.”",
    "bloodthirsty": "{partner} gives you a rare, genuine smile. “Funny. I was starting to think I liked you a little too much.”",
    "dark_minded": "{partner} watches you intently. “I don't say things like this often. But it's true for me too.”",
    "loyal": "{partner} sighs, then meets your eyes. “I've tried to ignore it because of our Clans. I can't deny how I feel.”",
    "bold": "{partner} lets out a triumphant purr. “Good! I was just about to tell you myself.”",
    "clever": "“Well, that answers something I've been wondering.” {partner} smiles. “I've started feeling that way too.”",
    "gentle": "{partner} looks at you fondly. “I'm glad you felt comfortable telling me. I've been feeling much the same.”",
    "honest": "{partner} nods. “I like you too. More than a friend, if we're being honest.”",
    "disciplined": "{partner}'s composed expression breaks into a small smile. “I've thought about it a great deal. Yes, I feel the same.”",
    "eccentric": "{partner}'s eyes brighten. “So that's why everything seems a little nicer when you're around. I wondered.”",
    "sociable": "{partner} beams. “You have no idea how much I've wanted to hear those words from you.”",
    "gloomy": "{partner} looks up in surprise. “I didn't think you'd feel that way about me. I'm glad you do. I like you too.”",
}


CRUSH_UNCERTAIN = {
    "shy": "{partner} glances at their paws. “I don't know yet. Could we spend a little more time together?”",
    "playful": "{partner} blinks, momentarily losing their grin. “Well, that caught me off guard. I suppose we could see where things go.”",
    "proud": "{partner} hums thoughtfully. “I hadn't considered it. Give me the chance to make up my own mind.”",
    "compassionate": "“I'm glad you trusted me enough to say that.” {partner} hesitates. “I'm still figuring out how I feel.”",
    "abrasive": "{partner} flicks an ear. “Huh. Didn't expect that. Ask me again after we've had a few more conversations.”",
    "reserved": "{partner} lowers their voice. “I haven't decided how I feel. I would rather take this slowly.”",
    "insecure": "{partner} looks flustered. “I don't want to get this wrong. Can we just keep meeting for now?”",
    "wise": "{partner} considers the confession. “Feelings can change as we learn about each other. Let's allow them to develop naturally.”",
    "bloodthirsty": "{partner} watches you curiously. “I can't say I feel quite the same yet. I'm willing to keep seeing you.”",
    "dark_minded": "{partner} tilts their head. “Interesting. I hadn't realized you were thinking that way. I'd like some time.”",
    "loyal": "{partner} looks toward their side of the boundary. “There's a lot to consider. I'd like to think about it.”",
    "bold": "{partner} chuckles softly. “You've surprised me. I'm curious, though. Let's keep seeing each other.”",
    "clever": "{partner} considers the question with a slight grin. “I haven't gathered enough evidence to know that yet.”",
    "gentle": "“I'm not quite sure about my own feelings,” {partner} admits. “But I'm happy to get to know you better.”",
    "honest": "{partner} says, “I can't honestly tell you I feel the same yet. I do enjoy being around you.”",
    "disciplined": "{partner} pauses. “I hadn't given this enough thought to answer properly. We'll see.”",
    "eccentric": "{partner} blinks slowly. “Oh! I need a little while for that thought to settle.”",
    "sociable": "{partner} gives you a bashful smile. “I really enjoy our company. I haven't decided if it's that kind of feeling.”",
    "gloomy": "{partner} breathes out softly. “I hadn't imagined that happening. Give me some time to get used to the idea.”",
}


CRUSH_DECLINED = {
    "shy": "{partner} shifts their paws uneasily. “I'm sorry. I just don't have those feelings for you.”",
    "playful": "{partner} grows unusually still. “You're good company, honestly. I don't think of you that way, though.”",
    "proud": "{partner} lifts their chin. “I appreciate your honesty. You deserve an honest answer too. I don't feel the same.”",
    "compassionate": "{partner} looks at you gently. “I don't want to hurt you, but it wouldn't be fair to pretend.”",
    "abrasive": "{partner} flicks their tail. “Sorry. I don't want that kind of relationship with you.”",
    "reserved": "After a brief silence, {partner} says, “I'd rather keep things as they are.”",
    "insecure": "{partner} folds their ears. “I hope you're not upset with me, but I haven't felt that way.”",
    "wise": "{partner} gives a sympathetic nod. “Affection doesn't always grow into romance. I don't think mine will.”",
    "bloodthirsty": "{partner} looks at you directly. “I don't share those feelings. It's better you know.”",
    "dark_minded": "{partner} narrows their eyes in thought. “I don't see our relationship going in that direction.”",
    "loyal": "{partner} lets out a small sigh. “I respect you, but my feelings toward you have stayed friendly.”",
    "bold": "{partner} answers plainly. “I'm flattered, but I don't feel the same way.”",
    "clever": "{partner} smiles apologetically. “I can't think of a clever way to soften this. It isn't how I feel about you.”",
    "gentle": "{partner} lowers their voice. “Thank you for telling me. I can't return those feelings, and I'm sorry.”",
    "honest": "{partner} takes a breath. “I won't mislead you. I feel friendship, nothing more.”",
    "disciplined": "{partner} considers you carefully. “I don't think it would be fair to encourage you. My feelings aren't romantic.”",
    "eccentric": "{partner} looks startled, then shakes their head. “Oh. I'm sorry, I hadn't been thinking about us that way at all.”",
    "sociable": "{partner} offers a small, sad smile. “I hope you know that I enjoy seeing you. I just don't feel anything romantic.”",
    "gloomy": "{partner} looks down. “I wish I could give you the answer you want. I don't feel the same.”",
}


def line(table, speaker, listener, tick, fallback):
    traits = voice(getattr(getattr(speaker, "personality", None), "trait", ""))
    options = table.get(next((kind for kind in table if kind in traits), ""), fallback)
    if isinstance(options, str):
        return options
    seed = sha256(f"{speaker.ID}:{listener.ID}:{tick}:{options[0]}".encode()).digest()
    return options[int.from_bytes(seed[:4], "big") % len(options)]
