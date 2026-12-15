"""Keep native extension loading usable in deeply nested Windows folders."""
from copy import copy
from functools import wraps
from importlib.machinery import ExtensionFileLoader
import ntpath
import os


def extended_path(path):
    if not isinstance(path, str) or path.startswith(('\\\\?\\', '\\\\.\\')):
        return path
    value = ntpath.normpath(path)
    drive, tail = ntpath.splitdrive(value)
    if drive.startswith('\\\\'):
        return '\\\\?\\UNC\\' + value[2:]
    if len(drive) == 2 and drive[1] == ':' and tail.startswith('\\'):
        return '\\\\?\\' + value
    return path


def install():
    if os.name != 'nt':
        return
    original = ExtensionFileLoader.create_module
    if getattr(original, '_ww_extended_native_paths', False):
        return

    @wraps(original)
    def create_module(loader, spec):
        origin = extended_path(spec.origin)
        if origin != spec.origin:
            # Do not mutate a finder-owned spec or change import search order.
            spec = copy(spec)
            spec.origin = origin
        return original(loader, spec)

    create_module._ww_extended_native_paths = True
    ExtensionFileLoader.create_module = create_module
