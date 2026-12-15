
from copy import deepcopy
from functools import wraps
from html import escape
import re
from urllib.parse import quote, unquote

from wilder_worlds_core import clan_wars
from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups
from wilder_worlds_core.hearing_jurisdiction import current_group


WAR = re.compile(r'(?<!\w)w_c(?P<suffix>Clanners|Clanner|Clan)?(?!\w)')
TOKEN = re.compile(r'(?<!\w)(?:[a-z]_c(?::\d+)?)(?=Clan|[^\w:]|$)')
TAG = re.compile(r'\{[^{}]*\}|<[^>]*>')
MARKER = re.compile(r'\ue000WW(\d+)([SE])\ue001')


def group_by_id(game, identifier):
    if identifier is None:
        return None
    if str(identifier) == FOUNDING_GROUP:
        return game.clan
    matches = [g for g in getattr(game.clan, 'all_other_clans', ())
               if getattr(g, 'group_ID', None) is not None
               and str(g.group_ID) == str(identifier)]
    return matches[0] if len(matches) == 1 else None


def active_enemy(game, player=None):
    world = game.clan
    player = player if player is not None else getattr(world, 'your_cat', None)
    group = current_group(player, world) if player is not None else FOUNDING_GROUP
    war = clan_wars.active(world, group)
    return group_by_id(game, war.opponent) if war is not None else None


def other_clan_choice(game, neighbors):
    from random import choice
    world = game.clan
    group = current_group(getattr(world, 'your_cat', None), world)
    player = getattr(world, 'your_cat', None)
    if group is None and player is not None and player.dead:
        previous = player.status.get_last_living_group()
        previous = str(previous) if previous is not None else None
        if previous in groups(world):
            group = previous
    if group not in (None, FOUNDING_GROUP):
        neighbors = [clan for key, clan in groups(world).items() if key != group]
    return choice(neighbors) if neighbors else None


def text_values(block):
    for key, value in block.items():
        if isinstance(value, list) and key not in {'tags', 'season', 'biome', 'camp', 'relationships'}:
            yield from (text for text in value if isinstance(text, str))
        elif key.endswith('_choices') and isinstance(value, dict):
            yield from (row['text'] for row in value.values()
                        if isinstance(row, dict) and isinstance(row.get('text'), str))


def prepare_dialogue(data, game, war_keys=(), *, player=None):
    enemy = active_enemy(game, player)
    result = {}
    for key, block in data.items():
        needs_war = (key in war_keys or block.get('_ww_requires_active_war') is True
                     or any(WAR.search(text) for text in text_values(block)))
        if not needs_war:
            result[key] = block
        elif enemy is not None:
            revised = deepcopy(block)
            revised['_ww_requires_active_war'] = True
            revised['_ww_enemy_group_id'] = FOUNDING_GROUP if enemy is game.clan else str(enemy.group_ID)
            result[key] = revised
    return result


def install_selection(owner, game):
    if getattr(owner, '_ww_integrity_selection', False):
        return
    native_load, native_choose = owner.load_texts, owner.choose_dialogue

    @wraps(native_load)
    def load(self):
        data = native_load(self)
        war_keys = ()
        if getattr(game.clan, 'focus', None) == 'war':
            from scripts.game_structure.localization import load_lang_resource
            war_keys = load_lang_resource('lifegen_talk/focuses/war.json').keys()
        return prepare_dialogue(data, game, war_keys, player=self.you)

    @wraps(native_choose)
    def choose(self, possible_dialogue, flirt=False):
        prepared = prepare_dialogue(possible_dialogue, game, player=self.you)
        key, block = native_choose(self, prepared, flirt)


        if key in prepared and prepared[key].get('_ww_requires_active_war') is True:
            block = prepared[key]
        return key, block

    owner.load_texts, owner.choose_dialogue = load, choose
    owner._ww_integrity_selection = True


def mark_mentions(template, participants):

    spans = [(m.start(), m.end()) for m in TAG.finditer(template)]
    mentions = []

    def replace(match):
        if any(start <= match.start() < end for start, end in spans):
            return match[0]
        cat = participants.get(match[0])
        if cat is None or not hasattr(cat, 'ID'):
            return match[0]
        index = len(mentions)
        mentions.append(str(cat.ID))
        return f'\ue000WW{index}S\ue001{match[0]}\ue000WW{index}E\ue001'

    return TOKEN.sub(replace, template), mentions


def unmark_mentions(formatted, mentions):
    plain, linked, position = [], [], 0
    allowed = set()
    for match in re.finditer(r'\ue000WW(\d+)S\ue001(.*?)\ue000WW\1E\ue001', str(formatted), re.S):
        index = int(match[1])
        prefix = str(formatted)[position:match.start()]
        plain.extend((prefix, match[2]))
        linked.append(prefix)
        if index < len(mentions):
            identifier = mentions[index]
            linked.append('<a href="cat://' + quote(identifier, safe='') + '">' + escape(match[2]) + '</a>')
            allowed.add(identifier)
        else:
            linked.append(match[2])
        position = match.end()
    plain.append(str(formatted)[position:])
    linked.append(str(formatted)[position:])

    return MARKER.sub('', ''.join(plain)), MARKER.sub('', ''.join(linked)), allowed


