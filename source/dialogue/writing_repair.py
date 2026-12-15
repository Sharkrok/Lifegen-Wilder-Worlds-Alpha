"""Retained reviewed conversations backed by actual disagreements."""
CANDIDATES = {'WW_B022_VOICE_011': {'guard': 'sibling_apology',
                       'route': 'repair_apology',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('clipped',),
                       'text': '"I was wrong. I am sorry."'},
 'WW_B022_VOICE_013': {'guard': 'sibling_apology',
                       'route': 'repair_apology',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('gentle',),
                       'text': '"I did not mean to hurt you. Can we talk?"'},
 'WW_B022_VOICE_014': {'guard': 'private_sibling_apology',
                       'route': 'repair_apology',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('guarded',),
                       'text': '"I should not have said that. Do not ask me to '
                               'explain it here."'},
 'WW_B022_VOICE_016': {'guard': 'sibling_apology',
                       'route': 'repair_apology',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('hesitant',),
                       'text': '"I kept thinking about what I said. It was '
                               'cruel."'},
 'WW_B022_VOICE_017': {'guard': 'meal_sibling_apology',
                       'route': 'repair_apology',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('blunt_affectionate',),
                       'text': '"I snapped at you. Should not have. Eat with '
                               'me?"'},
 'WW_B022_VOICE_018': {'guard': 'sibling_apology_intent',
                       'route': 'repair_apology_intent',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('ceremonial',),
                       'text': '"I owe you an apology, and I intend to make it '
                               'properly."'},
 'WW_B022_VOICE_019': {'guard': 'silence_sibling_apology',
                       'route': 'repair_apology',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('scholarly',),
                       'text': '"I mistook your silence for agreement. That '
                               'was unfair."'},
 'WW_B022_VOICE_020': {'guard': 'nursery_sibling_apology',
                       'route': 'repair_apology',
                       'speaker': 'actor',
                       'spoken': True,
                       'styles': ('storyteller',),
                       'text': '"One bad quarrel is enough. I don’t want this '
                               'one following us into tomorrow."'},
 'WW_B024_SIBLING_RECONCILIATION_01': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('clipped',),
                                       'text': '“I was wrong. Sorry.”'},
 'WW_B024_SIBLING_RECONCILIATION_02': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('rambling',),
                                       'text': '“I’ve been thinking about what '
                                               'I said, and the more I think, '
                                               'the less fair it sounds.”'},
 'WW_B024_SIBLING_RECONCILIATION_04': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('ceremonial',),
                                       'text': '“I spoke unfairly. You '
                                               'deserved better from me.”'},
 'WW_B024_SIBLING_RECONCILIATION_05': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('gentle',),
                                       'text': '“I don’t like fighting with '
                                               'you. Can we start again?”'},
 'WW_B024_SIBLING_RECONCILIATION_06': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('guarded',),
                                       'text': '"I shouldn\'t have said that. '
                                               "You don't have to forgive "
                                               'me."'},
 'WW_B024_SIBLING_RECONCILIATION_07': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('boisterous',),
                                       'text': '"I\'m sorry. I keep wanting to '
                                               'make a joke, and I '
                                               'shouldn\'t."'},
 'WW_B024_SIBLING_RECONCILIATION_08': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('scholarly',),
                                       'text': '“I let my temper outrun my '
                                               'judgment. I’ll try not to do '
                                               'it again.”'},
 'WW_B024_SIBLING_RECONCILIATION_09': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('hesitant',),
                                       'text': '“I didn’t mean—well, I did, '
                                               'then. I don’t now. I’m '
                                               'sorry.”'},
 'WW_B024_SIBLING_RECONCILIATION_10': {'guard': 'sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('blunt_affectionate',),
                                       'text': '“Come here, you nuisance. I '
                                               'owe you an apology.”'},
 'WW_B024_SIBLING_RECONCILIATION_11': {'guard': 'repeated_sibling_apology',
                                       'route': 'repair_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('storyteller',),
                                       'text': '“We’ve quarreled before, but I '
                                               'don’t want this one to '
                                               'linger.”'},
 'WW_B024_SIBLING_RECONCILIATION_12': {'guard': 'departing_sibling_apology',
                                       'route': 'repair_last_apology',
                                       'speaker': 'actor',
                                       'spoken': True,
                                       'styles': ('restless',),
                                       'text': '"Wait—I\'m sorry. I should '
                                               'have said that before you had '
                                               'to leave."'},
 'WW_B045_FAMILY_REPAIRED_TRUST_05': {'guard': 'family_different_account',
                                      'other_styles': {'actor': ('gentle',
                                                                 'guarded',
                                                                 'ceremonial',
                                                                 'scholarly',
                                                                 'blunt_affectionate')},
                                      'route': 'repair_different_account',
                                      'speaker': 'target',
                                      'spoken': False,
                                      'styles': ('gentle',
                                                 'guarded',
                                                 'ceremonial',
                                                 'scholarly',
                                                 'blunt_affectionate'),
                                      'text': '"I remember what happened '
                                              'differently," {target} says. '
                                              '{actor} nods. "Then tell me '
                                              'your part."'},
 'WW_B045_FAMILY_REPAIRED_TRUST_06': {'guard': 'family_den_walk',
                                      'route': 'repair_den_walk',
                                      'speaker': 'actor',
                                      'spoken': False,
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
                                      'text': '{actor} waits outside the den '
                                              'until {target} chooses to come '
                                              'out. They walk together without '
                                              'touching.'},
 'WW_B045_FAMILY_REPAIRED_TRUST_07': {'guard': 'family_know_now',
                                      'route': 'repair_know_now',
                                      'speaker': 'target',
                                      'spoken': False,
                                      'styles': ('boisterous',
                                                 'gentle',
                                                 'rambling',
                                                 'restless'),
                                      'text': '"I want us to know each other '
                                              'now," {target} says. "Not only '
                                              'the cats we used to be."'},
 'WW_B045_FAMILY_REPAIRED_TRUST_09': {'guard': 'family_ask_anger',
                                      'route': 'repair_ask_anger',
                                      'speaker': 'actor',
                                      'spoken': False,
                                      'styles': ('hesitant',
                                                 'gentle',
                                                 'guarded',
                                                 'rambling'),
                                      'text': '"You\'re angry with me, aren\'t '
                                              'you?" {actor} asks. "I\'d '
                                              'rather you said so."'},
 'WW_B045_FAMILY_REPAIRED_TRUST_10': {'guard': 'family_next_ordinary_talk',
                                      'route': 'repair_small_talk',
                                      'speaker': 'actor',
                                      'spoken': False,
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
                                      'text': 'The next meeting is awkward, '
                                              'then ordinary. They talk about '
                                              'prey and weather, and both are '
                                              'glad for it.'},
 'WW_B046_FAMILY_REPAIRED_TRUST_01': {'guard': 'family_interrupted',
                                      'other_styles': {'target': ('clipped',
                                                                  'guarded',
                                                                  'blunt_affectionate',
                                                                  'ceremonial',
                                                                  'gentle')},
                                      'route': 'repair_apology',
                                      'speaker': 'actor',
                                      'spoken': False,
                                      'styles': ('ceremonial',
                                                 'gentle',
                                                 'scholarly',
                                                 'guarded',
                                                 'blunt_affectionate'),
                                      'text': '"I should have listened before '
                                              'I answered," {actor} says. '
                                              '{target} looks at them for a '
                                              'long moment. "Yes. You should '
                                              'have."'},
 'WW_B046_FAMILY_REPAIRED_TRUST_02': {'guard': 'family_shouting_boundary',
                                      'route': 'repair_volume_boundary',
                                      'speaker': 'target',
                                      'spoken': False,
                                      'styles': ('guarded',
                                                 'clipped',
                                                 'gentle',
                                                 'ceremonial',
                                                 'blunt_affectionate'),
                                      'text': '"I’m willing to talk," {target} '
                                              'says, "but not while you’re '
                                              'shouting."'},
 'WW_B046_FAMILY_REPAIRED_TRUST_05': {'guard': 'family_not_ready',
                                      'route': 'repair_reply',
                                      'speaker': 'target',
                                      'spoken': False,
                                      'styles': ('hesitant',
                                                 'gentle',
                                                 'guarded',
                                                 'ceremonial',
                                                 'blunt_affectionate'),
                                      'text': '"I don’t know whether I’m ready '
                                              'to forgive you," {target} says. '
                                              '{actor} nods. "I can wait."'},
 'WW_B046_FAMILY_REPAIRED_TRUST_08': {'guard': 'family_finished_account',
                                      'route': 'repair_listen',
                                      'speaker': 'target',
                                      'spoken': False,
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
                                      'text': '{target} finishes explaining '
                                              'without being interrupted. '
                                              '{actor} takes a breath before '
                                              'offering their own account.'},
 'WW_B046_FAMILY_REPAIRED_TRUST_09': {'guard': 'family_heard_only',
                                      'route': 'repair_reply',
                                      'speaker': 'target',
                                      'spoken': False,
                                      'styles': ('guarded',
                                                 'clipped',
                                                 'ceremonial',
                                                 'blunt_affectionate',
                                                 'hesitant'),
                                      'text': '"I heard your apology," '
                                              '{target} says. "That’s all I '
                                              'can give you today."'},
 'WW_B047_FRIENDSHIP_REPAIR_AFTER_ARGUMENT_01': {'guard': 'friend_interrupted',
                                                 'route': 'repair_apology',
                                                 'speaker': 'actor',
                                                 'spoken': False,
                                                 'styles': ('ceremonial',
                                                            'gentle',
                                                            'scholarly',
                                                            'hesitant',
                                                            'guarded'),
                                                 'text': '"I spoke over you," '
                                                         '{actor} says. "You '
                                                         'were trying to '
                                                         'explain, and I’d '
                                                         'already decided I '
                                                         'was right."'},
 'WW_B047_FRIENDSHIP_REPAIR_AFTER_ARGUMENT_03': {'guard': 'friend_joke_boundary',
                                                 'route': 'repair_joke_boundary',
                                                 'speaker': 'target',
                                                 'spoken': False,
                                                 'styles': ('guarded',
                                                            'clipped',
                                                            'ceremonial',
                                                            'blunt_affectionate',
                                                            'scholarly'),
                                                 'text': '"I’ll hear your '
                                                         'apology," {target} '
                                                         'says, "but I need '
                                                         'you to stop making '
                                                         'jokes when I’m '
                                                         'trying to be '
                                                         'serious."'},
 'WW_B047_FRIENDSHIP_REPAIR_AFTER_ARGUMENT_04': {'guard': 'friend_missed_talk',
                                                 'route': 'repair_missed_talk',
                                                 'speaker': 'actor',
                                                 'spoken': False,
                                                 'styles': ('gentle',
                                                            'hesitant',
                                                            'guarded',
                                                            'rambling',
                                                            'blunt_affectionate'),
                                                 'text': '{actor} sits beside '
                                                         '{target}, leaving '
                                                         'room between them. '
                                                         '"I missed talking to '
                                                         'you. Even when I was '
                                                         'angry."'},
 'WW_B047_FRIENDSHIP_REPAIR_AFTER_ARGUMENT_05': {'guard': 'friend_declined_talk',
                                                 'route': 'repair_refusal',
                                                 'speaker': 'target',
                                                 'spoken': False,
                                                 'styles': ('guarded',
                                                            'clipped',
                                                            'gentle',
                                                            'blunt_affectionate',
                                                            'ceremonial'),
                                                 'text': '"I’m still angry," '
                                                         '{target} says. '
                                                         '{actor} dips their '
                                                         'head. "Then I’ll '
                                                         'come back another '
                                                         'time."'},
 'WW_B047_FRIENDSHIP_REPAIR_AFTER_ARGUMENT_09': {'guard': 'friend_try_listening',
                                                 'route': 'repair_try_listening',
                                                 'speaker': 'actor',
                                                 'spoken': False,
                                                 'styles': ('ceremonial',
                                                            'gentle',
                                                            'hesitant',
                                                            'scholarly',
                                                            'guarded'),
                                                 'text': '"I can try again," '
                                                         '{actor} says. "This '
                                                         'time I’ll listen '
                                                         'before I answer."'}}
