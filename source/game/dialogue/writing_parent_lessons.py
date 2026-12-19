"""Retained reviewed dialogue for played parent-and-kit lessons."""
CANDIDATES = {'WW_B003_FATHER_01': {'guard': 'crouch_taught',
                       'route': 'parent_lesson_crouch',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('ceremonial',
                                  'scholarly',
                                  'blunt_affectionate'),
                       'text': '{actor} settles beside {target} and shows them '
                               'how to crouch without rustling the grass. '
                               '"Keep low. And watch the wind; a mouse won\'t '
                               'wait for you to notice it\'s turned."'},
 'WW_B003_FATHER_03': {'guard': 'leaf_presented',
                       'route': 'parent_lesson_leaf_catch',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('boisterous', 'storyteller', 'gentle'),
                       'text': '{target} proudly carries a leaf to {actor}. “A '
                               'fine catch,” {actor} declares, inspecting it '
                               'as though it were a rabbit.'},
 'WW_B003_FATHER_07': {'guard': 'branch_balance',
                       'route': 'parent_lesson_balance',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('gentle', 'ceremonial', 'guarded'),
                       'text': '{actor} shows {target} how to balance along a '
                               'fallen branch. “One paw at a time. I’m right '
                               'here if you slip.”'},
 'WW_B003_FATHER_08': {'guard': 'stumbled_stop',
                       'route': 'parent_lesson_stop',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('clipped', 'blunt_affectionate'),
                       'text': '"Look at your paws. You\'re stumbling," '
                               '{actor} says. "We\'ll try again when you can '
                               'keep them under you."'},
 'WW_B004_FATHER_KIT_01': {'guard': 'tail_pounce',
                           'route': 'parent_lesson_tail',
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
                           'text': '{actor} lowers their tail into the moss, '
                                   'letting {target} practice a wobbly '
                                   'pounce.'},
 'WW_B004_FATHER_KIT_03': {'guard': 'twig_presented',
                           'route': 'parent_lesson_twig',
                           'speaker': 'actor',
                           'spoken': False,
                           'styles': ('ceremonial', 'storyteller', 'gentle'),
                           'text': '{target} presents a crooked twig as their '
                                   'finest catch. {actor} admires it with '
                                   'great seriousness.'},
 'WW_B004_FATHER_KIT_08': {'guard': 'forest_reassurance',
                           'route': 'parent_lesson_reassure',
                           'speaker': 'actor',
                           'spoken': False,
                           'styles': ('gentle',
                                      'guarded',
                                      'blunt_affectionate'),
                           'text': '"I can\'t make the whole forest safe for '
                                   'you," {actor} says. "But if something '
                                   'frightens you, come and find me."'},
 'WW_B004_FATHER_KIT_09': {'guard': 'backward_recall',
                           'route': 'parent_lesson_recall',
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
                           'text': '{target} proudly repeats a hunting lesson, '
                                   'getting nearly every step backward.'},
 'WW_B026_FATHER_KIT_LESSON_01': {'guard': 'retry_grounded',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('clipped',),
                                  'text': '“Keep your paws under you. Try '
                                          'again.”'},
 'WW_B026_FATHER_KIT_LESSON_02': {'guard': 'near_slip',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('rambling',),
                                  'text': '“You nearly had it that time. I saw '
                                          'where your paw slipped, and I think '
                                          'you’ll feel the difference if you '
                                          'slow down.”'},
 'WW_B026_FATHER_KIT_LESSON_03': {'guard': 'tumbled_leaf',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('wry',),
                                  'text': '“Excellent tumble. Shall we try '
                                          'catching the leaf instead of '
                                          'becoming one?”'},
 'WW_B026_FATHER_KIT_LESSON_04': {'guard': 'balanced_preparation',
                                  'route': 'parent_lesson_preparation',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('ceremonial',),
                                  'text': '“Watch the ground before you leap. '
                                          'Good balance comes before speed.”'},
 'WW_B026_FATHER_KIT_LESSON_05': {'guard': 'improved_attempt',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('gentle',),
                                  'text': '“There. That was better. You '
                                          'needn’t rush to impress me.”'},
 'WW_B026_FATHER_KIT_LESSON_06': {'guard': 'repeat_demonstration_offer',
                                  'route': 'parent_lesson_demo_offer',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('guarded',),
                                  'text': '"Watch if you like. I\'m going to '
                                          'try it once more."'},
 'WW_B026_FATHER_KIT_LESSON_07': {'guard': 'quicker_sunny',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('boisterous',),
                                  'text': '“You’re getting quick! Soon I’ll '
                                          'have to race you for the sunny '
                                          'patch.”'},
 'WW_B026_FATHER_KIT_LESSON_08': {'guard': 'raised_root_instruction',
                                  'route': 'parent_lesson_preparation',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('scholarly',),
                                  'text': '“The root is raised on this side. '
                                          'Put your weight here and you won’t '
                                          'stumble.”'},
 'WW_B026_FATHER_KIT_LESSON_09': {'guard': 'parent_uncertain',
                                  'route': 'parent_lesson_explain',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('hesitant',),
                                  'text': '“I thought I explained it badly. '
                                          'Would you like me to try again?”'},
 'WW_B026_FATHER_KIT_LESSON_10': {'guard': 'tumbled_leaf',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('blunt_affectionate',),
                                  'text': '“Up you get. A little dirt won’t '
                                          'hurt your pride.”'},
 'WW_B026_FATHER_KIT_LESSON_11': {'guard': 'messy_tale',
                                  'route': 'parent_lesson_tale',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('storyteller',),
                                  'text': '"There\'s time for the tale of your '
                                          'perfect leap later. Show me the '
                                          'messy one first."'},
 'WW_B026_FATHER_KIT_LESSON_12': {'guard': 'retry_landing',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('restless',),
                                  'text': '“Again! This time, look where '
                                          'you’re landing.”'},
 'WW_B029_FATHER_KIT_LESSON_01': {'guard': 'retry_grounded',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('clipped',),
                                  'text': '“Easy. Try again.”'},
 'WW_B029_FATHER_KIT_LESSON_02': {'guard': 'near_turning_leaf',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('rambling',),
                                  'text': '“You nearly had it that time. Watch '
                                          'how the leaf turns before you '
                                          'jump.”'},
 'WW_B029_FATHER_KIT_LESSON_03': {'guard': 'ground_pounce',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('wry',),
                                  'text': '“An impressive pounce. The ground '
                                          'never stood a chance.”'},
 'WW_B029_FATHER_KIT_LESSON_04': {'guard': 'set_paws',
                                  'route': 'parent_lesson_preparation',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('ceremonial',),
                                  'text': '“First, set your paws. Then choose '
                                          'where you mean to land.”'},
 'WW_B029_FATHER_KIT_LESSON_05': {'guard': 'unhurried_offer',
                                  'route': 'parent_lesson_preparation',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('gentle',),
                                  'text': '“There’s no hurry. We can practice '
                                          'until you’re tired.”'},
 'WW_B029_FATHER_KIT_LESSON_06': {'guard': 'parent_learning_misses',
                                  'route': 'parent_lesson_self_account',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('guarded',),
                                  'text': '“I won’t laugh if you miss. I '
                                          'missed plenty when I was '
                                          'learning.”'},
 'WW_B029_FATHER_KIT_LESSON_07': {'guard': 'successful_leap',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('boisterous',),
                                  'text': '“Look at that leap! Again, '
                                          'again—show me!”'},
 'WW_B029_FATHER_KIT_LESSON_08': {'guard': 'early_shadow',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('scholarly',),
                                  'text': '“You’re jumping too early. Watch '
                                          'the shadow move across the moss.”'},
 'WW_B029_FATHER_KIT_LESSON_09': {'guard': 'parent_demonstrated_wrong',
                                  'route': 'parent_lesson_explain',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('hesitant',),
                                  'text': '“Oh, I think I showed you wrong. '
                                          'Shall we both try once more?”'},
 'WW_B029_FATHER_KIT_LESSON_10': {'guard': 'tumbled_leaf',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('blunt_affectionate',),
                                  'text': '“Up you get. A little dirt never '
                                          'hurt a hunting lesson.”'},
 'WW_B029_FATHER_KIT_LESSON_11': {'guard': 'escaped_leaf',
                                  'route': 'parent_lesson_attempt',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('storyteller',),
                                  'text': '“The leaf got away this time. '
                                          'Tomorrow it might not be so '
                                          'lucky.”'},
 'WW_B029_FATHER_KIT_LESSON_12': {'guard': 'moving_leaf_offer',
                                  'route': 'parent_lesson_preparation',
                                  'speaker': 'actor',
                                  'spoken': True,
                                  'styles': ('restless',),
                                  'text': '“Come on! The leaf won’t wait for '
                                          'us forever.”'}}
