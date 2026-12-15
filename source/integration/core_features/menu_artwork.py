
import json
import os
from pathlib import Path
import random
import tempfile
import time

COLLECTIONS = (('polish', 'Polish Covers'), ('lifegen', 'LifeGen artwork'))
UPSTREAM_MENUS = ('.feather.brain..png', '.feather.brain.2.png', 'anvil.png', 'artistictrashpanda.png', 'bandit_wcue.png', 'catpaw616.png', 'catskeepmealive.png', 'crystalclear_emma.jpg', 'freakyyyyyfrost.png', 'hexamoron.png', 'iirxkatrii.png', 'maracutz.jpg', 'mightyguncat.png', 'natamalchance.png', 'omniscient_lynx.jpg', 'orvidfanatic.jpg', 'smightyguncat.png', 'spiral_kitty.png', 'spiral_kitty2.png', 'st.rmii.png', 'sxns_the_skeleton.png', 'sxns_the_skeleton2.png', 'thainalan.png', 'thatonesleepychild.png')
POLISH_EXCLUDED = ('brook_official_Cover-006-0.png', 'brook_official_Cover-101-0.png',
 'brook_official_Cover-103-0.png', 'brook_official_Cover-104-0.png',
 'brook_official_Cover-032-0.png', 'brook_official_Cover-033-0.png',
 'brook_official_Cover-140-0.png', 'brook_official_Cover-143-0.png',
 'brook_official_Cover-145-0.png', 'brook_official_Cover-136-0.png')


def preference_path():
    from scripts.housekeeping.datadir import get_data_dir
    return Path(get_data_dir()) / 'wilder-worlds' / 'menu-artwork.json'


def normalize(enabled):
    if not isinstance(enabled, (list, tuple, set)):
        return ('polish',)
    result = tuple(key for key, _ in COLLECTIONS if key in enabled)
    return result or ('polish',)


def load_preferences(path=None):
    try:
        data = json.loads((Path(path) if path is not None else preference_path()).read_text(encoding='utf-8'))
        return normalize(data.get('enabled')) if isinstance(data, dict) else ('polish',)
    except (OSError, ValueError, TypeError):
        return ('polish',)


def save_preferences(enabled, path=None):
    target = Path(path) if path is not None else preference_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.menu-artwork-', suffix='.tmp', dir=target.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump({'schema': 1, 'enabled': list(normalize(enabled))}, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def eligible_names(files, enabled):
    enabled = normalize(enabled)
    return sorted(name for name in files if
        ('polish' in enabled and name.startswith(('brook_official_Cover-', 'brook_official_Polish-'))
         and name.endswith('.png') and name not in POLISH_EXCLUDED)
        or ('lifegen' in enabled and name in UPSTREAM_MENUS))


def installed_collections(files):
    return tuple(key for key, _ in COLLECTIONS if eligible_names(files, (key,)))


def active_collections(files, enabled):
    installed = installed_collections(files)
    selected = tuple(key for key in installed if key in normalize(enabled))
    return selected or installed


def choose_menu(self, folder_path):
    enabled = getattr(self, '_ww_menu_collections', None)
    if enabled is None:
        enabled = self._ww_menu_collections = load_preferences()
    listing = os.listdir(folder_path)
    enabled = active_collections(listing, enabled)
    files = eligible_names(listing, enabled)
    if not files:
        files = sorted(name for name in listing if name in UPSTREAM_MENUS)
    if not files:
        self.brook_menu_bag = []
        self.brook_menu_current = None
        self.brook_menu_next = float('inf')
        return 'resources/images/menu.png'
    key = (enabled, tuple(files))
    bag = [name for name in getattr(self, 'brook_menu_bag', []) if name in files]
    if getattr(self, '_ww_menu_bag_key', None) != key:
        bag = []
    if not bag:
        bag = list(files)
        random.shuffle(bag)
        if len(bag) > 1 and bag[-1] == getattr(self, 'brook_menu_current', None):
            bag[0], bag[-1] = bag[-1], bag[0]
    selected = bag.pop()
    self.brook_menu_bag = bag
    self.brook_menu_current = selected
    self._ww_menu_bag_key = key
    self.brook_menu_next = time.monotonic() + 12
    return 'resources/menus/' + selected


def install(owner):
    from .menu_artwork_ui import install as install_ui
    install_ui(owner)
