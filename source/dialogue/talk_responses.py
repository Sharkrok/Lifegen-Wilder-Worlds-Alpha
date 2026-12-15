"""Reviewed supplemental ordinary Talk responses."""
POOLS = ({'all': ('shy', 'sick'),
  'expansion': None,
  'id': 'combinations.talk_sick_shy',
  'none': ('grieving', 'hostile'),
  'variants': (('combinations.talk_sick_shy.1',
                "I'm sorry I haven't said much. Being watched while I feel "
                "like this makes every little thing awkward. You haven't done "
                'anything wrong.',
                ()),
               ('combinations.talk_sick_shy.2',
                "Could you tell me what's happening outside? It's easier than "
                'having to find something to say about myself again.',
                ()),
               ('combinations.talk_sick_shy.3',
                'I wanted to ask for company earlier. Then I thought you might '
                "feel you had to stay. I'm glad you came without my having to "
                'work that out.',
                ()))},
 {'all': ('proud', 'sick'),
  'expansion': None,
  'id': 'combinations.talk_sick_proud',
  'none': ('grieving', 'hostile'),
  'variants': (('combinations.talk_sick_proud.1',
                "I'm resting. You don't need to look so relieved about it. "
                'Even I can recognise when an argument with my own body is '
                'going badly.',
                ()),
               ('combinations.talk_sick_proud.2',
                'I dislike how much of the day depends on asking someone else '
                "for something. I know it isn't their fault. That doesn't make "
                'me enjoy it.',
                ()),
               ('combinations.talk_sick_proud.3',
                "Tell me what needs doing when I'm better. Don't give me a "
                'grand task to make me feel useful. Give me a real one.',
                ()))},
 {'all': ('grieving', 'playful'),
  'expansion': None,
  'id': 'combinations.talk_grieving_playful',
  'none': ('hostile',),
  'variants': (('combinations.talk_grieving_playful.1',
                'I tried to make a joke and everyone looked so relieved that I '
                'nearly cried. Apparently being funny has become an '
                'announcement about my health.',
                ()),
               ('combinations.talk_grieving_playful.2',
                "I haven't forgotten how to laugh. Sometimes I just can't find "
                "my way to it. Please don't watch so closely for when I do.",
                ()),
               ('combinations.talk_grieving_playful.3',
                "They'd have hated how solemn I keep getting. Or perhaps "
                "they'd have teased me until I laughed. That's one of the "
                'things I miss.',
                ()))},
 {'all': ('abrasive', 'shunned'),
  'expansion': None,
  'id': 'combinations.talk_shunned_abrasive',
  'none': ('grieving', 'sick'),
  'variants': (('combinations.talk_shunned_abrasive.1',
                "Sit down or don't. All this hovering makes it look as though "
                "you're waiting for permission from every cat in the clearing.",
                ()),
               ('combinations.talk_shunned_abrasive.2',
                "Yes, I'm lonely. You can stop trying to get me to admit it "
                "with careful little questions. Now we've settled that, tell "
                'me something interesting.',
                ()),
               ('combinations.talk_shunned_abrasive.3',
                "I'm still difficult. Being shunned hasn't turned me into "
                "someone sweet and grateful. If that's what you came hoping "
                "for, we'll both be disappointed.",
                ()))},
 {'all': ('close', 'shy', 'trust_high'),
  'expansion': None,
  'id': 'combinations.talk_close_shy',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('combinations.talk_close_shy.1',
                "I like that you wait when I haven't found the words. Most "
                'cats think the quiet means the conversation is over.',
                ()),
               ('combinations.talk_close_shy.2',
                "I was hoping you'd come by. It feels less foolish to admit "
                'that to you than it used to.',
                ()),
               ('combinations.talk_close_shy.3',
                'I can say things here that I lose the courage for in a crowd. '
                "Don't let me forget what I was saying if someone comes over.",
                ()))},
 {'all': ('abrasive', 'close', 'trust_high'),
  'expansion': None,
  'id': 'combinations.talk_close_abrasive',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('combinations.talk_close_abrasive.1',
                "Move over. Yes, I came looking for you. Don't make me regret "
                'admitting it by looking delighted for the next hour.',
                ()),
               ('combinations.talk_close_abrasive.2',
                "There's room beside me. If anyone objects, they can find "
                "somewhere else. You're welcome.",
                ()),
               ('combinations.talk_close_abrasive.3',
                'You can tell me the complicated version. If I wanted a quiet '
                "afternoon more than I wanted your company, I'd have hidden "
                'better.',
                ()))},
 {'all': ('grieving', 'shunned', 'sick'),
  'expansion': None,
  'id': 'combinations.talk_all_states',
  'none': (),
  'variants': (('combinations.talk_all_states.1',
                "I'm ill enough to need help, sad enough to dread the quiet, "
                'and ashamed of how much I still hope someone will stop here. '
                "You don't have to answer all of that. Just don't ask me to "
                'make it sound smaller.',
                ('target_resting',)),
               ('combinations.talk_all_states.2',
                "I don't know which part of today to explain first. I haven't "
                'the strength to be alone so carefully anymore. Could you tell '
                "me whether you're staying?",
                ('target_resting',)),
               ('combinations.talk_all_states.3',
                'Sometimes I wish I could be upset about one thing at a time. '
                "At least then I'd know what to say when someone asks how I "
                'am.',
                ()))},
 {'all': ('bold',),
  'expansion': None,
  'id': 'complete-native-voices.talk_bold',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_bold.1',
                'I was beginning to think everyone had decided to spend the '
                'day standing still. Tell me you have something more '
                'interesting in mind.',
                ()),
               ('complete-native-voices.talk_bold.2',
                'I would rather try something and learn from it than spend all '
                'day rehearsing why it might go wrong. What do you think?',
                ()),
               ('complete-native-voices.talk_bold.3',
                "You have that look as though you're about to suggest "
                'something. Go on, then. I promise to hear the whole idea '
                'before racing ahead.',
                ()))},
 {'all': ('clever',),
  'expansion': None,
  'id': 'complete-native-voices.talk_clever',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_clever.1',
                'I like a puzzle with more than one possible answer. The '
                'inconvenient facts are usually the most interesting part.',
                ()),
               ('complete-native-voices.talk_clever.2',
                'The trouble with a good plan is that everyone starts treating '
                'it as though it has already worked. I prefer to leave room '
                'for surprises.',
                ()),
               ('complete-native-voices.talk_clever.3',
                "I've been listening to what isn't being said. Sometimes that "
                'tells you more than the cat who has been talking all morning.',
                ()))},
 {'all': ('gentle',),
  'expansion': None,
  'id': 'complete-native-voices.talk_gentle',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_gentle.1',
                'You can take your time telling me. I have no intention of '
                'turning a conversation into a race to see who speaks first.',
                ()),
               ('complete-native-voices.talk_gentle.2',
                "I don't think every difference between us needs settling. "
                'Sometimes it is pleasant to learn how another cat sees the '
                'same day.',
                ()),
               ('complete-native-voices.talk_gentle.3',
                "If you want company, say so. You don't have to bring an "
                'important reason every time you come to sit beside me.',
                ()))},
 {'all': ('honest',),
  'expansion': None,
  'id': 'complete-native-voices.talk_honest',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_honest.1',
                'I could give you the answer that sounds best, but I would '
                'rather give you one you can trust. Ask me what you really '
                'wanted to know.',
                ()),
               ('complete-native-voices.talk_honest.2',
                "I don't mind changing my answer when I hear more. I'd rather "
                'listen than keep defending something I no longer believe.',
                ()),
               ('complete-native-voices.talk_honest.3',
                "You don't need to agree with me to stay here. I would rather "
                'know what you think than mistake your silence for approval.',
                ()))},
 {'all': ('disciplined',),
  'expansion': None,
  'id': 'complete-native-voices.talk_disciplined',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_disciplined.1',
                'I meant to finish one thing before beginning another. '
                'Apparently the day has other plans, but I can still choose '
                'what deserves my attention.',
                ()),
               ('complete-native-voices.talk_disciplined.2',
                "Practice feels dull until the moment you need it. I don't "
                'mind repeating a task when I understand what I am trying to '
                'improve.',
                ()),
               ('complete-native-voices.talk_disciplined.3',
                'Tell me what you need, and I will see where it fits. I would '
                'rather make one promise I can keep than several I cannot.',
                ()))},
 {'all': ('eccentric',),
  'expansion': None,
  'id': 'complete-native-voices.talk_eccentric',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_eccentric.1',
                'Do you ever wonder whether a familiar place looks different '
                "when no cat is watching it? No, I haven't found a way to "
                'check.',
                ()),
               ('complete-native-voices.talk_eccentric.2',
                'I was following a thought and seem to have arrived somewhere '
                "entirely different. You can come with me, if you don't mind "
                'the route.',
                ()),
               ('complete-native-voices.talk_eccentric.3',
                'When everyone looks at the same thing, I find myself '
                'wondering about the little things beside it. What might we be '
                'missing?',
                ()))},
 {'all': ('sociable',),
  'expansion': None,
  'id': 'complete-native-voices.talk_sociable',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_sociable.1',
                'There you are! I have been collecting little pieces of '
                "everyone's day, and yours is the one I haven't heard yet.",
                ()),
               ('complete-native-voices.talk_sociable.2',
                'Come and join me before this becomes one of those '
                'conversations where we keep promising to talk properly '
                'another time.',
                ()),
               ('complete-native-voices.talk_sociable.3',
                'I was hoping you would stop for a moment. A day can be full '
                'of cats and still leave you wanting one particular '
                'conversation.',
                ()))},
 {'all': ('gloomy',),
  'expansion': None,
  'id': 'complete-native-voices.talk_gloomy',
  'none': ('grieving', 'hostile', 'injured', 'shunned', 'sick'),
  'variants': (('complete-native-voices.talk_gloomy.1',
                "I don't mean to darken your day. Mine has simply been moving "
                'slowly, and pretending otherwise takes more effort than I '
                'have to spare.',
                ()),
               ('complete-native-voices.talk_gloomy.2',
                'There are good things happening. I know that. Sometimes I '
                'need someone to sit beside me while I find my way back to '
                'noticing them.',
                ()),
               ('complete-native-voices.talk_gloomy.3',
                "You needn't cheer me up as though it is a task you can finish "
                'before sunset. I am glad you came to talk, just as you are.',
                ()))},
 {'all': ('close', 'scar_self_conscious', 'trust_high'),
  'expansion': 'colors-of-the-clans',
  'id': 'expansions.colors_talk_scar',
  'none': (),
  'variants': (('expansions.colors_talk_scar.1',
                'You can stop carefully looking anywhere except my scar. I '
                "know you're trying to be kind. Just look at me the way you "
                'used to, if you can.',
                ()),
               ('expansions.colors_talk_scar.2',
                "I don't want another speech about being brave. You know what "
                "I'd like? To talk about something so ordinary I forget which "
                "side of my face you're seeing.",
                ()),
               ('expansions.colors_talk_scar.3',
                "Some days I hardly notice it. Today I do. I'm glad I can tell "
                'you that without having to turn it into a lesson about '
                'accepting myself.',
                ()))},
 {'all': ('assessment_failed', 'close', 'trust_high'),
  'expansion': 'the-warriors-path',
  'id': 'expansions.warrior_talk_failed',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.warrior_talk_failed.1',
                'I keep replaying the assessment. In my head I notice the '
                'mistake in time. Then I remember that thinking of the right '
                "answer now doesn't change the morning.",
                ()),
               ('expansions.warrior_talk_failed.2',
                "Please don't tell me it didn't matter. It mattered to me. I'd "
                'rather you helped me stand being disappointed than talked as '
                'though I had nothing to lose.',
                ()),
               ('expansions.warrior_talk_failed.3',
                "I know I get another chance. Today I'm tired of that being "
                'the first thing everyone says. Can I be upset before I start '
                'being determined?',
                ()))},
 {'all': ('rescued_by_player', 'trust_high'),
  'expansion': 'beyond-the-borders',
  'id': 'expansions.borders_talk_rescue',
  'none': ('grieving', 'shunned'),
  'variants': (('expansions.borders_talk_rescue.1',
                'I keep remembering the moment I knew you were coming back for '
                "me. The frightening part hasn't faded, but neither has that.",
                ()),
               ('expansions.borders_talk_rescue.2',
                "I've been trying to thank you without making it sound small. "
                "Apparently there isn't a grand enough way to say I was glad "
                "you didn't leave.",
                ()),
               ('expansions.borders_talk_rescue.3',
                'Do you mind if we take another route next time? I trust you. '
                "I just don't think my paws trust that place yet.",
                ()))},
 {'all': ('heard_same_gathering_rumour',),
  'expansion': 'echoes-of-the-clans',
  'id': 'expansions.clans_talk_rumour',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.clans_talk_rumour.1',
                'Did you hear it from someone who saw it, or someone who heard '
                "it from someone else? I'm trying to work out how many cats "
                'have improved the story before it reached us.',
                ()),
               ('expansions.clans_talk_rumour.2',
                'Everyone sounded certain. That makes me less certain, '
                "somehow. I'd like one cat to admit which part they don't "
                'actually know.',
                ()),
               ('expansions.clans_talk_rumour.3',
                'We should remember what was said without deciding it was '
                "true. I know that's less interesting. It might also cause "
                'fewer arguments at the border.',
                ()))},
 {'all': ('close', 'transfer_trial', 'trust_high'),
  'expansion': 'interwoven-fates',
  'id': 'expansions.fates_talk_trial',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.fates_talk_trial.1',
                'I keep wondering which ordinary mistake will look like proof '
                "that I don't belong. It's exhausting trying to be a whole "
                "Clan's idea of a good choice.",
                ()),
               ('expansions.fates_talk_trial.2',
                "I wanted a chance. Now I've got one, I wish knowing whether "
                "I'm doing well didn't depend on so many faces I can't read "
                'yet.',
                ()),
               ('expansions.fates_talk_trial.3',
                "Could you talk to me about something that isn't the trial? "
                "I'd like to remember I can be company, not just someone being "
                'considered.',
                ()))},
 {'all': ('dark_training_shared_secret', 'trust_high'),
  'expansion': 'echoes-and-embers',
  'id': 'expansions.embers_talk_training',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.embers_talk_training.1',
                'Sometimes I wake up and expect the forest to feel different '
                "under my paws. Then it's just camp again, and I have to carry "
                'both places without looking as though I am.',
                ()),
               ('expansions.embers_talk_training.2',
                'Do you ever wonder which thoughts are your own anymore? I '
                "don't mean they're putting them there. I mean it's getting "
                'harder to remember what I believed before.',
                ()),
               ('expansions.embers_talk_training.3',
                "Keep your voice down. I don't want to stop talking about it. "
                'I just want to choose who gets to hear.',
                ()))},
 {'all': ('omen_shared_knowledge', 'trust_high'),
  'expansion': 'beneath-silverpelt',
  'id': 'expansions.silverpelt_talk_omen',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('expansions.silverpelt_talk_omen.1',
                "I don't think we've settled what it means. I'd rather go over "
                'what we know than turn an impression into certainty.',
                ()),
               ('expansions.silverpelt_talk_omen.2',
                'I keep noticing things that fit, then wondering how many '
                "things I ignored because they didn't. I want to be careful "
                'before I call it certainty.',
                ()),
               ('expansions.silverpelt_talk_omen.3',
                "Could we go over that account again? I'd like to separate "
                'what happened from what we hope it means.',
                ()))},
 {'all': ('grieving', 'shared_memory_of_deceased', 'trust_high'),
  'expansion': 'a-thousand-moons',
  'id': 'expansions.moons_talk_memory',
  'none': (),
  'variants': (('expansions.moons_talk_memory.1',
                "Do you remember that day too? I've been afraid I was getting "
                "the details wrong. Tell me your part, even if it doesn't "
                'match mine exactly.',
                ()),
               ('expansions.moons_talk_memory.2',
                'You knew them differently. I like hearing the pieces of their '
                "life I wasn't there for. It makes the remembering feel bigger "
                'than what I lost.',
                ()),
               ('expansions.moons_talk_memory.3',
                "Could we tell one funny story today? I don't want every "
                "memory to end at the moment they're gone. They were here for "
                'so much longer than that.',
                ()))},
 {'all': ('target_kit',),
  'expansion': None,
  'id': 'interaction-families.talk_kit',
  'none': (),
  'variants': (('interaction-families.talk_kit.1',
                "Will you sit here while I show you something? It isn't very "
                'important, but I have been waiting for someone to notice.',
                ()),
               ('interaction-families.talk_kit.2',
                'I was going to ask a question, but now I have thought of '
                'three more. Which one do you want to hear first?',
                ()),
               ('interaction-families.talk_kit.3',
                'Everyone keeps saying I will understand when I am older. I '
                'thought asking questions was how I was supposed to get there.',
                ()))},
 {'all': ('sick', 'target_kit'),
  'expansion': None,
  'id': 'interaction-families.talk_kit_sick',
  'none': (),
  'variants': (('interaction-families.talk_kit_sick.1',
                "I'm tired of being told to rest. Could you tell me what the "
                "others are doing, so I don't feel as though I missed the "
                'whole day?',
                ()),
               ('interaction-families.talk_kit_sick.2',
                'Can you stay until I get sleepy? The nest feels much bigger '
                "when I wake up and there isn't anyone beside it.",
                ()),
               ('interaction-families.talk_kit_sick.3',
                'I know I have to be patient. It just seems to take longer '
                'when I am the one who has to do it.',
                ()))},
 {'all': ('grieving', 'target_kit'),
  'expansion': None,
  'id': 'interaction-families.talk_kit_grieving',
  'none': (),
  'variants': (('interaction-families.talk_kit_grieving.1',
                'I keep thinking I hear them coming. Then I remember, and it '
                'feels new all over again. Does that happen to you too?',
                ()),
               ('interaction-families.talk_kit_grieving.2',
                'Will you tell me something you remember about them? A little '
                "thing is all right. I don't want to forget the little things.",
                ()),
               ('interaction-families.talk_kit_grieving.3',
                'Sometimes I want to play and then I feel bad about it. I '
                "don't know what I am supposed to feel instead.",
                ()))},
 {'all': ('target_adolescent',),
  'expansion': None,
  'id': 'interaction-families.talk_adolescent',
  'none': (),
  'variants': (('interaction-families.talk_adolescent.1',
                'Some days I feel ready for everything, and other days I want '
                "someone to tell me exactly where to put my paws. Please don't "
                'tell everyone I said that.',
                ()),
               ('interaction-families.talk_adolescent.2',
                'I have been trying to notice things before someone points '
                'them out. It is surprisingly difficult to look confident '
                'while concentrating that hard.',
                ()),
               ('interaction-families.talk_adolescent.3',
                'I know there is more to learn. I would just like someone to '
                'notice the things I can already do without turning them into '
                'my next lesson.',
                ()))},
 {'all': ('injured',),
  'expansion': None,
  'id': 'interaction-families.talk_injured',
  'none': (),
  'variants': (('interaction-families.talk_injured.1',
                'There is a particular kind of boredom that comes from knowing '
                'exactly how far you can move before something hurts. Tell me '
                "something that isn't about resting.",
                ()),
               ('interaction-families.talk_injured.2',
                "I'm learning how much of a day I used to do without thinking "
                'about my body. Now even settling into a nest takes planning.',
                ()),
               ('interaction-families.talk_injured.3',
                "Please don't ask me to prove I am getting better. I would "
                'rather tell you when I have noticed a difference myself.',
                ()))},
 {'all': ('grieving', 'injured'),
  'expansion': None,
  'id': 'interaction-families.talk_injured_grieving',
  'none': (),
  'variants': (('interaction-families.talk_injured_grieving.1',
                'I am tired of sorting the hurt in my body from the hurt that '
                'has nothing to do with it. Could we talk about something '
                'ordinary for a while?',
                ()),
               ('interaction-families.talk_injured_grieving.2',
                "Rest gives me too much room to remember. I don't need you to "
                "make that stop; I just don't want to do all of it alone.",
                ()),
               ('interaction-families.talk_injured_grieving.3',
                'Some days I can bear the aching better than the silence. It '
                'helps when someone comes in without making me explain which '
                'one is worse.',
                ()))},
 {'all': ('visible_condition',),
  'expansion': None,
  'id': 'interaction-families.talk_visible_condition',
  'none': (),
  'variants': (('interaction-families.talk_visible_condition.1',
                'You can ask me how I prefer to do something instead of '
                'deciding for me. I know my own habits rather better than you '
                'do.',
                ()),
               ('interaction-families.talk_visible_condition.2',
                "I don't need every conversation to begin with what my body "
                'can or cannot do. Tell me what has been happening in your '
                'day.',
                ()),
               ('interaction-families.talk_visible_condition.3',
                'Let me explain what would help, if I need help. We will both '
                'have an easier time than if you spend the whole visit '
                'guessing.',
                ()))},
 {'all': ('qpr_partner',),
  'expansion': None,
  'id': 'interaction-families.talk_qpr',
  'none': (),
  'variants': (('interaction-families.talk_qpr.1',
                "I like that we have made our own place in each other's lives. "
                "We don't have to explain it by borrowing someone else's kind "
                'of bond.',
                ()),
               ('interaction-families.talk_qpr.2',
                "Come and sit with me for a moment. There isn't anything "
                'urgent; I simply like being able to ask for your company.',
                ()),
               ('interaction-families.talk_qpr.3',
                'I was saving a little of my day to tell you about. You make '
                'the ordinary parts feel worth remembering.',
                ()))},
 {'all': ('bold', 'injured'),
  'expansion': None,
  'id': 'outcomes-and-roles.talk_visible_injury_bold',
  'none': (),
  'variants': (('outcomes-and-roles.talk_visible_injury_bold.1',
                "I have discovered that determination doesn't persuade an "
                'injury to hurry up. You may enjoy hearing me admit that '
                'exactly once.',
                ()),
               ('outcomes-and-roles.talk_visible_injury_bold.2',
                'I want to move more than I should, so I am trying to find an '
                'argument strong enough to keep myself in this nest.',
                ('target_resting',)),
               ('outcomes-and-roles.talk_visible_injury_bold.3',
                "Tell me something worth looking forward to. I don't need a "
                'reckless plan; I need a reason to be patient with the slow '
                'part.',
                ()))},
 {'all': ('player_injured',),
  'expansion': None,
  'id': 'outcomes-and-roles.talk_player_injured',
  'none': (),
  'variants': (('outcomes-and-roles.talk_player_injured.1',
                "You don't have to make yourself comfortable for my benefit. "
                'Tell me where you would rather sit, and I can come to you.',
                ()),
               ('outcomes-and-roles.talk_player_injured.2',
                "I won't keep asking whether you are better yet. If you want "
                'company, I am here to talk about something besides your '
                'injury.',
                ()),
               ('outcomes-and-roles.talk_player_injured.3',
                'We can take this at your pace. There is nothing in this '
                'conversation that needs you to prove you can do more than you '
                'should.',
                ()))},
 {'all': ('leader',),
  'expansion': None,
  'id': 'outcomes-and-roles.talk_leader',
  'none': (),
  'variants': (('outcomes-and-roles.talk_leader.1',
                'There are days when every answer I give seems to become a '
                'promise to someone. I am trying to remember which decisions '
                'truly need making today.',
                ()),
               ('outcomes-and-roles.talk_leader.2',
                'I can hear several reasonable sides of the same problem. '
                "Being the cat who has to choose doesn't make the other sides "
                'disappear.',
                ()),
               ('outcomes-and-roles.talk_leader.3',
                'If there is something you think I have missed, tell me '
                'plainly. I would rather hear it while I can still do '
                'something useful with it.',
                ()))},
 {'all': ('medicine_cat',),
  'expansion': None,
  'id': 'outcomes-and-roles.talk_medicine',
  'none': (),
  'variants': (('outcomes-and-roles.talk_medicine.1',
                'The quiet moments between patients are useful too. They give '
                'me time to put things in order instead of discovering what is '
                'missing when someone needs it.',
                ()),
               ('outcomes-and-roles.talk_medicine.2',
                'I would like to hear how you are doing before you decide '
                'whether it sounds important enough to mention. Small changes '
                'can be worth noticing.',
                ()),
               ('outcomes-and-roles.talk_medicine.3',
                'Sometimes the most helpful thing another cat can do is sit '
                'and listen. Not every difficult day comes with a herb that '
                'fixes it.',
                ()))},
 {'all': ('elder',),
  'expansion': None,
  'id': 'outcomes-and-roles.talk_elder',
  'none': (),
  'variants': (('outcomes-and-roles.talk_elder.1',
                "I don't mind telling a story, but I like being asked about "
                'the day I am living through now as well as the ones behind '
                'me.',
                ()),
               ('outcomes-and-roles.talk_elder.2',
                'There are things I notice more clearly now that I am not '
                'hurrying past them. Come and tell me whether you have noticed '
                'them too.',
                ()),
               ('outcomes-and-roles.talk_elder.3',
                "Age hasn't made every decision simple. It has mostly taught "
                'me how often the cats who sound certain are leaving something '
                'out.',
                ('elder_senior',)))},
 {'all': ('mentor_of_player',),
  'expansion': None,
  'id': 'outcomes-and-roles.talk_mentor',
  'none': (),
  'variants': (('outcomes-and-roles.talk_mentor.1',
                'You can speak to me without turning every conversation into '
                'another lesson. I am interested in the cat doing the learning '
                'too.',
                ()),
               ('outcomes-and-roles.talk_mentor.2',
                'Tell me what you have been wondering about, even if it '
                "doesn't fit neatly into what we were meant to practise.",
                ()),
               ('outcomes-and-roles.talk_mentor.3',
                'I want you to learn how to ask for advice without feeling '
                'that you have failed by needing it. No cat begins knowing '
                'everything.',
                ()))},
 {'all': ('reserved',),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_reserved',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_reserved.1',
                "I've had a quiet day. That's an answer, not an invitation to "
                "find out what I'm leaving out. Sometimes quiet is all there "
                'is.',
                ()),
               ('personalities-and-bonds.talk_reserved.2',
                "I don't mind your company. I may not have much to say, but "
                'you can sit here without making a project of getting me '
                'talking.',
                ()),
               ('personalities-and-bonds.talk_reserved.3',
                'I like being able to think before I answer. Most '
                "conversations seem to move on before I've decided whether I "
                'wanted to join them.',
                ()))},
 {'all': ('insecure',),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_insecure',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_insecure.1',
                'Was I talking too much? I thought you looked away, and then I '
                'forgot what I was saying while I tried to work out whether '
                "you'd lost interest.",
                ()),
               ('personalities-and-bonds.talk_insecure.2',
                'I keep thinking about something I said earlier. It probably '
                "wasn't important to anyone else. That's what makes it so "
                'difficult to ask.',
                ()),
               ('personalities-and-bonds.talk_insecure.3',
                "I was glad you came over. I'm trying to leave it at that "
                'instead of wondering how long it took you to decide.',
                ()))},
 {'all': ('wise',),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_wise',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_wise.1',
                "I used to think being certain meant I'd thought something "
                'through. Now I pay more attention to whether I can explain '
                'what might change my mind.',
                ()),
               ('personalities-and-bonds.talk_wise.2',
                "You look as though you're weighing a question. You can say it "
                "before you've arranged it perfectly. Sometimes the arranging "
                'is easier with company.',
                ()),
               ('personalities-and-bonds.talk_wise.3',
                "I'm quite capable of giving poor advice. If I sound too sure, "
                "ask me what I'm assuming. It improves the conversation for "
                'both of us.',
                ()))},
 {'all': ('bloodthirsty',),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_bloodthirsty',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_bloodthirsty.1',
                "I enjoy a fight. I'd rather say it plainly than have you "
                'stand beside me expecting a different cat when the claws come '
                'out.',
                ()),
               ('personalities-and-bonds.talk_bloodthirsty.2',
                "I've been restless all day. Sitting still doesn't make it "
                'better. Neither does being told I ought to find peace more '
                'satisfying.',
                ()),
               ('personalities-and-bonds.talk_bloodthirsty.3',
                "You can stop studying my paws. I'm having a conversation, not "
                'choosing where to put my claws.',
                ()))},
 {'all': ('close', 'player_sick', 'trust_high'),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_player_sick_close',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_player_sick_close.1',
                "You don't have to keep a conversation going for my sake. I "
                'came because I wanted to see you, not because I expected you '
                "to entertain me while you're ill.",
                ()),
               ('personalities-and-bonds.talk_player_sick_close.2',
                "Tell me if you're tired. I can stay quietly, or I can come "
                "back later. You shouldn't have to choose between company and "
                'rest.',
                ()),
               ('personalities-and-bonds.talk_player_sick_close.3',
                'I brought myself and very little interesting news. '
                "Fortunately you don't need to look impressed by either. How "
                'can I make this easier?',
                ()))},
 {'all': ('close', 'player_grieving', 'trust_high'),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_player_grieving_close',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_player_grieving_close.1',
                'We can talk about them, or about something entirely '
                "different. You don't need to choose the answer you think will "
                'make me most comfortable.',
                ()),
               ('personalities-and-bonds.talk_player_grieving_close.2',
                'If you forget what you were saying, we can start again. If '
                "you say it twice, I'll listen twice. I'm not keeping track of "
                'how neatly you manage today.',
                ()),
               ('personalities-and-bonds.talk_player_grieving_close.3',
                "You don't have to reassure me that you're coping. I'd rather "
                "know when you aren't than be proud of how well you hid it.",
                ()))},
 {'all': ('close', 'player_shunned', 'trust_high'),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_player_shunned_close',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_player_shunned_close.1',
                'I know things are difficult around camp. You can still speak '
                "to me plainly. I don't want you guessing which ordinary words "
                "you're allowed to use now.",
                ()),
               ('personalities-and-bonds.talk_player_shunned_close.2',
                "I'm glad you came over. You don't have to thank me for "
                'stopping what I was doing to hear you.',
                ()),
               ('personalities-and-bonds.talk_player_shunned_close.3',
                "I can't promise to fix what the Clan thinks. I can decide how "
                "I speak to you, and today I'm asking whether you'd like some "
                'company.',
                ()))},
 {'all': ('close', 'parent_of_player', 'trust_high'),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_parent',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_parent.1',
                "You don't have to need something to spend a little time with "
                "me. I'm pleased you chose to.",
                ()),
               ('personalities-and-bonds.talk_parent.2',
                "You don't have to tell me everything that's happened in your "
                'day. I can enjoy a quiet moment with you too.',
                ()),
               ('personalities-and-bonds.talk_parent.3',
                "Come sit down. I'm trying to get better at hearing how you "
                'are before I start deciding what advice you need.',
                ()))},
 {'all': ('close', 'sibling_of_player', 'trust_high'),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_sibling',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_sibling.1',
                "I have a feeling you're about to suggest something. Go on, "
                "then. Let's hear this very reasonable idea of yours.",
                ()),
               ('personalities-and-bonds.talk_sibling.2',
                "If you've got an opinion on it, I'd like to hear it. Being "
                "family doesn't mean we have to agree about everything.",
                ()),
               ('personalities-and-bonds.talk_sibling.3',
                'We could sit here arguing all day, or we could try to find '
                'something we both enjoy. Which sounds better to you?',
                ()))},
 {'all': ('former_mates', 'trust_low'),
  'expansion': None,
  'id': 'personalities-and-bonds.talk_former_mates',
  'none': ('grieving', 'mate', 'shunned', 'sick'),
  'variants': (('personalities-and-bonds.talk_former_mates.1',
                "I don't know how ordinary I'm supposed to sound with you yet. "
                'Some days I can manage it. Today I seem to be noticing the '
                'effort.',
                ()),
               ('personalities-and-bonds.talk_former_mates.2',
                "We can talk about camp. I'm not ready to talk about us just "
                'because we happen to be standing here together.',
                ()),
               ('personalities-and-bonds.talk_former_mates.3',
                'I nearly asked you something the way I used to. Give me a '
                "moment. Some habits haven't caught up with what's changed.",
                ()))},
 {'all': (),
  'expansion': None,
  'id': 'talk.neutral',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('talk.neutral.1',
                'I came out here to get a little quiet. Apparently I brought '
                'all my thoughts with me. How has your day been?',
                ()),
               ('talk.neutral.2',
                "Do you ever choose a place to sit and immediately wish you'd "
                "chosen the more comfortable patch beside it? I've been "
                'negotiating with myself over it.',
                ()),
               ('talk.neutral.3',
                "I haven't much news. You can stay anyway, if you like. We "
                "don't have to make something interesting happen just because "
                "we're talking.",
                ()),
               ('talk.neutral.4',
                "I was about to find something to eat. If you're heading the "
                "same way, walk with me. I'd like a reason to take my time.",
                ()))},
 {'all': ('sick',),
  'expansion': None,
  'id': 'talk.sick',
  'none': (),
  'variants': (('talk.sick.1',
                "I keep waking up convinced it's time to get on with the day. "
                "Then I try to stand and remember why I'm still here. It's a "
                'very dull surprise.',
                ('target_resting',)),
               ('talk.sick.2',
                "Tell me something ordinary. Who's arguing over nests, whether "
                "the wind has changed... I'd like to think about a day that "
                "isn't measured by how ill I feel.",
                ()),
               ('talk.sick.3',
                'I can manage a little conversation, but I might close my '
                "eyes. I'm still listening. It just takes less effort when I "
                "don't have to look awake as well.",
                ()),
               ('talk.sick.4',
                "I'm tired of being asked if I'm better yet. I know cats mean "
                'well. Sometimes I wish someone would ask what I want to talk '
                'about instead.',
                ()))},
 {'all': ('close', 'sick', 'trust_high'),
  'expansion': None,
  'id': 'talk.sick_close',
  'none': (),
  'variants': (('talk.sick_close.1',
                'You can stop pretending you only came to check the nest. I '
                'know your worried face. Come where I can see you without '
                'lifting my head.',
                ('target_resting',)),
               ('talk.sick_close.2',
                'I was trying not to listen for your pawsteps. It makes the '
                "waiting worse. Now you're here, I suppose I can admit I was "
                'doing a terrible job of it.',
                ()),
               ('talk.sick_close.3',
                "Don't promise I'll be fine. Just tell me you'll visit again "
                "when you can. That's a promise I can actually rest beside.",
                ()),
               ('talk.sick_close.4',
                "I don't have enough energy to be good company today. You know "
                "that, don't you? I need to be able to be miserable without "
                "worrying you'll take it home with you.",
                ('target_resting',)))},
 {'all': ('hostile', 'sick'),
  'expansion': None,
  'id': 'talk.sick_hostile',
  'none': (),
  'variants': (('talk.sick_hostile.1',
                'If you came to see whether being ill has made me easier to '
                "like, you'll be disappointed. Say what you need to say. I'm "
                'too tired for circling it.',
                ('target_resting',)),
               ('talk.sick_hostile.2',
                "I don't want your pity, and I haven't the strength to argue "
                "about whether that's what this is. Say what you need to say, "
                'then let me rest.',
                ('target_resting',)),
               ('talk.sick_hostile.3',
                'You can be concerned without sitting over me. I need rest '
                "more than I need to untangle why you've chosen today to be "
                'friendly.',
                ()),
               ('talk.sick_hostile.4',
                "For once I'd appreciate the distance you usually keep. "
                "Illness hasn't settled anything between us. It's only made me "
                'less able to discuss it.',
                ()))},
 {'all': ('grieving',),
  'expansion': None,
  'id': 'talk.grieving',
  'none': (),
  'variants': (('talk.grieving.1',
                'I keep thinking of things I want to tell them. Little things. '
                'Then I remember, and the whole day changes shape again.',
                ()),
               ('talk.grieving.2',
                "Everyone says I should eat. They're right. I just wish being "
                'right made the first mouthful any easier.',
                ()),
               ('talk.grieving.3',
                "Today hasn't been terrible every moment. Somehow I feel "
                'guilty admitting that, as though I ought to be missing them '
                'properly all the time.',
                ()),
               ('talk.grieving.4',
                "I don't want to tell the whole story again. Could we just sit "
                "for a while? You don't need to find words that make this "
                'better.',
                ()))},
 {'all': ('close', 'grieving', 'trust_high'),
  'expansion': None,
  'id': 'talk.grieving_close',
  'none': (),
  'variants': (('talk.grieving_close.1',
                "I can say I'm having a bad day to you without watching you "
                "search for a brighter answer. I hadn't realised how much I "
                'needed that until you came.',
                ()),
               ('talk.grieving_close.2',
                "Would you stay until I fall asleep? You don't have to keep "
                "talking. I just don't want the den to feel empty the moment I "
                'close my eyes.',
                ()),
               ('talk.grieving_close.3',
                "I almost laughed earlier. A real laugh. Will you tell me it's "
                'allowed, even if I need to ask you again tomorrow?',
                ()),
               ('talk.grieving_close.4',
                'I remember things differently every time I talk about them. '
                "If I repeat myself, please don't look impatient. I'm trying "
                'to keep what I can.',
                ()))},
 {'all': ('grieving', 'hostile'),
  'expansion': None,
  'id': 'talk.grieving_hostile',
  'none': (),
  'variants': (('talk.grieving_hostile.1',
                "We don't have to settle our differences today. I'd be "
                'grateful if you could leave them outside this conversation, '
                'though.',
                ()),
               ('talk.grieving_hostile.2',
                "I can't work out whether you're being kind, and I haven't the "
                'strength to keep guessing. Please say what you mean plainly.',
                ()),
               ('talk.grieving_hostile.3',
                "Don't expect this to make us friends. But if you've come "
                "without a quarrel, you can sit there. I don't especially want "
                'to be alone.',
                ()),
               ('talk.grieving_hostile.4',
                "I don't want to defend myself today. There are things I can't "
                'put down long enough for that. Could we leave our differences '
                'outside this conversation?',
                ()))},
 {'all': ('shunned',),
  'expansion': None,
  'id': 'talk.shunned',
  'none': (),
  'variants': (('talk.shunned.1',
                "You can stand closer. Unless you're worried someone will "
                "notice. I understand, but I'd rather you decided than kept "
                'looking past my shoulder.',
                ()),
               ('talk.shunned.2',
                'I had a whole conversation ready in my head. Now someone is '
                "actually talking to me, I've forgotten how it began.",
                ()),
               ('talk.shunned.3',
                'The camp sounds different when none of the voices are calling '
                'you over. I never noticed how often I used to expect my name.',
                ()),
               ('talk.shunned.4',
                "Are you asking how I am because you want to know? Sorry. I've "
                'had too much time to start hearing traps in ordinary '
                'questions.',
                ()))},
 {'all': ('close', 'shunned', 'trust_high'),
  'expansion': None,
  'id': 'talk.shunned_close',
  'none': (),
  'variants': (('talk.shunned_close.1',
                "For a moment I thought you'd walk past too. I know that "
                "wasn't fair to you. It's getting harder to stop expecting it.",
                ()),
               ('talk.shunned_close.2',
                'You still look at me like you recognise me. Do you know how '
                "strange that feels now? I wish I didn't need it as much as I "
                'do.',
                ()),
               ('talk.shunned_close.3',
                "Don't get yourself into trouble just to prove something. But "
                'if you can stay a little longer without making this worse, '
                "I'd like you to.",
                ()),
               ('talk.shunned_close.4',
                "I've been saving things to tell you. Stupid little things, "
                'mostly. They seemed less stupid when I imagined someone still '
                'wanted to hear them.',
                ()))},
 {'all': ('hostile', 'shunned'),
  'expansion': None,
  'id': 'talk.shunned_hostile',
  'none': (),
  'variants': (('talk.shunned_hostile.1',
                "Well? You don't have to wait for the others to stop "
                "listening. If you've come to enjoy this, at least have the "
                'courage to do it openly.',
                ()),
               ('talk.shunned_hostile.2',
                "I'm not going to thank you for speaking to me as though "
                "you've handed me prey. We can dislike each other without "
                'making this into charity.',
                ()),
               ('talk.shunned_hostile.3',
                "If you have a question, ask it. I've had enough cats "
                'pretending to talk to someone else while they watch my face.',
                ()),
               ('talk.shunned_hostile.4',
                "I know what the camp thinks. I'd rather hear your own words "
                'than another echo. What did you want to say?',
                ()))},
 {'all': ('close', 'trust_high'),
  'expansion': None,
  'id': 'talk.close',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('talk.close.1',
                'There you are. I was about to come looking, which would have '
                "looked terribly purposeful considering I hadn't decided what "
                'I wanted to say.',
                ()),
               ('talk.close.2',
                "Stay a moment. Nothing's wrong. I just like when a quiet part "
                'of the day happens to include you.',
                ()),
               ('talk.close.3',
                "I had a thought earlier and knew you'd disagree with it. Now "
                "I can't remember the thought, but I still rather want the "
                'argument.',
                ()),
               ('talk.close.4',
                "I don't have to keep checking whether I'm boring you. That's "
                'one of my favourite things about talking to you.',
                ()))},
 {'all': ('trust_low',),
  'expansion': None,
  'id': 'talk.distrust',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('talk.distrust.1',
                "I'll answer an ordinary question. Just don't turn it into "
                "asking where I've been, who I was with, and whether anyone "
                'else can prove it.',
                ()),
               ('talk.distrust.2',
                'I keep trying to decide what you want out of this '
                "conversation. It would help if you'd tell me before I guess "
                'something unkind.',
                ()),
               ('talk.distrust.3',
                "We can talk. That doesn't mean I'm ready to tell you "
                "everything that's been on my mind.",
                ()),
               ('talk.distrust.4',
                "I heard you. I'm choosing my answer carefully because I don't "
                'want to hear a different version of it from someone else '
                'tomorrow.',
                ()))},
 {'all': ('hostile',),
  'expansion': None,
  'id': 'talk.hostile',
  'none': ('grieving', 'shunned', 'sick'),
  'variants': (('talk.hostile.1',
                'Does this need both of us, or have you simply run out of '
                'other cats to bother? I was enjoying a perfectly tolerable '
                'afternoon.',
                ()),
               ('talk.hostile.2',
                'I can share a camp with you. Apparently I must also share '
                "this patch of shade. Don't expect me to be cheerful about "
                'both.',
                ()),
               ('talk.hostile.3',
                "If we're going to speak, let's make it useful. Neither of us "
                "has ever improved the other's mood by lingering.",
                ()),
               ('talk.hostile.4',
                "I'm listening. You can stop looking surprised; disliking you "
                "hasn't damaged my ears.",
                ()))},
 {'all': ('shy',),
  'expansion': None,
  'id': 'talk.shy',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('talk.shy.1',
                'I find it easier to speak to one cat at a time. Could you '
                'give me a moment to work out how to begin?',
                ()),
               ('talk.shy.2',
                "You can sit here. I mean, if you want to. I wasn't trying to "
                'order you into a conversation.',
                ()),
               ('talk.shy.3',
                'Sometimes I think of a good answer just after everyone has '
                'stopped listening. Could you give me a moment before you '
                "decide I've nothing to say?",
                ()),
               ('talk.shy.4',
                "I'm always looking for a quieter part of camp. I don't mind a "
                'little company while I look, though.',
                ()))},
 {'all': ('playful',),
  'expansion': None,
  'id': 'talk.playful',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('talk.playful.1',
                "I've decided to have an entirely sensible day. You're the "
                "first cat I've told, so if it goes wrong I'll know exactly "
                'where the bad influence started.',
                ()),
               ('talk.playful.2',
                'You look as though you have news. Please make it interesting. '
                "I've already exhausted the entertainment value of watching "
                'camp.',
                ()),
               ('talk.playful.3',
                'I was about to do something useful. Fortunately you arrived '
                'in time to give me an excuse. Be convincing if anyone asks.',
                ()),
               ('talk.playful.4',
                'Tell me something nobody will mind me repeating badly. I feel '
                'a tremendous need to become slightly less reliable as a '
                'source of news.',
                ()))},
 {'all': ('proud',),
  'expansion': None,
  'id': 'talk.proud',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('talk.proud.1',
                "I'd rather do a thing carefully once than spend half the day "
                'explaining why I rushed it. Apparently that makes me '
                'difficult. I can live with difficult.',
                ()),
               ('talk.proud.2',
                "You can disagree with me. I'd prefer you had a reason ready, "
                "though. I'm not changing my mind merely to make the "
                'conversation pleasant.',
                ()),
               ('talk.proud.3',
                'I know I can be demanding. I ask as much of myself. Some days '
                'that seems to make sense to nobody except me.',
                ()),
               ('talk.proud.4',
                'If you want my opinion, ask for it. If you want agreement, '
                'you may have chosen the wrong patch of shade.',
                ()))},
 {'all': ('compassionate',),
  'expansion': None,
  'id': 'talk.compassionate',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('talk.compassionate.1',
                'How are you, really? You can give me the ordinary answer if '
                "that's easier, but I have time for the longer one.",
                ()),
               ('talk.compassionate.2',
                'I keep thinking how many cats can live in the same camp and '
                "still miss when someone needs company. I'm trying to get "
                'better at noticing.',
                ()),
               ('talk.compassionate.3',
                "You don't need a problem to come and sit with me. I'd rather "
                'we had some good conversations before you started needing '
                'difficult ones.',
                ()),
               ('talk.compassionate.4',
                'Have you had a moment to yourself today? You can borrow this '
                "one. I'll make sure nobody mistakes your sitting down for "
                'being available.',
                ()))},
 {'all': ('abrasive',),
  'expansion': None,
  'id': 'talk.abrasive',
  'none': ('grieving', 'hostile', 'shunned', 'sick'),
  'variants': (('talk.abrasive.1',
                "Say what you're thinking. Watching you work up to it is "
                'beginning to take longer than whatever you wanted to tell me.',
                ()),
               ('talk.abrasive.2',
                "I'm in a reasonable mood. You can stop inspecting my face as "
                "though I'm about to bite the next cat who asks a question.",
                ()),
               ('talk.abrasive.3',
                "Of course you can sit down. Do I look like I'm guarding the "
                'dirt?',
                ()),
               ('talk.abrasive.4',
                "I don't know why everyone needs a warm greeting before a "
                "useful conversation. You're here, I'm listening. That ought "
                'to get us started.',
                ()))},
 {'all': ('grieving', 'sick'),
  'expansion': None,
  'id': 'talk.sick_grieving',
  'none': (),
  'variants': (('talk.sick_grieving.1',
                "Being ill leaves too much time to think. When I'm awake I "
                "miss them; when I sleep I sometimes forget. I can't decide "
                'which part wears me down more.',
                ()),
               ('talk.sick_grieving.2',
                "I don't know how much of this tiredness belongs to my body "
                'anymore. Everything feels heavy. Could you talk about '
                'something outside this den for a little while?',
                ()),
               ('talk.sick_grieving.3',
                "I want to get up and do something that matters, but I can't "
                "even manage that. Please don't tell me resting is enough "
                "until I've had a moment to be angry.",
                ('target_resting',)))},
 {'all': ('grieving', 'shunned'),
  'expansion': None,
  'id': 'talk.grieving_shunned',
  'none': (),
  'variants': (('talk.grieving_shunned.1',
                "I don't know whom I'm allowed to mourn beside. Grief used to "
                'look like cats gathering together. From here it looks like '
                'watching their backs.',
                ()),
               ('talk.grieving_shunned.2',
                'I can cope with the quiet until I remember why I wish someone '
                'were talking. Then I feel foolish for hoping the camp might '
                'make an exception.',
                ()),
               ('talk.grieving_shunned.3',
                "Would you hear one memory? You don't have to forgive me, or "
                'agree with me about anything. I just need it to exist '
                'somewhere outside my own head.',
                ()))},
 {'all': ('shunned', 'sick'),
  'expansion': None,
  'id': 'talk.sick_shunned',
  'none': (),
  'variants': (('talk.sick_shunned.1',
                "I'm trying not to ask for much. That's the trouble, isn't it? "
                "Feeling ill doesn't make it any easier to tell whether a cat "
                "wishes you'd stop needing things.",
                ()),
               ('talk.sick_shunned.2',
                "I listen to paws pass and wonder whether they're bringing "
                "something for me. After a while I wish I hadn't started "
                'listening.',
                ()),
               ('talk.sick_shunned.3',
                "Tell me plainly whether you're staying. I'd rather hear a "
                'refusal than spend this whole conversation trying not to hope '
                'too much.',
                ()))},
 {'all': ('playful', 'sick'),
  'expansion': None,
  'id': 'talk.sick_playful',
  'none': ('grieving',),
  'variants': (('talk.sick_playful.1',
                "I've made a discovery: lying here doing nothing is only "
                'enjoyable when nobody has ordered you to do it. I intend to '
                'complain once my strength returns.',
                ('target_resting',)),
               ('talk.sick_playful.2',
                "If I look miserable, it's because I'm losing an argument with "
                'my own legs. They have made several excellent points in '
                'favour of staying down.',
                ('target_resting',)),
               ('talk.sick_playful.3',
                'Bring me some news. Preferably something ridiculous. I need '
                'reassurance that camp is still perfectly capable of '
                'embarrassing itself without my help.',
                ()))},
 {'all': ('grieving', 'proud'),
  'expansion': None,
  'id': 'talk.grieving_proud',
  'none': (),
  'variants': (('talk.grieving_proud.1',
                "I know how I must look. I'd rather you didn't reassure me "
                "about it. I'm holding myself together as best I can, and I "
                'need that to be my business.',
                ()),
               ('talk.grieving_proud.2',
                'I can carry out my duties. Before you ask whether I should be '
                'doing them, understand that having something I know how to do '
                'is helping.',
                ()),
               ('talk.grieving_proud.3',
                "Please don't look so startled if I cry. I haven't forgotten "
                "who I am. I've lost someone, and apparently even I can't make "
                'that happen neatly.',
                ()))},
 {'all': ('dark_minded',),
  'expansion': None,
  'id': 'voice-coverage-completion.talk_dark_minded',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.talk_dark_minded.1',
                'I prefer to know what a cat wants before I decide how much of '
                'my own mind to show. What did you come to ask me?',
                ()),
               ('voice-coverage-completion.talk_dark_minded.2',
                'There is always more going on than the loudest cat in a '
                'clearing understands. I like having time to notice the '
                'quieter parts.',
                ()),
               ('voice-coverage-completion.talk_dark_minded.3',
                'I have been thinking about the things cats call fair when the '
                'answer suits them. It is an interesting habit to watch.',
                ()))},
 {'all': ('loyal',),
  'expansion': None,
  'id': 'voice-coverage-completion.talk_loyal',
  'none': ('grieving', 'injured', 'shunned', 'sick'),
  'variants': (('voice-coverage-completion.talk_loyal.1',
                "It matters to me that cats can depend on what I say. I don't "
                'like giving an answer simply because it would make the moment '
                'easier.',
                ()),
               ('voice-coverage-completion.talk_loyal.2',
                'I was thinking about the promises that hold an ordinary day '
                'together. Most of them are too small for anyone to make much '
                'fuss about.',
                ()),
               ('voice-coverage-completion.talk_loyal.3',
                'Tell me if there is something you need me to understand. I '
                'would rather hear a difficult truth from you than let silence '
                'do the work.',
                ()))})