REVISION = 'reviewed-2026-10-29'
HISTORICAL_TEXTS = {'WW_B003_QPR_01': {'spoken': False,
                    'text': '"I like knowing you will be there," {actor} '
                            'says.'},
 'WW_B003_QPR_03': {'spoken': False,
                    'text': '"You matter to me," {actor} says. "That is '
                            'enough."'},
 'WW_B003_QPR_06': {'spoken': False,
                    'text': '"We can make our own promises," {target} says.'},
 'WW_B003_QPR_10': {'spoken': False,
                    'text': '"We must be honest about this bond," {target} '
                            'says.'},
 'WW_B007_QPR_CONSENT_RESPONSES_03': {'spoken': False,
                                      'text': '"I don\'t make promises '
                                              'lightly," {target} says. '
                                              '"That\'s why my answer is '
                                              'yes."'},
 'WW_B007_QPR_CONSENT_RESPONSES_09': {'spoken': False,
                                      'text': '"I can\'t keep making this '
                                              'promise," {target} says. "I '
                                              "didn't want you to hear it from "
                                              'anyone else."'},
 'WW_B008_COMFORT_OFFERED_02': {'spoken': False,
                                'text': '"I need room to think," {target} '
                                        'says. {actor} steps away without '
                                        'looking offended.'},
 'WW_B008_COMFORT_OFFERED_05': {'spoken': False,
                                'text': '"You cannot fix this," {target} says. '
                                        '"I know," {actor} answers. "I only '
                                        'asked if you wanted me here."'},
 'WW_B008_QPR_NONROMANTIC_ACCEPTANCE_01': {'spoken': False,
                                           'text': '"Yes," {target} says. "But '
                                                   'let’s decide what this '
                                                   'means for us." {actor} '
                                                   'nods.'},
 'WW_B013_CONSENSUAL_COMFORT_03': {'spoken': False,
                                   'text': '"Not now," {target} murmurs. '
                                           '{actor} dips their head and leaves '
                                           'the space beside the nest empty.'},
 'WW_B013_CONSENSUAL_COMFORT_06': {'spoken': False,
                                   'text': '{actor} smooths the bedding beside '
                                           '{target}. "You need not entertain '
                                           'me. I only wanted to check on '
                                           'you."'},
 'WW_B013_CONSENSUAL_COMFORT_08': {'spoken': False,
                                   'text': '{actor} offers a clumsy word of '
                                           'encouragement. {target} almost '
                                           'laughs, then looks surprised at '
                                           'themself.'},
 'WW_B023_REFUSED_COMFORT_01': {'spoken': True,
                                'text': '"All right. I’ll leave you be."'},
 'WW_B023_REFUSED_COMFORT_02': {'spoken': True,
                                'text': '"I thought you might want company, '
                                        'but perhaps this is a poor time. I '
                                        'can go."'},
 'WW_B023_REFUSED_COMFORT_03': {'spoken': True,
                                'text': '"I see my delightful company has been '
                                        'refused."'},
 'WW_B023_REFUSED_COMFORT_05': {'spoken': True,
                                'text': '"You don’t have to explain. I’ll be '
                                        'nearby."'},
 'WW_B023_REFUSED_COMFORT_07': {'spoken': True,
                                'text': '"Fair enough! I’ll save my stories '
                                        'for another day."'},
 'WW_B023_REFUSED_COMFORT_09': {'spoken': True,
                                'text': '"Oh. Of course. I didn’t mean to '
                                        'crowd you."'},
 'WW_B023_REFUSED_COMFORT_11': {'spoken': True,
                                'text': '"Even the warmest nest feels crowded '
                                        'at times. I’ll give you room."'},
 'WW_B023_REFUSED_COMFORT_12': {'spoken': True,
                                'text': '"Right. I’ll go. Call if you need '
                                        'anything."'}}
