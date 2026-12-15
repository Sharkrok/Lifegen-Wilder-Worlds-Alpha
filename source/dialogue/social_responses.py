"""Reviewed ordinary Flirt and Insult responses."""
POOLS = ({'action': 'flirt',
  'all': ('accept', 'playful', 'sick'),
  'expansion': None,
  'id': 'combinations.flirt_sick_playful',
  'none': ('grieving', 'trust_low'),
  'variants': (('combinations.flirt_sick_playful.1',
                'I was about to complain about feeling awful. Now I have to '
                'complain about how easily you distracted me from it. A '
                'dreadful burden.',
                ()),
               ('combinations.flirt_sick_playful.2',
                "You have an unfair advantage while I'm too tired to think of "
                "anything clever. Come back when I'm better and let me "
                'embarrass you properly.',
                ('target_resting',)),
               ('combinations.flirt_sick_playful.3',
                "Apparently I haven't lost all my good sense. I still know "
                'pleasant company when it makes a nuisance of itself beside my '
                'nest.',
                ('target_resting',)))},
 {'action': 'flirt',
  'all': ('accept', 'grieving', 'shy'),
  'expansion': None,
  'id': 'combinations.flirt_grieving_shy',
  'none': ('trust_low',),
  'variants': (('combinations.flirt_grieving_shy.1',
                'I like you being here. I was afraid saying that would sound '
                "as though everything else had stopped hurting. It hasn't, but "
                'I still wanted you to know.',
                ()),
               ('combinations.flirt_grieving_shy.2',
                "Please don't ask me to explain all of it yet. I'm glad you "
                'said that. I can manage being glad quietly for now.',
                ()),
               ('combinations.flirt_grieving_shy.3',
                'Could we sit somewhere quieter? I want to hear you, and I '
                "don't want to have to keep making my face look easy for other "
                'cats to understand.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'proud', 'shunned'),
  'expansion': None,
  'id': 'combinations.flirt_shunned_proud',
  'none': ('grieving', 'sick', 'trust_low'),
  'variants': (('combinations.flirt_shunned_proud.1',
                "I won't pretend I don't like hearing that. I won't pretend it "
                "means more simply because other cats won't speak to me "
                'either. Let it be worth something on its own.',
                ()),
               ('combinations.flirt_shunned_proud.2',
                "Yes, I'd like you to stay. I can want your company without "
                'needing you to rescue me in front of an audience.',
                ()),
               ('combinations.flirt_shunned_proud.3',
                "Come and sit beside me because you want to. I don't want to "
                "be the brave thing you've decided to do today.",
                ()))},
 {'action': 'flirt',
  'all': ('close', 'reject'),
  'expansion': None,
  'id': 'combinations.flirt_reject_close',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('combinations.flirt_reject_close.1',
                "You matter to me. That isn't the same as what you're asking "
                "for, and I don't want to blur the difference because I'm "
                'afraid of hurting you.',
                ()),
               ('combinations.flirt_reject_close.2',
                'I like our closeness as it is. I hope you can hear that '
                "without deciding everything we've shared was a promise of "
                'something else.',
                ()),
               ('combinations.flirt_reject_close.3',
                'No. I wish I had an answer that felt easier for us both. I '
                "don't want to lose your company by being honest, but I can't "
                'keep it by pretending.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'hostile'),
  'expansion': None,
  'id': 'combinations.flirt_accept_hostile',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('combinations.flirt_accept_hostile.1',
                "This hasn't made you less infuriating. Apparently I can find "
                "you infuriating and still want you to come closer. I'm not "
                "enjoying the discovery as gracefully as I'd hoped.",
                ()),
               ('combinations.flirt_accept_hostile.2',
                "Don't look so triumphant. I said I liked hearing that, not "
                "that I've changed my opinion of the rest of your "
                'conversation.',
                ()),
               ('combinations.flirt_accept_hostile.3',
                "For once, you've said something I wanted to hear. Let's not "
                'spoil it by deciding we understand each other now.',
                ()))},
 {'action': 'insult',
  'all': ('proud', 'sick'),
  'expansion': None,
  'id': 'combinations.insult_sick_proud',
  'none': ('grieving',),
  'variants': (('combinations.insult_sick_proud.1',
                'You picked a moment when standing would cost me more than '
                "answering you. I hope you don't intend to mistake that for "
                'courage.',
                ('target_resting',)),
               ('combinations.insult_sick_proud.2',
                'Being ill is frustrating enough without your commentary. I '
                "can assure you I haven't asked for an assessment of my "
                'dignity.',
                ()),
               ('combinations.insult_sick_proud.3',
                "I don't need a long argument to tell you to leave. Find "
                'enough self-respect to hear it the first time.',
                ()))},
 {'action': 'insult',
  'all': ('abrasive', 'grieving'),
  'expansion': None,
  'id': 'combinations.insult_grieving_abrasive',
  'none': (),
  'variants': (('combinations.insult_grieving_abrasive.1',
                "Get away from me. I'm making a considerable effort to keep "
                "this to words, and you aren't worth spending any more of it "
                'on.',
                ()),
               ('combinations.insult_grieving_abrasive.2',
                "If you've come looking for a fight, find someone who hasn't "
                'spent the day trying to remember how to breathe around a '
                'loss.',
                ()),
               ('combinations.insult_grieving_abrasive.3',
                "I don't want your explanation. I want the space you were "
                'occupying before you decided my day needed you in it.',
                ()))},
 {'action': 'insult',
  'all': ('proud', 'shunned'),
  'expansion': None,
  'id': 'combinations.insult_shunned_proud',
  'none': ('grieving', 'sick'),
  'variants': (('combinations.insult_shunned_proud.1',
                "I've lost the camp's approval. That doesn't make coming over "
                'here to insult me an act of courage.',
                ()),
               ('combinations.insult_shunned_proud.2',
                'I may have lost their approval. You seem determined to show '
                'how cheaply you can spend your own.',
                ()),
               ('combinations.insult_shunned_proud.3',
                "I don't have to lower my head for you. Say what you came to "
                'say, then leave me some quiet.',
                ()))},
 {'action': 'insult',
  'all': ('close', 'shy'),
  'expansion': None,
  'id': 'combinations.insult_close_shy',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('combinations.insult_close_shy.1',
                "You were one of the cats I didn't have to think so carefully "
                "around. I don't know what I'm supposed to do with that now.",
                ()),
               ('combinations.insult_close_shy.2',
                "I want to ask whether you meant it, but I'm frightened you'll "
                'say yes. Please give me a little time before you say anything '
                'else.',
                ()),
               ('combinations.insult_close_shy.3',
                'I felt comfortable around you. If this is how you feel, I '
                "wish I'd known before I let myself stop worrying so much "
                'about what to say.',
                ()))},
 {'action': 'flirt',
  'all': ('grieving', 'reject', 'shunned', 'sick'),
  'expansion': None,
  'id': 'combinations.flirt_all_states_reject',
  'none': (),
  'variants': (('combinations.flirt_all_states_reject.1',
                "Please don't. I'm trying to manage being ill, missing "
                'someone, and not knowing who will still speak to me. I '
                "haven't room to make refusing you feel kind.",
                ()),
               ('combinations.flirt_all_states_reject.2',
                "I needed ordinary company. I don't want to have to earn it by "
                'answering that way. Please let me keep this conversation '
                'simple.',
                ()),
               ('combinations.flirt_all_states_reject.3',
                "No. I know I look lonely. That doesn't make it harder for me "
                'to know my answer; it makes it harder to risk saying it.',
                ()))},
 {'action': 'insult',
  'all': ('grieving', 'shunned', 'sick'),
  'expansion': None,
  'id': 'combinations.insult_all_states',
  'none': (),
  'variants': (('combinations.insult_all_states.1',
                "I'm too tired to defend every part of myself you've decided "
                'to dislike. Leave me enough quiet to remember someone I miss.',
                ()),
               ('combinations.insult_all_states.2',
                'I hoped you were bringing a little company. I would rather '
                'have kept hoping than found out what you actually came for.',
                ()),
               ('combinations.insult_all_states.3',
                "You can go. I won't follow, and I won't call after you. Today "
                'I need the strength for things that matter more.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'bold'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_bold',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_bold.1',
                'Yes, I noticed you looking. Come a little closer and give me '
                "a better reason to keep pretending I haven't.",
                ()),
               ('complete-native-voices.flirt_accept_bold.2',
                'If this is your way of asking for my company, you could have '
                'saved yourself some trouble. I was hoping you would.',
                ()),
               ('complete-native-voices.flirt_accept_bold.3',
                'I like a cat who can say what they want. It is even better '
                'when what they want happens to be me.',
                ()))},
 {'action': 'flirt',
  'all': ('bold', 'reject'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_bold',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_bold.1',
                'I admire your nerve, but I am not interested. There is no '
                'hidden challenge in that answer for you to win.',
                ()),
               ('complete-native-voices.flirt_reject_bold.2',
                "I hear what you're asking. My answer is no; there isn't a "
                'different answer waiting for you to surprise out of me.',
                ()),
               ('complete-native-voices.flirt_reject_bold.3',
                "Let's be straightforward with each other. I don't feel that "
                'way, and I would like you to respect the answer.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'clever'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_clever',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_clever.1',
                'I was prepared to accuse you of being obvious, but then I '
                'realised I was hoping you would become even more obvious.',
                ()),
               ('complete-native-voices.flirt_accept_clever.2',
                'You have distracted me from a perfectly good thought. I '
                'suppose I should ask whether you intend to take '
                'responsibility for that.',
                ()),
               ('complete-native-voices.flirt_accept_clever.3',
                'I could find a clever way to answer, or I could admit that '
                'you have made me rather happy. The second seems kinder.',
                ()))},
 {'action': 'flirt',
  'all': ('clever', 'reject'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_clever',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_clever.1',
                'I can see what you are asking. I would rather save us both '
                "the trouble of pretending I feel something I don't.",
                ()),
               ('complete-native-voices.flirt_reject_clever.2',
                'A well-chosen compliment is still a compliment I am allowed '
                "to decline. Please don't turn that into another argument to "
                'solve.',
                ()),
               ('complete-native-voices.flirt_reject_clever.3',
                "You don't have to dress the question in better words. I "
                'understand, and I am not interested.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'gentle'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_gentle',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_gentle.1',
                'That was sweetly said. If you would like to sit beside me for '
                'a while, I would be glad of your company.',
                ()),
               ('complete-native-voices.flirt_accept_gentle.2',
                "You don't need a grand speech to make me glad you came over. "
                'You being here is already doing quite well.',
                ()),
               ('complete-native-voices.flirt_accept_gentle.3',
                'I think you have made your feelings clear enough. Now let me '
                'make mine clear by asking you to stay a little longer.',
                ()))},
 {'action': 'flirt',
  'all': ('gentle', 'reject'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_gentle',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_gentle.1',
                "I don't share those feelings, but I am glad you felt able to "
                "tell me. You needn't be ashamed of asking once.",
                ()),
               ('complete-native-voices.flirt_reject_gentle.2',
                'I would rather answer gently than leave you hoping for '
                "something I cannot offer. I don't want this kind of "
                'closeness.',
                ()),
               ('complete-native-voices.flirt_reject_gentle.3',
                'Please believe me when I say no. It is possible for us to be '
                'kind to each other without wanting the same things.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'honest'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_honest',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_honest.1',
                "I don't see much point in pretending I haven't been pleased "
                'by your attention. Yes, I would like to spend more time with '
                'you.',
                ()),
               ('complete-native-voices.flirt_accept_honest.2',
                'You have made me smile, and I would rather tell you that than '
                'wait for you to guess whether your words were welcome.',
                ()),
               ('complete-native-voices.flirt_accept_honest.3',
                'I am interested in you. There, that seems a better answer '
                'than leaving you to interpret every twitch of my whiskers.',
                ()))},
 {'action': 'flirt',
  'all': ('honest', 'reject'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_honest',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_honest.1',
                "I don't feel that way about you. It would be easier to be "
                "vague, but I don't think that would be fair.",
                ()),
               ('complete-native-voices.flirt_reject_honest.2',
                'My answer is no. I would like us to understand each other, '
                'rather than leave you searching for a more hopeful meaning.',
                ()),
               ('complete-native-voices.flirt_reject_honest.3',
                'I have heard what you meant, and I need you to hear what I '
                'mean too. I am not interested in this.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'disciplined'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_disciplined',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_disciplined.1',
                'You have interrupted a very orderly set of thoughts. I find I '
                'am willing to forgive you if you stay a little longer.',
                ()),
               ('complete-native-voices.flirt_accept_disciplined.2',
                'I had a plan for the rest of the day. It seems sensible to '
                'make room for something I would genuinely enjoy.',
                ()),
               ('complete-native-voices.flirt_accept_disciplined.3',
                'You are making it difficult to concentrate. I suppose that is '
                'a useful sign that I ought to pay you some attention.',
                ()))},
 {'action': 'flirt',
  'all': ('disciplined', 'reject'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_disciplined',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_disciplined.1',
                "I know what I want, and this isn't it. Please don't mistake a "
                'measured answer for uncertainty that you can change.',
                ()),
               ('complete-native-voices.flirt_reject_disciplined.2',
                'I would like to return to what I was doing. My lack of '
                'interest is an answer, not another task for you to work at.',
                ()),
               ('complete-native-voices.flirt_reject_disciplined.3',
                "Let's leave this settled. I am not interested, and repeating "
                'the question will not make either of us more comfortable.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'eccentric'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_eccentric',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_eccentric.1',
                'I had an entirely different reply ready, but I forgot it when '
                'you smiled. I think that is probably an answer in itself.',
                ()),
               ('complete-native-voices.flirt_accept_eccentric.2',
                'You have given my thoughts a new place to wander. Would you '
                'mind coming with me while I find out where they go?',
                ()),
               ('complete-native-voices.flirt_accept_eccentric.3',
                "I don't always know what to do with a compliment. This time I "
                'think I would like to keep you nearby while I work it out.',
                ()))},
 {'action': 'flirt',
  'all': ('eccentric', 'reject'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_eccentric',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_eccentric.1',
                'I know I can be difficult to read, so let me make this part '
                "clear. I don't want to flirt with you.",
                ()),
               ('complete-native-voices.flirt_reject_eccentric.2',
                "My thoughts may wander, but this answer isn't wandering "
                'anywhere. I am not interested, and I would like you to '
                'listen.',
                ()),
               ('complete-native-voices.flirt_reject_eccentric.3',
                "You don't need to discover a secret meaning in what I said. "
                'No is the whole answer, even when I say it quietly.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'sociable'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_sociable',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_sociable.1',
                'You are taking up rather more of my attention than I '
                'expected. I am beginning to think we should stop pretending '
                'that is accidental.',
                ()),
               ('complete-native-voices.flirt_accept_sociable.2',
                'There are plenty of cats I enjoy talking to. You are the one '
                'I keep hoping will ask me to stay.',
                ()),
               ('complete-native-voices.flirt_accept_sociable.3',
                'I was trying to tell you something ordinary, and now you have '
                'made it very difficult to remember what that was.',
                ()))},
 {'action': 'flirt',
  'all': ('reject', 'sociable'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_sociable',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_sociable.1',
                "I like talking to you, but that isn't the same as wanting to "
                'flirt. I would rather you knew the difference now.',
                ()),
               ('complete-native-voices.flirt_reject_sociable.2',
                "I don't want you to mistake a warm welcome for a promise. I "
                'am not interested in this kind of attention.',
                ()),
               ('complete-native-voices.flirt_reject_sociable.3',
                'I can enjoy your company and still say no to this. Please '
                "don't ask me to become colder just to make you believe it.",
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'gloomy'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_accept_gloomy',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_accept_gloomy.1',
                "I didn't expect anything in this day to make me smile quite "
                'like that. Could you stay long enough for me to enjoy it?',
                ()),
               ('complete-native-voices.flirt_accept_gloomy.2',
                'You have found me on a quiet day, but your attention is '
                "welcome. I don't need to be bright and lively to be glad you "
                'are here.',
                ()),
               ('complete-native-voices.flirt_accept_gloomy.3',
                'I was afraid I would have nothing pleasant to give you in '
                'return. Then you looked at me, and that seemed to matter '
                'less.',
                ()))},
 {'action': 'flirt',
  'all': ('gloomy', 'reject'),
  'expansion': None,
  'id': 'complete-native-voices.flirt_reject_gloomy',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.flirt_reject_gloomy.1',
                "Please don't treat my answer as another sad thing you need to "
                "fix. I don't want this kind of attention.",
                ()),
               ('complete-native-voices.flirt_reject_gloomy.2',
                'I know you may mean to cheer me up. I am still allowed to say '
                "that flirting isn't what I want.",
                ()),
               ('complete-native-voices.flirt_reject_gloomy.3',
                "You don't have to take my mood upon yourself, and I don't "
                "have to accept something that doesn't feel right to me.",
                ()))},
 {'action': 'insult',
  'all': ('bold',),
  'expansion': None,
  'id': 'complete-native-voices.insult_bold',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_bold.1',
                'If you wanted my attention, you have it. Now decide whether '
                'you have something worth saying while I am listening.',
                ()),
               ('complete-native-voices.insult_bold.2',
                "I don't need to be liked by every cat I meet. I do expect "
                'them to know the difference between honesty and pointless '
                'cruelty.',
                ()),
               ('complete-native-voices.insult_bold.3',
                'You have made your opinion clear. Fortunately, I am not '
                'obliged to make it the measure of what I can do.',
                ()))},
 {'action': 'insult',
  'all': ('clever',),
  'expansion': None,
  'id': 'complete-native-voices.insult_clever',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_clever.1',
                'Was that supposed to tell me something about myself, or were '
                'you hoping I would be too annoyed to notice you had nothing '
                'useful to say?',
                ()),
               ('complete-native-voices.insult_clever.2',
                'I could spend the day taking that apart. I think I would '
                "rather spend it finding company that doesn't need an audience "
                'for its spite.',
                ()),
               ('complete-native-voices.insult_clever.3',
                'You have mistaken finding a weak spot for understanding the '
                'whole cat. It is a rather common mistake, though usually less '
                'loudly announced.',
                ()))},
 {'action': 'insult',
  'all': ('gentle',),
  'expansion': None,
  'id': 'complete-native-voices.insult_gentle',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_gentle.1',
                "I am willing to listen when you are upset. That doesn't mean "
                'I have agreed to sit here while you try to hurt me.',
                ()),
               ('complete-native-voices.insult_gentle.2',
                'You could have asked for space without being cruel. I will '
                "give you the space, but I won't pretend the cruelty was "
                'necessary.',
                ()),
               ('complete-native-voices.insult_gentle.3',
                "I don't want to answer you in the same way. I do want you to "
                'understand that I am choosing to leave this conversation.',
                ()))},
 {'action': 'insult',
  'all': ('honest',),
  'expansion': None,
  'id': 'complete-native-voices.insult_honest',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_honest.1',
                'If you believe that, tell me why. If you only wanted to upset '
                'me, at least have the honesty to admit it.',
                ()),
               ('complete-native-voices.insult_honest.2',
                'I have made mistakes I am willing to discuss. I am not '
                'willing to accept a careless insult as though it were a fair '
                'account of them.',
                ()),
               ('complete-native-voices.insult_honest.3',
                "You don't have to like me. You do have to stop pretending "
                'that disliking me makes every unkind thing you say true.',
                ()))},
 {'action': 'insult',
  'all': ('disciplined',),
  'expansion': None,
  'id': 'complete-native-voices.insult_disciplined',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_disciplined.1',
                'I have spent enough time on this conversation. When you have '
                'something constructive to say, you can ask whether I am ready '
                'to hear it.',
                ()),
               ('complete-native-voices.insult_disciplined.2',
                'I know where I need to improve. Your pleasure in pointing it '
                'out is not something I need to take instructions from.',
                ()),
               ('complete-native-voices.insult_disciplined.3',
                'I would rather put my effort into a task I can finish than an '
                'argument you are determined to keep unpleasant.',
                ()))},
 {'action': 'insult',
  'all': ('eccentric',),
  'expansion': None,
  'id': 'complete-native-voices.insult_eccentric',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_eccentric.1',
                "I don't understand why you thought that was worth saying. "
                'Perhaps we can leave it unexplained and go our separate ways.',
                ()),
               ('complete-native-voices.insult_eccentric.2',
                "Being different from what you expected isn't an insult I am "
                'obliged to accept. You may need to find something more '
                'interesting to complain about.',
                ()),
               ('complete-native-voices.insult_eccentric.3',
                'You seem very certain you have understood me. I had no idea I '
                "had become so simple while I wasn't paying attention.",
                ()))},
 {'action': 'insult',
  'all': ('sociable',),
  'expansion': None,
  'id': 'complete-native-voices.insult_sociable',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_sociable.1',
                'There were so many ways you could have begun a conversation '
                'with me. I am disappointed that this was the one you chose.',
                ()),
               ('complete-native-voices.insult_sociable.2',
                'If there is an audience you wanted to impress, go and find '
                'it. I am not going to help you make a performance of being '
                'unkind.',
                ()),
               ('complete-native-voices.insult_sociable.3',
                'I enjoy meeting other cats. Every now and then, one reminds '
                'me why that does not mean I have to keep every conversation '
                'going.',
                ()))},
 {'action': 'insult',
  'all': ('gloomy',),
  'expansion': None,
  'id': 'complete-native-voices.insult_gloomy',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.insult_gloomy.1',
                "I was having a difficult day before you came over. You don't "
                'need to make yourself responsible for finding a way to darken '
                'it further.',
                ()),
               ('complete-native-voices.insult_gloomy.2',
                "I don't have much energy to spare for defending myself from a "
                'remark you will probably forget before sunset. Please leave '
                'me alone.',
                ()),
               ('complete-native-voices.insult_gloomy.3',
                "You don't know what I have already been telling myself today. "
                'I am choosing not to give your voice a place beside it.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'scar_self_conscious', 'trust_high'),
  'expansion': 'colors-of-the-clans',
  'id': 'expansions.colors_flirt_scar',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.colors_flirt_scar.1',
                "You really mean that? Sorry. I wasn't trying to make you "
                "repeat it. I've just had a harder time believing good things "
                'about how I look lately.',
                ()),
               ('expansions.colors_flirt_scar.2',
                "I like how you look at me. As though you're pleased to find "
                "me here, rather than trying to work out which part you're "
                'supposed to be kind about.',
                ()),
               ('expansions.colors_flirt_scar.3',
                "You made me forget to be self-conscious for a moment. I'd "
                "rather like another moment, if you've nowhere urgent to be.",
                ()))},
 {'action': 'insult',
  'all': ('close', 'scar_self_conscious'),
  'expansion': 'colors-of-the-clans',
  'id': 'expansions.colors_insult_scar',
  'none': (),
  'variants': (('expansions.colors_insult_scar.1',
                "I'm already self-conscious about my scar. I didn't expect "
                'talking to you to give me another reason to brace myself for '
                'unkind words.',
                ()),
               ('expansions.colors_insult_scar.2',
                "Don't look at my face to see whether you've hurt me. You know "
                'me well enough to know you have.',
                ()),
               ('expansions.colors_insult_scar.3',
                "I don't need you to say something lovely afterwards. I need a "
                "little time without having to wonder which version of you I'm "
                'going to hear.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'assessment_passed', 'both_adult'),
  'expansion': 'the-warriors-path',
  'id': 'expansions.warrior_flirt_passed',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('expansions.warrior_flirt_passed.1',
                "I thought passing would be the best part of today. You're "
                'making a surprisingly strong argument for the conversation '
                'afterwards.',
                ()),
               ('expansions.warrior_flirt_passed.2',
                "Don't make me lose my composure now. I worked very hard to "
                "look as though I hadn't been shaking all morning.",
                ()),
               ('expansions.warrior_flirt_passed.3',
                "I'd like to celebrate with you. Somewhere I can stop "
                "pretending that I'm taking all this praise with great "
                'dignity.',
                ()))},
 {'action': 'insult',
  'all': ('injured_by_player_training',),
  'expansion': 'the-warriors-path',
  'id': 'expansions.warrior_insult_injury',
  'none': ('bloodthirsty', 'dark_minded'),
  'variants': (('expansions.warrior_insult_injury.1',
                "You pushed me until I was hurt, and now this? I don't know "
                "whether you want an apprentice or a cat who'll thank you for "
                'anything you do.',
                ()),
               ('expansions.warrior_insult_injury.2',
                'My injury was already enough of an answer to your judgement. '
                "I don't need your opinion of my weakness on top of it.",
                ()),
               ('expansions.warrior_insult_injury.3',
                "I listened when you told me I could manage more. I wish you'd "
                "put as much care into that decision as you're putting into "
                'making me feel small.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'shared_exploration', 'trust_high'),
  'expansion': 'beyond-the-borders',
  'id': 'expansions.borders_flirt_walk',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.borders_flirt_walk.1',
                'We could take that path again. I remember the way now, which '
                'means I can spend less time looking at the ground and more '
                'time looking at you.',
                ()),
               ('expansions.borders_flirt_walk.2',
                "I liked finding somewhere new with you. I think I'd also like "
                'going somewhere familiar and having no excuse except wanting '
                'your company.',
                ()),
               ('expansions.borders_flirt_walk.3',
                'If you ask me for a walk, I promise not to inspect every '
                'interesting scent along the way. Most of them, perhaps. '
                "You'll have to distract me.",
                ()))},
 {'action': 'insult',
  'all': ('recently_lost_together',),
  'expansion': 'beyond-the-borders',
  'id': 'expansions.borders_insult_lost',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.borders_insult_lost.1',
                "We both missed the turn. I'm willing to remember that "
                "accurately even if you'd prefer a version that leaves you "
                'looking clever.',
                ()),
               ('expansions.borders_insult_lost.2',
                "If you'd spent as much time watching the route as you're "
                'spending finding fault, we might have had a quieter walk '
                'home.',
                ()),
               ('expansions.borders_insult_lost.3',
                'I admitted I was unsure. You could try it sometime. It wastes '
                "less daylight than insisting you know where you're going.",
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'different_clans', 'gathering'),
  'expansion': 'echoes-of-the-clans',
  'id': 'expansions.clans_flirt_neighbour',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('expansions.clans_flirt_neighbour.1',
                'I was beginning to think the leaders would talk until '
                "moonset. Now I'm rather hoping nobody notices how long we've "
                'been doing the same thing.',
                ()),
               ('expansions.clans_flirt_neighbour.2',
                "You could have sat anywhere tonight. I'm trying not to look "
                'too pleased that you chose here.',
                ()),
               ('expansions.clans_flirt_neighbour.3',
                "Tell me something that isn't about borders. I'd like one "
                "conversation tonight where wanting to see you doesn't have to "
                'sound like diplomacy.',
                ()))},
 {'action': 'insult',
  'all': ('gathering', 'public_audience'),
  'expansion': 'echoes-of-the-clans',
  'id': 'expansions.clans_insult_public',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.clans_insult_public.1',
                "You have an audience. I hope that was worth what you've just "
                'shown them about yourself.',
                ()),
               ('expansions.clans_insult_public.2',
                'We came here under a truce. You could have used the evening '
                'to listen instead of finding out how loudly you can embarrass '
                'us both.',
                ()),
               ('expansions.clans_insult_public.3',
                "I won't help you turn this Gathering into a quarrel. You can "
                'explain the silence that follows your remark yourself.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'different_clans', 'mate', 'trust_high'),
  'expansion': 'interwoven-fates',
  'id': 'expansions.fates_flirt_mate',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.fates_flirt_mate.1',
                'I spend so much time missing you that I forget how shy I can '
                "feel when you're actually here. Come closer before I waste "
                'another moment on it.',
                ()),
               ('expansions.fates_flirt_mate.2',
                'Tell me one small thing about your day. I want the ordinary '
                "parts too, even the ones you think aren't worth carrying "
                'across a border.',
                ()),
               ('expansions.fates_flirt_mate.3',
                "When I go home, I'll wish I'd asked you to stay beside me a "
                "little longer. I'm trying to get better at remembering that "
                'while I still can.',
                ()))},
 {'action': 'insult',
  'all': ('player_betrayal_known', 'trust_low'),
  'expansion': 'interwoven-fates',
  'id': 'expansions.fates_insult_betrayal',
  'none': (),
  'variants': (('expansions.fates_insult_betrayal.1',
                "You don't get to hurt me and then decide I'm foolish for "
                'having trusted you. That part was something I offered in good '
                'faith.',
                ()),
               ('expansions.fates_insult_betrayal.2',
                "I already know what happened. Insulting me won't turn this "
                "into an argument where we're equally to blame.",
                ()),
               ('expansions.fates_insult_betrayal.3',
                'I was beginning to think we might talk honestly. Thank you '
                'for making it clear how far away that still is.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'dark_training_shared_secret', 'trust_high'),
  'expansion': 'echoes-and-embers',
  'id': 'expansions.embers_flirt_shared',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.embers_flirt_shared.1',
                'I like that you know this part of me and still come closer. I '
                "don't have to spend the whole conversation guarding a door in "
                'my own head.',
                ()),
               ('expansions.embers_flirt_shared.2',
                "For once I'd like to stay beside you without a lesson waiting "
                'at the end of it. No challenges. Just you, and a little '
                'quiet.',
                ()),
               ('expansions.embers_flirt_shared.3',
                "You make waking up feel less like returning alone. I hadn't "
                'planned to admit that quite so plainly.',
                ()))},
 {'action': 'insult',
  'all': ('dark_minded', 'vengeance_against_player_known'),
  'expansion': 'echoes-and-embers',
  'id': 'expansions.embers_insult_vengeance',
  'none': (),
  'variants': (('expansions.embers_insult_vengeance.1',
                'You keep giving me reasons to stop doubting myself. I wonder '
                'whether you understand how useful that is.',
                ()),
               ('expansions.embers_insult_vengeance.2',
                'I thought about leaving the past alone. Then you spoke, and I '
                "remembered why it won't leave me alone either.",
                ()),
               ('expansions.embers_insult_vengeance.3',
                'Go on thinking this is only a quarrel. You seem more '
                'comfortable when you can imagine it ending with the '
                'conversation.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'omen_shared_knowledge', 'trust_high'),
  'expansion': 'beneath-silverpelt',
  'id': 'expansions.silverpelt_flirt_omen',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.silverpelt_flirt_omen.1',
                "I'm glad this part doesn't need interpreting. You're here, I "
                "like you being here, and for once I don't need to ask the sky "
                'what comes next.',
                ()),
               ('expansions.silverpelt_flirt_omen.2',
                'There are enough things for us to wonder about. Please be '
                "plain with me. I'd like one happy thing I don't have to "
                'puzzle over.',
                ()),
               ('expansions.silverpelt_flirt_omen.3',
                "No, I don't think this was foretold. I think you chose to "
                'come and speak to me, and I find that rather more pleasing.',
                ()))},
 {'action': 'insult',
  'all': ('omen_shared_knowledge', 'trust_low'),
  'expansion': 'beneath-silverpelt',
  'id': 'expansions.silverpelt_insult_omen',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.silverpelt_insult_omen.1',
                'Question what we know if you need to. I question it too. '
                "Don't pretend that makes being cruel the same thing as being "
                'careful.',
                ()),
               ('expansions.silverpelt_insult_omen.2',
                "Uncertainty isn't proof that someone is a fool. You can ask "
                'what we actually know without using the gaps as an excuse to '
                'be cruel.',
                ()),
               ('expansions.silverpelt_insult_omen.3',
                "You can disagree without sneering. I'd trust your doubts more "
                "if you weren't enjoying mine so much.",
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'longtime_mates', 'mate', 'trust_high'),
  'expansion': 'a-thousand-moons',
  'id': 'expansions.moons_flirt_old_mates',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.moons_flirt_old_mates.1',
                "You used that look on me moons ago. I remember thinking I'd "
                "be sensible about it. It's comforting to know some of my "
                'worst predictions turned out so well.',
                ()),
               ('expansions.moons_flirt_old_mates.2',
                "I know the next thing you'll say, and I still want to hear "
                "it. Isn't that a ridiculous, lovely way to spend a life?",
                ()),
               ('expansions.moons_flirt_old_mates.3',
                "Come sit beside me. We don't have to pretend this feels like "
                "the first time for it to be something I'd choose all over "
                'again.',
                ()))},
 {'action': 'insult',
  'all': ('grieving', 'player_mocked_deceased'),
  'expansion': 'a-thousand-moons',
  'id': 'expansions.moons_insult_memory',
  'none': (),
  'variants': (('expansions.moons_insult_memory.1',
                "You can quarrel with me. Leave them out of it. I won't stand "
                'here while you make someone I miss into a weapon.',
                ()),
               ('expansions.moons_insult_memory.2',
                "I don't care whether you thought it was clever. I want you to "
                'stop speaking about them that way.',
                ()),
               ('expansions.moons_insult_memory.3',
                "They aren't here to answer you. I am, and I'm telling you "
                'this conversation is over.',
                ()))},
 {'action': 'flirt',
  'all': ('accept',),
  'expansion': None,
  'id': 'flirt.accept',
  'none': ('grieving', 'hostile', 'shunned', 'sick', 'trust_low'),
  'variants': (('flirt.accept.1',
                "I was wondering whether you meant to say that, or whether I'd "
                "started hearing what I wanted. I'm glad I don't have to keep "
                'guessing.',
                ()),
               ('flirt.accept.2',
                "You can come closer. I don't usually enjoy being interrupted "
                'this much, but you seem to be making a convincing case for '
                'it.',
                ()),
               ('flirt.accept.3',
                "Say that again when you're not looking quite so pleased with "
                'yourself. Actually, no. I rather like the pleased part too.',
                ()),
               ('flirt.accept.4',
                "I had something sensible to do. Now I'm trying to remember "
                'whether it was important enough to leave you here.',
                ()))},
 {'action': 'flirt',
  'all': ('reject',),
  'expansion': None,
  'id': 'flirt.reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('flirt.reject.1',
                "I understood what you meant. I don't feel the same way, and I "
                "don't want to leave you guessing because I'm afraid of an "
                'awkward conversation.',
                ()),
               ('flirt.reject.2',
                "Let's leave it there. You haven't offended me, but I don't "
                'want you mistaking politeness for encouragement.',
                ()),
               ('flirt.reject.3',
                "I'd rather you didn't. We can talk about something else if "
                'you like, but I need you to hear that first.',
                ()),
               ('flirt.reject.4',
                "No. You don't need to find a better way to ask. The words "
                "weren't the problem.",
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'shy'),
  'expansion': None,
  'id': 'flirt.accept_shy',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('flirt.accept_shy.1',
                'Could you say it a little more quietly? I want to hear it '
                "again. I just don't particularly want the whole clearing "
                'hearing my answer.',
                ()),
               ('flirt.accept_shy.2',
                'I had an answer ready for if you ever said something like '
                "that. It was much more graceful than whatever I'm about to "
                'manage.',
                ()),
               ('flirt.accept_shy.3',
                "You can't look at me like that and expect me to remember what "
                "I was saying. Though I suppose remembering wasn't especially "
                'important.',
                ()),
               ('flirt.accept_shy.4',
                "Yes, I like it when you come over. There. I've said something "
                "plain. Please don't make me start again.",
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'playful'),
  'expansion': None,
  'id': 'flirt.accept_playful',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('flirt.accept_playful.1',
                'Was that your best attempt? Good. Now come sit beside me and '
                'try your second-best. I intend to be here for a while.',
                ()),
               ('flirt.accept_playful.2',
                "You seem awfully confident that I'll enjoy this attention. "
                'Unfortunately, I appear to be helping your argument.',
                ()),
               ('flirt.accept_playful.3',
                "If you're trying to distract me, you should know it's working "
                "disgracefully well. I'm considering blaming you for the rest "
                'of the day.',
                ()),
               ('flirt.accept_playful.4',
                "I could pretend I hadn't been hoping you'd come over. Would "
                'you like me to? I can make a very unconvincing effort.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'proud'),
  'expansion': None,
  'id': 'flirt.accept_proud',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('flirt.accept_proud.1',
                'I wondered how long it would take you to say something. '
                "Before you get smug, I wasn't doing much better at being "
                'direct.',
                ()),
               ('flirt.accept_proud.2',
                "I'll admit I like the attention. Don't confuse that with "
                'permission to become unbearable about it.',
                ()),
               ('flirt.accept_proud.3',
                "You have excellent taste. I'd appreciate a moment to recover "
                'from how pleased I am that you pointed it at me.',
                ()),
               ('flirt.accept_proud.4',
                "I prefer knowing where I stand. Right now I'd prefer standing "
                'rather closer to you.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'compassionate'),
  'expansion': None,
  'id': 'flirt.accept_compassionate',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('flirt.accept_compassionate.1',
                "You don't have to be impressive every moment you're near me. "
                "I like you when you're stumbling over the words too.",
                ()),
               ('flirt.accept_compassionate.2',
                'That was sweet. Come and sit down before you talk yourself '
                "into believing you've said the wrong thing.",
                ()),
               ('flirt.accept_compassionate.3',
                'I was hoping this meant something to you. We can take our '
                "time finding out what. I'd like that.",
                ()),
               ('flirt.accept_compassionate.4',
                "You don't need to doubt whether I like your company. I'm "
                'happy to say it plainly, if that makes it easier for you to '
                'believe.',
                ()))},
 {'action': 'flirt',
  'all': ('abrasive', 'accept'),
  'expansion': None,
  'id': 'flirt.accept_abrasive',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('flirt.accept_abrasive.1',
                'You could have just said you wanted my company. Yes, I want '
                "yours too. Don't make a ceremony of the admission.",
                ()),
               ('flirt.accept_abrasive.2',
                'That was dreadful. Come closer and let me hear whether you '
                'can do worse.',
                ()),
               ('flirt.accept_abrasive.3',
                'I am pleased to see you. If you tell anyone I said it quite '
                "that plainly, I'll spend the next moon being difficult on "
                'principle.',
                ()),
               ('flirt.accept_abrasive.4',
                "Stop hovering. If I wanted you gone, you'd know. I haven't "
                'exactly cultivated a reputation for hiding it.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'mate', 'trust_high'),
  'expansion': None,
  'id': 'flirt.accept_mate',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('flirt.accept_mate.1',
                "You don't have to win me over before we can talk. I do "
                'appreciate how determined you seem to be about it anyway.',
                ()),
               ('flirt.accept_mate.2',
                'I recognise that look. Come here before you start saying '
                "something that makes me forget we're in the middle of camp.",
                ()),
               ('flirt.accept_mate.3',
                "How do you still manage to make me feel as though we're "
                'sharing a new secret? I know that smile better than my own '
                'paws.',
                ()),
               ('flirt.accept_mate.4',
                "Yes, I'd choose a quiet patch of camp with you again. Even "
                "when you're stealing most of the room with that enormous "
                'head.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'sick'),
  'expansion': None,
  'id': 'flirt.accept_sick',
  'none': ('trust_low',),
  'variants': (('flirt.accept_sick.1',
                "I'm too tired to answer as cleverly as I'd like. But you made "
                "me smile, and that hasn't happened much today.",
                ('target_resting',)),
               ('flirt.accept_sick.2',
                "I probably look a mess. It's rather unfair of you to make me "
                "feel pleased with myself while I'm trying to be miserable.",
                ()),
               ('flirt.accept_sick.3',
                'Save some of that charm for when I can stay awake long enough '
                'to enjoy it properly. I would like there to be a next time.',
                ('target_resting',)),
               ('flirt.accept_sick.4',
                'No closer for now. I can like hearing that and still need my '
                "rest. You'll have to settle for knowing I want you to come "
                'back.',
                ('target_resting',)))},
 {'action': 'flirt',
  'all': ('reject', 'sick'),
  'expansion': None,
  'id': 'flirt.reject_sick',
  'none': (),
  'variants': (('flirt.reject_sick.1',
                "Please don't ask me for that sort of answer today. I barely "
                'have enough strength to ask for water.',
                ('target_resting',)),
               ('flirt.reject_sick.2',
                "I need to rest. I shouldn't have to make refusing sound "
                "charming before you'll let me close my eyes.",
                ('target_resting',)),
               ('flirt.reject_sick.3',
                "Perhaps you meant to cheer me up. It isn't helping. I'd "
                'rather you asked what I actually need.',
                ()),
               ('flirt.reject_sick.4',
                "No. And please don't decide I only said it because I'm ill. I "
                'can still know what I want.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'grieving'),
  'expansion': None,
  'id': 'flirt.accept_grieving',
  'none': ('trust_low',),
  'variants': (('flirt.accept_grieving.1',
                'I like hearing that from you. I may go quiet again in a '
                "moment; please don't take the quiet as me wishing you hadn't "
                'said it.',
                ()),
               ('flirt.accept_grieving.2',
                'That made me feel something warm, and then I felt guilty for '
                'it. Could we go slowly? I want to be here without pretending '
                'the rest has vanished.',
                ()),
               ('flirt.accept_grieving.3',
                "I'm glad you're here. I can't offer a lighthearted "
                "conversation, but I don't want you to think that means I want "
                'you farther away.',
                ()),
               ('flirt.accept_grieving.4',
                "You can sit beside me. I don't know what to call what I'm "
                "feeling yet. I only know your company doesn't feel like "
                'something I have to endure.',
                ()))},
 {'action': 'flirt',
  'all': ('grieving', 'reject'),
  'expansion': None,
  'id': 'flirt.reject_grieving',
  'none': (),
  'variants': (('flirt.reject_grieving.1',
                "I can't make room for this. Please don't ask me when that "
                "will change. I don't know, and I don't want you waiting for "
                "an answer I haven't promised.",
                ()),
               ('flirt.reject_grieving.2',
                "No. I need company sometimes, but that isn't an invitation to "
                'turn my grief into something between us.',
                ()),
               ('flirt.reject_grieving.3',
                'I know you may have meant it kindly. Today it feels as though '
                "you've asked me to step out of my own sorrow so I can take "
                'care of your hopes.',
                ()),
               ('flirt.reject_grieving.4',
                "Please let this be an ordinary conversation. If you can't do "
                'that, I need to be alone.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'shunned'),
  'expansion': None,
  'id': 'flirt.accept_shunned',
  'none': ('trust_low',),
  'variants': (('flirt.accept_shunned.1',
                'Did you mean that for me to hear, or for everyone else? I '
                "want it to be for me. I'd like one good thing that isn't an "
                'argument with the camp.',
                ()),
               ('flirt.accept_shunned.2',
                "I thought I'd imagined that warmth in your voice. You can't "
                "know how glad I am that I didn't.",
                ()),
               ('flirt.accept_shunned.3',
                "I like you being here. I'm frightened of letting it matter "
                "too much, but I don't want fear making every decision for me.",
                ()),
               ('flirt.accept_shunned.4',
                "Come a little closer if you mean it. I'm tired of trying to "
                'feel wanted from the far side of a conversation.',
                ()))},
 {'action': 'flirt',
  'all': ('reject', 'shunned'),
  'expansion': None,
  'id': 'flirt.reject_shunned',
  'none': (),
  'variants': (('flirt.reject_shunned.1',
                "Being lonely hasn't made me available to anyone who notices. "
                "I'd like you to understand that before we say anything else.",
                ()),
               ('flirt.reject_shunned.2',
                "If this is pity, keep it. If it isn't, my answer is still no. "
                'Those are separate things.',
                ()),
               ('flirt.reject_shunned.3',
                "I need someone to talk to. Please don't make me regret being "
                'glad you stopped.',
                ()),
               ('flirt.reject_shunned.4',
                "You haven't insulted me by asking. You will if you decide I "
                'ought to be grateful enough to say yes.',
                ()))},
 {'action': 'flirt',
  'all': ('hostile', 'reject'),
  'expansion': None,
  'id': 'flirt.reject_hostile',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('flirt.reject_hostile.1',
                'Was that meant to improve my opinion of you? You might start '
                "by listening when I say I'd rather you left me alone.",
                ()),
               ('flirt.reject_hostile.2',
                "No. I'm being plain because I don't want you retelling this "
                'as charming resistance.',
                ()),
               ('flirt.reject_hostile.3',
                'I can hardly tolerate an ordinary conversation with you. I '
                "don't know what made you expect this one to go better.",
                ()),
               ('flirt.reject_hostile.4',
                "Take that smile elsewhere. I'm not interested in finding out "
                'how long you can mistake irritation for affection.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'trust_low'),
  'expansion': None,
  'id': 'flirt.accept_distrust',
  'none': (),
  'variants': (('flirt.accept_distrust.1',
                "I wish liking you made this simpler. It doesn't. I can enjoy "
                "your being here without pretending I've forgotten why I "
                'hesitate.',
                ()),
               ('flirt.accept_distrust.2',
                'Yes, you can make me smile. Trust is going to take something '
                'less easy than that.',
                ()),
               ('flirt.accept_distrust.3',
                'I want to believe you mean it. I also remember how certain '
                "I've felt before. Could we let this be a small good moment "
                'instead of a promise?',
                ()),
               ('flirt.accept_distrust.4',
                "I'm drawn to you. I'm still wary of you. If you want to stay, "
                'you need to be able to hear both.',
                ()))},
 {'action': 'flirt',
  'all': ('reject', 'shy'),
  'expansion': None,
  'id': 'flirt.reject_shy',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('flirt.reject_shy.1',
                "I don't know how to say this without making it awkward. No, I "
                "don't feel that way. Please don't make me say it louder.",
                ()),
               ('flirt.reject_shy.2',
                "I'm quiet because I'm uncomfortable, not because I'm waiting "
                'for you to persuade me.',
                ()),
               ('flirt.reject_shy.3',
                "Could we stop? I don't want this. I was trying to find a "
                'gentler way to say it, but it keeps sounding less clear.',
                ()),
               ('flirt.reject_shy.4',
                "I didn't mean to encourage you by smiling. I just didn't know "
                'what else to do. My answer is no.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'grieving', 'sick'),
  'expansion': None,
  'id': 'flirt.accept_sick_grieving',
  'none': (),
  'variants': (('flirt.accept_sick_grieving.1',
                "I like you here. That's about the only simple feeling I have "
                'today. Please let it stay simple for a little while.',
                ()),
               ('flirt.accept_sick_grieving.2',
                "You made me smile, but I'm still exhausted and still sad. I "
                "need you to understand that a good moment doesn't mean I'm "
                'suddenly better.',
                ('target_resting',)),
               ('flirt.accept_sick_grieving.3',
                "Could we just sit? I'm glad you said it. I haven't the "
                'strength to work out what comes after.',
                ('target_resting',)))},
 {'action': 'insult',
  'all': (),
  'expansion': None,
  'id': 'insult.neutral',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.neutral.1',
                'Was there something useful buried in that, or did you come '
                'all this way just to see whether you could spoil my mood?',
                ()),
               ('insult.neutral.2',
                "You've said it. Now you can decide whether you want a "
                "conversation or an audience, because I'm not offering both.",
                ()),
               ('insult.neutral.3',
                "I don't know what reaction you were hoping for. You can keep "
                'hoping somewhere else.',
                ()),
               ('insult.neutral.4',
                'If you have a grievance, explain it. If all you have is that, '
                "I've already given it more attention than it deserves.",
                ()))},
 {'action': 'insult',
  'all': ('close', 'trust_high'),
  'expansion': None,
  'id': 'insult.close',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.close.1',
                'You know me well enough to choose a place that hurts. I '
                "didn't realise you'd started using that knowledge this way.",
                ()),
               ('insult.close.2',
                "I'd have laughed if I thought you were joking. Give me a "
                "moment. I'm trying to work out whether I still believe you "
                'might be.',
                ()),
               ('insult.close.3',
                "I don't want an answer yet. I want you to think about why you "
                'chose to say that to me, of all cats.',
                ()),
               ('insult.close.4',
                "The words aren't even the worst part. It's that I wasn't "
                'bracing for them when you came over.',
                ()))},
 {'action': 'insult',
  'all': ('mate',),
  'expansion': None,
  'id': 'insult.mate',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.mate.1',
                "Talk to me about what's wrong. Don't use being my mate as "
                'permission to be cruel and expect me to know what you really '
                'meant.',
                ()),
               ('insult.mate.2',
                "You can be angry with me. I won't pretend this is an "
                'acceptable way to show it simply because I love you.',
                ()),
               ('insult.mate.3',
                "I would have listened if you'd asked. Now I need a little "
                'distance before I can hear anything past that.',
                ()),
               ('insult.mate.4',
                "Don't follow that with a fond look and expect it to turn into "
                'teasing. I heard the words before I saw your face.',
                ()))},
 {'action': 'insult',
  'all': ('hostile',),
  'expansion': None,
  'id': 'insult.hostile',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.hostile.1',
                'There you are. I was wondering how long you could stand a '
                'quiet moment without making your opinion my problem.',
                ()),
               ('insult.hostile.2',
                "If that's the best you have, I can stop worrying that I've "
                'underestimated you.',
                ()),
               ('insult.hostile.3',
                "You could have saved your breath. I don't like you, and this "
                "isn't giving me a reason to reconsider.",
                ()),
               ('insult.hostile.4',
                "Say it where everyone can hear, then. I don't intend to help "
                'you look pleasant by arguing in a corner.',
                ()))},
 {'action': 'insult',
  'all': ('shy',),
  'expansion': None,
  'id': 'insult.shy',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.shy.1',
                "I heard you. You don't need to repeat it just because I'm "
                'taking a moment to answer.',
                ()),
               ('insult.shy.2',
                "Please move. I'd like to leave before this becomes something "
                'you perform for the rest of camp.',
                ()),
               ('insult.shy.3',
                "I can't think of anything clever to say back. That doesn't "
                'make what you said true.',
                ()),
               ('insult.shy.4',
                "I was trying to have a quiet day. I don't understand why that "
                'bothered you enough to come over.',
                ()))},
 {'action': 'insult',
  'all': ('proud',),
  'expansion': None,
  'id': 'insult.proud',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.proud.1',
                "You don't have to respect me. You do have to understand that "
                "saying something loudly doesn't make it a judgement worth "
                'hearing.',
                ()),
               ('insult.proud.2',
                'If you wanted to unsettle me, you should have found an '
                'opinion I valued.',
                ()),
               ('insult.proud.3',
                "I'll answer a fair criticism. Dress spite up as honesty again "
                "and you'll discover how little patience I have for the "
                'costume.',
                ()),
               ('insult.proud.4',
                "You seem pleased with yourself. Enjoy it. I won't be staying "
                'to help.',
                ()))},
 {'action': 'insult',
  'all': ('playful',),
  'expansion': None,
  'id': 'insult.playful',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.playful.1',
                "I've heard better insults from a thorn in my paw. At least "
                'that had the decency to make a point.',
                ()),
               ('insult.playful.2',
                "Was that rehearsed? I'm asking because I'd hate to think you "
                'spent time on it.',
                ()),
               ('insult.playful.3',
                "I could answer, but then we'd both be wasting my time. You're "
                'doing quite well at that on your own.',
                ()),
               ('insult.playful.4',
                'I almost laughed. Then I realised you were serious, which was '
                'much funnier and considerably less flattering to you.',
                ()))},
 {'action': 'insult',
  'all': ('compassionate',),
  'expansion': None,
  'id': 'insult.compassionate',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.compassionate.1',
                "Has something happened? I'm willing to listen. I'm not "
                "willing to stand here while you hurt me because you haven't "
                'decided how to say it.',
                ()),
               ('insult.compassionate.2',
                "I want to think you didn't mean that. But I need you to tell "
                'me, rather than leave me doing the kind work for both of us.',
                ()),
               ('insult.compassionate.3',
                "Being patient with you doesn't mean it doesn't hurt. Please "
                'stop before you mistake one for the other.',
                ()),
               ('insult.compassionate.4',
                "We can talk when you're ready to speak to me with some care. "
                'Until then, I think distance will be kinder to both of us.',
                ()))},
 {'action': 'insult',
  'all': ('abrasive',),
  'expansion': None,
  'id': 'insult.abrasive',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.abrasive.1',
                'Finished? Good. Take whatever miserable mood produced that '
                'and find somewhere else to display it.',
                ()),
               ('insult.abrasive.2',
                'You came here to make trouble, and now you look offended that '
                'I noticed. Spare me the performance.',
                ()),
               ('insult.abrasive.3',
                "I don't owe you a graceful answer. Leave before I stop making "
                'the effort to give you one.',
                ()),
               ('insult.abrasive.4',
                'You can dislike my temper from farther away. That would '
                'improve it considerably.',
                ()))},
 {'action': 'insult',
  'all': ('sick',),
  'expansion': None,
  'id': 'insult.sick',
  'none': (),
  'variants': (('insult.sick.1',
                "You picked a moment when I'd rather be left in peace. I'm "
                'trying to understand why you thought an insult would help.',
                ()),
               ('insult.sick.2',
                "I haven't the energy to argue. Don't mistake that for your "
                'having won anything.',
                ('target_resting',)),
               ('insult.sick.3',
                "I'd like to rest now. You can tell yourself whatever makes "
                'leaving feel less embarrassing.',
                ('target_resting',)),
               ('insult.sick.4',
                'You found me on a bad day and decided it needed your help '
                'getting worse. I hope that tells you something.',
                ()))},
 {'action': 'insult',
  'all': ('close', 'sick'),
  'expansion': None,
  'id': 'insult.sick_close',
  'none': (),
  'variants': (('insult.sick_close.1',
                "I was glad when I heard you coming. I'd like a moment to get "
                'past how foolish that feels now.',
                ()),
               ('insult.sick_close.2',
                "I can barely manage being ill. I can't manage wondering "
                'whether you meant to hurt me as well.',
                ('target_resting',)),
               ('insult.sick_close.3',
                "You know I don't have the strength for this. Was that part of "
                'why you thought you could say it?',
                ('target_resting',)),
               ('insult.sick_close.4',
                "Please go. I need rest, and apparently I can't get it while "
                "I'm waiting for the next thing you'll say.",
                ('target_resting',)))},
 {'action': 'insult',
  'all': ('grieving',),
  'expansion': None,
  'id': 'insult.grieving',
  'none': (),
  'variants': (('insult.grieving.1',
                'You can have the last word. I have something worse to carry '
                "than this conversation, and I'd like to stop making room for "
                'both.',
                ()),
               ('insult.grieving.2',
                "I don't know what you hoped to find underneath my grief. If "
                'it was an easier target, congratulations. You can leave now.',
                ()),
               ('insult.grieving.3',
                'This is the day you chose? There will be others. I hope '
                'remembering this one makes you think before you speak.',
                ()),
               ('insult.grieving.4',
                "I'm trying very hard to be here at all. I need you to move "
                "away from me before I say something I don't have the strength "
                'to regret.',
                ()))},
 {'action': 'insult',
  'all': ('close', 'grieving'),
  'expansion': None,
  'id': 'insult.grieving_close',
  'none': (),
  'variants': (('insult.grieving_close.1',
                'I thought you were one place I could put my guard down. '
                'Please leave before I have to understand that differently.',
                ()),
               ('insult.grieving_close.2',
                "I'm already struggling with this loss. I thought I could "
                'trust you to give me a little kindness without making me ask '
                'for it.',
                ()),
               ('insult.grieving_close.3',
                "I needed you to be kind. If you couldn't manage that, silence "
                'would have been enough.',
                ()),
               ('insult.grieving_close.4',
                "Don't tell me you were trying to take my mind off it. This "
                "hasn't made me forget anything. It's just given me another "
                'thing to remember.',
                ()))},
 {'action': 'insult',
  'all': ('shunned',),
  'expansion': None,
  'id': 'insult.shunned',
  'none': (),
  'variants': (('insult.shunned.1',
                'Do you need me to answer, or was being cruel in front of '
                "someone who can't expect much support enough for you?",
                ()),
               ('insult.shunned.2',
                "Being shunned hasn't made me unable to recognise cruelty. I "
                'hoped you would think better of adding to it.',
                ()),
               ('insult.shunned.3',
                'I still have ears. And feelings, inconveniently. You can stop '
                'testing whether the camp has taken those away too.',
                ()),
               ('insult.shunned.4',
                'You can go now. If you intend to repeat this conversation, I '
                'hope you find something worth being proud of in it.',
                ()))},
 {'action': 'insult',
  'all': ('close', 'shunned'),
  'expansion': None,
  'id': 'insult.shunned_close',
  'none': (),
  'variants': (('insult.shunned_close.1',
                'Did you need to prove how little you care? I could have '
                "understood you keeping your distance. I didn't expect this "
                'instead.',
                ()),
               ('insult.shunned_close.2',
                "I kept telling myself you still knew me. Now I don't know "
                'whether I was wrong or whether that made this easier for you.',
                ()),
               ('insult.shunned_close.3',
                "I'd have preferred you walked past. At least then I could "
                'have invented a kinder reason.',
                ()),
               ('insult.shunned_close.4',
                "If you're ashamed of what you said, you can say that plainly "
                "too. I shouldn't have to guess which part you meant.",
                ()))},
 {'action': 'insult',
  'all': ('dark_minded',),
  'expansion': None,
  'id': 'insult.dark_minded',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('insult.dark_minded.1',
                "I wonder whether you'll remember this conversation as clearly "
                'as I will. You seem to be enjoying it enough.',
                ()),
               ('insult.dark_minded.2',
                "Go on. It's useful, knowing what a cat says when they think "
                "there won't be a cost.",
                ()),
               ('insult.dark_minded.3',
                "You wanted my attention. Now you've got it. I don't think "
                "you're going to enjoy how long it lasts.",
                ()),
               ('insult.dark_minded.4',
                "I won't make a scene. You'd like that too much. There are "
                'other ways to remember an insult.',
                ()))},
 {'action': 'insult',
  'all': ('grieving', 'sick'),
  'expansion': None,
  'id': 'insult.sick_grieving',
  'none': (),
  'variants': (('insult.sick_grieving.1',
                "I haven't the energy for an argument. Please stop. I haven't "
                'enough of myself left today to keep defending it.',
                ('target_resting',)),
               ('insult.sick_grieving.2',
                "I'm ill, I'm exhausted, and I miss them. If you need a "
                "sharper answer to feel satisfied, you won't get it from me.",
                ('target_resting',)),
               ('insult.sick_grieving.3',
                "Let me close my eyes. You don't have to be kind, apparently, "
                'but you can at least be quiet.',
                ('target_resting',)))},
 {'action': 'insult',
  'all': ('grieving', 'shunned'),
  'expansion': None,
  'id': 'insult.grieving_shunned',
  'none': (),
  'variants': (('insult.grieving_shunned.1',
                "I already know how alone I am. You didn't have to come over "
                'and make sure I understood it.',
                ()),
               ('insult.grieving_shunned.2',
                'I had one memory keeping me company before you arrived. I '
                'would like to go back to it now.',
                ()),
               ('insult.grieving_shunned.3',
                'You can disapprove of me without reaching into this. There '
                'ought to be somewhere even you decide to stop.',
                ()))},
 {'action': 'insult',
  'all': ('target_kit',),
  'expansion': None,
  'id': 'interaction-families.insult_kit',
  'none': (),
  'variants': (('interaction-families.insult_kit.1',
                "That was mean. I was trying to talk to you, and now I don't "
                'think I want to do that anymore.',
                ()),
               ('interaction-families.insult_kit.2',
                'You could have told me what bothered you without saying it '
                'like that. I would have listened if you had asked.',
                ()),
               ('interaction-families.insult_kit.3',
                "I don't have to stay here while you make me feel small. I am "
                'going to find someone who wants my company.',
                ()))},
 {'action': 'insult',
  'all': ('target_adolescent',),
  'expansion': None,
  'id': 'interaction-families.insult_adolescent',
  'none': (),
  'variants': (('interaction-families.insult_adolescent.1',
                "I make mistakes because I am still learning. That doesn't "
                'give you a good reason to enjoy pointing them out.',
                ()),
               ('interaction-families.insult_adolescent.2',
                'If you have something useful to tell me, tell me. If you only '
                'wanted to be cruel, I have better things to do.',
                ()),
               ('interaction-families.insult_adolescent.3',
                "You don't know every thought that goes through my head. Don't "
                'talk as though one mistake has explained all of me.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'injured'),
  'expansion': None,
  'id': 'outcomes-and-roles.flirt_injured_accept',
  'none': (),
  'variants': (('outcomes-and-roles.flirt_injured_accept.1',
                'You can sit on my good side and tell me more. I am still '
                'allowed to enjoy your company while the rest of me is being '
                'inconvenient.',
                ()),
               ('outcomes-and-roles.flirt_injured_accept.2',
                'That is a welcome distraction. Just let me find a comfortable '
                'way to settle before you make me forget I am supposed to be '
                'careful.',
                ('target_resting',)),
               ('outcomes-and-roles.flirt_injured_accept.3',
                'I might not be ready to follow you anywhere today. I would be '
                'very pleased if you chose to stay beside me instead.',
                ()))},
 {'action': 'flirt',
  'all': ('injured', 'reject'),
  'expansion': None,
  'id': 'outcomes-and-roles.flirt_injured_reject',
  'none': (),
  'variants': (('outcomes-and-roles.flirt_injured_reject.1',
                "I need some space around me right now. That isn't a puzzle "
                'about how to win my attention; it is what I am asking for.',
                ()),
               ('outcomes-and-roles.flirt_injured_reject.2',
                "Please don't make me spend my resting time finding a gentler "
                'way to say no. I am not interested in this.',
                ('target_resting',)),
               ('outcomes-and-roles.flirt_injured_reject.3',
                "You may mean kindly, but flirting isn't what I want from this "
                'visit. I would like you to hear that without arguing.',
                ()))},
 {'action': 'insult',
  'all': ('injured',),
  'expansion': None,
  'id': 'outcomes-and-roles.insult_injured',
  'none': (),
  'variants': (('outcomes-and-roles.insult_injured.1',
                'I am already doing what I can to get through this. Your '
                'impatience is not a treatment I have asked anyone to give me.',
                ()),
               ('outcomes-and-roles.insult_injured.2',
                'If you want to know what I can manage, ask. If you want to '
                "make me feel useless, I don't have to stay and help you.",
                ()),
               ('outcomes-and-roles.insult_injured.3',
                "Being hurt hasn't made me unable to recognise an unkind "
                'remark. You can leave before you decide to offer another one.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'reserved'),
  'expansion': None,
  'id': 'personalities-and-bonds.flirt_accept_reserved',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('personalities-and-bonds.flirt_accept_reserved.1',
                "I like hearing that. I'm aware I haven't given you much of a "
                'reaction. You can take the words seriously anyway.',
                ()),
               ('personalities-and-bonds.flirt_accept_reserved.2',
                "Stay. I don't need to make a great display of wanting your "
                'company for it to be what I want.',
                ()),
               ('personalities-and-bonds.flirt_accept_reserved.3',
                'You have my attention. I thought that was obvious, but '
                'apparently I need to be a little less subtle.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'insecure'),
  'expansion': None,
  'id': 'personalities-and-bonds.flirt_accept_insecure',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('personalities-and-bonds.flirt_accept_insecure.1',
                'You mean it? I want to believe you without asking that every '
                "time. I just haven't quite learned how yet.",
                ()),
               ('personalities-and-bonds.flirt_accept_insecure.2',
                "I like you being here so much that I've started worrying I'll "
                "make it obvious. Apparently you're helping me give myself "
                'away.',
                ()),
               ('personalities-and-bonds.flirt_accept_insecure.3',
                "I had several reasons ready for why you probably weren't "
                "interested. It's very inconvenient of you to make me happy "
                'instead.',
                ()))},
 {'action': 'flirt',
  'all': ('reject', 'wise'),
  'expansion': None,
  'id': 'personalities-and-bonds.flirt_reject_wise',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.flirt_reject_wise.1',
                "No. I don't think an elaborate explanation would make that "
                "easier to hear. I'd rather be clear and let you decide how "
                'much space you need.',
                ()),
               ('personalities-and-bonds.flirt_reject_wise.2',
                "We don't want the same thing here. That doesn't mean either "
                'of us has to be made foolish for it.',
                ()),
               ('personalities-and-bonds.flirt_reject_wise.3',
                "I'd like to stop before a kind conversation becomes an "
                "unclear one. I don't return those feelings. You deserve to "
                'know.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'bloodthirsty'),
  'expansion': None,
  'id': 'personalities-and-bonds.flirt_accept_bloodthirsty',
  'none': ('grieving', 'shunned', 'sick', 'trust_low'),
  'variants': (('personalities-and-bonds.flirt_accept_bloodthirsty.1',
                "You don't seem put off by how much I enjoy a fight. I like "
                'that. I like you closer, too.',
                ()),
               ('personalities-and-bonds.flirt_accept_bloodthirsty.2',
                "For once I don't feel restless with nothing to do. Come sit "
                'beside me before you make me admit why.',
                ()),
               ('personalities-and-bonds.flirt_accept_bloodthirsty.3',
                'Yes, I noticed you watching. I was deciding whether to let '
                'you come over or save you the trouble.',
                ()))},
 {'action': 'insult',
  'all': ('reserved',),
  'expansion': None,
  'id': 'personalities-and-bonds.insult_reserved',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.insult_reserved.1',
                "I heard it. I don't intend to spend the day demonstrating "
                'that by arguing with you.',
                ()),
               ('personalities-and-bonds.insult_reserved.2',
                "If you need a visible reaction, you'll have to be "
                "disappointed. I'm choosing not to give you any more of my "
                'attention.',
                ()),
               ('personalities-and-bonds.insult_reserved.3',
                "I don't have an answer that would improve this conversation. "
                "I'm ending it instead.",
                ()))},
 {'action': 'insult',
  'all': ('insecure',),
  'expansion': None,
  'id': 'personalities-and-bonds.insult_insecure',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.insult_insecure.1',
                "Is that what everyone thinks? No, don't answer that. I "
                "shouldn't have handed you another way to make this worse.",
                ()),
               ('personalities-and-bonds.insult_insecure.2',
                "I was already wondering whether I'd done something wrong. I "
                "wish you'd told me plainly instead of making me feel foolish "
                'for not knowing.',
                ()),
               ('personalities-and-bonds.insult_insecure.3',
                "I know I'm going to remember that longer than you do. I wish "
                'knowing it were enough to stop.',
                ()))},
 {'action': 'insult',
  'all': ('wise',),
  'expansion': None,
  'id': 'personalities-and-bonds.insult_wise',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.insult_wise.1',
                "I don't think either of us will say anything worth hearing "
                "while you're enjoying the possibility of hurting me. Come "
                'back when that changes.',
                ()),
               ('personalities-and-bonds.insult_wise.2',
                "Perhaps there's something I ought to hear in your anger. "
                "You've made it unnecessarily difficult to find.",
                ()),
               ('personalities-and-bonds.insult_wise.3',
                "I won't pretend it doesn't sting. I also won't give the sting "
                'the rest of my day.',
                ()))},
 {'action': 'insult',
  'all': ('bloodthirsty',),
  'expansion': None,
  'id': 'personalities-and-bonds.insult_bloodthirsty',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.insult_bloodthirsty.1',
                'You seem remarkably willing to find out how much restraint I '
                "have today. I'd reconsider before you mistake my patience for "
                'a promise.',
                ()),
               ('personalities-and-bonds.insult_bloodthirsty.2',
                "If you're trying to start something, say it plainly. I "
                'dislike being made to stand through the dull part first.',
                ()),
               ('personalities-and-bonds.insult_bloodthirsty.3',
                "You've got my attention. Now decide whether you actually "
                'wanted it before you speak again.',
                ()))},
 {'action': 'flirt',
  'all': ('former_mates', 'reject'),
  'expansion': None,
  'id': 'personalities-and-bonds.flirt_former_mates_reject',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.flirt_former_mates_reject.1',
                'We used to say things like that. Remembering how they sounded '
                "isn't the same as wanting to begin again.",
                ()),
               ('personalities-and-bonds.flirt_former_mates_reject.2',
                'No. I need us to learn what speaking to each other means now '
                'without borrowing answers from when we were mates.',
                ()),
               ('personalities-and-bonds.flirt_former_mates_reject.3',
                "You can miss something and still not want it back. That's "
                "where I am. Please don't ask me to make it harsher before "
                "you'll hear it.",
                ()))},
 {'action': 'flirt',
  'all': ('playful', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_playful_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_playful_reject.1',
                "I like a little teasing, but I don't want to flirt with you. "
                "That answer isn't part of the joke. Let's find something else "
                'to laugh about.',
                ()),
               ('voice-coverage-completion.flirt_playful_reject.2',
                'You have caught me in a good mood, so believe me when I say '
                "this kindly: I am not interested, and the answer isn't a "
                'game.',
                ()),
               ('voice-coverage-completion.flirt_playful_reject.3',
                'I can enjoy a joke without wanting to become its prize. '
                "Please don't turn a friendly moment into an attempt to win "
                'me.',
                ()))},
 {'action': 'flirt',
  'all': ('proud', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_proud_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_proud_reject.1',
                'I understand perfectly well that you find me interesting. '
                "That doesn't make your attention something I am obliged to "
                'welcome.',
                ()),
               ('voice-coverage-completion.flirt_proud_reject.2',
                'You can admire me from a respectful distance. My answer is '
                "no, and I don't intend to turn it into a debate.",
                ()),
               ('voice-coverage-completion.flirt_proud_reject.3',
                'I am not waiting for a better compliment. I am telling you '
                "that I don't want you flirting with me.",
                ()))},
 {'action': 'flirt',
  'all': ('compassionate', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_compassionate_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_compassionate_reject.1',
                "I don't want to hurt you by being unclear. I don't share "
                'these feelings, and kindness would be a poor reason to '
                'pretend otherwise.',
                ()),
               ('voice-coverage-completion.flirt_compassionate_reject.2',
                'I am glad you trusted me enough to ask. My answer is still '
                'no, and I hope we can both make room for that.',
                ()),
               ('voice-coverage-completion.flirt_compassionate_reject.3',
                'You deserve an honest answer rather than a hopeful silence. I '
                "care about how you feel, but I don't want to flirt with you.",
                ()))},
 {'action': 'flirt',
  'all': ('abrasive', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_abrasive_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_abrasive_reject.1',
                "No, I haven't suddenly become difficult to read. I am not "
                'interested, and I would like you to stop hovering for a '
                'different answer.',
                ()),
               ('voice-coverage-completion.flirt_abrasive_reject.2',
                'You have made your point, and now I am making mine. This '
                'conversation is not going where you hoped it would.',
                ()),
               ('voice-coverage-completion.flirt_abrasive_reject.3',
                "I don't owe you a softer expression to make my answer clear. "
                'No, I am not interested.',
                ()))},
 {'action': 'flirt',
  'all': ('reject', 'reserved'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_reserved_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_reserved_reject.1',
                "I would rather not have this kind of attention. You don't "
                'need to fill the silence while I wait for you to accept that '
                'answer.',
                ()),
               ('voice-coverage-completion.flirt_reserved_reject.2',
                "I know I don't always say very much. This part is quite "
                'clear, though: I am not interested in flirting with you.',
                ()),
               ('voice-coverage-completion.flirt_reserved_reject.3',
                "There isn't another answer hidden behind the quiet one. I "
                "don't want this, and I would like to return to my own "
                'company.',
                ()))},
 {'action': 'flirt',
  'all': ('insecure', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_insecure_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_insecure_reject.1',
                'I keep worrying that I am being unkind, so I need to say this '
                'clearly before I change the words again. I am not interested.',
                ()),
               ('voice-coverage-completion.flirt_insecure_reject.2',
                "You haven't failed to find the right compliment. I simply "
                "don't want this, and I am trying to trust that I can tell you "
                'so.',
                ()),
               ('voice-coverage-completion.flirt_insecure_reject.3',
                "I know I sound uncertain when I am nervous. That doesn't make "
                'my answer uncertain. Please believe me when I say no.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'wise'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_wise_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_wise_accept.1',
                'I have learned enough about myself to recognise when '
                "someone's company is welcome. Yours is, if you would like to "
                'stay beside me.',
                ()),
               ('voice-coverage-completion.flirt_wise_accept.2',
                "You needn't make this more elaborate than it is. I am pleased "
                'by your attention, and I would like to give you some of mine.',
                ()),
               ('voice-coverage-completion.flirt_wise_accept.3',
                "I don't see much sense in pretending a pleasant moment hasn't "
                'found us. Come and share it with me for a while.',
                ()))},
 {'action': 'flirt',
  'all': ('bloodthirsty', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_bloodthirsty_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_bloodthirsty_reject.1',
                "I don't want your attention in this way. Find somewhere else "
                'to direct that determination before we waste more words on '
                'it.',
                ()),
               ('voice-coverage-completion.flirt_bloodthirsty_reject.2',
                'I am not interested in your attention. Find something else to '
                'be determined about before this becomes a longer conversation '
                'than it needs to be.',
                ()),
               ('voice-coverage-completion.flirt_bloodthirsty_reject.3',
                "Don't mistake my willingness to meet your eyes for an "
                'invitation. My answer is no, and I expect you to hear it.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'dark_minded'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_dark_minded_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_dark_minded_accept.1',
                'You have my attention, and I suspect you know it. Come closer '
                'instead of making us both pretend this conversation is about '
                'something ordinary.',
                ()),
               ('voice-coverage-completion.flirt_dark_minded_accept.2',
                'I enjoy a cat who can hold my gaze without rushing to explain '
                'it away. You may stay and see where that takes us.',
                ()),
               ('voice-coverage-completion.flirt_dark_minded_accept.3',
                'I was wondering how long you meant to keep circling the '
                'question. Yes, I am interested; you can stop making me guess '
                'what you wanted.',
                ()))},
 {'action': 'flirt',
  'all': ('dark_minded', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_dark_minded_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_dark_minded_reject.1',
                'You seem very sure that you have found something I want. I '
                'suggest you listen to my answer before you build a plan '
                'around that belief.',
                ()),
               ('voice-coverage-completion.flirt_dark_minded_reject.2',
                "I don't want your attention in this way. There is no hidden "
                'invitation in the fact that I let you finish speaking.',
                ()),
               ('voice-coverage-completion.flirt_dark_minded_reject.3',
                "You don't need to search my expression for a weakness in the "
                'answer. No, I am not interested.',
                ()))},
 {'action': 'flirt',
  'all': ('accept', 'loyal'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_loyal_accept',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_loyal_accept.1',
                "I don't like leaving a cat to guess whether my attention is "
                'sincere. Yours is welcome, and I would like to give you some '
                'of mine.',
                ()),
               ('voice-coverage-completion.flirt_loyal_accept.2',
                'Yes, I have noticed you. I was trying to decide how to tell '
                'you that your company has begun to matter in a different way.',
                ()),
               ('voice-coverage-completion.flirt_loyal_accept.3',
                'Come and sit beside me. I would like a quiet moment in which '
                'neither of us has to pretend we came over for some other '
                'reason.',
                ()))},
 {'action': 'flirt',
  'all': ('loyal', 'reject'),
  'expansion': None,
  'id': 'voice-coverage-completion.flirt_loyal_reject',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.flirt_loyal_reject.1',
                "I don't want to encourage feelings I cannot return. You "
                'deserve a clear answer from me, and the answer is no.',
                ()),
               ('voice-coverage-completion.flirt_loyal_reject.2',
                'I know you may have hoped for something different. I would '
                'rather disappoint you honestly than keep you waiting for a '
                "change I don't expect.",
                ()),
               ('voice-coverage-completion.flirt_loyal_reject.3',
                "A gentle answer is still a no. Please don't ask me to become "
                'unkind before you believe me.',
                ()))},
 {'action': 'insult',
  'all': ('loyal',),
  'expansion': None,
  'id': 'voice-coverage-completion.insult_loyal',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.insult_loyal.1',
                'You could have told me what was wrong without trying to make '
                'me ashamed of myself. I would have listened to a fair '
                'complaint.',
                ()),
               ('voice-coverage-completion.insult_loyal.2',
                "I don't stop caring about a commitment because someone has "
                'found a cruel way to question it. Tell me what you actually '
                'mean.',
                ()),
               ('voice-coverage-completion.insult_loyal.3',
                'If you want me to understand you, speak plainly. I will not '
                "spend the day proving myself against an accusation you won't "
                'explain.',
                ()))})
