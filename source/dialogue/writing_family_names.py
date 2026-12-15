"""Retained reviewed adoptive-family dialogue."""
CANDIDATES = {'WW_B025_FOSTER_REASSURANCE_01': {'guard': 'welcome',
                                   'other_styles': {},
                                   'route': 'family_names_welcome',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['gentle',
                                              'blunt_affectionate',
                                              'ceremonial'],
                                   'text': '"You belong here."'},
 'WW_B025_FOSTER_REASSURANCE_02': {'guard': 'origins',
                                   'other_styles': {},
                                   'route': 'family_names_origins',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['gentle', 'scholarly', 'guarded'],
                                   'text': '"You may have questions about '
                                           'where you came from, and I may not '
                                           'know every answer. You can still '
                                           'ask me."'},
 'WW_B025_FOSTER_REASSURANCE_03': {'guard': 'welcome',
                                   'other_styles': {},
                                   'route': 'family_names_welcome',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['wry',
                                              'boisterous',
                                              'blunt_affectionate'],
                                   'text': '"If anyone says you’re not family, '
                                           'send them to me. I could use a '
                                           'good argument."'},
 'WW_B025_FOSTER_REASSURANCE_04': {'guard': 'nest_right',
                                   'other_styles': {},
                                   'route': 'family_names_nest',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['ceremonial',
                                              'guarded',
                                              'blunt_affectionate'],
                                   'text': '"You have a place in this den, and '
                                           'no cat may take it from you '
                                           'lightly."'},
 'WW_B025_FOSTER_REASSURANCE_05': {'guard': 'space_offered',
                                   'other_styles': {},
                                   'route': 'family_names_nest',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['gentle', 'guarded', 'hesitant'],
                                   'text': '"There’s room beside me, if you '
                                           'want it."'},
 'WW_B025_FOSTER_REASSURANCE_06': {'guard': 'feelings',
                                   'other_styles': {},
                                   'route': 'family_names_feelings',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['gentle',
                                              'guarded',
                                              'ceremonial'],
                                   'text': '"I won’t tell you what to feel '
                                           'about the cats you came from."'},
 'WW_B025_FOSTER_REASSURANCE_07': {'guard': 'fresh_soft_moss',
                                   'other_styles': {},
                                   'route': 'family_names_nest',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['boisterous',
                                              'restless',
                                              'gentle'],
                                   'text': '"Come on, there’s fresh moss! I '
                                           'saved the softest bit for you."'},
 'WW_B025_FOSTER_REASSURANCE_08': {'guard': 'unknown_history',
                                   'other_styles': {},
                                   'route': 'family_names_unknown_history',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['scholarly',
                                              'guarded',
                                              'blunt_affectionate'],
                                   'text': '"I can\'t fill in the part before '
                                           'we met. I can tell you what '
                                           'happened after."'},
 'WW_B025_FOSTER_REASSURANCE_09': {'guard': 'welcome',
                                   'other_styles': {},
                                   'route': 'family_names_welcome',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['hesitant', 'guarded'],
                                   'text': '"I don’t know if I’m saying this '
                                           'right, but I’m glad you’re here."'},
 'WW_B025_FOSTER_REASSURANCE_10': {'guard': 'welcome',
                                   'other_styles': {},
                                   'route': 'family_names_welcome',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['blunt_affectionate',
                                              'gentle',
                                              'ceremonial'],
                                   'text': '"You\'re family. You don\'t have '
                                           'to earn your nest."'},
 'WW_B025_FOSTER_REASSURANCE_11': {'guard': 'new_nest',
                                   'other_styles': {},
                                   'route': 'family_names_nest',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['hesitant', 'gentle', 'guarded'],
                                   'text': '"I’m still learning how to make '
                                           'room for you. I hope this nest '
                                           'feels like yours soon."'},
 'WW_B025_FOSTER_REASSURANCE_12': {'guard': 'give_spot',
                                   'other_styles': {},
                                   'route': 'family_names_give_spot',
                                   'speaker': 'actor',
                                   'spoken': True,
                                   'styles': ['blunt_affectionate',
                                              'boisterous',
                                              'restless'],
                                   'text': '"Here, take my spot. You can tell '
                                           'me what’s bothering you after you '
                                           'settle."'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_01': {'guard': 'offer_name',
                                       'other_styles': {},
                                       'route': 'family_names_offer_name',
                                       'speaker': 'actor',
                                       'spoken': False,
                                       'styles': ['gentle',
                                                  'guarded',
                                                  'ceremonial'],
                                       'text': '"You can call me whatever '
                                               'feels right," {actor} says. '
                                               '"I’m not going anywhere '
                                               'because you choose a different '
                                               'word."'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_02': {'guard': 'try_name',
                                       'other_styles': {},
                                       'route': 'family_names_try_name',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['hesitant',
                                                  'guarded',
                                                  'gentle'],
                                       'text': '{target} tries a new name for '
                                               '{actor}, then goes quiet. '
                                               '{actor} waits until they are '
                                               'ready to try again.'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_03': {'guard': 'mother',
                                       'other_styles': {'actor': ['gentle',
                                                                  'guarded',
                                                                  'ceremonial']},
                                       'route': 'family_names_mother',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['guarded',
                                                  'blunt_affectionate',
                                                  'ceremonial'],
                                       'text': '"I already have a mother," '
                                               '{target} says. {actor} nods. '
                                               '"Then I won’t ask you to call '
                                               'me one."'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_04': {'guard': 'settle',
                                       'other_styles': {},
                                       'route': 'family_names_settle',
                                       'speaker': 'actor',
                                       'spoken': False,
                                       'styles': ['gentle',
                                                  'guarded',
                                                  'hesitant'],
                                       'text': '{actor} leaves space in the '
                                               'nest without announcing it. '
                                               '{target} curls into the warm '
                                               'patch after a long '
                                               'hesitation.'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_05': {'guard': 'quiet_family',
                                       'other_styles': {},
                                       'route': 'family_names_quiet_family',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['hesitant',
                                                  'gentle',
                                                  'guarded'],
                                       'text': '"You’re family," {target} '
                                               'says, almost too softly to '
                                               'hear. {actor} smiles but does '
                                               'not ask them to repeat it.'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_06': {'guard': 'younger_question',
                                       'other_styles': {},
                                       'route': 'family_names_younger_question',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['hesitant',
                                                  'gentle',
                                                  'guarded'],
                                       'text': 'A younger cat asks whether '
                                               'they are truly siblings. '
                                               '{target} glances at {actor}. '
                                               '"We’re still learning how to '
                                               'be," they answer.'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_07': {'guard': 'origin_touch',
                                       'other_styles': {'actor': ['gentle',
                                                                  'blunt_affectionate',
                                                                  'guarded']},
                                       'route': 'family_names_origin_touch',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['guarded',
                                                  'hesitant',
                                                  'gentle'],
                                       'text': '"I don’t want to forget where '
                                               'I came from," {target} admits. '
                                               '{actor} brushes their '
                                               'shoulder. "You shouldn’t have '
                                               'to."'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_08': {'guard': 'gathering_introduce',
                                       'other_styles': {},
                                       'route': 'family_names_gathering_introduce',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['ceremonial',
                                                  'guarded',
                                                  'gentle'],
                                       'text': 'At the next Gathering, {actor} '
                                               'waits for {target} to '
                                               'introduce them. The chosen '
                                               'word matters more than the '
                                               'curious looks.'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_09': {'guard': 'stranger_regret',
                                       'other_styles': {'actor': ['hesitant',
                                                                  'gentle',
                                                                  'blunt_affectionate']},
                                       'route': 'family_names_stranger_regret',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['guarded',
                                                  'blunt_affectionate',
                                                  'hesitant'],
                                       'text': '"You called me a stranger," '
                                               '{target} says. {actor} winces. '
                                               '"I was angry. I didn’t mean '
                                               'it, but I said it."'},
 'WW_B047_FOSTER_KIN_CHOOSE_NAME_10': {'guard': 'return_nest',
                                       'other_styles': {},
                                       'route': 'family_names_return_nest',
                                       'speaker': 'target',
                                       'spoken': False,
                                       'styles': ['guarded',
                                                  'hesitant',
                                                  'gentle'],
                                       'text': '{target} returns to the nest '
                                               'they once refused to share. '
                                               '{actor} shifts aside without a '
                                               'word, letting them decide how '
                                               'close to settle.'}}
