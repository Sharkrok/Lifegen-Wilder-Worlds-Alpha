"""Passive retention of unrecognized root save fields; no optional imports or hooks.

Recognized fields remain owned by their native/Core codecs, including fields
that those codecs intentionally omit after clearing. The field inventory belongs
to the supported native schema and must be updated alongside new save adapters.
"""
from copy import deepcopy

KNOWN = {
    'cat': frozenset(('ID', 'accessory', 'adoptive_parents', 'backstory', 'backstory_str', 'birth_cooldown', 'compassion', 'connected_dialogue', 'courage', 'current_apprentice', 'dark_forest_affinity', 'dead', 'dead_for', 'dead_moons', 'df', 'df_apprentices', 'df_join_moon', 'df_mentor', 'df_patrols', 'did_activity', 'died_by', 'driven_out', 'empathy', 'exiled', 'experience', 'eye_colour', 'eye_colour2', 'facets', 'faded_offspring', 'faith', 'favourite', 'flirted', 'forgiven', 'former_apprentices', 'former_mentor', 'gender', 'gender_align', 'graduated_df', 'insulted', 'intelligence', 'inventory', 'joined_df', 'lock_faith', 'mate', 'mentor', 'mentor_influence', 'moons', 'name_prefix', 'name_suffix', 'no_faith', 'no_kits', 'no_mates', 'no_retire', 'old_status', 'opacity', 'outside', 'paralyzed', 'parent1', 'parent2', 'patrol_with_mentor', 'pattern', 'pelt_color', 'pelt_length', 'pelt_name', 'points', 'prevent_fading', 'previous_mates', 'pronouns', 'revealed', 'reverse', 'revives', 'scar_event', 'scars', 'shunned', 'skill', 'skill_dict', 'skin', 'specialty', 'specialty2', 'specsuffix_hidden', 'spirit_adolescent', 'spirit_adult', 'spirit_elder', 'spirit_kitten', 'sprite_adolescent', 'sprite_adult', 'sprite_kitten', 'sprite_newborn', 'sprite_para_adult', 'sprite_senior', 'starclan_affinity', 'status', 'talked_to', 'tint', 'tortie_base', 'tortie_color', 'tortie_marking', 'tortie_pattern', 'trait', 'vitiligo', 'w_done', 'white_patches', 'white_patches_tint', 'ww_quarter_moon_age', 'ww_unavailable_cosmetics', 'ww_weekly_birth_cooldown', 'ww_weekly_narrative', 'ww_weekly_reward_carry')),
    'clan': frozenset(('_ww_campaign_checkpoint', 'achievements', 'affair', 'biome', 'camp_bg', 'clan_age', 'clan_cats', 'clan_symbol', 'clanage', 'clanname', 'clans_in_focus', 'cruel_cards', 'custom_pronouns', 'dated_cats', 'dead_cats_to_grieve', 'demon', 'deputy', 'deputy_predecessors', 'disaster', 'disaster_moon', 'displayname', 'exile_return', 'faded_cats', 'focus', 'focus_cat', 'focus_moons', 'following_starclan', 'gamemode', 'grief_to_assign', 'household_bg', 'instructor', 'just_died', 'last_focus_change', 'leader', 'leader_lives', 'leader_predecessors', 'loner_group_bg', 'med_cat', 'med_cat_number', 'med_cat_predecessors', 'mediated', 'murdered', 'no_group_bg', 'other_clan_chosen_symbol', 'other_clan_temperament', 'other_clans', 'other_clans_names', 'other_clans_relations', 'patrolled_cats', 'reputation', 'rogue_group_bg', 'source_build', 'starting_season', 'talks', 'temperament', 'told_story', 'used_group_IDs', 'version_commit', 'version_name', 'war', 'ww_quarter_moon_clock', 'ww_turn_action_budgets', 'ww_weekly_narrative_world', 'ww_weekly_player_flavor', 'ww_weekly_reward_carry', 'your_cat')),
    'history': frozenset(('afterlife_acceptance', 'app_ceremony', 'beginning', 'died_by', 'lead_ceremony', 'mentor_influence', 'murder', 'possible_history', 'scar_events', 'wrong_placement')),
    'skills': frozenset(('hidden', 'primary', 'secondary')),
}

ATTRIBUTES={'cat':'_ww_preserved_unknown_cat_fields','clan':'_ww_preserved_unknown_clan_fields','history':'_ww_preserved_unknown_history_fields','skills':'_ww_preserved_unknown_skill_fields'}

def _scope(scope):
    if scope not in KNOWN:raise ValueError('Unsupported saved-record scope.')
    return KNOWN[scope],ATTRIBUTES[scope]

def capture(owner,data,scope):
    known,attribute=_scope(scope)
    if not isinstance(data,dict) or any(not isinstance(key,str) for key in data):
        raise ValueError('Saved records must have named fields.')
    retained={key:deepcopy(value) for key,value in data.items() if key not in known}
    setattr(owner,attribute,retained)

def captured_keys(owner,scope):
    known,attribute=_scope(scope);value=getattr(owner,attribute,{})
    if not isinstance(value,dict) or any(not isinstance(key,str) for key in value):
        raise ValueError('The retained saved-record data needs review.')
    return frozenset(key for key in value if key not in known)

def saved(owner,data,scope):
    known,attribute=_scope(scope)
    if not isinstance(data,dict):raise ValueError('The native saved record must be a mapping.')
    keys=captured_keys(owner,scope);retained=getattr(owner,attribute,{})
    # Native Clan saving uses this mapping in place and ignores its return.
    for key in keys:
        if key not in data:data[key]=deepcopy(retained[key])
    return data
