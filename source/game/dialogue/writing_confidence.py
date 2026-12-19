"""Retained private conversations with actual consent and context guards."""
CANDIDATES = {'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_01': {'guard': 'first_and_empty_clearing',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '{actor} waits '
                                                             'until the '
                                                             'clearing '
                                                             'empties. "I '
                                                             'haven’t told '
                                                             'anyone else '
                                                             'this. Will you '
                                                             'listen?"',
                                            'route': 'confidence_opening',
                                            'speaker': 'actor',
                                            'styles': ('clipped',),
                                            'text': '{actor} waits for the '
                                                    'clearing to empty. "Got a '
                                                    'moment? Just you and '
                                                    'me."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_02': {'guard': 'private_invitation',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '"I can keep '
                                                             'quiet," {target} '
                                                             'says. "But if '
                                                             'you’re in '
                                                             'danger, I’ll '
                                                             'help you find '
                                                             'someone who '
                                                             'can."',
                                            'route': 'confidence_invitation',
                                            'speaker': 'target',
                                            'styles': ('gentle', 'ceremonial'),
                                            'text': '"Come sit by me," '
                                                    '{target} murmurs. "This '
                                                    'stays between us."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_03': {'guard': 'paused',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '{actor} starts '
                                                             'twice before the '
                                                             'words come. '
                                                             '{target} lets '
                                                             'the silence '
                                                             'stretch without '
                                                             'pressing.',
                                            'route': 'confidence_hesitation',
                                            'speaker': 'actor',
                                            'styles': ('hesitant',),
                                            'text': '"I was... I mean..." '
                                                    '{actor} trails off. '
                                                    '{target} waits.'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_04': {'guard': 'first_thought_after_news',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '"You’re the '
                                                             'first cat I '
                                                             'thought of," '
                                                             '{actor} admits. '
                                                             '"That surprised '
                                                             'me more than the '
                                                             'news."',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'actor',
                                            'styles': ('rambling',
                                                       'boisterous',
                                                       'restless'),
                                            'text': '"You were the first cat I '
                                                    'thought of," {actor} '
                                                    'adds.'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_05': {'guard': 'real_mouse_offer',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '{target} settles '
                                                             'beside {actor} '
                                                             'with a mouse. '
                                                             '"We can eat '
                                                             'first. Whatever '
                                                             'it is can wait '
                                                             'until you’re '
                                                             'ready."',
                                            'route': 'confidence_meal_offer',
                                            'speaker': 'target',
                                            'styles': ('gentle',
                                                       'blunt_affectionate',
                                                       'storyteller',
                                                       'ceremonial'),
                                            'text': '{target} sets down a '
                                                    'mouse. "Half each? I can '
                                                    'listen while I chew."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_06': {'guard': 'owned_action_shared',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '"I’m not asking '
                                                             'you to agree," '
                                                             '{actor} says. "I '
                                                             'just want you to '
                                                             'understand why I '
                                                             'did it."',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'actor',
                                            'styles': ('guarded',
                                                       'blunt_affectionate'),
                                            'text': '{actor} looks away. '
                                                    '"Don’t make me say it '
                                                    'twice, all right?"'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_07': {'guard': 'public_postponement',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '{target} glances '
                                                             'toward the den '
                                                             'entrance. "Not '
                                                             'here. There are '
                                                             'too many ears."',
                                            'route': 'confidence_postponed',
                                            'speaker': 'target',
                                            'styles': ('guarded',
                                                       'clipped',
                                                       'scholarly'),
                                            'text': '"With all these ears '
                                                    'pricked?" {target} shakes '
                                                    'their head. "Catch me '
                                                    'later."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_08': {'guard': 'failed_joke_permitted_touch',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '{actor} tries to '
                                                             'make a joke and '
                                                             'fails. {target} '
                                                             'bumps their '
                                                             'shoulder gently, '
                                                             'and the '
                                                             'explanation '
                                                             'finally begins.',
                                            'route': 'confidence_joke',
                                            'speaker': 'actor',
                                            'styles': ('wry',
                                                       'boisterous',
                                                       'rambling'),
                                            'text': '"What do you call a... '
                                                    'Oh, never mind." {actor} '
                                                    'gives up on the joke. '
                                                    '{target} bumps shoulders '
                                                    'with them.'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_09': {'guard': 'new_disclosure',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': '"I\'ll keep this '
                                                             'to myself," '
                                                             '{target} says. '
                                                             '"Thank you for '
                                                             'telling me."',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('gentle',
                                                       'guarded',
                                                       'clipped',
                                                       'ceremonial'),
                                            'text': '{target} leans in to '
                                                    'answer, their voice low '
                                                    'enough that only {actor} '
                                                    'can hear.'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_10': {'guard': 'quiet_return_chosen_relief',
                                            'milestone': 'pair_first_confidence',
                                            'previous_text': 'Afterward, the '
                                                             'two cats walk '
                                                             'back to camp '
                                                             'without '
                                                             'mentioning the '
                                                             'secret. {actor} '
                                                             'finds the '
                                                             'silence easier '
                                                             'than before.',
                                            'route': 'confidence_relief',
                                            'speaker': 'actor',
                                            'styles': ('clipped',
                                                       'rambling',
                                                       'wry',
                                                       'ceremonial',
                                                       'gentle',
                                                       'guarded',
                                                       'boisterous',
                                                       'scholarly',
                                                       'hesitant',
                                                       'blunt_affectionate',
                                                       'storyteller',
                                                       'restless'),
                                            'text': 'On the way back to camp, '
                                                    '{actor} finds they can '
                                                    'enjoy the quiet again.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_01': {'guard': 'private_worry',
                                            'previous_text': '"There’s '
                                                             'something I’ve '
                                                             'been worrying '
                                                             'over," {actor} '
                                                             'says. "I don’t '
                                                             'need you to fix '
                                                             'it. I just need '
                                                             'someone to hear '
                                                             'me."',
                                            'route': 'confidence_opening',
                                            'speaker': 'actor',
                                            'styles': ('rambling',
                                                       'gentle',
                                                       'guarded'),
                                            'text': '"Have you got a little '
                                                    'time?" {actor} asks. '
                                                    '"There’s something on my '
                                                    'mind."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_02': {'guard': 'private_invitation',
                                            'previous_text': '"I won’t repeat '
                                                             'this," {target} '
                                                             'says. "But if '
                                                             'someone is in '
                                                             'danger, we may '
                                                             'have to find '
                                                             'help."',
                                            'route': 'confidence_invitation',
                                            'speaker': 'target',
                                            'styles': ('guarded',
                                                       'ceremonial',
                                                       'gentle'),
                                            'text': '{target} tips an ear '
                                                    'toward {actor}. "No one '
                                                    'else needs to hear it. Go '
                                                    'on."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_03': {'guard': 'new_disclosure',
                                            'previous_text': '"Do you want to '
                                                             'know what I '
                                                             'think?" {target} '
                                                             'asks when '
                                                             '{actor} has '
                                                             'finished.',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('scholarly',
                                                       'blunt_affectionate'),
                                            'text': '{target} considers that '
                                                    'for a few heartbeats.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_04': {'guard': 'new_disclosure',
                                            'previous_text': '"You picked me '
                                                             'to keep a '
                                                             'secret?" '
                                                             '{target} says. '
                                                             '"My mouth is '
                                                             'usually faster '
                                                             'than my paws. '
                                                             'But I can be '
                                                             'careful for '
                                                             'you."',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('wry',
                                                       'rambling',
                                                       'boisterous',
                                                       'restless'),
                                            'text': '{target} opens their '
                                                    'mouth, thinks better of '
                                                    'the joke and gives '
                                                    '{actor} a small smile.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_05': {'guard': 'paused',
                                            'previous_text': '{actor} begins '
                                                             'twice and stops '
                                                             'twice. {target} '
                                                             'waits, looking '
                                                             'out across the '
                                                             'clearing rather '
                                                             'than staring.',
                                            'route': 'confidence_hesitation',
                                            'speaker': 'actor',
                                            'styles': ('hesitant',),
                                            'text': '{actor} starts twice and '
                                                    'stops. {target} looks '
                                                    'down at one paw, giving '
                                                    '{actor} time.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_06': {'guard': 'owned_action_shared',
                                            'previous_text': '"I can hear you '
                                                             'out," {target} '
                                                             'says, "but I '
                                                             'can’t promise to '
                                                             'agree with '
                                                             'everything '
                                                             'you’ve done."',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('guarded',
                                                       'blunt_affectionate',
                                                       'ceremonial'),
                                            'text': '{target} nods at the '
                                                    'memory.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_07': {'guard': 'chosen_relief',
                                            'previous_text': '{actor} lets out '
                                                             'a breath they '
                                                             'had been '
                                                             'holding. "It '
                                                             'sounds smaller '
                                                             'when I say it '
                                                             'aloud."',
                                            'route': 'confidence_relief',
                                            'speaker': 'actor',
                                            'styles': ('clipped',
                                                       'guarded',
                                                       'hesitant',
                                                       'gentle'),
                                            'text': '"That was the hard part." '
                                                    '{actor} breathes out. '
                                                    '"Getting the words out."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_08': {'guard': 'chosen_listener_only',
                                            'previous_text': '"You could have '
                                                             'asked anyone," '
                                                             '{target} says. '
                                                             '{actor} shakes '
                                                             'their head. "Not '
                                                             'like this. Not '
                                                             'anyone."',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('hesitant',
                                                       'storyteller',
                                                       'gentle'),
                                            'text': '"I only want you to '
                                                    'know," {actor} adds. '
                                                    '{target} nods and draws a '
                                                    'little closer.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_09': {'guard': 'bedding_resumed_after_disclosure',
                                            'previous_text': 'They return to '
                                                             'sorting bedding '
                                                             'after the '
                                                             'conversation. '
                                                             'Neither mentions '
                                                             'it again, though '
                                                             '{target} works a '
                                                             'little closer '
                                                             'than before.',
                                            'route': 'confidence_resumed_work',
                                            'speaker': 'target',
                                            'styles': ('clipped',
                                                       'rambling',
                                                       'wry',
                                                       'ceremonial',
                                                       'gentle',
                                                       'guarded',
                                                       'boisterous',
                                                       'scholarly',
                                                       'hesitant',
                                                       'blunt_affectionate',
                                                       'storyteller',
                                                       'restless'),
                                            'text': '{target} pushes half the '
                                                    'moss toward {actor}. They '
                                                    'settle a little closer '
                                                    'together to finish '
                                                    'sorting it.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_10': {'guard': 'chosen_reciprocity',
                                            'previous_text': '"Next time it’s '
                                                             'my turn to '
                                                             'talk," {target} '
                                                             'says. {actor} '
                                                             'smiles. "I’ll '
                                                             'listen as long '
                                                             'as you need."',
                                            'route': 'confidence_reciprocity',
                                            'speaker': 'target',
                                            'styles': ('clipped',
                                                       'rambling',
                                                       'wry',
                                                       'ceremonial',
                                                       'gentle',
                                                       'guarded',
                                                       'boisterous',
                                                       'scholarly',
                                                       'hesitant',
                                                       'blunt_affectionate',
                                                       'storyteller',
                                                       'restless'),
                                            'text': '"Next time, I’ll listen," '
                                                    '{actor} offers. "Even if '
                                                    'it takes till dawn." '
                                                    '{target} smiles. "I’ll '
                                                    'remember that."'}}
