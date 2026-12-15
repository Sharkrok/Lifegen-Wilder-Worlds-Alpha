"""Retained private conversations with actual consent and context guards."""
CANDIDATES = {'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_01': {'guard': 'first_and_empty_clearing',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_opening',
                                            'speaker': 'actor',
                                            'styles': ('clipped',),
                                            'text': '{actor} waits until the '
                                                    'clearing empties. "I '
                                                    'haven’t told anyone else '
                                                    'this. Will you listen?"'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_02': {'guard': 'private_invitation',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_invitation',
                                            'speaker': 'target',
                                            'styles': ('gentle', 'ceremonial'),
                                            'text': '"I can keep quiet," '
                                                    '{target} says. "But if '
                                                    'you’re in danger, I’ll '
                                                    'help you find someone who '
                                                    'can."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_03': {'guard': 'paused',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_hesitation',
                                            'speaker': 'actor',
                                            'styles': ('hesitant',),
                                            'text': '{actor} starts twice '
                                                    'before the words come. '
                                                    '{target} lets the silence '
                                                    'stretch without '
                                                    'pressing.'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_04': {'guard': 'first_thought_after_news',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'actor',
                                            'styles': ('rambling',
                                                       'boisterous',
                                                       'restless'),
                                            'text': '"You’re the first cat I '
                                                    'thought of," {actor} '
                                                    'admits. "That surprised '
                                                    'me more than the news."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_05': {'guard': 'real_mouse_offer',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_meal_offer',
                                            'speaker': 'target',
                                            'styles': ('gentle',
                                                       'blunt_affectionate',
                                                       'storyteller',
                                                       'ceremonial'),
                                            'text': '{target} settles beside '
                                                    '{actor} with a mouse. "We '
                                                    'can eat first. Whatever '
                                                    'it is can wait until '
                                                    'you’re ready."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_06': {'guard': 'owned_action_shared',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'actor',
                                            'styles': ('guarded',
                                                       'blunt_affectionate'),
                                            'text': '"I’m not asking you to '
                                                    'agree," {actor} says. "I '
                                                    'just want you to '
                                                    'understand why I did '
                                                    'it."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_07': {'guard': 'public_postponement',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_postponed',
                                            'speaker': 'target',
                                            'styles': ('guarded',
                                                       'clipped',
                                                       'scholarly'),
                                            'text': '{target} glances toward '
                                                    'the den entrance. "Not '
                                                    'here. There are too many '
                                                    'ears."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_08': {'guard': 'failed_joke_permitted_touch',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_joke',
                                            'speaker': 'actor',
                                            'styles': ('wry',
                                                       'boisterous',
                                                       'rambling'),
                                            'text': '{actor} tries to make a '
                                                    'joke and fails. {target} '
                                                    'bumps their shoulder '
                                                    'gently, and the '
                                                    'explanation finally '
                                                    'begins.'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_09': {'guard': 'new_disclosure',
                                            'milestone': 'pair_first_confidence',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('gentle',
                                                       'guarded',
                                                       'clipped',
                                                       'ceremonial'),
                                            'text': '"I\'ll keep this to '
                                                    'myself," {target} says. '
                                                    '"Thank you for telling '
                                                    'me."'},
 'WW_B045_FRIENDSHIP_FIRST_CONFIDENCE_10': {'guard': 'quiet_return_chosen_relief',
                                            'milestone': 'pair_first_confidence',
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
                                            'text': 'Afterward, the two cats '
                                                    'walk back to camp without '
                                                    'mentioning the secret. '
                                                    '{actor} finds the silence '
                                                    'easier than before.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_01': {'guard': 'private_worry',
                                            'route': 'confidence_opening',
                                            'speaker': 'actor',
                                            'styles': ('rambling',
                                                       'gentle',
                                                       'guarded'),
                                            'text': '"There’s something I’ve '
                                                    'been worrying over," '
                                                    '{actor} says. "I don’t '
                                                    'need you to fix it. I '
                                                    'just need someone to hear '
                                                    'me."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_02': {'guard': 'private_invitation',
                                            'route': 'confidence_invitation',
                                            'speaker': 'target',
                                            'styles': ('guarded',
                                                       'ceremonial',
                                                       'gentle'),
                                            'text': '"I won’t repeat this," '
                                                    '{target} says. "But if '
                                                    'someone is in danger, we '
                                                    'may have to find help."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_03': {'guard': 'new_disclosure',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('scholarly',
                                                       'blunt_affectionate'),
                                            'text': '"Do you want to know what '
                                                    'I think?" {target} asks '
                                                    'when {actor} has '
                                                    'finished.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_04': {'guard': 'new_disclosure',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('wry',
                                                       'rambling',
                                                       'boisterous',
                                                       'restless'),
                                            'text': '"You picked me to keep a '
                                                    'secret?" {target} says. '
                                                    '"My mouth is usually '
                                                    'faster than my paws. But '
                                                    'I can be careful for '
                                                    'you."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_05': {'guard': 'paused',
                                            'route': 'confidence_hesitation',
                                            'speaker': 'actor',
                                            'styles': ('hesitant',),
                                            'text': '{actor} begins twice and '
                                                    'stops twice. {target} '
                                                    'waits, looking out across '
                                                    'the clearing rather than '
                                                    'staring.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_06': {'guard': 'owned_action_shared',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('guarded',
                                                       'blunt_affectionate',
                                                       'ceremonial'),
                                            'text': '"I can hear you out," '
                                                    '{target} says, "but I '
                                                    'can’t promise to agree '
                                                    'with everything you’ve '
                                                    'done."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_07': {'guard': 'chosen_relief',
                                            'route': 'confidence_relief',
                                            'speaker': 'actor',
                                            'styles': ('clipped',
                                                       'guarded',
                                                       'hesitant',
                                                       'gentle'),
                                            'text': '{actor} lets out a breath '
                                                    'they had been holding. '
                                                    '"It sounds smaller when I '
                                                    'say it aloud."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_08': {'guard': 'chosen_listener_only',
                                            'route': 'confidence_disclosure',
                                            'speaker': 'target',
                                            'styles': ('hesitant',
                                                       'storyteller',
                                                       'gentle'),
                                            'text': '"You could have asked '
                                                    'anyone," {target} says. '
                                                    '{actor} shakes their '
                                                    'head. "Not like this. Not '
                                                    'anyone."'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_09': {'guard': 'bedding_resumed_after_disclosure',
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
                                            'text': 'They return to sorting '
                                                    'bedding after the '
                                                    'conversation. Neither '
                                                    'mentions it again, though '
                                                    '{target} works a little '
                                                    'closer than before.'},
 'WW_B047_FRIENDSHIP_TRUST_CONFIDENCE_10': {'guard': 'chosen_reciprocity',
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
                                            'text': '"Next time it’s my turn '
                                                    'to talk," {target} says. '
                                                    '{actor} smiles. "I’ll '
                                                    'listen as long as you '
                                                    'need."'}}
