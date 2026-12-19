"""Shared game/companion sidecar location, independent of the developer checkout."""
import os
from pathlib import Path

def data_root(environ=None):
    env = os.environ if environ is None else environ
    value = env.get('WILDER_WORLDS_DATA_DIR')
    if not value or not Path(value).is_absolute():
        raise ValueError('An absolute isolated Core data directory is required')
    return Path(value).resolve() / 'wilder-worlds'

def sidecar(name, environ=None):
    from .storage_migration import checked_path
    return checked_path(data_root(environ), name)
