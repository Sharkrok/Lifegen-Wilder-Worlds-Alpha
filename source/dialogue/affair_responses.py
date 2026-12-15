"""Reviewed consent responses; discovery is a separate outcome."""
POOLS = ({'all': ('accept',),
  'expansion': None,
  'id': 'affair.accept',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('affair.accept.1',
                "I know what you're asking. I want you here, and I won't "
                'pretend I misunderstood simply because understanding makes '
                'this harder.',
                ()),
               ('affair.accept.2',
                "I know what you're asking, and my answer is yes. I want this "
                "too, even though wanting it doesn't make every part simple.",
                ()),
               ('affair.accept.3',
                "Come closer. I don't know how I'll feel about every part of "
                "this tomorrow, but I'm not going to lie about wanting you "
                'now.',
                ()),
               ('affair.accept.4',
                'Yes. Before either of us starts inventing a reason that '
                'sounds better, let me say it plainly: I want this too.',
                ()))},
 {'all': ('reject',),
  'expansion': None,
  'id': 'affair.reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('affair.reject.1',
                "No. I understood the offer, and I don't want it. Please don't "
                'make me regret answering you plainly.',
                ()),
               ('affair.reject.2',
                "I'm not going with you. You can be disappointed, but that "
                "isn't something I can fix by changing my answer.",
                ()),
               ('affair.reject.3',
                'Stop there. Whatever you imagined happening between us, I '
                "haven't agreed to it.",
                ()),
               ('affair.reject.4',
                "I'd rather we ended this conversation now. There's no kinder "
                'version of my answer waiting underneath this one.',
                ()))},
 {'all': ('accept', 'close', 'trust_high'),
  'expansion': None,
  'id': 'affair.accept_close',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('affair.accept_close.1',
                'I know you too well to pretend this means nothing. If we do '
                'this, I need us to keep speaking honestly afterwards, even '
                'when honesty becomes less pleasant.',
                ()),
               ('affair.accept_close.2',
                "You already matter to me. That's why this frightens me more "
                "than a passing impulse would. It's also why I haven't asked "
                'you to leave.',
                ()),
               ('affair.accept_close.3',
                "I don't want tomorrow to turn us into cats who can't look at "
                "each other. Tell me we're still going to talk, whatever else "
                'becomes difficult.',
                ()),
               ('affair.accept_close.4',
                'Yes, I want you. I wanted you before this moment too. Saying '
                'it makes everything feel less simple and more true.',
                ()))},
 {'all': ('accept', 'shy'),
  'expansion': None,
  'id': 'affair.accept_shy',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('affair.accept_shy.1',
                "I do want this. I'm going to need you to ask instead of "
                'guessing when I go quiet, though. Quiet can mean several '
                'things for me.',
                ()),
               ('affair.accept_shy.2',
                "Could we slow down? I'm saying yes. I just want time to hear "
                'myself say it without feeling as though the whole forest is '
                'listening.',
                ()),
               ('affair.accept_shy.3',
                'I want to be close to you. Admitting that is difficult, but I '
                "don't want my quiet answer to sound uncertain.",
                ()),
               ('affair.accept_shy.4',
                "Stay. I know I keep looking away, but I'm trying to find the "
                'courage to say what I want, and what I want is for you to '
                'stay.',
                ()))},
 {'all': ('accept', 'playful'),
  'expansion': None,
  'id': 'affair.accept_playful',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('affair.accept_playful.1',
                'I was going to make you ask more gracefully. Then I noticed '
                'how much I wanted to say yes and decided not to waste our '
                'time.',
                ()),
               ('affair.accept_playful.2',
                'I hope the next part of your plan involved me agreeing, '
                'because I would rather like to say yes.',
                ()),
               ('affair.accept_playful.3',
                'I could pretend you surprised me. Would that make you feel '
                'more impressive? Come here before I start being sensible.',
                ()),
               ('affair.accept_playful.4',
                'You picked a terrible moment for me to remember how much I '
                'like your company. Or an excellent one, depending on how '
                "honest we're being.",
                ()))},
 {'all': ('accept', 'proud'),
  'expansion': None,
  'id': 'affair.accept_proud',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('affair.accept_proud.1',
                "I make my own choices. This is one of them. Don't mistake "
                'that for my being willing to let you make the next ten on my '
                'behalf.',
                ()),
               ('affair.accept_proud.2',
                "I want you here. I won't apologise for knowing what I want, "
                "but I won't accept being treated as a decision you made alone "
                'either.',
                ()),
               ('affair.accept_proud.3',
                "We both know what we've agreed to. Whatever happens "
                "afterwards, don't reduce me to a mistake you were too weak to "
                'avoid.',
                ()),
               ('affair.accept_proud.4',
                'Yes. And I expect the same honesty from you afterwards, when '
                'this choice may feel harder to explain.',
                ()))},
 {'all': ('accept', 'trust_low'),
  'expansion': None,
  'id': 'affair.accept_distrust',
  'none': (),
  'variants': (('affair.accept_distrust.1',
                "Wanting you doesn't mean I trust every promise you've brought "
                'with you. Leave the promises out of it. I need you to be '
                'honest about this moment.',
                ()),
               ('affair.accept_distrust.2',
                "Yes, but don't mistake wanting this for trusting you "
                'completely. I need us to be honest about the difference.',
                ()),
               ('affair.accept_distrust.3',
                "I'm choosing this with my eyes open. Don't assume that it "
                'will settle everything difficult between us.',
                ()),
               ('affair.accept_distrust.4',
                'We can want the same thing and still have a difficult '
                "conversation ahead. I'd like us to remember that.",
                ()))},
 {'all': ('accept', 'sick'),
  'expansion': None,
  'id': 'affair.accept_sick',
  'none': ('trust_low',),
  'variants': (('affair.accept_sick.1',
                'I want you here, but I need to set the pace. Being glad you '
                "came doesn't mean I have strength to spare.",
                ()),
               ('affair.accept_sick.2',
                'Yes. Stay where I can reach you without getting up. Today I '
                'need wanting someone to be something gentle.',
                ('target_resting',)),
               ('affair.accept_sick.3',
                "I'm tired, and I may need to stop. I need to know you'll "
                'listen the first time I say so.',
                ('target_resting',)),
               ('affair.accept_sick.4',
                "I can be ill and still know I want you near me. Just don't "
                "ask me to pretend I'm feeling better than I am.",
                ()))},
 {'all': ('reject', 'sick'),
  'expansion': None,
  'id': 'affair.reject_sick',
  'none': (),
  'variants': (('affair.reject_sick.1',
                "I need rest. I don't want to spend what little strength I "
                'have making my refusal easier for you to hear.',
                ()),
               ('affair.reject_sick.2',
                "No. Coming to see me while I'm ill doesn't mean I've invited "
                'anything else.',
                ()),
               ('affair.reject_sick.3',
                "I'd like you to leave now. Please make this the one thing I "
                "don't have to struggle with today.",
                ()),
               ('affair.reject_sick.4',
                "I'm too unwell for this conversation, and I don't want what "
                "you're offering. Those are both reasons to stop.",
                ()))},
 {'all': ('accept', 'grieving'),
  'expansion': None,
  'id': 'affair.accept_grieving',
  'none': ('trust_low',),
  'variants': (('affair.accept_grieving.1',
                "I want to be close to you. I need you to understand that I'm "
                'still grieving, and I might feel more than one thing at once.',
                ()),
               ('affair.accept_grieving.2',
                "Yes. But don't tell me this will take the hurt away. I don't "
                "want a cure from you. I want you to hear what I'm actually "
                'asking for.',
                ()),
               ('affair.accept_grieving.3',
                'I may go quiet. I may cry. I still want you here, if you can '
                'stay without needing me to become someone easier.',
                ()),
               ('affair.accept_grieving.4',
                "Let me choose this without explaining it as loneliness. I'm "
                "lonely, yes. I'm also here with you because I want to be.",
                ()))},
 {'all': ('grieving', 'reject'),
  'expansion': None,
  'id': 'affair.reject_grieving',
  'none': (),
  'variants': (('affair.reject_grieving.1',
                "I could welcome company. This isn't the company I want. "
                "Please don't make being around you something else that hurts.",
                ()),
               ('affair.reject_grieving.2',
                "No. I need a place where being vulnerable doesn't become "
                'something I have to defend.',
                ()),
               ('affair.reject_grieving.3',
                "You may believe this would comfort me. I'm telling you it "
                "wouldn't. I need my answer to matter more than your idea of "
                'what I need.',
                ()),
               ('affair.reject_grieving.4',
                "I can't do this, and I don't want to. Don't ask which part "
                'you might be able to change.',
                ()))},
 {'all': ('accept', 'shunned'),
  'expansion': None,
  'id': 'affair.accept_shunned',
  'none': ('trust_low',),
  'variants': (('affair.accept_shunned.1',
                "I want this. But I need to know you'll still look at me "
                "afterwards when there's nothing secret about where we're "
                'standing.',
                ()),
               ('affair.accept_shunned.2',
                "Don't treat me as though I'm grateful enough to accept "
                "anything. I'm choosing you. I need you to understand that I'm "
                'still making a choice.',
                ()),
               ('affair.accept_shunned.3',
                "Yes. For a little while I'd like to feel like a cat somebody "
                'wants beside them. Let that be honest, even if the rest is '
                'complicated.',
                ()),
               ('affair.accept_shunned.4',
                "Come here. I'm tired of letting the camp decide which parts "
                "of my life I'm allowed to want.",
                ()))},
 {'all': ('reject', 'shunned'),
  'expansion': None,
  'id': 'affair.reject_shunned',
  'none': (),
  'variants': (('affair.reject_shunned.1',
                "You thought I'd be easier to persuade now? I hope I'm wrong "
                'about that. Either way, the answer is no.',
                ()),
               ('affair.reject_shunned.2',
                "I don't want this. Loneliness isn't permission, and being "
                "shunned hasn't made my answer worth less.",
                ()),
               ('affair.reject_shunned.3',
                "I would welcome someone coming simply to talk. I don't want "
                "what you're offering, and I'd like you to leave now.",
                ()),
               ('affair.reject_shunned.4',
                "There are things I miss. This isn't one of them. Don't decide "
                "for me just because you can see I'm unhappy.",
                ()))},
 {'all': ('hostile', 'reject'),
  'expansion': None,
  'id': 'affair.reject_hostile',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('affair.reject_hostile.1',
                "There is no welcome for this offer. I don't want you close to "
                'me, and I would like you to leave.',
                ()),
               ('affair.reject_hostile.2',
                "Absolutely not. Find a way to cope with that which doesn't "
                'involve asking me again.',
                ()),
               ('affair.reject_hostile.3',
                "Whatever story you told yourself about us, you've left my "
                "opinion out of it. Here's my opinion: leave.",
                ()),
               ('affair.reject_hostile.4',
                "I don't want you near me. That isn't coyness, and it isn't a "
                'challenge.',
                ()))},
 {'all': ('loyal', 'reject', 'target_has_mate'),
  'expansion': None,
  'id': 'affair.reject_loyal',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('affair.reject_loyal.1',
                "I have a mate. I don't want to turn going home into something "
                'I have to rehearse an explanation for.',
                ()),
               ('affair.reject_loyal.2',
                "No. My feelings aren't yours to weigh against what you think "
                'I could get away with.',
                ()),
               ('affair.reject_loyal.3',
                'I chose my mate. If something between us needs changing, that '
                'conversation belongs with them before it belongs with you.',
                ()),
               ('affair.reject_loyal.4',
                "You can tell me nobody would know. I would. That's enough of "
                'an answer for me.',
                ()))},
 {'all': ('player_has_mate', 'reject'),
  'expansion': None,
  'id': 'affair.reject_player_mated',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('affair.reject_player_mated.1',
                "You have a mate. If you're unhappy, tell them. I won't become "
                "the place you put a conversation you don't want to have.",
                ()),
               ('affair.reject_player_mated.2',
                "I'm not interested in being something you hide on your way "
                "home. Whatever you think you're offering, it isn't enough.",
                ()),
               ('affair.reject_player_mated.3',
                'No. Sort out what you want from your own relationship before '
                'you ask me to stand inside the confusion.',
                ()),
               ('affair.reject_player_mated.4',
                "Don't explain how little it would mean. You're asking me to "
                "matter so little that someone else needn't know. I don't want "
                'that.',
                ()))},
 {'all': ('accept', 'guilty', 'target_has_mate'),
  'expansion': None,
  'id': 'affair.accept_guilty',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('affair.accept_guilty.1',
                "I keep thinking about going home. I want you here anyway. I'm "
                'not proud of being able to mean both things.',
                ()),
               ('affair.accept_guilty.2',
                "Don't tell me it doesn't matter. It matters, and I'm still "
                'choosing it. I need to at least be honest about that much.',
                ()),
               ('affair.accept_guilty.3',
                "Yes. I wish saying it felt simpler. I wish wanting you didn't "
                'also mean knowing whom I could hurt.',
                ()),
               ('affair.accept_guilty.4',
                "I can't pretend I forgot my mate for a moment. I haven't "
                "forgotten. That makes this a choice, and I'm frightened of "
                'what it says about me.',
                ()))},
 {'all': ('accept', 'grieving', 'sick'),
  'expansion': None,
  'id': 'affair.accept_sick_grieving',
  'none': (),
  'variants': (('affair.accept_sick_grieving.1',
                "I want you beside me. I don't have much strength and I don't "
                "have much lightness to offer. Please don't make me pretend "
                'otherwise.',
                ('target_resting',)),
               ('affair.accept_sick_grieving.2',
                'Stay, but let me tell you when I need to rest. Everything in '
                'me is tired, even the parts that are glad you came.',
                ('target_resting',)),
               ('affair.accept_sick_grieving.3',
                "I'm choosing your company. That isn't a promise that I won't "
                'feel ill or sad halfway through being happy to have it.',
                ('target_resting',)))},
 {'all': ('close', 'reject'),
  'expansion': None,
  'id': 'combinations.affair_reject_close',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('combinations.affair_reject_close.1',
                "I don't want this. I do want you in my life. Please don't "
                'make me choose between lying to you and losing an ordinary '
                'conversation with you.',
                ()),
               ('combinations.affair_reject_close.2',
                "You know how much you matter to me. That isn't permission to "
                "assume I'll want every kind of closeness you do.",
                ()),
               ('combinations.affair_reject_close.3',
                'No. I need to be able to trust you with that answer as much '
                "as I've trusted you with everything else.",
                ('trust_high',)))},
 {'all': ('reject', 'shy', 'sick'),
  'expansion': None,
  'id': 'combinations.affair_sick_shy',
  'none': ('grieving',),
  'variants': (('combinations.affair_sick_shy.1',
                "Please leave. I'm finding it hard to say no clearly, and "
                'being tired is making that worse. I need you to understand me '
                'now.',
                ()),
               ('combinations.affair_sick_shy.2',
                "I don't want this. I'd like to rest, and I'd like to do it "
                'alone. Please let that be enough.',
                ()),
               ('combinations.affair_sick_shy.3',
                "No. I know I'm speaking quietly. It isn't because I'm "
                'uncertain.',
                ()))},
 {'all': ('grieving', 'proud', 'reject'),
  'expansion': None,
  'id': 'combinations.affair_grieving_proud',
  'none': (),
  'variants': (('combinations.affair_grieving_proud.1',
                "I know what I want well enough to tell you this isn't it. "
                "Don't make my grief an excuse to doubt my judgement.",
                ()),
               ('combinations.affair_grieving_proud.2',
                "You don't need to persuade me that life goes on. I'm living "
                'it. Today that includes deciding not to go with you.',
                ()),
               ('combinations.affair_grieving_proud.3',
                "I won't have this explained to me as something I need. I've "
                'answered. Show me enough respect to accept that.',
                ()))},
 {'all': ('abrasive', 'reject', 'shunned'),
  'expansion': None,
  'id': 'combinations.affair_shunned_abrasive',
  'none': ('grieving', 'sick'),
  'variants': (('combinations.affair_shunned_abrasive.1',
                'No. If you came expecting a lonely cat to make you feel '
                "irresistible, you've had a wasted walk.",
                ()),
               ('combinations.affair_shunned_abrasive.2',
                'I still get to be particular about whose company I want. '
                'Yours has just become a good deal less appealing.',
                ()),
               ('combinations.affair_shunned_abrasive.3',
                "Take the offer elsewhere. Being shut out of the Clan's "
                "conversation hasn't made me eager for every conversation I "
                'can get.',
                ()))},
 {'all': ('grieving', 'reject', 'shunned', 'sick'),
  'expansion': None,
  'id': 'combinations.affair_all_states_reject',
  'none': (),
  'variants': (('combinations.affair_all_states_reject.1',
                "No. Please don't ask me to list all the ways I'm hurting "
                "before you'll accept that. My answer ought to be enough by "
                'itself.',
                ()),
               ('combinations.affair_all_states_reject.2',
                'I need rest and someone I can speak to without being asked '
                "for more. If you can't be that someone, please leave quietly.",
                ()),
               ('combinations.affair_all_states_reject.3',
                "You may think you're offering comfort. I'm telling you what "
                "would comfort me: being heard the first time I say I don't "
                'want this.',
                ()))},
 {'all': ('former_kittypet', 'reject', 'wears_collar'),
  'expansion': 'colors-of-the-clans',
  'id': 'expansions.colors_affair_collar',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.colors_affair_collar.1',
                'No. And before you start making assumptions about where I '
                "came from, this has nothing to do with the collar. It's "
                'simply what I want.',
                ()),
               ('expansions.colors_affair_collar.2',
                "Wearing this collar doesn't tell you what kind of life I "
                'want. You can ask me, and you also have to listen to my '
                'answer.',
                ()),
               ('expansions.colors_affair_collar.3',
                "I'm not interested. You don't need a story about my old home "
                "to explain it, and I won't give you one.",
                ()))},
 {'all': ('reject', 'training_colleagues'),
  'expansion': 'the-warriors-path',
  'id': 'expansions.warrior_affair_reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.warrior_affair_reject.1',
                "We work together. I'd like to keep doing that without "
                'wondering whether a quiet moment will become a request for '
                'something more.',
                ()),
               ('expansions.warrior_affair_reject.2',
                "No. I value being able to trust you beside me when we're "
                "training. Don't make that harder by refusing to hear me now.",
                ()),
               ('expansions.warrior_affair_reject.3',
                "We can be training partners without choosing this. I'd like "
                'to keep that part of our lives as it is.',
                ()))},
 {'all': ('accept', 'safe_private_site', 'trust_high'),
  'expansion': 'beyond-the-borders',
  'id': 'expansions.borders_affair_accept',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.borders_affair_accept.1',
                "We can stay here a little longer. For once I don't want to "
                "know what's beyond the next bend. I like who's beside me at "
                'this one.',
                ()),
               ('expansions.borders_affair_accept.2',
                "I know the way home. Right now I'm choosing not to take it "
                'yet. Come and stay beside me.',
                ()),
               ('expansions.borders_affair_accept.3',
                'Yes, I want to stay with you. We should still listen for '
                "trouble. Being distracted doesn't make the territory stop "
                'being itself.',
                ()))},
 {'all': ('different_clans', 'gathering', 'reject'),
  'expansion': 'echoes-of-the-clans',
  'id': 'expansions.clans_affair_reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.clans_affair_reject.1',
                "I came to meet cats from other Clans. That isn't the same as "
                "wanting this. Don't mistake friendliness for an offer.",
                ()),
               ('expansions.clans_affair_reject.2',
                "No. I'd like to go back to the Gathering without you "
                'following and trying another version of the question.',
                ()),
               ('expansions.clans_affair_reject.3',
                "We're sharing one peaceful night. I'd rather spend it "
                'talking, without this kind of closeness. My answer is no.',
                ()))},
 {'all': ('accept', 'previous_affair_together', 'trust_high'),
  'expansion': 'interwoven-fates',
  'id': 'expansions.fates_affair_repeat',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.fates_affair_repeat.1',
                "I wondered whether you'd come back. I tried to tell myself I "
                "wasn't waiting to find out. Apparently I wasn't very "
                'convincing.',
                ()),
               ('expansions.fates_affair_repeat.2',
                "We can't keep calling this something that happened once. I "
                'want you here again, and I want us to be honest about the '
                'again.',
                ()),
               ('expansions.fates_affair_repeat.3',
                "Yes. But before we leave, tell me how you've been. I don't "
                'want us becoming cats who only know how to meet in one way.',
                ()))},
 {'all': ('dark_training_shared_secret', 'reject'),
  'expansion': 'echoes-and-embers',
  'id': 'expansions.embers_affair_reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.embers_affair_reject.1',
                "Sharing a secret doesn't mean I owe you closeness. If you "
                "value being trusted with mine, you'll hear that without "
                'making me say it twice.',
                ()),
               ('expansions.embers_affair_reject.2',
                'No. We can know things about each other that nobody else '
                'knows and still not want the same things.',
                ()),
               ('expansions.embers_affair_reject.3',
                "Don't confuse the danger we've shared with an answer I "
                "haven't given you. My answer is no.",
                ()))},
 {'all': ('player_claimed_destiny', 'reject'),
  'expansion': 'beneath-silverpelt',
  'id': 'expansions.silverpelt_affair_reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.silverpelt_affair_reject.1',
                "Don't tell me the stars want this. You asked me, and I've "
                "answered. Whatever you believe you saw, it doesn't speak in "
                'my place.',
                ()),
               ('expansions.silverpelt_affair_reject.2',
                "If there was a sign, you've interpreted it without asking "
                "what I want. You can stop interpreting now. I'm telling you "
                'plainly.',
                ()),
               ('expansions.silverpelt_affair_reject.3',
                "I won't argue with the sky over a choice that belongs to me. "
                'My answer is no.',
                ()))},
 {'all': ('grieving', 'mate_deceased', 'reject'),
  'expansion': 'a-thousand-moons',
  'id': 'expansions.moons_affair_reject',
  'none': (),
  'variants': (('expansions.moons_affair_reject.1',
                'I still miss my mate. If I ever want this, the wanting has to '
                'come from me. My answer is no.',
                ()),
               ('expansions.moons_affair_reject.2',
                "I'm still working out how to live a day that doesn't include "
                'them. I need to choose my own pace, and my answer is no.',
                ()),
               ('expansions.moons_affair_reject.3',
                "Missing my mate doesn't mean I'm asking you to take their "
                "place. I'm asking you to hear no without explaining my grief "
                'back to me.',
                ()))},
 {'all': ('accept', 'injured'),
  'expansion': None,
  'id': 'outcomes-and-roles.affair_injured_accept',
  'none': (),
  'variants': (('outcomes-and-roles.affair_injured_accept.1',
                'I want to be here with you, but I need you to listen when I '
                "say what is comfortable. Being close doesn't make the pain "
                'disappear.',
                ()),
               ('outcomes-and-roles.affair_injured_accept.2',
                'Yes, I want your company in this way. We will have to be '
                'patient with what my body can manage today.',
                ()),
               ('outcomes-and-roles.affair_injured_accept.3',
                'I have made my choice, and I need you to respect my limits as '
                'carefully as you would respect my answer.',
                ()))},
 {'all': ('injured', 'reject'),
  'expansion': None,
  'id': 'outcomes-and-roles.affair_injured_reject',
  'none': (),
  'variants': (('outcomes-and-roles.affair_injured_reject.1',
                'No. I need to be able to rest without wondering whether every '
                'kind visit will turn into another request I have to refuse.',
                ()),
               ('outcomes-and-roles.affair_injured_reject.2',
                'I am not agreeing to this. Please let that be enough, without '
                'asking whether you could persuade me on a better day.',
                ()),
               ('outcomes-and-roles.affair_injured_reject.3',
                'You have heard my answer. I need space to recover, and I '
                "don't want you making this part of what I have to deal with.",
                ()))},
 {'all': ('reject', 'reserved'),
  'expansion': None,
  'id': 'personalities-and-bonds.affair_reject_reserved',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.affair_reject_reserved.1',
                "No. I don't want to explain my private feelings in order to "
                'make that answer seem acceptable. It is the answer.',
                ()),
               ('personalities-and-bonds.affair_reject_reserved.2',
                "I'd prefer to leave it there. You don't need to understand "
                'every reason in order to respect the decision.',
                ()),
               ('personalities-and-bonds.affair_reject_reserved.3',
                "I'm not interested. Please don't interpret my lack of a scene "
                'as uncertainty.',
                ()))},
 {'all': ('accept', 'insecure'),
  'expansion': None,
  'id': 'personalities-and-bonds.affair_accept_insecure',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('personalities-and-bonds.affair_accept_insecure.1',
                'I want this. I need you to be clear with me afterwards, '
                'though. I know how easily I can turn quiet into believing '
                "you've begun to regret me.",
                ()),
               ('personalities-and-bonds.affair_accept_insecure.2',
                "Yes. Please don't make promises simply because I look as "
                "though I need them. I'd rather know what you can mean "
                'honestly.',
                ()),
               ('personalities-and-bonds.affair_accept_insecure.3',
                "I keep wondering why you chose me. I'm trying to let wanting "
                'you be enough for this moment without finding a reason to '
                'spoil it.',
                ()))},
 {'all': ('reject', 'wise'),
  'expansion': None,
  'id': 'personalities-and-bonds.affair_reject_wise',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.affair_reject_wise.1',
                "No. I don't think wanting a different answer will make "
                'another round of this conversation useful.',
                ()),
               ('personalities-and-bonds.affair_reject_wise.2',
                "I don't want what you're offering. We can let that be "
                'disappointing without turning it into an argument about '
                "whether I'm right to feel it.",
                ()),
               ('personalities-and-bonds.affair_reject_wise.3',
                "I've heard you carefully. Now I'd like you to hear me with "
                "the same care: this isn't something I choose.",
                ()))},
 {'all': ('accept', 'bloodthirsty'),
  'expansion': None,
  'id': 'personalities-and-bonds.affair_accept_bloodthirsty',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('personalities-and-bonds.affair_accept_bloodthirsty.1',
                'Yes, I want you here. I can make room for wanting someone '
                'close, and right now that someone is you.',
                ()),
               ('personalities-and-bonds.affair_accept_bloodthirsty.2',
                "Come closer. I know what I want, and I'm rather pleased "
                "you're finally asking about this part of it.",
                ()),
               ('personalities-and-bonds.affair_accept_bloodthirsty.3',
                'I can be gentle when I choose. I want to choose that with '
                'you, if we keep listening to each other.',
                ()))},
 {'all': ('former_mates', 'reject'),
  'expansion': None,
  'id': 'personalities-and-bonds.affair_former_mates_reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.affair_former_mates_reject.1',
                "No. I don't want to put us back into something familiar "
                'simply because deciding what comes after has been '
                'uncomfortable.',
                ()),
               ('personalities-and-bonds.affair_former_mates_reject.2',
                "You don't get to assume you still know my answer because "
                "there was a time you did. I'm telling you what it is now.",
                ()),
               ('personalities-and-bonds.affair_former_mates_reject.3',
                "I remember being close to you. This isn't how I want to "
                'revisit it. Please let the answer stay simple.',
                ()))},
 {'all': ('playful', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_playful_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_playful_reject.1',
                "I don't want this. We can stop here before this becomes "
                'something with consequences neither of us wanted to think '
                'about.',
                ()),
               ('voice-coverage-completion.affair_playful_reject.2',
                'You are asking for more than a little harmless fun. My answer '
                'is no, and I would like us to leave it there.',
                ()),
               ('voice-coverage-completion.affair_playful_reject.3',
                'Let me be clear, whatever else you might think of me. I '
                "haven't agreed, and I don't want to go further.",
                ()))},
 {'all': ('accept', 'compassionate'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_compassionate_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_compassionate_accept.1',
                "I want this too, but I won't pretend our feelings are the "
                'only ones that matter. We will need to face what follows '
                'honestly.',
                ()),
               ('voice-coverage-completion.affair_compassionate_accept.2',
                "Yes, I am choosing to be close to you. I don't want either of "
                'us treating that choice as though it has no weight beyond '
                'this moment.',
                ()),
               ('voice-coverage-completion.affair_compassionate_accept.3',
                "I care for you, and I know that doesn't make every part of "
                "this simple. Don't ask me to mistake wanting something for it "
                'being painless.',
                ('close',)))},
 {'all': ('compassionate', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_compassionate_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_compassionate_reject.1',
                "I don't want to become part of a hurt we have decided not to "
                'think about. My answer is no, and I need you to respect it.',
                ()),
               ('voice-coverage-completion.affair_compassionate_reject.2',
                "You may be looking for comfort, but this isn't comfort I can "
                'offer. I would rather leave you with an honest refusal than a '
                'promise I cannot keep.',
                ()),
               ('voice-coverage-completion.affair_compassionate_reject.3',
                "I can care about you and still refuse this. Please don't make "
                'compassion into another way of asking me to ignore my own '
                'limits.',
                ()))},
 {'all': ('abrasive', 'accept'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_abrasive_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_abrasive_accept.1',
                "Yes, I want this. I don't need you wrapping the decision in "
                "pretty words, and I don't want either of us pretending we "
                "didn't make it.",
                ()),
               ('voice-coverage-completion.affair_abrasive_accept.2',
                'Come closer, then. We both know what we are choosing, so '
                'leave the excuses outside instead of bringing them between '
                'us.',
                ()),
               ('voice-coverage-completion.affair_abrasive_accept.3',
                'I am not agreeing because you wore me down. I am agreeing '
                'because I want to, and I expect you to understand the '
                'difference.',
                ()))},
 {'all': ('accept', 'reserved'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_reserved_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_reserved_accept.1',
                'I have thought about what you are asking. My answer is yes, '
                'but I would rather let it be a quiet choice than a '
                'performance.',
                ()),
               ('voice-coverage-completion.affair_reserved_accept.2',
                "I want you close. There, I have said it plainly, and I don't "
                'need us to keep circling around the words.',
                ()),
               ('voice-coverage-completion.affair_reserved_accept.3',
                'Yes. Give me a moment to settle into the decision instead of '
                'asking me to explain every thought that brought me here.',
                ()))},
 {'all': ('insecure', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_insecure_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_insecure_reject.1',
                "I don't want to agree just because I am frightened of "
                'disappointing you. My answer is no, even if saying it makes '
                'me anxious.',
                ()),
               ('voice-coverage-completion.affair_insecure_reject.2',
                "I have been trying to find the gentlest words, but I don't "
                'want gentleness to leave you hoping. I am not choosing this.',
                ()),
               ('voice-coverage-completion.affair_insecure_reject.3',
                'I may be nervous about saying no, but I still mean it. Please '
                'trust me to know my own mind.',
                ()))},
 {'all': ('accept', 'wise'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_wise_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_wise_accept.1',
                'I understand what we are choosing, and I am choosing it too. '
                "Knowing there may be consequences doesn't make it an "
                'accidental decision.',
                ()),
               ('voice-coverage-completion.affair_wise_accept.2',
                "Yes. I won't offer us a story in which wanting each other "
                'makes every difficult part disappear, but I do want to be '
                'here.',
                ()),
               ('voice-coverage-completion.affair_wise_accept.3',
                'Let us be honest at least about this moment. I am not '
                "confused about my answer, and I don't want us disguising it "
                'as something that simply happened.',
                ()))},
 {'all': ('bloodthirsty', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_bloodthirsty_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_bloodthirsty_reject.1',
                "I know what you are asking, and I don't want it. You don't "
                'need to test whether I will become more interested if you ask '
                'again.',
                ()),
               ('voice-coverage-completion.affair_bloodthirsty_reject.2',
                "No. I choose where I put my attention, and this isn't where I "
                'want it. Let that be the end of the question.',
                ()),
               ('voice-coverage-completion.affair_bloodthirsty_reject.3',
                "You have mistaken intensity for agreement. I haven't given "
                'you the latter, and I expect you to understand that now.',
                ()))},
 {'all': ('accept', 'dark_minded'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_dark_minded_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_dark_minded_accept.1',
                'I want this too. Let us not dress the choice in innocence '
                "just because it feels easier to meet each other's eyes that "
                'way.',
                ()),
               ('voice-coverage-completion.affair_dark_minded_accept.2',
                'Yes, but remember that we are both choosing. I have no '
                'interest in becoming the excuse you use to explain your own '
                'decision later.',
                ()),
               ('voice-coverage-completion.affair_dark_minded_accept.3',
                'Come closer. We know enough about what we are doing to leave '
                'the convenient misunderstandings outside this moment.',
                ()))},
 {'all': ('dark_minded', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_dark_minded_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_dark_minded_reject.1',
                "I have thought about what you are offering, and it isn't "
                'something I want. You would be wise to take the answer '
                'without testing it.',
                ()),
               ('voice-coverage-completion.affair_dark_minded_reject.2',
                "No. I don't need to explain every reason for you to "
                'understand that I have made a decision about my own company.',
                ()),
               ('voice-coverage-completion.affair_dark_minded_reject.3',
                'You have mistaken understanding your intentions for sharing '
                'them. I know what you want, and I am not agreeing to it.',
                ()))},
 {'all': ('accept', 'loyal'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_loyal_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_loyal_accept.1',
                'I cannot call this an accident or pretend my feelings settle '
                'every obligation around us. I am choosing it, and I will have '
                'to answer for that choice.',
                ()),
               ('voice-coverage-completion.affair_loyal_accept.2',
                'Yes, I want to be close to you. I also know that wanting '
                "something doesn't make it simple, and I don't want either of "
                'us hiding behind that idea.',
                ()),
               ('voice-coverage-completion.affair_loyal_accept.3',
                "I have heard what you are asking. My answer is yes, but don't "
                "ask me to pretend the difficult parts are someone else's "
                'responsibility.',
                ()))},
 {'all': ('accept', 'bold'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_bold_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_bold_accept.1',
                'Yes, I want this. I would rather we paid attention to each '
                'other now, and kept listening as we go.',
                ()),
               ('voice-coverage-completion.affair_bold_accept.2',
                'Come closer, then. I am choosing this with you, and I have no '
                'intention of pretending I was swept along without a say.',
                ()),
               ('voice-coverage-completion.affair_bold_accept.3',
                'I know my answer. What matters now is that we keep listening '
                'to each other instead of treating the decision as permission '
                'to stop.',
                ()))},
 {'all': ('bold', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_bold_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_bold_reject.1',
                "No. Being willing to take risks doesn't mean I want every "
                "risk someone puts in front of me. This one isn't mine to "
                'take.',
                ()),
               ('voice-coverage-completion.affair_bold_reject.2',
                "I am not interested, and I don't need another attempt to "
                "convince me that I should be. Let's leave the answer where it "
                'is.',
                ()),
               ('voice-coverage-completion.affair_bold_reject.3',
                'This is a choice about what I want, not a challenge to prove '
                'something. My answer is no.',
                ()))},
 {'all': ('accept', 'clever'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_clever_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_clever_accept.1',
                'I could produce a very polished explanation for why we '
                "shouldn't. It would not be an honest explanation of what I am "
                'choosing now.',
                ()),
               ('voice-coverage-completion.affair_clever_accept.2',
                'Yes. Let us at least avoid the mistake of confusing a private '
                'decision with one that has no consequences beyond the moment.',
                ()),
               ('voice-coverage-completion.affair_clever_accept.3',
                'I know what you mean, and I want it too. No elaborate '
                'explanation would be more honest than saying that plainly.',
                ()))},
 {'all': ('clever', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_clever_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_clever_reject.1',
                'I have considered the question. Adding a more appealing '
                "explanation won't make the answer less of a no.",
                ()),
               ('voice-coverage-completion.affair_clever_reject.2',
                "You don't need to find the argument I have overlooked. This "
                "isn't a problem you solve by persuading me to want something "
                'different.',
                ()),
               ('voice-coverage-completion.affair_clever_reject.3',
                'I can understand why you are interested without agreeing to '
                "join you. Please don't confuse the two just because I heard "
                'you out.',
                ()))},
 {'all': ('accept', 'gentle'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_gentle_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_gentle_accept.1',
                'Yes, I want to be close to you. We can take our time and keep '
                'asking what feels right instead of rushing because the answer '
                'was yes.',
                ()),
               ('voice-coverage-completion.affair_gentle_accept.2',
                'I am choosing this too. Let us be careful with each other, '
                'even if the feelings around the choice are difficult to put '
                'into words.',
                ()),
               ('voice-coverage-completion.affair_gentle_accept.3',
                'Come and settle beside me. I want this moment to be something '
                'we both chose with room to speak honestly about our limits.',
                ()))},
 {'all': ('gentle', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_gentle_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_gentle_reject.1',
                "I don't want this. I know it may hurt to hear, but a kind "
                'refusal is more honest than an agreement made to spare your '
                'feelings.',
                ()),
               ('voice-coverage-completion.affair_gentle_reject.2',
                "Please don't ask me to soften the answer until it begins to "
                'sound like hope. I am not agreeing, and I need you to hear '
                'that.',
                ()),
               ('voice-coverage-completion.affair_gentle_reject.3',
                'I can care about how you feel without offering this kind of '
                'closeness. Let us stop before either of us mistakes kindness '
                'for consent.',
                ()))},
 {'all': ('accept', 'honest'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_honest_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_honest_accept.1',
                'I want this too. Whatever else we may need to face, I would '
                'rather begin by being truthful about the choice we are '
                'making.',
                ()),
               ('voice-coverage-completion.affair_honest_accept.2',
                'Yes. I am not going to tell myself a story in which I had no '
                "say, and I don't want you doing that either.",
                ()),
               ('voice-coverage-completion.affair_honest_accept.3',
                'I have thought about my answer, and I mean it. Let us keep '
                'speaking as plainly about what we need as we have about what '
                'we want.',
                ()))},
 {'all': ('honest', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_honest_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_honest_reject.1',
                'My answer is no. It would be easier to offer an excuse, but I '
                "don't want you waiting for a different day when the answer "
                "itself won't change.",
                ()),
               ('voice-coverage-completion.affair_honest_reject.2',
                'I understand what you have asked. I am not interested in '
                'agreeing to it, and I would rather be clear than leave you '
                'hoping.',
                ()),
               ('voice-coverage-completion.affair_honest_reject.3',
                "You don't need a longer explanation to make the refusal real. "
                'I have told you what I want, and I need you to respect it.',
                ()))},
 {'all': ('accept', 'disciplined'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_disciplined_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_disciplined_accept.1',
                'I have considered this, and I am choosing it too. That '
                "doesn't mean we can stop thinking about what we are doing to "
                'each other.',
                ()),
               ('voice-coverage-completion.affair_disciplined_accept.2',
                "Yes. I don't make the answer lightly, and I expect us both to "
                'keep listening as carefully after it as we did before.',
                ()),
               ('voice-coverage-completion.affair_disciplined_accept.3',
                'I know what I want in this moment. Let us not spoil the '
                'honesty of that by pretending we never paused to make a '
                'decision.',
                ()))},
 {'all': ('disciplined', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_disciplined_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_disciplined_reject.1',
                "I don't want this. Repeating the request is not practice that "
                'will eventually make a different answer feel right to me.',
                ()),
               ('voice-coverage-completion.affair_disciplined_reject.2',
                'I have made my decision, and I would like to return to the '
                'rest of my day without being asked to reconsider it.',
                ()),
               ('voice-coverage-completion.affair_disciplined_reject.3',
                'You have heard my answer. I am not interested in turning a '
                'clear boundary into a task you can keep trying to complete.',
                ()))},
 {'all': ('accept', 'eccentric'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_eccentric_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_eccentric_accept.1',
                'I have been searching for an elaborate way to explain my '
                'feelings. Perhaps I can begin with the simple part: yes, I '
                'want this too.',
                ()),
               ('voice-coverage-completion.affair_eccentric_accept.2',
                "You have my attention in a way I hadn't quite expected. I "
                'would like to stay with that feeling, if we keep listening to '
                'each other.',
                ()),
               ('voice-coverage-completion.affair_eccentric_accept.3',
                "Yes. I don't have a neat account of every thought that "
                'brought me here, but I know that this is a choice I want to '
                'make.',
                ()))},
 {'all': ('eccentric', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_eccentric_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_eccentric_reject.1',
                'I know I can take a wandering route through an answer, so I '
                "will make this one direct. No, I don't want this.",
                ()),
               ('voice-coverage-completion.affair_eccentric_reject.2',
                "There isn't a hidden invitation in my curiosity about you. I "
                'have heard the question, and I am not agreeing to it.',
                ()),
               ('voice-coverage-completion.affair_eccentric_reject.3',
                "Please don't keep translating my refusal into something more "
                'convenient. I mean what I said, even if I said it differently '
                'than you expected.',
                ()))},
 {'all': ('accept', 'sociable'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_sociable_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_sociable_accept.1',
                "Yes, I want to be here with you. For once I don't want to "
                'fill every quiet moment with another story; I want to pay '
                'attention to this one.',
                ()),
               ('voice-coverage-completion.affair_sociable_accept.2',
                'You have made your feelings clear, and I am glad to tell you '
                'that I share them. We can stop circling around that part now.',
                ()),
               ('voice-coverage-completion.affair_sociable_accept.3',
                'Come a little closer. I have enjoyed your company in so many '
                'ordinary ways that I would like to choose this kind of '
                'closeness too.',
                ('close',)))},
 {'all': ('reject', 'sociable'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_sociable_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_sociable_reject.1',
                "I like being able to welcome your company, but this isn't "
                "part of that welcome. I don't want us to go further.",
                ('close',)),
               ('voice-coverage-completion.affair_sociable_reject.2',
                'Spending time together can mean many things. This is a '
                'different question from simply keeping company, and my answer '
                'is no.',
                ()),
               ('voice-coverage-completion.affair_sociable_reject.3',
                "Please don't ask me to give up being friendly in order to "
                'make a boundary clear. I am not interested in this kind of '
                'closeness.',
                ()))},
 {'all': ('accept', 'gloomy'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_gloomy_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_gloomy_accept.1',
                'I want this too. I may not have a bright, easy way to show '
                'it, but I can tell you plainly that your closeness is '
                'welcome.',
                ()),
               ('voice-coverage-completion.affair_gloomy_accept.2',
                "Yes. I don't want either of us treating this as a cure for "
                'everything difficult, but I do want to share the moment with '
                'you.',
                ()),
               ('voice-coverage-completion.affair_gloomy_accept.3',
                "You don't need to make me into a happier version of myself "
                'before believing my answer. I am choosing this as I am.',
                ()))},
 {'all': ('gloomy', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_gloomy_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_gloomy_reject.1',
                "I don't want this, and I don't need you to explain my refusal "
                'away as part of a mood you might improve.',
                ()),
               ('voice-coverage-completion.affair_gloomy_reject.2',
                "No. Please don't make me comfort you about the answer while I "
                'am trying to find enough energy to say it clearly.',
                ()),
               ('voice-coverage-completion.affair_gloomy_reject.3',
                'I can be having a difficult day and still know my own mind. '
                'This kind of closeness is not what I want.',
                ()))},
 {'all': ('reject', 'shy'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_shy_reject_baseline',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_shy_reject_baseline.1',
                'I know what you are asking. My answer may be quiet, but it is '
                'no, and I need you to respect that.',
                ()),
               ('voice-coverage-completion.affair_shy_reject_baseline.2',
                "Please don't mistake my hesitation for agreement. I was "
                'trying to find a gentle way to refuse; I am not trying to be '
                'persuaded.',
                ()),
               ('voice-coverage-completion.affair_shy_reject_baseline.3',
                'I would rather have one difficult conversation here than '
                'spend every quiet moment afraid of who might discover us. I '
                "won't do this.",
                ()))},
 {'all': ('proud', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_proud_reject_baseline',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_proud_reject_baseline.1',
                "Do you really think I would be content to become someone's "
                'carefully hidden secret? You have badly mistaken what I want '
                'from you.',
                ()),
               ('voice-coverage-completion.affair_proud_reject_baseline.2',
                'If you cannot make an offer openly and honestly, you can keep '
                "it. I don't want what you are asking for.",
                ()),
               ('voice-coverage-completion.affair_proud_reject_baseline.3',
                'I expect more from a relationship than secrecy. There is '
                'nothing here that I want to agree to, and that is my answer.',
                ()))},
 {'all': ('abrasive', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_abrasive_reject_baseline',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_abrasive_reject_baseline.1',
                'No. Spare me the explanation about how complicated everything '
                'is. You asked, I answered, and I am not going to argue about '
                'it.',
                ()),
               ('voice-coverage-completion.affair_abrasive_reject_baseline.2',
                "Keep your voice down if you like; it won't change my answer. "
                'I am not interested in sneaking around with you.',
                ()),
               ('voice-coverage-completion.affair_abrasive_reject_baseline.3',
                "Don't drag me into a mess and call it affection. Take your "
                'offer elsewhere, and leave me out of whatever follows.',
                ()))},
 {'all': ('loyal', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.affair_loyal_reject_baseline',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.affair_loyal_reject_baseline.1',
                'Someone is trusting us to do better than this. I am not going '
                "to pretend that their trust stops mattering when they aren't "
                'standing beside us.',
                ()),
               ('voice-coverage-completion.affair_loyal_reject_baseline.2',
                'You may think keeping it secret would spare everyone pain. I '
                'think it would give that pain more time to grow. My answer is '
                'no.',
                ()),
               ('voice-coverage-completion.affair_loyal_reject_baseline.3',
                'If this matters to you, begin with honesty about the bonds '
                'already involved. Until then, there is nothing for us to '
                'discuss.',
                ()))})