def resolve_war_text(screen, text, game):
    if not WAR.search(text):
        return text
    block = getattr(screen, 'chosen_text_value', {})
    enemy = group_by_id(game, block.get('_ww_enemy_group_id'))
    if enemy is None:

        label = 'the opposing Clan'
    else:
        label = str(getattr(enemy, 'displayname', None) or enemy.name)
        if not label.endswith('Clan'):
            label += 'Clan'
    def substitute(match):
        suffix = match['suffix']
        value = label + ('ners' if suffix == 'Clanners' else 'ner' if suffix == 'Clanner' else '')
        return escape(value)
    return WAR.sub(substitute, text)


def follow_link(screen, event, cats):
    import pygame_gui
    if (event.type != pygame_gui.UI_TEXT_BOX_LINK_CLICKED
            or getattr(event, 'ui_element', None) is not getattr(screen, 'dialogue_box', None)):
        return False
    target = getattr(event, 'link_target', '')
    if not isinstance(target, str) or not target.startswith('cat://'):
        return False
    identifier = unquote(target[6:])
    if identifier not in getattr(screen, '_ww_visible_links', set()):
        return True
    cat = cats.get(identifier)
    if cat is None or getattr(cat, 'faded', False):
        from scripts.game_structure import game
        from .dialogue_shunning_binding import follow_faded
        follow_faded(screen, identifier, game)
        return True
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.screens.enums import GameScreen
    switch_set_value(Switch.cat, cat.ID)
    screen.change_screen(GameScreen.PROFILE)
    return True


def install_screen(owner, game):
    if getattr(owner, '_ww_integrity_screen', False):
        return
    native_begin, native_text = owner.screen_switches, owner.adjust_text
    native_event = owner.handle_event
    native_exit = owner.exit_screen

    @wraps(native_begin)
    def begin(self, *args, **kwargs):
        from .dialogue_shunning_binding import close_faded
        close_faded(self)
        self._ww_reference_lines = {}
        self._ww_visible_links = set()
        return native_begin(self, *args, **kwargs)

    @wraps(native_text)
    def text(self, template):
        from scripts.cat.cats import Cat
        from .dialogue_shunning_binding import reference
        participants = dict(self.cat_dict)
        participants.update(y_c=game.clan.your_cat, t_c=self.the_cat)

        participants = {key: cat for key, cat in participants.items()
                        if cat is not None and (Cat.all_cats.get(str(cat.ID)) is cat or reference(self,cat,game))}
        template = resolve_war_text(self, template, game)
        marked, mentions = mark_mentions(template, participants)
        before = getattr(self, 'other_clan', None)
        enemy = group_by_id(game, getattr(self, 'chosen_text_value', {}).get('_ww_enemy_group_id'))
        if enemy is not None:
            self.other_clan = str(getattr(enemy, 'displayname', None) or enemy.name).removesuffix('Clan')
            from i18n import t
            self.other_clan = t('general.clan', name=self.other_clan)
        try:
            formatted = native_text(self, marked)
        finally:
            self.other_clan = before
        plain, linked, allowed = unmark_mentions(formatted, mentions)
        if not hasattr(self, '_ww_reference_lines'):
            self._ww_reference_lines = {}
        self._ww_reference_lines[plain] = (linked, allowed)
        if '|' in plain:


            body = linked.rsplit('|', 1)[-1]
            visible_ids = {unquote(value) for value in re.findall(r'href="cat://([^"<>]+)"', body)}
            self._ww_reference_lines[plain.rsplit('|', 1)[-1]] = (body, allowed & visible_ids)
        return plain

    def frame_text(self, frame):
        self._ww_visible_links = set()
        if self.text_index >= len(self.text_frames):
            return frame
        frames = self.text_frames[self.text_index]
        if frames and self.frame_index >= len(frames) - 1:
            linked, allowed = self._ww_reference_lines.get(frame, (frame, set()))
            self._ww_visible_links = allowed
            return linked
        return frame

    @wraps(native_event)
    def event(self, value):
        from scripts.cat.cats import Cat
        if follow_link(self, value, Cat.all_cats):
            return
        return native_event(self, value)

    @wraps(native_exit)
    def leave(self, *args, **kwargs):
        from .dialogue_shunning_binding import close_faded
        close_faded(self)
        return native_exit(self, *args, **kwargs)

    owner.screen_switches, owner.adjust_text = begin, text
    owner.dialogue_frame_text, owner.handle_event = frame_text, event
    owner.exit_screen = leave
    owner._ww_integrity_screen = True