KNOWLEDGE_REPLIES = {'expansions.silverpelt_talk_omen.1': {'listener': 'I can listen to what you '
                                                   'saw without pretending I '
                                                   'know what it means. Shall '
                                                   'we go over it again?',
                                       'observer': 'I can tell you what I saw. '
                                                   "I can't honestly tell you "
                                                   "what it means yet. I'd "
                                                   'rather you knew where my '
                                                   'certainty ends.'},
 'expansions.silverpelt_talk_omen.2': {'listener': 'When you describe it, I '
                                                   'keep thinking of things '
                                                   "that might fit. I'd like "
                                                   'to hear the parts that '
                                                   "don't fit, too, before we "
                                                   'decide what it means.',
                                       'observer': 'I keep noticing things '
                                                   'that fit, then wondering '
                                                   'how many things I ignored '
                                                   "because they didn't. I "
                                                   'want to be careful before '
                                                   'I call it certainty.'},
 'expansions.silverpelt_talk_omen.3': {'listener': 'Would you describe it '
                                                   'again? Help me separate '
                                                   'what you actually noticed '
                                                   "from the answer we're "
                                                   'hoping to find.',
                                       'observer': 'Would you listen while I '
                                                   "describe it again? Don't "
                                                   'interpret it for me at '
                                                   'first. Help me remember '
                                                   'which parts were there '
                                                   'before I started wanting '
                                                   'an answer.'}}
