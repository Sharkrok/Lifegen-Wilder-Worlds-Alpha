"""Retained visit dialogue with actual context and speaker guards."""
CANDIDATES = {'WW_B007_ACTION_SPECIFIC_SPEECH_01': {'guard': 'native_patrol_den_report',
                                       'route': 'visit_greeting',
                                       'speaker': 'target',
                                       'styles': ('gentle',
                                                  'ceremonial',
                                                  'rambling',
                                                  'scholarly',
                                                  'blunt_affectionate',
                                                  'storyteller'),
                                       'text': '"I cleared a spot by the den '
                                               'wall," {target} says. "Tell me '
                                               'how your patrol went."'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_01': {'guard': 'awaited_sun_visit',
                                        'route': 'visit_greeting',
                                        'speaker': 'target',
                                        'styles': ('gentle',
                                                   'rambling',
                                                   'blunt_affectionate',
                                                   'storyteller',
                                                   'ceremonial'),
                                        'text': '{target} shifts over on the '
                                                'sun-warmed stone. "I was '
                                                'wondering when you would come '
                                                'by."'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_02': {'guard': 'nursery_moss_refusal',
                                        'route': 'visit_refusal',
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
                                        'text': '{target} pauses with moss in '
                                                'their jaws. "Not today. The '
                                                'nursery needs me."'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_03': {'guard': 'warm_linger',
                                        'route': 'visit_linger',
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
                                        'text': '{actor} sits beside {target} '
                                                'through the warm afternoon. '
                                                'Neither is in a hurry to '
                                                'leave.'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_04': {'guard': 'quiet_refusal',
                                        'route': 'visit_refusal',
                                        'speaker': 'target',
                                        'styles': ('gentle',
                                                   'guarded',
                                                   'clipped',
                                                   'hesitant',
                                                   'blunt_affectionate',
                                                   'ceremonial'),
                                        'text': '"Thanks for asking," {target} '
                                                'says. "I\'d like the quiet to '
                                                'myself for a bit."'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_05': {'guard': 'saved_story_started',
                                        'route': 'visit_story_start',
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
                                        'text': '{target} makes {actor} sit '
                                                'down before beginning a story '
                                                'they have been saving for the '
                                                'right ears.'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_06': {'guard': 'between_patrols',
                                        'route': 'visit_greeting',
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
                                        'text': '{actor} checks on {target} '
                                                'between patrols. The few '
                                                'shared words seem worth the '
                                                'trip.'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_07': {'guard': 'entrance_refusal',
                                        'route': 'visit_refusal',
                                        'speaker': 'target',
                                        'styles': ('gentle',
                                                   'guarded',
                                                   'clipped',
                                                   'hesitant',
                                                   'blunt_affectionate',
                                                   'ceremonial'),
                                        'text': '{target} looks past {actor} '
                                                'toward the camp entrance. "I '
                                                'do not want company right '
                                                'now."'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_08': {'guard': 'falling_leaf_challenge',
                                        'route': 'visit_leaf',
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
                                        'text': '{target} challenges {actor} '
                                                'to catch the last falling '
                                                'leaf before it touches the '
                                                'ground.'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_09': {'guard': 'patient_sun_visit',
                                        'route': 'visit_greeting',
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
                                        'text': '{target} cannot leave the '
                                                'medicine den, so {actor} sits '
                                                'where the sunlight reaches '
                                                'the nest.'},
 'WW_B008_VISITS_ACCEPTED_REFUSED_10': {'guard': 'patrol_postponement',
                                        'route': 'visit_refusal',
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
                                        'text': '"Ask me after the patrol '
                                                'returns," {target} says. '
                                                '{actor} agrees to leave the '
                                                'matter there.'},
 'WW_B010_EXPANDED_RESPONSE_POOLS_08': {'guard': 'paused_openings',
                                        'route': 'confidence_disclosure',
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
                                        'text': '{actor} starts a sentence '
                                                'twice. {target} waits until '
                                                'the words arrive.'},
 'WW_B019_CHARACTER_VOICE_RESPONSE_DIVERSITY_02': {'guard': 'offered_moss_seat',
                                                   'route': 'visit_invitation',
                                                   'speaker': 'actor',
                                                   'styles': ('hesitant',
                                                              'gentle',
                                                              'guarded',
                                                              'clipped'),
                                                   'text': '{actor} nudges a '
                                                           'little space clear '
                                                           'in the moss. "You '
                                                           'can sit here. If '
                                                           'you want."'},
 'WW_B019_CHARACTER_VOICE_RESPONSE_DIVERSITY_03': {'guard': 'unprepared_refusal',
                                                   'route': 'visit_refusal',
                                                   'speaker': 'target',
                                                   'styles': ('clipped',
                                                              'guarded',
                                                              'blunt_affectionate',
                                                              'scholarly'),
                                                   'text': '"Why now?" '
                                                           '{target} asks. '
                                                           '{actor} has no '
                                                           'answer ready, and '
                                                           'the visit ends '
                                                           'there.'},
 'WW_B019_CHARACTER_VOICE_RESPONSE_DIVERSITY_06': {'guard': 'actual_decline',
                                                   'route': 'comfort_declined',
                                                   'speaker': 'target',
                                                   'styles': ('clipped',
                                                              'guarded',
                                                              'gentle',
                                                              'hesitant',
                                                              'blunt_affectionate'),
                                                   'text': '"Not yet," '
                                                           '{target} says. '
                                                           '{actor} dips their '
                                                           'head and leaves '
                                                           'them alone.'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_01': {'guard': 'sun_room_offered',
                                           'route': 'visit_greeting',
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
                                           'text': '{target} shifts into the '
                                                   'sunlight, leaving room '
                                                   'beside them. {actor} '
                                                   'settles into the offered '
                                                   'space.'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_02': {'guard': 'moss_patrol_postponement',
                                           'route': 'visit_refusal',
                                           'speaker': 'target',
                                           'styles': ('wry',
                                                      'rambling',
                                                      'restless',
                                                      'boisterous'),
                                           'text': '"After the patrol," '
                                                   '{target} says, lifting a '
                                                   'bundle of moss. "If I '
                                                   'still have paws by then."'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_03': {'guard': 'den_invitation',
                                           'route': 'visit_greeting',
                                           'speaker': 'target',
                                           'styles': ('guarded',
                                                      'clipped',
                                                      'blunt_affectionate',
                                                      'hesitant',
                                                      'ceremonial'),
                                           'text': '{actor} stops at the edge '
                                                   'of the den. {target} lifts '
                                                   'their head. "Come in. We '
                                                   'can manage a '
                                                   'conversation."'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_04': {'guard': 'bedding_refusal',
                                           'route': 'visit_refusal',
                                           'speaker': 'target',
                                           'styles': ('guarded',
                                                      'clipped',
                                                      'blunt_affectionate',
                                                      'hesitant',
                                                      'ceremonial'),
                                           'text': '"Not today," {target} '
                                                   'calls from the bedding. '
                                                   '{actor} turns away before '
                                                   'the answer can become an '
                                                   'argument.'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_05': {'guard': 'rain_story_choice',
                                           'route': 'visit_rain_story',
                                           'speaker': 'target',
                                           'styles': ('wry',
                                                      'rambling',
                                                      'restless',
                                                      'boisterous'),
                                           'text': 'The rain starts before '
                                                   '{actor} can leave. '
                                                   '{target} laughs. "Now you '
                                                   'have to hear the rest of '
                                                   'my story."'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_06': {'guard': 'childhood_stone_repeated',
                                           'route': 'visit_childhood_stone',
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
                                           'text': '{actor} sits a tail-length '
                                                   'away. {target} nudges a '
                                                   'smooth stone between them, '
                                                   'the way they once did as '
                                                   'kits.'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_07': {'guard': 'limited_visit',
                                           'route': 'visit_greeting',
                                           'speaker': 'target',
                                           'styles': ('guarded',
                                                      'clipped',
                                                      'blunt_affectionate',
                                                      'hesitant',
                                                      'ceremonial'),
                                           'text': '"You can stay a little," '
                                                   '{target} says. "I\'m still '
                                                   'learning what to say to '
                                                   'you."'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_08': {'guard': 'public_secrecy_refusal',
                                           'route': 'confidence_postponed',
                                           'speaker': 'target',
                                           'styles': ('hesitant',
                                                      'guarded',
                                                      'blunt_affectionate',
                                                      'gentle'),
                                           'text': '{target} looks toward the '
                                                   'busy clearing. "I can\'t '
                                                   'keep a secret for you. '
                                                   'Please don\'t ask."'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_09': {'guard': 'young_branch_shown',
                                           'route': 'visit_childhood_branch',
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
                                           'text': '{target} points at a '
                                                   'crooked branch. "I broke '
                                                   'that when I was young." '
                                                   '{actor} looks up, '
                                                   'impressed.'},
 'WW_B019_VISITS_ACCEPTED_OR_REFUSED_10': {'guard': 'company_without_forgiveness',
                                           'route': 'visit_greeting',
                                           'speaker': 'target',
                                           'styles': ('guarded',
                                                      'clipped',
                                                      'blunt_affectionate',
                                                      'hesitant',
                                                      'ceremonial'),
                                           'text': '"You can sit," {target} '
                                                   'says. "I\'m not saying I '
                                                   'forgive you." {actor} sits '
                                                   'anyway.'},
 'WW_B045_FRIENDSHIP_CHOSEN_COMPANION_01': {'guard': 'known_shady_place',
                                            'route': 'visit_greeting',
                                            'speaker': 'actor',
                                            'styles': ('wry',
                                                       'gentle',
                                                       'ceremonial',
                                                       'blunt_affectionate',
                                                       'storyteller'),
                                            'text': '"I saved you the shady '
                                                    'spot," {actor} says. "You '
                                                    'always complain about the '
                                                    'sun in your eyes."'},
 'WW_B045_FRIENDSHIP_CHOSEN_COMPANION_09': {'guard': 'missed_friend',
                                            'other_styles': {'target': ('gentle',
                                                                        'guarded',
                                                                        'wry',
                                                                        'ceremonial',
                                                                        'blunt_affectionate',
                                                                        'storyteller')},
                                            'route': 'visit_missed',
                                            'speaker': 'actor',
                                            'styles': ('wry',
                                                       'gentle',
                                                       'boisterous',
                                                       'rambling',
                                                       'restless'),
                                            'text': '"You don\'t have to come '
                                                    'every time," {target} '
                                                    'says. {actor} grins. "I '
                                                    "missed you. Isn't that "
                                                    'reason enough?"'},
 'WW_B046_FRIENDSHIP_REGULAR_COMPANIONS_03': {'guard': 'friend_appreciation',
                                              'route': 'visit_appreciate',
                                              'speaker': 'actor',
                                              'styles': ('hesitant',
                                                         'rambling',
                                                         'gentle',
                                                         'guarded'),
                                              'text': '"We seem to keep ending '
                                                      'up together," {actor} '
                                                      'says. Their ears grow '
                                                      'warm. "I don’t mind."'},
 'WW_B046_FRIENDSHIP_REGULAR_COMPANIONS_04': {'guard': 'familiar_hunting_joke',
                                              'route': 'visit_hunt_memory',
                                              'speaker': 'target',
                                              'styles': ('wry',
                                                         'rambling',
                                                         'restless',
                                                         'boisterous'),
                                              'text': '"If we keep hunting '
                                                      'together, they’ll start '
                                                      'assigning us as a '
                                                      'pair," {target} says. '
                                                      '"What a dreadful '
                                                      'fate."'},
 'WW_B046_FRIENDSHIP_REGULAR_COMPANIONS_05': {'guard': 'friendly_solitude',
                                              'route': 'visit_refusal',
                                              'speaker': 'target',
                                              'styles': ('gentle',
                                                         'guarded',
                                                         'ceremonial',
                                                         'blunt_affectionate',
                                                         'storyteller'),
                                              'text': '"I like spending time '
                                                      'with you," {target} '
                                                      'says, "but I still need '
                                                      'some days to myself."'}}