NARRATIVES = {"After a hard day, you find solace in a_n's comforting words and gentle touch. You dream of a future where you and a_n can be together openly, but the thought of betraying m_n keeps haunting your thoughts.": 'You '
                                                                                                                                                                                                                 'and '
                                                                                                                                                                                                                 'a_n '
                                                                                                                                                                                                                 'choose '
                                                                                                                                                                                                                 'a '
                                                                                                                                                                                                                 'private '
                                                                                                                                                                                                                 'meeting. '
                                                                                                                                                                                                                 'For '
                                                                                                                                                                                                                 'now, '
                                                                                                                                                                                                                 'your '
                                                                                                                                                                                                                 'meeting '
                                                                                                                                                                                                                 'remains '
                                                                                                                                                                                                                 'secret '
                                                                                                                                                                                                                 'from '
                                                                                                                                                                                                                 'm_n.',
 'After discovering your affair, m_n, in a fit of rage, lunges at a_n. It takes the combined strength of several Clanmates to pull them apart. The rift in your relationship is palpable.': 'm_n '
                                                                                                                                                                                            'discovers '
                                                                                                                                                                                            'your '
                                                                                                                                                                                            'affair '
                                                                                                                                                                                            'with '
                                                                                                                                                                                            'a_n. '
                                                                                                                                                                                            'You '
                                                                                                                                                                                            'are '
                                                                                                                                                                                            'still '
                                                                                                                                                                                            'mates, '
                                                                                                                                                                                            'but '
                                                                                                                                                                                            'the '
                                                                                                                                                                                            'discovery '
                                                                                                                                                                                            'leaves '
                                                                                                                                                                                            'a '
                                                                                                                                                                                            'strain '
                                                                                                                                                                                            'on '
                                                                                                                                                                                            'your '
                                                                                                                                                                                            'relationship.',
 "After learning of your affair, m_n bluntly states that it's best for the both of you to part ways.": 'After '
                                                                                                       'learning '
                                                                                                       'of '
                                                                                                       'your '
                                                                                                       'affair, '
                                                                                                       'm_n '
                                                                                                       'says '
                                                                                                       'that '
                                                                                                       'it '
                                                                                                       'is '
                                                                                                       'best '
                                                                                                       'to '
                                                                                                       'part '
                                                                                                       'ways. '
                                                                                                       '{PRONOUN/m_n/subject/CAP} '
                                                                                                       '{VERB/m_n/end/ends} '
                                                                                                       'your '
                                                                                                       'relationship.',
 'After learning of your affair, m_n breaks it off with you immediately. {PRONOUN/m_n/subject/CAP} {VERB/m_n/avoid/avoids} you whenever possible.': 'After '
                                                                                                                                                    'learning '
                                                                                                                                                    'of '
                                                                                                                                                    'your '
                                                                                                                                                    'affair, '
                                                                                                                                                    'm_n '
                                                                                                                                                    'ends '
                                                                                                                                                    'your '
                                                                                                                                                    'relationship. '
                                                                                                                                                    'The '
                                                                                                                                                    'discovery '
                                                                                                                                                    'leaves '
                                                                                                                                                    '{PRONOUN/m_n/object} '
                                                                                                                                                    'heartbroken.',
 "After learning of your affair, m_n coldly brushes past you, refusing to look at or acknowledge you at all. It's safe to say that your relationship is over ... or at least, it will never be the same.": 'm_n '
                                                                                                                                                                                                           'learns '
                                                                                                                                                                                                           'about '
                                                                                                                                                                                                           'your '
                                                                                                                                                                                                           'affair '
                                                                                                                                                                                                           'and '
                                                                                                                                                                                                           'decides '
                                                                                                                                                                                                           'not '
                                                                                                                                                                                                           'to '
                                                                                                                                                                                                           'remain '
                                                                                                                                                                                                           'your '
                                                                                                                                                                                                           'mate. '
                                                                                                                                                                                                           'The '
                                                                                                                                                                                                           'breakup '
                                                                                                                                                                                                           'leaves '
                                                                                                                                                                                                           '{PRONOUN/m_n/object} '
                                                                                                                                                                                                           'grieving '
                                                                                                                                                                                                           'the '
                                                                                                                                                                                                           'relationship.',
 'After learning of your affair, m_n confronts you, {PRONOUN/m_n/poss} eyes filled with hurt and betrayal. {PRONOUN/m_n/subject/CAP} {VERB/m_n/declare/declares} that StarClan would never approve of your actions, and neither {VERB/m_n/do/does} {PRONOUN/m_n/subject}. With a heavy heart, {PRONOUN/m_n/subject} {VERB/m_n/end/ends} your relationship.': 'm_n '
                                                                                                                                                                                                                                                                                                                                                             'learns '
                                                                                                                                                                                                                                                                                                                                                             'what '
                                                                                                                                                                                                                                                                                                                                                             'happened '
                                                                                                                                                                                                                                                                                                                                                             'with '
                                                                                                                                                                                                                                                                                                                                                             'a_n '
                                                                                                                                                                                                                                                                                                                                                             'and '
                                                                                                                                                                                                                                                                                                                                                             'ends '
                                                                                                                                                                                                                                                                                                                                                             'your '
                                                                                                                                                                                                                                                                                                                                                             'relationship. '
                                                                                                                                                                                                                                                                                                                                                             'The '
                                                                                                                                                                                                                                                                                                                                                             'hurt '
                                                                                                                                                                                                                                                                                                                                                             'of '
                                                                                                                                                                                                                                                                                                                                                             'the '
                                                                                                                                                                                                                                                                                                                                                             'breakup '
                                                                                                                                                                                                                                                                                                                                                             'remains '
                                                                                                                                                                                                                                                                                                                                                             'with '
                                                                                                                                                                                                                                                                                                                                                             '{PRONOUN/m_n/object}.',
 "After learning of your affair, m_n publicly announces {PRONOUN/m_n/poss} decision to break up with you, citing your betrayal. The weight of the Clan's collective gaze is almost too much to bear.": 'The '
                                                                                                                                                                                                       'discovery '
                                                                                                                                                                                                       'of '
                                                                                                                                                                                                       'your '
                                                                                                                                                                                                       'affair '
                                                                                                                                                                                                       'ends '
                                                                                                                                                                                                       'your '
                                                                                                                                                                                                       'relationship '
                                                                                                                                                                                                       'with '
                                                                                                                                                                                                       'm_n. '
                                                                                                                                                                                                       '{PRONOUN/m_n/subject/CAP} '
                                                                                                                                                                                                       '{VERB/m_n/struggle/struggles} '
                                                                                                                                                                                                       'with '
                                                                                                                                                                                                       'heartbreak '
                                                                                                                                                                                                       'afterwards.',
 'After learning of your affair, you plead with m_n to give you a second chance. After a while, m_n accepts, making you swear to never look at a_n again.': 'After '
                                                                                                                                                            'learning '
                                                                                                                                                            'of '
                                                                                                                                                            'your '
                                                                                                                                                            'affair, '
                                                                                                                                                            'm_n '
                                                                                                                                                            'remains '
                                                                                                                                                            'your '
                                                                                                                                                            'mate. '
                                                                                                                                                            'That '
                                                                                                                                                            'decision '
                                                                                                                                                            'does '
                                                                                                                                                            'not '
                                                                                                                                                            'erase '
                                                                                                                                                            'the '
                                                                                                                                                            'hurt '
                                                                                                                                                            'or '
                                                                                                                                                            'the '
                                                                                                                                                            'damage '
                                                                                                                                                            'between '
                                                                                                                                                            'you.',
 "After m_n learns of your affair, you apologize, expecting {PRONOUN/m_n/object} to be angry. Instead {PRONOUN/m_n/subject}{VERB/m_n/'re/'s} ... Tearful? m_n begs you to tell {PRONOUN/m_n/object} what {PRONOUN/m_n/subject} did wrong, why you felt you couldn't trust {PRONOUN/m_n/object}, and what a_n provides you that {PRONOUN/m_n/subject} {VERB/m_n/don't/doesn't}. For the first time, you feel a pang of regret, and question why you ever thought of betraying {PRONOUN/m_n/object} in the first place.": 'Your '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'affair '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'comes '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'to '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'light. '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'm_n '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'does '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'not '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'end '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'the '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'relationship, '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'though '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'things '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'between '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'you '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'are '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'more '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'difficult '
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        'now.',
 'After m_n learns of your affair, {PRONOUN/m_n/subject} {VERB/m_n/confide/confides} in {PRONOUN/m_n/poss} closest friends. You overhear {PRONOUN/m_n/object} talking, {PRONOUN/m_n/poss} voices filled with pain and confusion. Realizing the depth of your betrayal, you approach m_n, hoping to find a way to make amends.': 'm_n '
                                                                                                                                                                                                                                                                                                                                'learns '
                                                                                                                                                                                                                                                                                                                                'about '
                                                                                                                                                                                                                                                                                                                                'your '
                                                                                                                                                                                                                                                                                                                                'affair. '
                                                                                                                                                                                                                                                                                                                                'You '
                                                                                                                                                                                                                                                                                                                                'remain '
                                                                                                                                                                                                                                                                                                                                'mates, '
                                                                                                                                                                                                                                                                                                                                'but '
                                                                                                                                                                                                                                                                                                                                'the '
                                                                                                                                                                                                                                                                                                                                'discovery '
                                                                                                                                                                                                                                                                                                                                'has '
                                                                                                                                                                                                                                                                                                                                'damaged '
                                                                                                                                                                                                                                                                                                                                '{PRONOUN/m_n/poss} '
                                                                                                                                                                                                                                                                                                                                'feelings '
                                                                                                                                                                                                                                                                                                                                'towards '
                                                                                                                                                                                                                                                                                                                                'you.',
 "As you're out by the river watching the fish, one of them reminds you of a_n. Your cheeks blush up as you realize how often your mind rests on {PRONOUN/a_n/object}, soon followed by shame. If you thought of a_n before m_n, then what is your relationship worth? You reflect on the question together with the cat you can trust, a_n. {PRONOUN/a_n/subject/CAP} {VERB/a_n/seem/seems} to be the only cat to understand you lately.": 'You '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'spend '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'time '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'alone '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'with '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'a_n, '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'keeping '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'the '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'meeting '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'private. '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'No '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'one '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'discovers '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'the '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'two '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'of '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'you '
                                                                                                                                                                                                                                                                                                                                                                                                                                            'together.',
 'In another life, a_n would have loved to have been with you ... But {PRONOUN/a_n/subject} {VERB/a_n/state/states} {PRONOUN/a_n/poss} responsibility is to the Clan now, and yours is to your mate. If only you had gotten to {PRONOUN/a_n/object} when you were younger ...': 'You '
                                                                                                                                                                                                                                                                                'and '
                                                                                                                                                                                                                                                                                'a_n '
                                                                                                                                                                                                                                                                                'choose '
                                                                                                                                                                                                                                                                                'to '
                                                                                                                                                                                                                                                                                'spend '
                                                                                                                                                                                                                                                                                'time '
                                                                                                                                                                                                                                                                                'together, '
                                                                                                                                                                                                                                                                                'but '
                                                                                                                                                                                                                                                                                'the '
                                                                                                                                                                                                                                                                                'affair '
                                                                                                                                                                                                                                                                                'is '
                                                                                                                                                                                                                                                                                'exposed. '
                                                                                                                                                                                                                                                                                'm_n '
                                                                                                                                                                                                                                                                                'now '
                                                                                                                                                                                                                                                                                'knows '
                                                                                                                                                                                                                                                                                'about '
                                                                                                                                                                                                                                                                                'it.',
 "Is it possible to love two cats at once? You still appreciate m_n's loyalty, but a_n is just something else entirely. As you sigh into {PRONOUN/a_n/poss} fur, all at once, the world seems to have color again.": 'You '
                                                                                                                                                                                                                     'and '
                                                                                                                                                                                                                     'a_n '
                                                                                                                                                                                                                     'spend '
                                                                                                                                                                                                                     'time '
                                                                                                                                                                                                                     'together '
                                                                                                                                                                                                                     'away '
                                                                                                                                                                                                                     'from '
                                                                                                                                                                                                                     'company. '
                                                                                                                                                                                                                     'For '
                                                                                                                                                                                                                     'now, '
                                                                                                                                                                                                                     'the '
                                                                                                                                                                                                                     'affair '
                                                                                                                                                                                                                     'remains '
                                                                                                                                                                                                                     'between '
                                                                                                                                                                                                                     'the '
                                                                                                                                                                                                                     'two '
                                                                                                                                                                                                                     'of '
                                                                                                                                                                                                                     'you.',
 'One evening, as you watch the stars, a_n joins you. The night stretches on as the two of you dream of a different life together.': 'You '
                                                                                                                                     'spend '
                                                                                                                                     'some '
                                                                                                                                     'time '
                                                                                                                                     'alone '
                                                                                                                                     'with '
                                                                                                                                     'a_n. '
                                                                                                                                     'You '
                                                                                                                                     'return '
                                                                                                                                     'without '
                                                                                                                                     'your '
                                                                                                                                     'meeting '
                                                                                                                                     'being '
                                                                                                                                     'discovered.',
 "The second you sneak out of camp with a_n, you're hit with a twinge of regret. What would m_n say if {PRONOUN/m_n/subject} knew ...?": 'You '
                                                                                                                                         'meet '
                                                                                                                                         'privately '
                                                                                                                                         'with '
                                                                                                                                         'a_n. '
                                                                                                                                         'm_n '
                                                                                                                                         'does '
                                                                                                                                         'not '
                                                                                                                                         'learn '
                                                                                                                                         'about '
                                                                                                                                         'this '
                                                                                                                                         'meeting.',
 "Thrilled by your confession, a_n has {PRONOUN/a_n/poss} tail wrapped around you the entire walk to the secluded cliffside ... where, as it turns out, a very confused warrior is training. You make up some random excuse to them, thinking they'll buy it, but you return to camp to see them talking with m_n ...": 'You '
                                                                                                                                                                                                                                                                                                                        'meet '
                                                                                                                                                                                                                                                                                                                        'with '
                                                                                                                                                                                                                                                                                                                        'a_n, '
                                                                                                                                                                                                                                                                                                                        'hoping '
                                                                                                                                                                                                                                                                                                                        'for '
                                                                                                                                                                                                                                                                                                                        'privacy. '
                                                                                                                                                                                                                                                                                                                        'News '
                                                                                                                                                                                                                                                                                                                        'of '
                                                                                                                                                                                                                                                                                                                        'your '
                                                                                                                                                                                                                                                                                                                        'affair '
                                                                                                                                                                                                                                                                                                                        'reaches '
                                                                                                                                                                                                                                                                                                                        'm_n.',
 'When you confess your feelings to a_n, {PRONOUN/a_n/subject} {VERB/a_n/curl/curls} {PRONOUN/a_n/poss} lip as if {PRONOUN/a_n/subject} just tasted bad prey. Clearly, you were mistaken in assuming {PRONOUN/a_n/subject} felt the same way ...': 'You '
                                                                                                                                                                                                                                                   'and '
                                                                                                                                                                                                                                                   'a_n '
                                                                                                                                                                                                                                                   'share '
                                                                                                                                                                                                                                                   'a '
                                                                                                                                                                                                                                                   'private '
                                                                                                                                                                                                                                                   'meeting. '
                                                                                                                                                                                                                                                   'Afterwards, '
                                                                                                                                                                                                                                                   'm_n '
                                                                                                                                                                                                                                                   'learns '
                                                                                                                                                                                                                                                   'that '
                                                                                                                                                                                                                                                   'your '
                                                                                                                                                                                                                                                   'relationship '
                                                                                                                                                                                                                                                   'has '
                                                                                                                                                                                                                                                   'crossed '
                                                                                                                                                                                                                                                   'that '
                                                                                                                                                                                                                                                   'boundary.',
 'You and a_n decide to meet at the old Twoleg barn for some privacy. But as you share a moment, a patrol suddenly appears, having decided to check the barn for rogues.': 'Your '
                                                                                                                                                                           'private '
                                                                                                                                                                           'meeting '
                                                                                                                                                                           'with '
                                                                                                                                                                           'a_n '
                                                                                                                                                                           'is '
                                                                                                                                                                           'discovered. '
                                                                                                                                                                           'You '
                                                                                                                                                                           'must '
                                                                                                                                                                           'now '
                                                                                                                                                                           'face '
                                                                                                                                                                           'm_n '
                                                                                                                                                                           'knowing '
                                                                                                                                                                           'about '
                                                                                                                                                                           'the '
                                                                                                                                                                           'affair.',
 "You bury your face into a_n's fur, {PRONOUN/a_n/poss} touch filling you with a warmth that m_n hasn't been able to muster in moons. If being with a_n is wrong, maybe you don't want to be right.": 'For '
                                                                                                                                                                                                      'a '
                                                                                                                                                                                                      'while, '
                                                                                                                                                                                                      'you '
                                                                                                                                                                                                      'and '
                                                                                                                                                                                                      'a_n '
                                                                                                                                                                                                      'have '
                                                                                                                                                                                                      'each '
                                                                                                                                                                                                      'other’s '
                                                                                                                                                                                                      'company. '
                                                                                                                                                                                                      'Your '
                                                                                                                                                                                                      'meeting '
                                                                                                                                                                                                      'remains '
                                                                                                                                                                                                      'a '
                                                                                                                                                                                                      'secret.',
 "You can no longer deny your feelings for a_n and sneak out to a nearby glade to confess to {PRONOUN/a_n/object}. {PRONOUN/a_n/subject/CAP} {VERB/a_n/curl/curls} {PRONOUN/a_n/poss} tail around yours with a purr, making your heart leap. What m_n doesn't know can't hurt {PRONOUN/m_n/object}, right?": 'You '
                                                                                                                                                                                                                                                                                                             'and '
                                                                                                                                                                                                                                                                                                             'a_n '
                                                                                                                                                                                                                                                                                                             'share '
                                                                                                                                                                                                                                                                                                             'a '
                                                                                                                                                                                                                                                                                                             'quiet '
                                                                                                                                                                                                                                                                                                             'moment '
                                                                                                                                                                                                                                                                                                             'together. '
                                                                                                                                                                                                                                                                                                             'm_n '
                                                                                                                                                                                                                                                                                                             'does '
                                                                                                                                                                                                                                                                                                             'not '
                                                                                                                                                                                                                                                                                                             'discover '
                                                                                                                                                                                                                                                                                                             'your '
                                                                                                                                                                                                                                                                                                             'meeting.',
 'You come back to your den that night to see that m_n has moved {PRONOUN/m_n/poss} nest away from yours. It seems like after {PRONOUN/m_n/subject} learned of your affair, {PRONOUN/m_n/subject} decided that you will no longer be mates.': 'When '
                                                                                                                                                                                                                                              'm_n '
                                                                                                                                                                                                                                              'learns '
                                                                                                                                                                                                                                              'of '
                                                                                                                                                                                                                                              'the '
                                                                                                                                                                                                                                              'affair, '
                                                                                                                                                                                                                                              '{PRONOUN/m_n/subject} '
                                                                                                                                                                                                                                              '{VERB/m_n/choose/chooses} '
                                                                                                                                                                                                                                              'to '
                                                                                                                                                                                                                                              'part '
                                                                                                                                                                                                                                              'from '
                                                                                                                                                                                                                                              'you. '
                                                                                                                                                                                                                                              'You '
                                                                                                                                                                                                                                              'are '
                                                                                                                                                                                                                                              'no '
                                                                                                                                                                                                                                              'longer '
                                                                                                                                                                                                                                              'mates.',
 'You cuddle with a_n in a hidden spot outside the territory, thrilled by your forbidden romance together ... little do you know a nosy warrior, who followed you the whole way here, sees the whole thing from a nearby tree.': 'Your '
                                                                                                                                                                                                                                 'meeting '
                                                                                                                                                                                                                                 'with '
                                                                                                                                                                                                                                 'a_n '
                                                                                                                                                                                                                                 'does '
                                                                                                                                                                                                                                 'not '
                                                                                                                                                                                                                                 'remain '
                                                                                                                                                                                                                                 'secret. '
                                                                                                                                                                                                                                 'm_n '
                                                                                                                                                                                                                                 'learns '
                                                                                                                                                                                                                                 'what '
                                                                                                                                                                                                                                 'has '
                                                                                                                                                                                                                                 'happened.',
 "You leave a gift for a_n as a token of your affection. But later, you overhear {PRONOUN/a_n/object} laughing with {PRONOUN/a_n/poss} friends about the 'mystery admirer', clearly not taking your feelings seriously.": 'You '
                                                                                                                                                                                                                          'try '
                                                                                                                                                                                                                          'to '
                                                                                                                                                                                                                          'keep '
                                                                                                                                                                                                                          'your '
                                                                                                                                                                                                                          'meeting '
                                                                                                                                                                                                                          'with '
                                                                                                                                                                                                                          'a_n '
                                                                                                                                                                                                                          'between '
                                                                                                                                                                                                                          'the '
                                                                                                                                                                                                                          'two '
                                                                                                                                                                                                                          'of '
                                                                                                                                                                                                                          'you. '
                                                                                                                                                                                                                          'm_n '
                                                                                                                                                                                                                          'finds '
                                                                                                                                                                                                                          'out '
                                                                                                                                                                                                                          'about '
                                                                                                                                                                                                                          'the '
                                                                                                                                                                                                                          'affair.',
 'You meet with a_n in a secluded glade. The two of you feel a connection neither of you can deny. The bushes rustle, revealing a teary-eyed m_n.': 'You '
                                                                                                                                                    'meet '
                                                                                                                                                    'privately '
                                                                                                                                                    'with '
                                                                                                                                                    'a_n, '
                                                                                                                                                    'but '
                                                                                                                                                    'your '
                                                                                                                                                    'affair '
                                                                                                                                                    'is '
                                                                                                                                                    'discovered. '
                                                                                                                                                    'm_n '
                                                                                                                                                    'learns '
                                                                                                                                                    'that '
                                                                                                                                                    'the '
                                                                                                                                                    'two '
                                                                                                                                                    'of '
                                                                                                                                                    'you '
                                                                                                                                                    'have '
                                                                                                                                                    'been '
                                                                                                                                                    'together.',
 "You've done your best to be a loyal mate and partner, but your feelings for a_n are just too strong to resist. You swear over and over that every secret meeting will be the last, but somehow, it's a mistake you can't seem to stop making.": 'You '
                                                                                                                                                                                                                                                  'choose '
                                                                                                                                                                                                                                                  'to '
                                                                                                                                                                                                                                                  'meet '
                                                                                                                                                                                                                                                  'with '
                                                                                                                                                                                                                                                  'a_n, '
                                                                                                                                                                                                                                                  'knowing '
                                                                                                                                                                                                                                                  'that '
                                                                                                                                                                                                                                                  'm_n '
                                                                                                                                                                                                                                                  'is '
                                                                                                                                                                                                                                                  'also '
                                                                                                                                                                                                                                                  'part '
                                                                                                                                                                                                                                                  'of '
                                                                                                                                                                                                                                                  'your '
                                                                                                                                                                                                                                                  'life. '
                                                                                                                                                                                                                                                  'This '
                                                                                                                                                                                                                                                  'meeting '
                                                                                                                                                                                                                                                  'goes '
                                                                                                                                                                                                                                                  'undiscovered.',
 'Your attraction to a_n is the worst kept secret around camp, so no one is surprised when the two of you sneak out onto the territory together. Not even m_n, who looks away bitterly, pretending not to notice.': 'You '
                                                                                                                                                                                                                    'find '
                                                                                                                                                                                                                    'a '
                                                                                                                                                                                                                    'moment '
                                                                                                                                                                                                                    'to '
                                                                                                                                                                                                                    'meet '
                                                                                                                                                                                                                    'privately '
                                                                                                                                                                                                                    'with '
                                                                                                                                                                                                                    'a_n. '
                                                                                                                                                                                                                    'This '
                                                                                                                                                                                                                    'time, '
                                                                                                                                                                                                                    'no '
                                                                                                                                                                                                                    'one '
                                                                                                                                                                                                                    'exposes '
                                                                                                                                                                                                                    'your '
                                                                                                                                                                                                                    'affair.',
 "a_n is flattered by your confession, but a little concerned by the state of your relationship with m_n. {PRONOUN/a_n/subject/CAP} {VERB/a_n/suggest/suggests} the two of you talk things out, and {VERB/a_n/assure/assures} you {PRONOUN/a_n/subject}'ll still be here when you're really ready.": 'a_n '
                                                                                                                                                                                                                                                                                                     'agrees '
                                                                                                                                                                                                                                                                                                     'to '
                                                                                                                                                                                                                                                                                                     'meet '
                                                                                                                                                                                                                                                                                                     'you, '
                                                                                                                                                                                                                                                                                                     'but '
                                                                                                                                                                                                                                                                                                     'the '
                                                                                                                                                                                                                                                                                                     'meeting '
                                                                                                                                                                                                                                                                                                     'is '
                                                                                                                                                                                                                                                                                                     'discovered. '
                                                                                                                                                                                                                                                                                                     'You '
                                                                                                                                                                                                                                                                                                     'cannot '
                                                                                                                                                                                                                                                                                                     'keep '
                                                                                                                                                                                                                                                                                                     'what '
                                                                                                                                                                                                                                                                                                     'happened '
                                                                                                                                                                                                                                                                                                     'from '
                                                                                                                                                                                                                                                                                                     'm_n.',
 "a_n is horrified at the thought that you'd make {PRONOUN/a_n/object} into a homewrecker! Later that day, you see {PRONOUN/a_n/object} whispering with m_n, stealing glances in your direction. What did you just get yourself into?": 'You '
                                                                                                                                                                                                                                        'and '
                                                                                                                                                                                                                                        'a_n '
                                                                                                                                                                                                                                        'try '
                                                                                                                                                                                                                                        'to '
                                                                                                                                                                                                                                        'keep '
                                                                                                                                                                                                                                        'your '
                                                                                                                                                                                                                                        'meeting '
                                                                                                                                                                                                                                        'private. '
                                                                                                                                                                                                                                        'It '
                                                                                                                                                                                                                                        'does '
                                                                                                                                                                                                                                        'not '
                                                                                                                                                                                                                                        'stay '
                                                                                                                                                                                                                                        'that '
                                                                                                                                                                                                                                        'way: '
                                                                                                                                                                                                                                        'm_n '
                                                                                                                                                                                                                                        'learns '
                                                                                                                                                                                                                                        'about '
                                                                                                                                                                                                                                        'the '
                                                                                                                                                                                                                                        'affair.',
 'a_n listens to your confession, but instead of reciprocating, {PRONOUN/a_n/subject} {VERB/a_n/remind/reminds} you of the importance of loyalty. {PRONOUN/a_n/subject/CAP} {VERB/a_n/suggest/suggests} you seek guidance from the medicine cat to heal your troubled heart.': 'You '
                                                                                                                                                                                                                                                                               'and '
                                                                                                                                                                                                                                                                               'a_n '
                                                                                                                                                                                                                                                                               'meet '
                                                                                                                                                                                                                                                                               'away '
                                                                                                                                                                                                                                                                               'from '
                                                                                                                                                                                                                                                                               'company. '
                                                                                                                                                                                                                                                                               'Your '
                                                                                                                                                                                                                                                                               'attempt '
                                                                                                                                                                                                                                                                               'at '
                                                                                                                                                                                                                                                                               'secrecy '
                                                                                                                                                                                                                                                                               'fails, '
                                                                                                                                                                                                                                                                               'and '
                                                                                                                                                                                                                                                                               'm_n '
                                                                                                                                                                                                                                                                               'learns '
                                                                                                                                                                                                                                                                               'of '
                                                                                                                                                                                                                                                                               'the '
                                                                                                                                                                                                                                                                               'affair.',
 "a_n rejects your confession, stating that you're the sixth cat this moon who's fallen for {PRONOUN/a_n/object}.": 'You '
                                                                                                                    'spend '
                                                                                                                    'time '
                                                                                                                    'alone '
                                                                                                                    'with '
                                                                                                                    'a_n, '
                                                                                                                    'but '
                                                                                                                    'your '
                                                                                                                    'affair '
                                                                                                                    'does '
                                                                                                                    'not '
                                                                                                                    'stay '
                                                                                                                    'hidden. '
                                                                                                                    'm_n '
                                                                                                                    'finds '
                                                                                                                    'out.',
 "a_n seems to be warming up to your affections, but one day {PRONOUN/a_n/subject} {VERB/a_n/pull/pulls} you aside. {PRONOUN/a_n/subject/CAP} said {PRONOUN/a_n/subject} had a dream from StarClan, warning {PRONOUN/a_n/object} of the consequences of your actions. {PRONOUN/a_n/subject/CAP} {VERB/a_n/decide/decides} it's best to stay away from you.": 'a_n '
                                                                                                                                                                                                                                                                                                                                                             'accepts '
                                                                                                                                                                                                                                                                                                                                                             'your '
                                                                                                                                                                                                                                                                                                                                                             'private '
                                                                                                                                                                                                                                                                                                                                                             'meeting. '
                                                                                                                                                                                                                                                                                                                                                             'It '
                                                                                                                                                                                                                                                                                                                                                             'is '
                                                                                                                                                                                                                                                                                                                                                             'discovered, '
                                                                                                                                                                                                                                                                                                                                                             'and '
                                                                                                                                                                                                                                                                                                                                                             'm_n '
                                                                                                                                                                                                                                                                                                                                                             'learns '
                                                                                                                                                                                                                                                                                                                                                             'of '
                                                                                                                                                                                                                                                                                                                                                             'your '
                                                                                                                                                                                                                                                                                                                                                             'choice.',
 'a_n sneaks into your nest during the night and leaves before m_n can rouse you in the morning. You wonder if this will start becoming a regular thing.': 'a_n '
                                                                                                                                                           'makes '
                                                                                                                                                           'time '
                                                                                                                                                           'to '
                                                                                                                                                           'be '
                                                                                                                                                           'alone '
                                                                                                                                                           'with '
                                                                                                                                                           'you. '
                                                                                                                                                           'The '
                                                                                                                                                           'two '
                                                                                                                                                           'of '
                                                                                                                                                           'you '
                                                                                                                                                           'keep '
                                                                                                                                                           'the '
                                                                                                                                                           'meeting '
                                                                                                                                                           'to '
                                                                                                                                                           'yourselves.',
 "a_n's scent is becoming more familiar to you than m_n's. Every time you're near {PRONOUN/a_n/object}, your heart races, and you can't help but be drawn to {PRONOUN/a_n/object}.": 'a_n '
                                                                                                                                                                                     'stays '
                                                                                                                                                                                     'close '
                                                                                                                                                                                     'during '
                                                                                                                                                                                     'your '
                                                                                                                                                                                     'private '
                                                                                                                                                                                     'meeting. '
                                                                                                                                                                                     'You '
                                                                                                                                                                                     'part '
                                                                                                                                                                                     'without '
                                                                                                                                                                                     'the '
                                                                                                                                                                                     'affair '
                                                                                                                                                                                     'being '
                                                                                                                                                                                     'discovered.',
 "a_n's voice is the one you seek out lately, {PRONOUN/a_n/poss} touch the one you crave. But every time m_n looks your way, you're reminded of the promises you made and the trust you're breaking.": 'You '
                                                                                                                                                                                                       'and '
                                                                                                                                                                                                       'a_n '
                                                                                                                                                                                                       'choose '
                                                                                                                                                                                                       'to '
                                                                                                                                                                                                       'spend '
                                                                                                                                                                                                       'some '
                                                                                                                                                                                                       'private '
                                                                                                                                                                                                       'time '
                                                                                                                                                                                                       'together. '
                                                                                                                                                                                                       'For '
                                                                                                                                                                                                       'now, '
                                                                                                                                                                                                       'm_n '
                                                                                                                                                                                                       'does '
                                                                                                                                                                                                       'not '
                                                                                                                                                                                                       'learn '
                                                                                                                                                                                                       'of '
                                                                                                                                                                                                       'it.',
 "m_n confronts you in front of the Clan, {PRONOUN/m_n/poss} voice filled with hurt and betrayal. As the Clan murmurs in shock, you're filled with shame and regret, wishing you could turn back time.": 'After '
                                                                                                                                                                                                         'learning '
                                                                                                                                                                                                         'of '
                                                                                                                                                                                                         'your '
                                                                                                                                                                                                         'affair, '
                                                                                                                                                                                                         'm_n '
                                                                                                                                                                                                         'stays '
                                                                                                                                                                                                         'in '
                                                                                                                                                                                                         'the '
                                                                                                                                                                                                         'relationship. '
                                                                                                                                                                                                         'You '
                                                                                                                                                                                                         'will '
                                                                                                                                                                                                         'have '
                                                                                                                                                                                                         'to '
                                                                                                                                                                                                         'live '
                                                                                                                                                                                                         'with '
                                                                                                                                                                                                         'the '
                                                                                                                                                                                                         'hurt '
                                                                                                                                                                                                         'your '
                                                                                                                                                                                                         'choice '
                                                                                                                                                                                                         'has '
                                                                                                                                                                                                         'caused.',
 "m_n has been failing you at every turn lately. {PRONOUN/m_n/subject/CAP} never {VERB/a_n/listen/listens} to you, never {VERB/m_n/make/makes} time for you, and never {VERB/m_n/make/makes} efforts to change. On the other hand, when you're with a_n, you feel more seen and cherished than ever. The choice is easy, and you have no regrets.": 'You '
                                                                                                                                                                                                                                                                                                                                                    'and '
                                                                                                                                                                                                                                                                                                                                                    'a_n '
                                                                                                                                                                                                                                                                                                                                                    'make '
                                                                                                                                                                                                                                                                                                                                                    'a '
                                                                                                                                                                                                                                                                                                                                                    'private '
                                                                                                                                                                                                                                                                                                                                                    'choice '
                                                                                                                                                                                                                                                                                                                                                    'to '
                                                                                                                                                                                                                                                                                                                                                    'be '
                                                                                                                                                                                                                                                                                                                                                    'together. '
                                                                                                                                                                                                                                                                                                                                                    'Whatever '
                                                                                                                                                                                                                                                                                                                                                    'your '
                                                                                                                                                                                                                                                                                                                                                    'relationship '
                                                                                                                                                                                                                                                                                                                                                    'with '
                                                                                                                                                                                                                                                                                                                                                    'm_n '
                                                                                                                                                                                                                                                                                                                                                    'has '
                                                                                                                                                                                                                                                                                                                                                    'been, '
                                                                                                                                                                                                                                                                                                                                                    'it '
                                                                                                                                                                                                                                                                                                                                                    'is '
                                                                                                                                                                                                                                                                                                                                                    'a '
                                                                                                                                                                                                                                                                                                                                                    'choice '
                                                                                                                                                                                                                                                                                                                                                    'you '
                                                                                                                                                                                                                                                                                                                                                    'are '
                                                                                                                                                                                                                                                                                                                                                    'making '
                                                                                                                                                                                                                                                                                                                                                    'now.'}
