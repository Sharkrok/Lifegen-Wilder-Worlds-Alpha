"""Keep release players' Clans separate from the working game's save profile."""

import json
import os
from pathlib import Path
import re


def apply(environ=None):
    env = os.environ if environ is None else environ
    if env.get("WW_CONTRIBUTOR_CHECK_ROOT"):
        return
    if not env.get("WILDER_WORLDS_DATA_DIR"):
        # Running main.py directly from the public source has no launcher.
        from platformdirs import user_data_dir

        env["WILDER_WORLDS_DATA_DIR"] = user_data_dir(
            "Wilder Worlds Source", appauthor=False
        )
    # Windows can give us a short or redirected AppData path. Use the
    # same spelling for the first save, later saves and recovery. Leave
    # the saves folder and each Clan for the transaction checks.
    if "WILDER_WORLDS_DATA_DIR" in env:
        data = Path(env["WILDER_WORLDS_DATA_DIR"])
        if not data.is_absolute():
            raise ValueError("The game data directory must be absolute")
        env["WILDER_WORLDS_DATA_DIR"] = str(data.resolve())
    root = env.get("WILDER_WORLDS_CONTRIBUTOR_ROOT")
    if not root:
        return
    marker = Path(root) / "release.json"
    if not marker.is_file():
        return
    value = json.loads(marker.read_text(encoding="utf-8"))
    channel = value.get("save_channel")
    if not isinstance(channel, str) or not re.fullmatch(r"alpha-[0-9]+\.[0-9]+", channel):
        raise ValueError("Invalid alpha save profile")
    if env.get("WILDER_WORLDS_RELEASE_CHANNEL") == channel:
        return
    # Selecting the alpha never copies, resets or deletes the working Clans.
    data = Path(env["WILDER_WORLDS_DATA_DIR"])
    if not data.is_absolute():
        raise ValueError("The game data directory must be absolute")
    env["WILDER_WORLDS_DATA_DIR"] = str(data / channel)
    if env.get("BROOK_DATA_ROOT"):
        env["BROOK_DATA_ROOT"] = str(Path(env["BROOK_DATA_ROOT"]) / channel)
    else:
        env["BROOK_DATA_ROOT"] = str(data / channel / "shared")
    env["WILDER_WORLDS_RELEASE_CHANNEL"] = channel
