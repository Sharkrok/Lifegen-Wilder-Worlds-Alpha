"""Run save checks with the game that requested the copy."""
import hashlib
import os
from pathlib import Path
import sys


def command(executable, env):
    if getattr(sys, "frozen", False):
        return [str(executable), "--check"]
    script = Path(__file__).resolve().parents[1] / "check_build.py"
    if not script.is_file():
        raise ValueError("The source save checker is missing. Restore check_build.py.")
    env.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    return [str(executable), "-B", "-X", "utf8", str(script)]


def snapshot(validate):
    """Use the launcher's verified cache, or fingerprint standalone source."""
    if getattr(sys, "frozen", False) or os.environ.get("WILDER_WORLDS_CONTRIBUTOR_ROOT"):
        return validate(os.environ["WILDER_WORLDS_CONTRIBUTOR_ROOT"])
    return source_snapshot(Path(__file__).resolve().parents[1])


def source_snapshot(root):
    paths = list(root.glob("*.py"))
    for package in ("scripts", "dialogue", "expansions", "integration", "wilder_worlds_core"):
        paths.extend((root / package).rglob("*.py"))
    hashes = {}
    for path in paths:
        name = path.relative_to(root).as_posix()
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    if "main.py" not in hashes or "check_build.py" not in hashes:
        raise ValueError("The game source is incomplete.")
    digest = hashlib.sha256(repr(sorted(hashes.items())).encode()).hexdigest()
    return dict(modules=len(hashes), sha256=digest)
