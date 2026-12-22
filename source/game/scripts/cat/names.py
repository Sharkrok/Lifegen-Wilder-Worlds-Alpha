"""
Module that handles the name generation for all cats.
"""
import os
import random
import ujson
from scripts.game_structure import constants
from scripts.cat.enums import CatRank, CatGroup, CatAge
from scripts.housekeeping.datadir import get_save_dir

class Name:
    """
    Stores & handles name generation.
    """
    if os.path.exists('resources/dicts/names/names.json'):
        with open('resources/dicts/names/names.json', encoding='utf-8') as read_file:
            names_dict = ujson.loads(read_file.read())
        if os.path.exists(get_save_dir() + '/prefixlist.txt'):
            with open(str(get_save_dir() + '/prefixlist.txt'), 'r', encoding='utf-8') as read_file:
                name_list = read_file.read()
                if_names = len(name_list)
            if if_names > 0:
                new_names = name_list.split('\n')
                for new_name in new_names:
                    if new_name != '':
                        if new_name.startswith('-'):
                            while new_name[1:] in names_dict['normal_prefixes']:
                                names_dict['normal_prefixes'].remove(new_name[1:])
                        else:
                            names_dict['normal_prefixes'].append(new_name)
        if os.path.exists(get_save_dir() + '/suffixlist.txt'):
            with open(str(get_save_dir() + '/suffixlist.txt'), 'r', encoding='utf-8') as read_file:
                name_list = read_file.read()
                if_names = len(name_list)
            if if_names > 0:
                new_names = name_list.split('\n')
                for new_name in new_names:
                    if new_name != '':
                        if new_name.startswith('-'):
                            while new_name[1:] in names_dict['normal_suffixes']:
                                names_dict['normal_suffixes'].remove(new_name[1:])
                        else:
                            names_dict['normal_suffixes'].append(new_name)
        if os.path.exists(get_save_dir() + '/specialsuffixes.txt'):
            with open(str(get_save_dir() + '/specialsuffixes.txt'), 'r', encoding='utf-8') as read_file:
                name_list = read_file.read()
                if_names = len(name_list)
            if if_names > 0:
                new_names = name_list.split('\n')
                for new_name in new_names:
                    if new_name != '':
                        if new_name.startswith('-'):
                            del names_dict['special_suffixes'][new_name[1:]]
                        elif ':' in new_name:
                            _tmp = new_name.split(':')
                            names_dict['special_suffixes'][_tmp[0]] = _tmp[1]

    def __init__(self, prefix=None, suffix=None, biome=None, specsuffix_hidden=False, load_existing_name=False, cat=None):
        self.prefix = prefix
        self.suffix = suffix
        self.specsuffix_hidden = specsuffix_hidden
        self.cat = cat
        try:
            color = cat.pelt.colour
            eyes = cat.pelt.eye_colour
            pelt = cat.pelt.name
            tortie_pattern = cat.pelt.tortie_pattern
        except AttributeError:
            color = None
            eyes = None
            pelt = None
            tortie_pattern = None
        # Set prefix
        if prefix is None:
            self.give_prefix(eyes, color, biome)
        # needed for random dice when we're changing the Prefix
        # Set suffix
        if suffix is None:
            # needed for random dice when we're changing the Prefix
            # Prevent triple letter names from joining prefix and suffix from occurring (ex. Beeeye)
            self.give_suffix(pelt, biome, tortie_pattern)

    def __str__(self):
        return self.__repr__()

    # Generate possible prefix
    def give_prefix(self, eyes, colour, biome):
        """Generate possible prefix."""
        recent = getattr(globals().get('names'), 'prefix_history', None)
        # decided in constants.CONFIG: cat_name_controls
        if constants.CONFIG['cat_name_controls']['always_name_after_appearance']:
            named_after_appearance = True
        else:
            named_after_appearance = not random.getrandbits(2)  # Chance for True is '1/4'
        named_after_biome_ = not random.getrandbits(3)  # chance for True is 1/8
        # Add possible prefix categories to list.
        possible_prefix_categories = []
        if eyes in self.names_dict['eye_prefixes'] and constants.CONFIG['cat_name_controls']['allow_eye_names']:
            possible_prefix_categories.append(self.names_dict['eye_prefixes'][eyes])
        if colour in self.names_dict['colour_prefixes']:
            possible_prefix_categories.append(self.names_dict['colour_prefixes'][colour])
        if biome is not None and biome in self.names_dict['biome_prefixes']:
            possible_prefix_categories.append(self.names_dict['biome_prefixes'][biome])
        # Choose appearance-based prefix if possible and named_after_appearance because True.
        if named_after_appearance and possible_prefix_categories and (not named_after_biome_) or (named_after_biome_ and possible_prefix_categories):
            prefix_category = random.choice(possible_prefix_categories)
            self.prefix = _ww_name_generation.choose_prefix(self, prefix_category, random.choice, recent)
        else:
            # This thing prevents any prefix duplications from happening.
            # Try statement stops this form running when initializing.
            # do this recursively until a name that isn't on the history list.
            # Set the maximin length to 8 just to be sure
            # removing at zero so the oldest gets removed
            self.prefix = _ww_name_generation.choose_prefix(self, self.names_dict['normal_prefixes'], random.choice, recent)

    # Generate possible suffix
    def give_suffix(self, pelt, biome, tortie_pattern):
        """Generate possible suffix."""
        if pelt is None or pelt == 'SingleColour':
            self.suffix = _ww_name_generation.choose_suffix(self, self.names_dict['normal_suffixes'], random.choice)
        else:
            named_after_pelt = not random.getrandbits(2)  # Chance for True is '1/8'.
            named_after_biome = not random.getrandbits(3)  # 1/8
            # Pelt name only gets used if there's an associated suffix.
            if named_after_pelt:
                if pelt in ('Tortie', 'Calico') and tortie_pattern in self.names_dict['tortie_pelt_suffixes']:
                    self.suffix = _ww_name_generation.choose_suffix(self, self.names_dict['tortie_pelt_suffixes'][tortie_pattern], random.choice)
                elif pelt in self.names_dict['pelt_suffixes']:
                    self.suffix = _ww_name_generation.choose_suffix(self, self.names_dict['pelt_suffixes'][pelt], random.choice)
                else:
                    self.suffix = _ww_name_generation.choose_suffix(self, self.names_dict['normal_suffixes'], random.choice)
            elif named_after_biome:
                if biome in self.names_dict['biome_suffixes']:
                    self.suffix = _ww_name_generation.choose_suffix(self, self.names_dict['biome_suffixes'][biome], random.choice)
                else:
                    self.suffix = _ww_name_generation.choose_suffix(self, self.names_dict['normal_suffixes'], random.choice)
            else:
                self.suffix = _ww_name_generation.choose_suffix(self, self.names_dict['normal_suffixes'], random.choice)

    def get_specsuffix_name(self, rank: CatRank=CatRank.LEADER):
        """
        Return the cat's name with the appropriate special suffix. If no specsuffix is given for that rank, returns
        default prefix + suffix. If specsuffix_hidden is true, return default prefix + suffix.
        :param rank: CatRank matching
        :return: Cat's name string
        """
        if rank in self.names_dict['special_suffixes'] and (not self.specsuffix_hidden):
            return self.prefix + self.names_dict['special_suffixes'][rank]
        return self.prefix + self.suffix

    def __repr__(self):
        # Handles predefined suffixes (such as newborns being kit),
        # then suffixes based on ages (fixes #2004, just trust me)
        # Handles suffix assignment with outside cats
        if self.cat.status.is_lost(CatGroup.PLAYER_CLAN_ID) and (not self.cat.status.is_former_clancat) and self.suffix:
            # these are cats who were born to a parent who'd been lost frm their clan, and who's parent decided to keep with traditional naming
            age_to_rank = {CatAge.NEWBORN: CatRank.NEWBORN, CatAge.KITTEN: CatRank.KITTEN, CatAge.ADOLESCENT: CatRank.APPRENTICE}
            if self.cat.age in age_to_rank:
                rank = age_to_rank[self.cat.age]
                return self.prefix + self.names_dict['special_suffixes'][rank]
            else:
                return self.prefix + self.suffix
        if self.cat.status.is_former_clancat:
            old_rank = self.cat.status.find_prior_clan_rank()
            if old_rank in self.names_dict['special_suffixes'] and (not self.specsuffix_hidden):
                return self.prefix + self.names_dict['special_suffixes'][old_rank]
        if self.cat.status.rank in self.names_dict['special_suffixes'] and (not self.specsuffix_hidden):
            return self.prefix + self.names_dict['special_suffixes'][self.cat.status.rank]
        if constants.CONFIG['fun']['april_fools']:
            return f'{self.prefix}egg'
        return self.prefix + self.suffix
from wilder_worlds_core import name_generation as _ww_name_generation
from wilder_worlds_core.saved_names import expand as _ww_extend_names
_ww_extend_names(Name.names_dict)
names = Name()
names.prefix_history = []

from wilder_worlds_core.specialist_roles import install_names as _ww_install_retraining_names
_ww_install_retraining_names(Name)

# Original LifeGen notes for source that has since changed.
# Prevent double animal names (ex. Spiderfalcon)
# Prevent the inappropriate names
# Prevent double names (ex. Iceice)
# Prevent suffixes containing the prefix (ex. Butterflyfly)
# check if random die was for prefix
# prevent infinite recursion
