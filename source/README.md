# Lifegen Wilder Worlds · Alpha v0.1.02

Wilder Worlds is a LifeGen mod by Sharkrok of Kelpclaw Studios.

## Run from source on Windows

Install 64-bit Python 3.12. Extract the ZIP, then open a terminal in the folder that contains `main.py`.

Run these commands once.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Start the game with this command.

```powershell
.\.venv\Scripts\python.exe main.py
```

To try a change, close the game, edit the files and run the last command again. You can also select the same Python interpreter in your editor and run `main.py`.

## Where things live

- `scripts/` contains the LifeGen screens and game logic.
- `wilder_worlds_core/` and `integration/` connect Wilder Worlds to LifeGen.
- `expansions/` contains the eight expansions.
- `resources/`, `sprites/` and `dialogue/` contain game data, artwork and dialogue.

The source version keeps its own Clans under `%LOCALAPPDATA%\Wilder Worlds Source\core-only\saves` by default. The folder name comes from the save profile. All eight expansions are included.

See `LICENSES/` for credits and notices.
