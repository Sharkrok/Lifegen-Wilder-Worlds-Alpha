"""Retained reviewed dialogue for actual mentor lessons and assessments."""
CANDIDATES = {'WW_ASSESSMENT_VOICE_FAIL_01': {'guard': 'recorded_assigned_mentor_assessment',
                                 'previous_text': 'This tells us what to work '
                                                  "on. We'll take the next "
                                                  'lesson one step at a time.',
                                 'route': 'assessment_failed',
                                 'speaker': 'actor',
                                 'spoken': True,
                                 'styles': ('clipped',
                                            'guarded',
                                            'scholarly',
                                            'ceremonial'),
                                 'text': 'Let’s walk back together. Tell me '
                                         'where it got tricky, and we’ll work '
                                         'out what to practice next.'},
 'WW_ASSESSMENT_VOICE_FAIL_02': {'guard': 'recorded_assigned_mentor_assessment',
                                 'previous_text': "I'd rather you learned the "
                                                  'difficult part safely now. '
                                                  'Rest, and then we can look '
                                                  'at it together.',
                                 'route': 'assessment_failed',
                                 'speaker': 'actor',
                                 'spoken': True,
                                 'styles': ('gentle',
                                            'hesitant',
                                            'storyteller',
                                            'rambling'),
                                 'text': 'I know you wanted to pass today. '
                                         'Come sit with me. We can talk about '
                                         'the hunt when you’re ready.'},
 'WW_ASSESSMENT_VOICE_FAIL_03': {'guard': 'recorded_assigned_mentor_assessment',
                                 'previous_text': "It's all right to be "
                                                  'disappointed. Tell me which '
                                                  "part felt hardest; we'll "
                                                  'start there.',
                                 'route': 'assessment_failed',
                                 'speaker': 'actor',
                                 'spoken': True,
                                 'styles': ('wry',
                                            'boisterous',
                                            'blunt_affectionate',
                                            'restless'),
                                 'text': 'All right, if you could do one bit '
                                         'of that hunt over, which would you '
                                         'pick? We’ll start there.'},
 'WW_ASSESSMENT_VOICE_PASS_01': {'guard': 'recorded_assigned_mentor_assessment',
                                 'previous_text': 'You made your own '
                                                  'decisions. That judgment '
                                                  'matters as much as the '
                                                  'catch you bring home.',
                                 'route': 'assessment_passed',
                                 'speaker': 'actor',
                                 'spoken': True,
                                 'styles': ('ceremonial',
                                            'clipped',
                                            'guarded',
                                            'blunt_affectionate'),
                                 'text': 'You passed. I’d trust you to make '
                                         'those calls on patrol.'},
 'WW_ASSESSMENT_VOICE_PASS_02': {'guard': 'recorded_assigned_mentor_assessment',
                                 'previous_text': 'You completed the hunt on '
                                                  'your own. Being ready '
                                                  "doesn't mean you'll never "
                                                  'need advice again.',
                                 'route': 'assessment_passed',
                                 'speaker': 'actor',
                                 'spoken': True,
                                 'styles': ('scholarly',
                                            'wry',
                                            'storyteller',
                                            'rambling'),
                                 'text': 'You passed. I hope you’ll still come '
                                         'to me with questions. I’ve got a few '
                                         'for you, too.'},
 'WW_ASSESSMENT_VOICE_PASS_03': {'guard': 'recorded_assigned_mentor_assessment',
                                 'previous_text': 'Take a moment to be pleased '
                                                  'with yourself. Keep '
                                                  'practicing, but notice how '
                                                  "far you've come.",
                                 'route': 'assessment_passed',
                                 'speaker': 'actor',
                                 'spoken': True,
                                 'styles': ('gentle',
                                            'hesitant',
                                            'boisterous',
                                            'restless'),
                                 'text': 'You did it! Can I tell the others, '
                                         'or do you want to see their faces '
                                         'yourself?'},
 'WW_B003_MENTOR_01': {'guard': 'touch_cue',
                       'route': 'mentor_lesson_tail_cue',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('ceremonial',
                                  'scholarly',
                                  'blunt_affectionate'),
                       'text': '{actor} taps {target}’s hindleg with their '
                               'tail. "Keep your weight there. Now try the '
                               'turn again."'},
 'WW_B003_MENTOR_02': {'guard': 'moving_target_question',
                       'route': 'mentor_lesson_movement_question',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('scholarly', 'guarded', 'ceremonial'),
                       'text': '"Don\'t watch where it was," {actor} says. '
                               '"Where was it going when you struck?"'},
 'WW_B003_MENTOR_03': {'guard': 'climb_retry_requested',
                       'route': 'mentor_lesson_climb_request',
                       'speaker': 'target',
                       'spoken': False,
                       'styles': ('boisterous', 'restless'),
                       'text': '"Can I try the climb again?" {target} asks, '
                               'already eyeing the first branch. They have '
                               'scarcely caught their breath.'},
 'WW_B003_MENTOR_04': {'guard': 'pupil_scent_first',
                       'route': 'mentor_lesson_scent',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('gentle', 'scholarly', 'ceremonial'),
                       'text': '{actor} pauses over the trail. "You caught '
                               'that scent before I did," they tell {target}. '
                               '"What gave it away?"'},
 'WW_B003_MENTOR_05': {'guard': 'real_hunt_planned',
                       'route': 'mentor_lesson_hunt_plan',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('ceremonial', 'gentle', 'blunt_affectionate'),
                       'text': '"Eat before we go hunting," {actor} reminds '
                               '{target}. "I’d rather you think about the '
                               'trail than your empty belly."'},
 'WW_B003_MENTOR_06': {'guard': 'flinch_then_quieter',
                       'route': 'mentor_lesson_quiet_retry',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('gentle', 'ceremonial', 'hesitant'),
                       'text': '{target} flinches at the sharp order. {actor} '
                               'takes a breath and tries again, this time '
                               'without raising their voice.'},
 'WW_B003_MENTOR_07': {'guard': 'trail_account_heard',
                       'route': 'mentor_lesson_trail',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('scholarly', 'guarded', 'gentle'),
                       'text': '{actor} asks {target} why they chose that '
                               'trail. They listen to the answer before '
                               'pointing out the tracks along the other path.'},
 'WW_B003_MENTOR_08': {'guard': 'turn_back_lesson',
                       'route': 'mentor_lesson_risk',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('clipped',
                                  'ceremonial',
                                  'blunt_affectionate'),
                       'text': '"Being brave won\'t keep a whole patrol '
                               'alive," {actor} says. "You need to know when '
                               'to turn back."'},
 'WW_B003_MENTOR_09': {'guard': 'muddy_return_seen_by_peers',
                       'route': 'mentor_lesson_muddy_return',
                       'speaker': 'target',
                       'spoken': False,
                       'styles': ('boisterous', 'restless', 'hesitant'),
                       'text': '{target} returns from training with mud '
                               'clinging to their whiskers and belly fur. The '
                               'other apprentices struggle not to laugh.'},
 'WW_B003_MENTOR_10': {'guard': 'younger_peer_help_observed',
                       'route': 'mentor_lesson_peer_help',
                       'speaker': 'actor',
                       'spoken': False,
                       'styles': ('gentle',
                                  'guarded',
                                  'ceremonial',
                                  'storyteller'),
                       'text': '{actor} notices {target} helping a younger '
                               'apprentice. They stay back, allowing the '
                               'lesson to finish before offering praise.'},
 'WW_B004_MENTOR_CONFLICT_01': {'guard': 'repeat_prepared',
                                'route': 'mentor_lesson_repeat',
                                'speaker': 'actor',
                                'spoken': False,
                                'styles': ('clipped', 'ceremonial', 'restless'),
                                'text': '“Again,” {actor} says. {target} sets '
                                        'their paws and prepares for another '
                                        'leap.'},
 'WW_B004_MENTOR_CONFLICT_02': {'guard': 'whole_patrol_watched_stance',
                                'route': 'mentor_lesson_public_stance',
                                'speaker': 'target',
                                'spoken': False,
                                'styles': ('clipped',
                                           'guarded',
                                           'restless',
                                           'blunt_affectionate'),
                                'text': '{target} bristles when {actor} '
                                        'corrects their stance in front of the '
                                        'whole patrol.'},
 'WW_B004_MENTOR_CONFLICT_03': {'guard': 'wind_bent_branches',
                                'route': 'mentor_lesson_weather',
                                'speaker': 'actor',
                                'spoken': False,
                                'styles': ('scholarly',
                                           'ceremonial',
                                           'guarded'),
                                'text': '{actor} studies the wind-bent '
                                        'branches. “This was a poor day for '
                                        'that lesson.”'},
 'WW_B004_MENTOR_CONFLICT_04': {'guard': 'actual_comparison_objected_to',
                                'route': 'mentor_lesson_comparison_objection',
                                'speaker': 'target',
                                'spoken': False,
                                'styles': ('guarded',
                                           'blunt_affectionate',
                                           'restless',
                                           'hesitant'),
                                'text': '"I want you to teach me," {target} '
                                        'says, "not compare me to another '
                                        'apprentice."'},
 'WW_B004_MENTOR_CONFLICT_05': {'guard': 'private_practice_place',
                                'route': 'mentor_lesson_quiet_place',
                                'speaker': 'actor',
                                'spoken': False,
                                'styles': ('gentle', 'guarded', 'ceremonial'),
                                'text': '{actor} finds a quieter patch of '
                                        'ground where {target} can practice '
                                        'without an audience.'},
 'WW_B004_MENTOR_CONFLICT_06': {'guard': 'native_month_assessment_delay',
                                'route': 'assessment_delay_response',
                                'speaker': 'target',
                                'spoken': False,
                                'styles': ('restless',
                                           'boisterous',
                                           'hesitant',
                                           'blunt_affectionate'),
                                'text': '“Another moon?” {target} asks. “What '
                                        'do I still need to learn?”'},
 'WW_B004_MENTOR_CONFLICT_07': {'guard': 'wind_noticed',
                                'route': 'mentor_lesson_wind',
                                'speaker': 'actor',
                                'spoken': False,
                                'styles': ('scholarly', 'gentle', 'ceremonial'),
                                'text': '"You noticed the wind," {actor} says. '
                                        '"That mattered more than speed."'},
 'WW_B004_MENTOR_CONFLICT_08': {'guard': 'shout_apology_look_away',
                                'route': 'mentor_lesson_apology',
                                'speaker': 'actor',
                                'spoken': False,
                                'styles': ('gentle', 'hesitant', 'ceremonial'),
                                'text': '{actor} apologizes for shouting. '
                                        '{target} looks away before '
                                        'answering.'},
 'WW_B004_MENTOR_CONFLICT_09': {'guard': 'empty_return_with_plan',
                                'route': 'mentor_lesson_return',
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
                                'text': 'The pair return to camp carrying no '
                                        'prey but a much clearer plan for '
                                        'tomorrow.'},
 'WW_B004_MENTOR_CONFLICT_10': {'guard': 'completed_turn_after_misses',
                                'route': 'mentor_lesson_success',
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
                                'text': '{target} completes the turn at last. '
                                        '{actor} answers with a small, '
                                        'approving nod.'},
 'WW_B007_HARSH_TRAINING_01': {'guard': 'dusk_repeat_failure',
                               'route': 'mentor_lesson_press',
                               'speaker': 'actor',
                               'spoken': False,
                               'styles': ('clipped', 'ceremonial', 'restless'),
                               'text': '{target} misses the landing again. '
                                       '{actor} calls for one more attempt, '
                                       'though dusk has swallowed the training '
                                       'hollow.'},
 'WW_B007_HARSH_TRAINING_02': {'guard': 'whole_patrol_public_objection',
                               'route': 'mentor_lesson_public_objection',
                               'speaker': 'target',
                               'spoken': False,
                               'styles': ('blunt_affectionate',
                                          'guarded',
                                          'restless',
                                          'wry'),
                               'text': '"I can take correction," {target} '
                                       'snaps. "Did you have to make the whole '
                                       'patrol watch?"'},
 'WW_B007_HARSH_TRAINING_03': {'guard': 'injured_paw_hesitation',
                               'route': 'mentor_lesson_injured_command',
                               'speaker': 'actor',
                               'spoken': False,
                               'styles': ('clipped',
                                          'blunt_affectionate',
                                          'guarded'),
                               'text': '{target} hesitates before lifting '
                                       "their injured paw. {actor}'s next "
                                       'command makes the hesitation worse.'},
 'WW_B007_HARSH_TRAINING_04': {'guard': 'cleaner_turn_retried',
                               'route': 'mentor_lesson_demand',
                               'speaker': 'actor',
                               'spoken': False,
                               'styles': ('clipped',
                                          'ceremonial',
                                          'blunt_affectionate'),
                               'text': '{actor} demands a cleaner turn. '
                                       '{target} grumbles, then tries again '
                                       'with their tail held higher.'},
 'WW_B007_HARSH_TRAINING_05': {'guard': 'actual_witness_intervened',
                               'roles': {'third': 'target'},
                               'route': 'mentor_lesson_intervention',
                               'speaker': 'target',
                               'spoken': False,
                               'styles': ('blunt_affectionate',
                                          'guarded',
                                          'clipped',
                                          'ceremonial'),
                               'text': '"They heard you the first time," '
                                       '{third} tells {actor}. "Shouting '
                                       'doesn\'t sharpen their claws."'},
 'WW_B007_HARSH_TRAINING_06': {'guard': 'avoidance_after_silent_leader',
                               'route': 'mentor_lesson_pile_avoidance',
                               'speaker': 'target',
                               'spoken': False,
                               'styles': ('guarded', 'hesitant', 'clipped'),
                               'text': '{target} avoids {actor} at the '
                                       'freshkill pile. The leader has said '
                                       'nothing, but the training hollow has '
                                       'become a sore subject.'},
 'WW_B007_HARSH_TRAINING_07': {'guard': 'harsh_apology',
                               'route': 'mentor_lesson_apology',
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
                               'text': '"I was wrong to speak to you that '
                                       'way," {actor} says. {target} takes a '
                                       'moment before answering.'},
 'WW_B007_HARSH_TRAINING_08': {'guard': 'break_before_requested',
                               'route': 'mentor_lesson_break',
                               'speaker': 'actor',
                               'spoken': False,
                               'styles': ('gentle', 'guarded', 'ceremonial'),
                               'text': '{actor} calls a break before {target} '
                                       'asks for one. The apprentice notices, '
                                       'even if neither cat comments.'},
 'WW_B007_HARSH_TRAINING_09': {'guard': 'learning_boundary',
                               'route': 'mentor_lesson_boundary',
                               'speaker': 'target',
                               'spoken': False,
                               'styles': ('hesitant', 'guarded', 'gentle'),
                               'text': '"I want to learn," {target} says '
                                       'quietly. "I just don\'t think I can '
                                       'keep learning like this."'},
 'WW_B007_HARSH_TRAINING_10': {'guard': 'den_account_invitation',
                               'route': 'mentor_lesson_den_talk',
                               'speaker': 'actor',
                               'spoken': False,
                               'styles': ('gentle', 'guarded', 'ceremonial'),
                               'text': '{actor} waits outside the apprentice '
                                       'den. "Tell me what happened," they ask '
                                       '{target}, keeping their voice '
                                       'carefully even.'},
 'WW_B013_WARRIOR_ASSESSMENT_09': {'roles': {'apprentice': 'target',
                                             'mentor': 'actor'},
                                   'route': 'assessment_passed',
                                   'speaker': 'actor',
                                   'styles': ('ceremonial',
                                              'gentle',
                                              'boisterous',
                                              'blunt_affectionate',
                                              'restless'),
                                   'text': '{mentor} touches noses with '
                                           '{apprentice}. "I have nothing left '
                                           'to test. Let us tell the leader."'},
 'WW_B016_ASSESSMENTS_THAT_MEAN_SOMETHING_06': {'roles': {'apprentice': 'target',
                                                          'mentor': 'actor'},
                                                'route': 'assessment_failed',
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
                                                'text': '"You are not ready '
                                                        'yet," {mentor} says. '
                                                        '{apprentice} digs '
                                                        'claws into the moss, '
                                                        'then asks what to '
                                                        'practice next.'},
 'WW_B016_ASSESSMENTS_THAT_MEAN_SOMETHING_10': {'roles': {'apprentice': 'target',
                                                          'mentor': 'actor'},
                                                'route': 'assessment_passed',
                                                'speaker': 'actor',
                                                'styles': ('clipped',
                                                           'guarded',
                                                           'scholarly',
                                                           'hesitant',
                                                           'rambling',
                                                           'wry',
                                                           'storyteller'),
                                                'text': '"I will recommend '
                                                        'you," {mentor} says. '
                                                        '{apprentice} '
                                                        'straightens. "The '
                                                        'leader still has to '
                                                        'decide," the mentor '
                                                        'adds.'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_01': {'guard': 'retry_needed',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('clipped',),
                                        'text': '"Back to where you started. '
                                                'Again."'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_02': {'guard': 'rushed_turn',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('rambling',),
                                        'text': '“Your first step was good, '
                                                'but you rushed the turn. I’d '
                                                'like you to try it slowly '
                                                'before we add speed.”'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_03': {'guard': 'bramble_hit',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('wry',),
                                        'text': '“Well, the bramble certainly '
                                                'learned to fear you.”'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_04': {'guard': 'movement_known',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('ceremonial',),
                                        'text': '"You know the movement. Now '
                                                'take your time with it."'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_05': {'guard': 'together_offered',
                                        'route': 'mentor_lesson_together',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('gentle',),
                                        'text': '"Come back beside me. We\'ll '
                                                'try it together."'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_06': {'guard': 'choice_of_instruction',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('guarded',),
                                        'text': '“I saw where it went wrong. '
                                                'Do you want me to show you, '
                                                'or would you rather try once '
                                                'more?”'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_07': {'guard': 'almost_landed',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('boisterous',),
                                        'text': '“That was almost it! Come on, '
                                                'give it another go!”'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_08': {'guard': 'back_paws_first',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('scholarly',),
                                        'text': '“Your back paws moved before '
                                                'your shoulders. That threw '
                                                'off the leap.”'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_09': {'guard': 'hesitation_observed',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('hesitant',),
                                        'text': '“I think you can do it. I’m '
                                                'sorry if I’m making you '
                                                'nervous.”'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_10': {'guard': 'worry_heard_demo',
                                        'route': 'mentor_lesson_worry_demo',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('blunt_affectionate',),
                                        'text': '“Enough worrying. Watch my '
                                                'paws, then follow.”'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_11': {'guard': 'next_landing',
                                        'route': 'mentor_lesson_landing',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('storyteller',),
                                        'text': '"That leap is over. Show me '
                                                'where you mean to land on the '
                                                'next one."'},
 'WW_B026_APPRENTICE_MENTOR_TRUST_12': {'guard': 'daylight_retry',
                                        'route': 'mentor_lesson_correction',
                                        'speaker': 'actor',
                                        'spoken': True,
                                        'styles': ('restless',),
                                        'text': '“Again! We’ve still got '
                                                'daylight.”'},
 'WW_B028_MENTOR_REGRET_01': {'guard': 'pushed_after_warning',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('clipped',),
                              'text': '“I pushed too hard. I’m sorry.”'},
 'WW_B028_MENTOR_REGRET_02': {'guard': 'struggle_seen_continued',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('rambling',),
                              'text': '“I thought being strict would help you '
                                      'learn, but I could see you struggling, '
                                      'and I kept going. That was wrong.”'},
 'WW_B028_MENTOR_REGRET_03': {'guard': 'shouted_not_demonstrated',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('wry',),
                              'text': '"I could have shown you. I shouted '
                                      'instead. Clever of me. I\'m sorry."'},
 'WW_B028_MENTOR_REGRET_04': {'guard': 'bad_judgment',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('ceremonial',),
                              'text': '“My judgment failed you. I owe you an '
                                      'apology, not another order.”'},
 'WW_B028_MENTOR_REGRET_05': {'guard': 'fright_observed',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('gentle',),
                              'text': '“You looked frightened of me today. I '
                                      'never wanted that.”'},
 'WW_B028_MENTOR_REGRET_06': {'guard': 'own_frustration_disclosed',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('guarded',),
                              'text': '“I was angry with myself. You had no '
                                      'reason to carry it.”'},
 'WW_B028_MENTOR_REGRET_07': {'guard': 'bad_lesson',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('boisterous',),
                              'text': '"I made a fox-brained mess of that '
                                      'lesson. Me, not you."'},
 'WW_B028_MENTOR_REGRET_08': {'guard': 'ordinary_error_harsh_response',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('scholarly',),
                              'text': '“Your mistakes were ordinary. My '
                                      'response was not.”'},
 'WW_B028_MENTOR_REGRET_09': {'guard': 'stop_warning_acknowledged',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('hesitant',),
                              'text': '“I—well, I should have stopped. I knew '
                                      'that even then.”'},
 'WW_B028_MENTOR_REGRET_10': {'guard': 'cruel_pressure',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('blunt_affectionate',),
                              'text': '“I was cruel. I won’t dress it up.”'},
 'WW_B028_MENTOR_REGRET_11': {'guard': 'fear_memory_concern',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('storyteller',),
                              'text': '"I wanted you to remember the lesson. '
                                      "I'm afraid you'll remember being "
                                      'frightened of me instead."'},
 'WW_B028_MENTOR_REGRET_12': {'guard': 'departing_apology',
                              'route': 'mentor_lesson_apology',
                              'speaker': 'actor',
                              'spoken': True,
                              'styles': ('restless',),
                              'text': '“Wait. Before you go—I’m sorry for what '
                                      'I said.”'},
 'WW_B045_MENTOR_MUTUAL_TRUST_01': {'guard': 'trust_own_way',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_own_way',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('gentle',
                                               'ceremonial',
                                               'blunt_affectionate'),
                                    'text': '"Try it your way," {mentor} says. '
                                            '"I’ll be close if you need me."'},
 'WW_B045_MENTOR_MUTUAL_TRUST_02': {'guard': 'trust_why',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_why',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('scholarly',
                                               'guarded',
                                               'restless',
                                               'hesitant'),
                                    'text': '{apprentice} asks why the lesson '
                                            'matters. {mentor} explains '
                                            'instead of ordering them to '
                                            'repeat it.'},
 'WW_B045_MENTOR_MUTUAL_TRUST_03': {'guard': 'trust_wind_first',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_wind_first',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('gentle',
                                               'ceremonial',
                                               'blunt_affectionate',
                                               'wry'),
                                    'text': '"You noticed the wind before I '
                                            'did," {mentor} admits. The '
                                            'apprentice stands a little '
                                            'taller.'},
 'WW_B045_MENTOR_MUTUAL_TRUST_04': {'guard': 'trust_patrol_return',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_patrol_return',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('gentle',
                                               'ceremonial',
                                               'guarded'),
                                    'text': '{mentor} lets {apprentice} lead '
                                            'the final stretch of patrol, '
                                            'watching their choices without '
                                            'interrupting.'},
 'WW_B045_MENTOR_MUTUAL_TRUST_05': {'guard': 'trust_morning_reset',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_morning_reset',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('blunt_affectionate',
                                               'gentle',
                                               'guarded'),
                                    'text': '"I was too hard on you '
                                            'yesterday," {mentor} says. "We’ll '
                                            'begin again."'},
 'WW_B045_MENTOR_MUTUAL_TRUST_06': {'guard': 'trust_assessment_worry',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_assessment_worry',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('hesitant',
                                               'guarded',
                                               'ceremonial'),
                                    'text': '{apprentice} confesses they are '
                                            'frightened of failing the '
                                            'assessment. {mentor} listens '
                                            'before offering advice.'},
 'WW_B045_MENTOR_MUTUAL_TRUST_07': {'guard': 'trust_dusk_walk',
                                    'other_styles': {'actor': ('boisterous',
                                                               'wry',
                                                               'gentle',
                                                               'storyteller')},
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_dusk_walk',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('boisterous', 'wry', 'restless'),
                                    'text': 'The pair practice until the light '
                                            'fades, then spend the walk home '
                                            'arguing cheerfully about the best '
                                            'hunting route.'},
 'WW_B045_MENTOR_MUTUAL_TRUST_08': {'guard': 'trust_own_error',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_own_error',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('blunt_affectionate',
                                               'ceremonial',
                                               'gentle',
                                               'wry'),
                                    'text': '"You don\'t have to copy me when '
                                            'I get it wrong," {mentor} says. '
                                            '"I\'d rather you told me."'},
 'WW_B045_MENTOR_MUTUAL_TRUST_09': {'guard': 'trust_peer_offer',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_peer_offer',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('gentle',
                                               'ceremonial',
                                               'boisterous'),
                                    'text': '{apprentice} offers to help a '
                                            'younger cat practice. {mentor} '
                                            'watches from the edge of the '
                                            'clearing.'},
 'WW_B045_MENTOR_MUTUAL_TRUST_10': {'guard': 'trust_own_way',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_own_way',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('ceremonial',
                                               'guarded',
                                               'scholarly'),
                                    'text': '"I trust your judgment," {mentor} '
                                            'says. "That doesn’t mean I’ll '
                                            'stop asking questions."'},
 'WW_B046_MENTOR_MUTUAL_TRUST_01': {'guard': 'trust_failed_assessment_worry',
                                    'other_styles': {'actor': ('gentle',
                                                               'blunt_affectionate',
                                                               'ceremonial')},
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_assessment_worry',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('hesitant',
                                               'guarded',
                                               'clipped'),
                                    'text': '"I\'m frightened of failing '
                                            'again," {apprentice} admits. '
                                            '"Show me where you lose your '
                                            'nerve," {mentor} says. "We\'ll '
                                            'start there."'},
 'WW_B046_MENTOR_MUTUAL_TRUST_02': {'guard': 'trust_footing',
                                    'other_styles': {'actor': ('wry',
                                                               'boisterous',
                                                               'gentle')},
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_footing',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('blunt_affectionate',
                                               'ceremonial',
                                               'guarded'),
                                    'text': '"You were right about my '
                                            'footing," {apprentice} says. '
                                            '{mentor} blinks. "Could you say '
                                            'that again? I’d like to remember '
                                            'it."'},
 'WW_B046_MENTOR_MUTUAL_TRUST_03': {'guard': 'trust_confidence',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_confidence',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('hesitant',
                                               'guarded',
                                               'restless'),
                                    'text': '"Can I tell you something without '
                                            'getting another lecture?" '
                                            '{apprentice} asks. {mentor} nods '
                                            'and waits.'},
 'WW_B046_MENTOR_MUTUAL_TRUST_04': {'guard': 'trust_waited_retry',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_waited_retry',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('gentle',
                                               'ceremonial',
                                               'guarded'),
                                    'text': '{mentor} watches the apprentice '
                                            'attempt the same turn again. This '
                                            'time they wait until asked before '
                                            'offering advice.'},
 'WW_B046_MENTOR_MUTUAL_TRUST_05': {'guard': 'trust_lost_scent',
                                    'other_styles': {'actor': ('gentle',
                                                               'blunt_affectionate',
                                                               'wry')},
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_lost_scent',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('guarded',
                                               'hesitant',
                                               'blunt_affectionate'),
                                    'text': '"I lost the scent," {apprentice} '
                                            'admits. "Good," {mentor} says. '
                                            '"Now we know where to begin."'},
 'WW_B046_MENTOR_MUTUAL_TRUST_06': {'guard': 'trust_familiar_trail',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_familiar_trail',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('restless',
                                               'ceremonial',
                                               'guarded'),
                                    'text': '{apprentice} takes the lead along '
                                            'the familiar trail. {mentor} '
                                            'follows at a distance, ready to '
                                            'help but no longer directing '
                                            'every pawstep.'},
 'WW_B046_MENTOR_MUTUAL_TRUST_07': {'guard': 'trust_interrupt_objection',
                                    'other_styles': {'actor': ('gentle',
                                                               'blunt_affectionate',
                                                               'ceremonial')},
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_interrupt_objection',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('blunt_affectionate',
                                               'guarded',
                                               'restless'),
                                    'text': '"You keep correcting me before I '
                                            'finish," {apprentice} says. '
                                            '{mentor} takes a breath. "You’re '
                                            'right. Show me the whole move."'},
 'WW_B046_MENTOR_MUTUAL_TRUST_08': {'guard': 'trust_wind_first',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_wind_first',
                                    'speaker': 'actor',
                                    'spoken': False,
                                    'styles': ('wry',
                                               'gentle',
                                               'ceremonial',
                                               'blunt_affectionate'),
                                    'text': '"You spotted the wind change '
                                            'before I did," {mentor} says. '
                                            '{apprentice} straightens, trying '
                                            'not to look too pleased.'},
 'WW_B046_MENTOR_MUTUAL_TRUST_09': {'guard': 'trust_stream',
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_stream',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('gentle',
                                               'guarded',
                                               'hesitant',
                                               'storyteller'),
                                    'text': 'They sit beside the stream after '
                                            'training. {apprentice} speaks of '
                                            'home while {mentor} listens '
                                            'without interrupting.'},
 'WW_B046_MENTOR_MUTUAL_TRUST_10': {'guard': 'trust_privacy',
                                    'other_styles': {'actor': ('gentle',
                                                               'ceremonial',
                                                               'blunt_affectionate')},
                                    'roles': {'apprentice': 'target',
                                              'mentor': 'actor'},
                                    'route': 'mentor_lesson_trust_privacy',
                                    'speaker': 'target',
                                    'spoken': False,
                                    'styles': ('hesitant',
                                               'guarded',
                                               'ceremonial'),
                                    'text': '"If I make a mistake, will you '
                                            'tell the whole Clan?" '
                                            '{apprentice} asks. "I\'ll speak '
                                            'to you first," {mentor} replies. '
                                            '"We can work out who else needs '
                                            'to know."'}}
