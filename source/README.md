# Lifegen Wilder Worlds | Alpha v0.1.06

Created by Sharkrok dba Kelpclaw Studios  
Based on LifeGen v0.7.7.5 and ClanGen.

If you downloaded the source and can't figure out which file to open, it's [game/main.py](game/main.py). The Windows launcher has its own folder. You can leave that alone if you're running the game from source.

[What's new](game/changelog.txt) · [Where to find things in the code](CODE_MAP.md) · [Wilder Worlds Discord](https://discord.gg/26ccZuJUK)

## Running the game on Windows

Extract the whole ZIP first. Open this folder in your editor and open a terminal next to this README. You'll need 64-bit Python 3.12.

Run these once to set up the game.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Double-click `run.bat` to play. If you're working on the game, select `.venv\Scripts\python.exe` in your editor and run `game/main.py`. You can also start it from the terminal.

```powershell
.\.venv\Scripts\python.exe game\main.py
```

Close the game before trying out an edit. You don't have to reinstall everything each time.

## macOS and Linux

If you have Python 3.12 and the dependencies are available for your system, you can try the source with the commands below. This Alpha was tested on Windows.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
sh run.sh
```

## Where did my Clan go?

The source game and the Windows download keep separate saves. On Windows, the source game uses `%LOCALAPPDATA%\Wilder Worlds Source 0.1.03\core-only\saves`. I kept the old folder name so the game could still find your Clans. Back up your saves before you make changes.

If something breaks, let me know which cat you were playing, what you clicked and what happened. Please include the error or a screenshot if you have one. You can find me in the [Wilder Worlds Discord](https://discord.gg/26ccZuJUK).

See [LICENSES](LICENSES/) for the original credits, licenses and third-party notices.
