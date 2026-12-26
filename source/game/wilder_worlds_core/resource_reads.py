from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache, wraps
import sys
import os.path
import pickle

_CLUSTERS = ContextVar("ww_action_cluster_reads", default=None)


_PATROL_SOURCES = ContextVar("ww_patrol_sources", default=None)


@contextmanager
def patrol_sources():
    files = {}
    token = _PATROL_SOURCES.set(files)
    try:
        yield files
    finally:
        _PATROL_SOURCES.reset(token)


def file_stamp(path):
    try:
        info = os.stat(path)
    except OSError:
        return None
    return info.st_ino, info.st_size, info.st_mtime_ns


@contextmanager
def scope():
    if _CLUSTERS.get() is not None:
        yield
        return
    token = _CLUSTERS.set({})
    try:
        yield
    finally:
        _CLUSTERS.reset(token)


def home_sites():
    """Read-only site lookups share the current action's snapshot."""
    cache = _CLUSTERS.get()
    if cache is not None:
        return cache.setdefault(("home_sites",), {})


def install():
    lifegen_utility = sys.modules.get("scripts.lifegen_utility")
    native = getattr(lifegen_utility, "get_cluster", None)
    if native is not None and not getattr(native, "_ww_action_cluster_reads", False):
        _install_cluster(native)
    localization = sys.modules.get("scripts.game_structure.localization")
    native = getattr(localization, "load_lang_resource", None)
    if native is not None and not getattr(native, "_ww_action_language_reads", False):
        _install_language(localization, native)
    translations = sys.modules.get("i18n.resource_loader")
    native = getattr(translations, "load_resource", None)
    if native is not None and not getattr(
        native, "_ww_action_translation_reads", False
    ):
        _install_translations(translations, native)


def _replace(native, wrapped):
    for name, module in tuple(sys.modules.items()):
        if module is not None and name.startswith(
            ("scripts.", "integration.", "expansions.", "wilder_worlds_core.")
        ):
            for key, value in tuple(vars(module).items()):
                if value is native:
                    setattr(module, key, wrapped)


def _install_cluster(native):
    @wraps(native)
    def cluster(trait):
        cache = _CLUSTERS.get()
        if cache is None:
            return native(trait)
        try:
            hash(trait)
        except TypeError:
            return native(trait)
        key = ("cluster", trait)
        if key not in cache:
            cache[key] = native(trait)
        return cache[key]

    cluster._ww_action_cluster_reads = True
    _replace(native, cluster)


def _install_language(localization, native):
    # Many cats draw from the same few files every week. Keep the serialized
    # templates so each cat still gets its own lists to extend and filter.
    @lru_cache(maxsize=48)
    def thoughts(key, stamp, location, root_directory):
        return pickle.dumps(native(location, root_directory=root_directory), protocol=5)

    @wraps(native)
    def language(location, *, root_directory=None):
        cache = _CLUSTERS.get()
        if cache is None:
            return native(location, root_directory=root_directory)
        config = localization.i18n.config
        root = os.path.abspath(
            root_directory
            if root_directory is not None
            else os.path.join("resources", "lang")
        )
        key = (
            "language",
            root,
            os.path.normpath(location).lstrip("\\/"),
            str(config.get("locale")),
            str(config.get("fallback")),
        )
        if key in cache:
            return pickle.loads(cache[key])
        if key[2].startswith("thoughts" + os.sep) and key[2].endswith(".json"):
            path = os.path.join(root, key[3], key[2].replace("{lang}", key[3]))
            stamp = file_stamp(path)
            if stamp is not None:
                cache[key] = thoughts(key, stamp, location, root_directory)
                return pickle.loads(cache[key])
        sources = _PATROL_SOURCES.get()
        if sources is not None and location.startswith("patrols/"):
            # A missing translation can fall back to another file. Let the
            # normal loader pick it again next week if that happens.
            path = os.path.join(root, key[3], key[2].replace("{lang}", key[3]))
            sources[path] = file_stamp(path)
        value = native(location, root_directory=root_directory)
        cache[key] = pickle.dumps(value, protocol=5)
        return value

    language._ww_action_language_reads = True
    _replace(native, language)


def _install_translations(module, native):
    @wraps(native)
    def resource(filename, *args, **kwargs):
        cache = _CLUSTERS.get()
        if cache is None or os.path.splitext(filename)[1].lower() not in (
            ".json",
            ".yaml",
            ".yml",
        ):
            return native(filename, *args, **kwargs)
        key = (
            "translation",
            os.path.abspath(filename),
            pickle.dumps((args, kwargs), protocol=5),
            str(module.config.get("encoding")),
            tuple(
                (extension, id(loader)) for extension, loader in module.loaders.items()
            ),
        )
        if key in cache:
            return pickle.loads(cache[key])
        value = native(filename, *args, **kwargs)
        cache[key] = pickle.dumps(value, protocol=5)
        return value

    resource._ww_action_translation_reads = True
    module.load_resource = resource
