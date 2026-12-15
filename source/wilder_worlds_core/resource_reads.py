from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
import sys
import os.path
import pickle

_CLUSTERS = ContextVar("ww_action_cluster_reads", default=None)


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
