"""Player-owned keyboard preferences and locally generated bug reports."""
from pathlib import Path
from functools import lru_cache
import json

BINDINGS = {
    "previous_tab": ("Previous Events tab", ("up", "w")),
    "next_tab": ("Next Events tab", ("down", "s")),
    "open_tab": ("Open selected tab", ("return", "e")),
    "save": ("Save Clan", ("space", "f5")),
    "previous_page": ("Previous page", ("pageup", "q")),
    "next_page": ("Next page", ("pagedown", "r")),
}


def settings_path():
    from scripts.housekeeping.datadir import get_save_dir
    return Path(get_save_dir()) / "ww-keybindings.json"


def preferences():
    path = settings_path()
    try:
        stamp = path.stat().st_mtime_ns
    except OSError:
        stamp = None
    return dict(_preferences(path, stamp))


@lru_cache(maxsize=4)
def _preferences(path, stamp):
    defaults = {name: choices[0] for name, (_, choices) in BINDINGS.items()}
    try:
        value = json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError, TypeError):
        return defaults
    if isinstance(value, dict):
        for name, (_, choices) in BINDINGS.items():
            if value.get(name) in choices:
                defaults[name] = value[name]
    return defaults


def cycle(name):
    from scripts.game_structure.game.save_load import safe_save

    value = preferences()
    choices = BINDINGS[name][1]
    value[name] = choices[(choices.index(value[name]) + 1) % len(choices)]
    safe_save(settings_path(), value)
    _preferences.cache_clear()
    return value


def reset():
    from scripts.game_structure.game.save_load import safe_save
    safe_save(settings_path(), {name: choices[0] for name, (_, choices) in BINDINGS.items()})
    _preferences.cache_clear()


def controls(event):
    import pygame

    key = pygame.key.name(event.key).replace(" ", "")
    return next((name for name, value in preferences().items() if value == key), None)


def bug_report(game):
    import platform
    from scripts.housekeeping.version import get_version_info
    from scripts.game_structure.game.switches import Switch, switch_get_value

    version = get_version_info()
    error = switch_get_value(Switch.traceback)
    rows = ["Wilder Worlds bug report", f"Game version: {version.version_number}",
            f"Operating system: {platform.system()} {platform.release()}",
            f"Screen: {getattr(game, 'currentscreen', 'unknown')}"]
    if error:
        rows.append(f"Error type: {type(error).__name__}")
        rows.append(f"Error: {str(error)}")
    rows.extend(("", "What happened?", "", "Steps to reproduce:", "", "Expected result:"))
    return "\n".join(rows)


def copy_report(game):
    import pygame
    text = bug_report(game)
    try:
        pygame.scrap.put_text(text)
    except (AttributeError, pygame.error):
        path = settings_path().with_name("ww-bug-report.txt")
        path.write_text(text, encoding="utf8")
        return "Report saved as ww-bug-report.txt in your game data directory."
    return "Report copied. Paste it into your bug report and add what happened."

def load_error_message(message, error):
    """Keep the original error available for a report and make the first line useful."""
    if error is None:
        return str(message)
    cause = error
    seen = set()
    while isinstance(cause, BaseException) and id(cause) not in seen:
        seen.add(id(cause))
        original = cause.__cause__ or cause.__context__
        if original is None:
            break
        cause = original
    if isinstance(cause, json.JSONDecodeError):
        return f"A save file contains invalid JSON at line {cause.lineno}. Your save has not been opened. Keep the original files and share the error below."
    if isinstance(cause, FileNotFoundError):
        return "A file needed to open this Clan is missing. Keep the original save and share the error below."
    detail = str(cause).strip().splitlines()
    if detail and "roster identities" in detail[0].lower():
        return "The saved Clan roster could not be matched to its cats. Keep your original save and share the error below."
    if detail:
        return f"{message} ({type(cause).__name__}: {detail[0][:160]})"
    return str(message)