PROTECTED_KEYS = frozenset(('Introspective_kitten_choice_H1~1', 'Introspective_mentor_H10', 'Introspective_mentor_H8', 'Introspective_mentor_H9', 'Introspective_murder', 'Introspective_murder3', 'Living_strange_H1', 'Living_strange_H2', 'ParalyzedKit_Guy1', 'TinyTeddy_stable_Deputy_Gen_01', 'TinyTeddy_stable_Flirting_GenApp_TheyNotMate_09', 'TinyTeddy_stable_Flirting_Gen_TheyNotMate_06', 'TinyTeddy_stable_sibling_theyadult_youadult_01', 'TinyTeddy_stable_sibling_theyadult_youadult_02', 'TinyTeddy_stable_sibling_theyadult_youadult_04', 'TinyTeddy_stable_sibling_theyadult_youadult_05', 'TinyTeddy_stable_sibling_theyadult_youapp_01', 'TinyTeddy_stable_sibling_theyadult_youapp_02', 'TinyTeddy_stable_sibling_theyadult_youapp_03', 'TinyTeddy_stable_sibling_theyadult_youkitten_01', 'TinyTeddy_stable_sibling_theyadult_youkitten_02', 'TinyTeddy_stable_sibling_theyadult_youkitten_03', 'TinyTeddy_stable_theydep_youadult_02', 'TinyTeddy_stable_theyparent_theyany_youleader_03', 'TinyTeddy_stable_theyparent_theyany_youqueen_02', 'TinyTeddy_stable_theywarrior_youdeputy_01', 'TinyTeddy_stable_theywarrior_youmedicinecat_01', 'about_assertive_SQ1~1', 'about_assertive_SQ1~2', 'about_assertive_SQ1~3', 'about_assertive_SQ6', 'about_kit1', 'about_kit2', 'about_kit9', 'about_kit_frommate', 'about_kit_frommate3', 'about_kit_frommate5', 'about_neurotic_SQ11', 'about_silly_SQ2~1', 'about_silly_SQ2~2', 'apprentice__assertive_dislike1_3', 'apprentice_confront_yourcrush', 'apprentice_yourkit', 'apprentice_yourkit1', 'apprentice_yourkit2', 'apprentice_yourkit3', 'artistankit_tonotnewborn_JOL', 'assertive_10', 'assertive_1_2', 'assertive_5_3', 'assertive_7', 'assertive_app', 'assertive_app29', 'assertive_app29_2', 'assertive_apprentice', 'assertive_apprentice10', 'assertive_apprentice11', 'assertive_apprentice12', 'assertive_apprentice14', 'assertive_apprentice15_2', 'assertive_apprentice17', 'assertive_apprentice18', 'assertive_apprentice2', 'assertive_apprentice22', 'assertive_apprentice3', 'assertive_apprentice5', 'assertive_apprentice7', 'assertive_apprentice8', 'assertive_deadclose', 'assertive_deadclose5', 'assertive_dislike1_3', 'assertive_elder', 'assertive_elder_16', 'assertive_elder_2', 'assertive_elder_22', 'assertive_elder_2_3', 'assertive_elder_2_4', 'assertive_elder_2_6', 'assertive_elder_3', 'assertive_elder_5', 'assertive_elder_6_4', 'assertive_elder_8', 'assertive_elder_move6', 'assertive_elder_retag5', 'assertive_jealous01', 'assertive_jealous1_2', 'assertive_jealous1_3', 'assertive_jealous1_4', 'assertive_jealous1_5', 'assertive_jealous1_6', 'assertive_mediatorapp_AJ', 'assertive_mediatorapp_AJ1', 'assertive_parent04', 'assertive_parent4', 'assertive_parent4_2', 'assertive_parent4_2_4', 'assertive_parent4_3', 'assertive_parent4_3_3', 'assertive_parent4_4', 'assertive_parent4_6', 'assertive_parentdislike1', 'assertive_parenthate1', 'assertive_queensapp_3', 'assertive_tka_AJ', 'assertive_trust_2', 'assertive_youill', 'assertiveapp_6', 'assertivekit_26', 'assertivekit_27', 'assertivekit_28', 'assertivekit_29', 'assertivekit_30', 'assertivekit_sibling2', 'assertivekit_your', 'assertivekit_your1', 'assertivekit_your2', 'assertivekit_your3', 'assertivemedapp_7_2', 'assertivewarrior_mediatorapp1', 'assertivewarrior_mediatorapp1_2', 'assertivewarrior_mediatorapp1_3', 'assertivewarrior_mediatorapp_3', 'birchcamp_avix1', 'blind_grieving_H1', 'blinddeafnewborn_to_griefingkitten_H1', 'bloodthirsty_kit1_Rr', 'bloodthirsty_kit1_Rr_2', 'bloodthirsty_kit1_Rr_3', 'bloodthirsty_kit1_Rr_4', 'bloodthirsty_kit_Rr', 'bloodthirsty_kit_Rr_2', 'bloodthirsty_kit_Rr_3', 'bloodthirsty_kit_Rr_4', 'bloodthirsty_rom_Rr_4', 'both_dftraineesam1', 'bothgrieving_flirt_J10', 'brooding_gen4', 'brooding_gen5_3', 'brooding_general2', 'brooding_joke_AJ', 'brooding_loveAJ', 'brooding_love_3', 'brooding_love_4', 'brooding_med_youcondition', 'brooding_med_youcondition_2', 'brooding_medapp_2', 'brooding_medapp_2_2', 'brooding_medapp_3', 'brooding_medapp_3_2', 'brooding_medapp_4', 'brooding_medcat_AJ', 'brooding_medcat_AJ_2', 'brooding_mediator_AJ', 'brooding_mediator_AJ_2', 'brooding_mediatorapp_2', 'brooding_nestAJ', 'brooding_nest_loveAJ', 'brooding_sibling_AJ', 'brooding_tomedAJ', 'brooding_tomedapp3', 'brooding_tomedapp4', 'brooding_tomedapp5', 'broodingapp_toapp2', 'broodingapp_toqueenapp11', 'broodingapp_toqueenapp13', 'broodingapp_toqueenapp_2', 'broodingapp_toqueenapp_3', 'broodingapp_toqueenapp_6', 'broodingnewborn_8', 'bullying_kittens_H10', 'campartistan_tokit_JOL', 'campgrieving_avix1', 'campgrieving_avix2', 'campgrieving_avix3', 'campgrieving_avix4', 'campsgrieving_avix6', 'castle_leadernkitten_H1', 'castle_leadernkitten_H2', 'cityleaffall1May', 'cliffcamp_avix1', 'clouds_kitten_H1', 'cool_2_1_1', 'cool_4', 'cool_about_kit', 'cool_grieving', 'cool_kit_3', 'cool_kit_AJ10~2', 'cool_medcat_AJ10', 'cool_medcat_AJ11_2', 'cool_mediator_AJ1', 'cool_queen', 'cool_queen_2', 'coolkit_newborn_H2', 'coolkit_newborn_H3', 'coughing_SQ4', 'crystalcavecamp_avix2', 'crystalcavecamp_avix3', 'damagedeyes_H2', 'dead_skill_J9', 'dead_theygrieving1', 'dead_theygrieving2', 'dead_theygrievingyou1', 'dead_theygrievingyou2', 'dead_to_blind_J1', 'dead_to_blind_J2', 'deaf_grieving_flirt_H1', 'deaf_newborn_J4', 'deafgrievingflirt_SQ1', 'dep_3', 'dep_32', 'deputy__assertive_1_2', 'deputy__assertive_parent4_2', 'deputy__assertive_parent4_3', 'deputy__assertivewarrior_mediatorapp_3', 'deputy__broodingapp_toqueenapp_2', 'desertcamp_avix3', 'df_living_J1', 'df_living_J2', 'df_living_J3', 'df_living_J4', 'df_they_living', 'df_they_living2', 'df_they_living3', 'df_they_living4', 'df_they_living5', 'df_they_living_2', 'dfkit4', 'disciplined_kittens_H1', 'elder_1', 'elder_neg_youshunned_H2', 'elder_neg_youshunned_H3', 'elder_neg_youshunned_H4', 'eldershunned_H3', 'fcshunned_deaf_J2', 'fcshunned_deaf_J3', 'fisherlake1_JOL', 'fjordcamp_avix1', 'flirt_app_reject_rad7', 'flirt_hate_sam1', 'flirt_reject_H24', 'flirt_reject_H27', 'flirt_sh_J25', 'flirt_sh_J28', 'flirt_sh_J31', 'flirt_sh_J32', 'flirt_sh_J43', 'flirt_sh_J46', 'flirting_shunned_Ren2', 'flirting_shunned_SQ1', 'frogslakepine_JOL', 'from_mate_u_shunned_CM2', 'from_medapp_youshunned_pos_rad2', 'from_medapp_youshunned_pos_rad3', 'fromkit_neg_shunned_H7', 'fromkit_pos_shunned_H4', 'fromkit_pos_shunned_H5', 'fromkit_pos_shunned_H6', 'fromkit_pos_shunned_H8', 'frommate_neg_shunned_H1', 'frommate_neg_shunned_H6', 'frommate_neg_shunned_H9', 'frommate_neg_shunned_H9_2', 'frommate_sh_J1', 'gen_mate07', 'gen_yourkit6', 'gen_yourkit7', 'gen_yourkit8', 'general_no_kit__campgrieving_avix3', 'general_no_kit__campsgrieving_avix6', 'general_no_newborn__campgrieving_avix4', 'general_sh_J22', 'general_sh_J7', 'genleafbaretunnels_JOL1', 'genparent_toapp', 'grieving_flirt_reuse4', 'grieving_flirt_reuse41', 'grieving_flirt_reuse42', 'grieving_flirt_reuse432', 'grieving_sh_J27', 'grieving_sh_J29', 'grottocamp_leaffall_ashe1', 'hail_focus_AJ15', 'hasmate_reject_H10', 'hasmate_reject_H4', 'hasmate_reject_H5', 'hasmate_success_H2', 'hate_ignoring', 'hate_insult_shunned_CM1', 'heartbroken_1', 'heartbroken_2', 'heartbroken_3', 'heartbroken_4', 'heartbroken_5', 'heartbroken_7', 'impulsive_kittens_H1', 'introspective_elder_3', 'introspective_mate_31', 'introspective_queenapp', 'introspective_queenapp_3', 'introspective_to_kit_6', 'introspective_unkmur_H5', 'introspective_youcrush_H1', 'kit2314', 'kit_df_Guy~1', 'kit_grief', 'kit_yourkit', 'kit_yourkit1', 'kit_yourkit2', 'kit_yourkit3', 'kit_yourkit4', 'kitten_dfcat_J1', 'kitten_sh_J17', 'lakesidecamp_avix1', 'leader_10', 'leader_6', 'leader__assertive_app29_2', 'leader__assertivewarrior_mediatorapp1_2', 'littermatelakegreenleaf1_JOL', 'manipulative_kittens_H3', 'mcgrievingonly_flirting_H7', 'mcgrievingonly_flirting_c3', 'mcgrievingonly_generaldf_H3', 'meddy_crush', 'mediator_theyshunned_H1', 'mediator_youshunned_H1', 'mediator_youshunned_H2', 'mentor_youshunned_app_pos_rad1', 'necrotic_gen8', 'neurotic_aboutkk_SQ2', 'neurotic_aboutkk_SQ3', 'neurotic_aboutshunned_SQ7', 'neurotic_app', 'neurotic_app2', 'neurotic_app4', 'neurotic_app4_2', 'neurotic_app4_3', 'neurotic_app4_4', 'neurotic_choice_aboutneuroticcrush_SQ24', 'neurotic_choice_fromkitsibling_SQ44', 'neurotic_choice_nightapprentice_SQ38', 'neurotic_choice_skillswimmerfish_SQ33~5', 'neurotic_choices_dfmentorchoice_SQ10', 'neurotic_choices_grieving_SQ22', 'neurotic_choices_shunnedfreshkill_SQ9', 'neurotic_flirt_SQ3', 'neurotic_flirt_SQ4', 'neurotic_fromyourkit_SQ2', 'neurotic_fromyourkit_SQ2_2', 'neurotic_fromyourkit_SQ2_3', 'neurotic_gen2', 'neurotic_gen4', 'neurotic_gen5', 'neurotic_gen_connected_SQ1~1', 'neurotic_gen_connected_SQ1~2', 'neurotic_gen_connected_SQ1~3', 'neurotic_general_SQ1', 'neurotic_general_SQ20', 'neurotic_general_SQ44', 'neurotic_general_SQ45~1', 'neurotic_general_SQ45~2', 'neurotic_kit1', 'neurotic_kit__5', 'neurotic_kit__6', 'neurotic_kit__7', 'neurotic_kitten_SQ1', 'neurotic_kitten_SQ19', 'neurotic_leafbare_SQ11', 'neurotic_medapp_SQ3', 'neurotic_medcat_SQ13', 'neurotic_medcat_SQ7', 'neurotic_mediatorapp_SQ1', 'neurotic_queenapp_SQ1', 'neurotic_queenapp_SQ2', 'neurotic_siblings', 'neurotic_skillgrace_SQ1', 'neurotic_skilltunneler_SQ2', 'neurotic_warfocus_SQ123', 'neurotic_warfocus_SQ16', 'neurotic_warrior_SQ1', 'neurotic_warrior_SQ3', 'neurotic_warriorapprentice_SQ12', 'neurotic_warriorapprentice_SQ6~1', 'neurotic_warriorapprentice_SQ6~2', 'neurotic_warriorapprentice_SQ6~3', 'neurotic_warriorapprentice_SQ7', 'neurotic_warriorapprentice_SQ8', 'neurotic_warriorapprentice_SQ9', 'neurotic_youforgiven_SQ6', 'neurotic_youshunned_SQ2', 'neurotickit_shytonotkit_JOL', 'new_shunned_J6', 'newborn_shunned2', 'newborn_shunned3', 'newborn_unabashed4', 'newshunned_flirt_J2', 'no_kit_brooding_SQ24', 'nurserysibling_toadult_JOL', 'oldflirts_131', 'oldflirts_35', 'oldflirts_38', 'oldflirts_39', 'oshunned_deaf_J2', 'oshunned_deaf_J3', 'pinecamp_avix1', 'praying_connected_J1~3', 'quarrycamp_avix1', 'queenskillsKITMay', 'quilled_SQ3', 'rebellious_kitten_ant2', 'recovering_from_birth_SQ2', 'retag_assertive_sibling_H1', 'revived_grievingkit_J1', 'revived_grievingkit_J2', 'revived_grievingyou1', 'revived_grievingyou2', 'revived_grievingyou3', 'revived_grievingyou4', 'rockyslopecamp_avix1', 'romantic_upstanding4', 'sandtrip_kit_avix1', 'sandtrip_kit_avix2', 'sandtrip_kit_avix3', 'sc_living', 'sc_living_J2', 'sc_living_J3', 'sc_living_J4', 'sc_living_J5', 'sc_living_J6', 'sc_they_living1', 'sc_they_living2', 'sc_they_living3', 'sc_they_living4', 'sc_they_living5', 'sckit4', 'sckit_urnew_R1', 'sckit_urnew_R2', 'sckit_urnew_R3', 'sckit_urnew_R4', 'sckit_urnew_R5', 'scnew_urnew_R2', 'scnew_urnew_R4', 'shunned_df', 'shunned_grieving_flirt_H1', 'shunned_sc', 'shy_friend_rad1', 'sibling_H2', 'sibling_brooding', 'sibling_cool_discomfort_youshunned_rad1', 'sibling_gen', 'silly_deputy_plotting', 'silly_kit_sticks', 'silly_leafbare_skaters', 'silly_mate_heroes', 'silly_mediator_savetheprey', 'silly_queenapp_mycats', 'silly_theyinjured_2', 'sprain_SQ1', 'stable_11', 'stable_13', 'stable_15', 'stable_apprentice_12', 'stable_apprentice_18', 'stable_apprentice_32', 'stable_apprentice_6', 'stable_apprentice_7', 'stable_kit_06', 'stable_kit_younewborn_4', 'stable_mate_48', 'stable_mate_5', 'stable_mate_7', 'stable_shunned_you_02', 'stable_shunned_you_05', 'stable_shunned_you_10', 'stable_shunned_you_Apprentice_04', 'stable_shunned_you_Apprentice_Mediator_03', 'stable_shunned_you_Queen_05', 'stable_shunned_you_Warrior_05', 'stable_warrior_03', 'stable_warrior_11', 'stable_warrior_16', 'stable_warriortoKITTEN_12', 'stable_warriortoKITTEN_2', 'stable_warriortoKITTEN_3', 'stable_warriortoKITTEN_7', 'stable_warriortoKITTEN_FROMSIB_1', 'stable_warriortoKITTEN_FROMSIB_2', 'stable_warriortoKITTEN_FROMSIB_3', 'stable_warriortoNEWBORN_11', 'stable_warriortoNEWBORN_13', 'stable_warriortoNEWBORN_6', 'stable_warriortoNEWBORN_7', 'stable_warriortoNEWBORN_FROMParent10', 'starClan_they_living', 'strange_unkmur_H1', 'sweet_apprentice_19', 'sweet_deputy_20', 'sweet_elder_12', 'sweet_elder_13', 'sweet_elder_15', 'sweet_elder_17', 'sweet_elder_23', 'sweet_elder_8', 'sweet_kit_29', 'sweet_kit_32', 'sweet_kitten_theygrieving_rad1', 'sweet_leader_4', 'sweet_livingtotrainee_PS3', 'sweet_medapp_11', 'sweet_medapp_17', 'sweet_medapp_19', 'sweet_medapp_24', 'sweet_medapp_25', 'sweet_meddie_15', 'sweet_meddie_18', 'sweet_meddie_22', 'sweet_mediapp_12', 'sweet_mediapp_12_2', 'sweet_mediapp_19_2', 'sweet_mediapp_1_2', 'sweet_mediapp_22_2', 'sweet_mediapp_23_2', 'sweet_mediapp_25_2', 'sweet_mediapp_8_2', 'sweet_queen_11', 'sweet_queen_13', 'sweet_queen_17', 'sweet_queen_18', 'sweet_queen_19', 'sweet_queenapp_11', 'sweet_queenapp_18', 'sweet_queenapp_22', 'sweet_queenapp_24', 'sweet_queenapp_24_2', 'sweet_trainee_PS1', 'sweet_trainee_PS10', 'sweet_trainee_PS11', 'sweet_trainee_PS12', 'sweet_trainee_PS2', 'sweet_trainee_PS4', 'sweet_trainee_PS5', 'sweet_trainee_PS6', 'sweet_trainee_PS7', 'sweet_trainee_PS8', 'sweet_trainee_PS9', 'sweet_warrior_23', 'sweet_you_expecting_2', 'sweetgrief_yougrief10', 'sweetgrief_yougrief9', 'swimmerlakegreenleaf1_JOL', 'they_runnynose_rad1', 'they_shunned_grieving2', 'they_shunned_grieving3', 'they_sillysam4', 'they_ur_J5_2', 'theydeaf_sh_J10', 'theygrief_14_2', 'trainee_df_1c', 'trainee_df_2_2c', 'trainee_df_2c', 'trainee_df_3c', 'trainee_df_4c', 'trust_crush', 'tunnelscamp_avix1', 'unabashed_both_shunned1', 'unabashed_warrior2', 'unkmurder_J1', 'unkmurder_focus_SQ1', 'unkmurder_focus_SQ14', 'unkmurder_focus_SQ38', 'unkmurder_focus_SQ39', 'unkmurder_focus_SQ40', 'unkmurder_focus_SQ41', 'unknown_murder_J2', 'unknown_murder_J3', 'unlawful_gen12', 'unlawful_gen7', 'unlawful_hate_list', 'unlawful_kit_Rr', 'unlawful_theygriefGuy2', 'unlawful_todepGuy1_2', 'unlawful_tomedcatappGuy1', 'unlawful_tomediatorappGuy1', 'upstanding_apprentice5', 'upstanding_apprentice_SQ1', 'upstanding_deputy_SQ4', 'upstanding_deputy_SQ5', 'upstanding_general8', 'upstanding_general9', 'upstanding_general_no_kit_SQ1', 'upstanding_general_no_kit_SQ18', 'upstanding_general_no_kit_SQ5', 'upstanding_general_no_kit_SQ6', 'upstanding_kit15', 'upstanding_kit21', 'upstanding_kit23', 'upstanding_medapp3', 'upstanding_warrior18', 'upstanding_warrior19', 'upstanding_you_expecting1', 'upstanding_you_expecting2', 'upstanding_you_grief1', 'upstanding_you_shunnedE1', 'valentine_focus_SQ7', 'war_app_H1', 'war_focus_AJ12', 'war_focus_AJ202', 'war_focus_AJ28', 'war_focus_AJ6', 'war_focus_J2', 'war_focus_J3', 'war_focus_assertive2_AJ', 'war_focus_sh_J2', 'war_focus_sh_J5', 'you_dfsam1', 'you_kit_brooding_SQ5', 'you_kit_brooding_SQ8', 'you_newborn', 'you_newborn_from_parent2', 'you_newborn_from_parent3', 'you_newborn_from_parent4', 'you_sc_they_ur_CM1', 'you_shunned_112', 'you_shunned_c', 'you_shunned_flirt_E1', 'you_ur_J1', 'you_ur_J2', 'you_ur_J3', 'youdeaf_R13', 'youdeaf_SQ12', 'youdeaf_SQ9', 'yourcrush_apprentice', 'yourecovering_H6'))
