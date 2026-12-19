# Lifegen Wilder Worlds | Alpha v0.1.07 Hotfix

Created by Sharkrok dba Kelpclaw Studios · Based on LifeGen v0.7.7.5 and ClanGen

[**Play on Windows**](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.07-alpha/Lifegen-Wilder-Worlds-0.1.07-Alpha-Windows-x64.zip) · [**Download the source**](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.07-alpha/Lifegen-Wilder-Worlds-v0.1.07-Source.zip) · [What's new](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/tag/v0.1.07-alpha) · [Wilder Worlds Discord](https://discord.gg/26ccZuJUK)

**Want to look through the code before downloading anything?** You can [read the game files](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/tree/v0.1.07-alpha/source/game), [check the Windows launcher](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/blob/v0.1.07-alpha/source/launcher/contributor_launcher.py) and [see which files changed since v0.1.06](source/docs/CHANGED_FILES.md) right here on GitHub.

## I just want to play on Windows

1. Download [**Lifegen-Wilder-Worlds-0.1.07-Alpha-Windows-x64.zip**](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.07-alpha/Lifegen-Wilder-Worlds-0.1.07-Alpha-Windows-x64.zip). This is the whole game! You don't need Visual Studio, Python or a separate copy of LifeGen.
2. Open **Downloads** in File Explorer. Right-click the ZIP, choose **Extract All**, then **Extract**. If Windows says a file name is too long, try extracting to a short folder like `C:\Games\WW`.
3. Open the **extracted** folder, then **Lifegen Wilder Worlds Alpha v0.1.07**. Double-click **Lifegen Wilder Worlds.exe**. If Windows hides the `.exe`, look for **Lifegen Wilder Worlds** with **Application** under Type.
4. Click **New Clan** to get started. Once you've saved your Clan, you can use **Continue** the next time you play. I included a `QUICK_START.txt` if you need a little help with your first few weeks.

Keep `_internal` in the same folder as the game. If you want the game on your desktop, right-click the application and make a shortcut. Moving the application by itself will break it.

**Can't find the game?** If you're looking at `requirements.txt`, `run.bat` or a folder called `source`, you downloaded the code. Grab the Windows ZIP in step 1.

**Already playing?** Save your Clan, close the game and back up your saves. Extract this update into its own folder. If you've been playing the Windows build since v0.1.03 or later, click **Continue** or **Switch Clan**. Keep your old version for Clans from before v0.1.03.

## I want to run the game from source

### Getting the files

1. [Download the source ZIP](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.07-alpha/Lifegen-Wilder-Worlds-v0.1.07-Source.zip) and extract the whole thing. On Windows, right-click it and select **Extract All**. A short folder like `C:\Games\WWSource` helps if you get a file length error.
2. Open the folder containing **run.bat**, **requirements.txt** and **game**. If you used GitHub's green **Code** button or cloned the repo, open the **source** folder first.
3. If you're using VS Code, use **File → Open Folder** and select that folder. The file that starts the game is **game/main.py**. You can leave the `launcher` folder alone.

### First time on Windows

**Getting “Could not open requirements file” in PowerShell?** You can fix this without reinstalling Python!

1. Open the **extracted** folder in File Explorer. Keep opening folders until you see `run.bat`, `requirements.txt` and `game` together. Windows might show the names as **run** and **requirements**. If you see `Lifegen Wilder Worlds.exe` and `_internal`, you already have the playable version. Just double-click the game!
2. Click the **address bar** where the folder path is, press **Ctrl+A**, type `powershell` and press **Enter**. Leave the search box alone.
3. In the new blue or black window, type `Test-Path .\requirements.txt` and press **Enter**. If it says `True`, you're in the right place. Keep **that same window** open for the steps below. If it says `False`, go back to step 1. If you downloaded the whole repo, look inside the **source** folder.

You'll need **64-bit Python 3.12** and an internet connection for setup. If you don't have Python, install the [Python Install Manager](https://www.python.org/downloads/windows/) first.

1. Open PowerShell in the folder with `run.bat` as shown above, or use **Terminal → New Terminal** in VS Code. Check that `Test-Path .\requirements.txt` returns `True` before continuing.
2. Type `py -3.12 --version` and press **Enter**. If you see `Python 3.12` followed by another number, you're good! If 3.12 is missing, use `py install 3.12` with the [Python Install Manager](https://docs.python.org/3/using/windows.html). Reopen PowerShell after installing it.
3. Run these commands one at a time. Wait for the prompt to come back before starting the next one. The first creates a folder called `.venv` for this copy of the game. The second installs the packages it needs.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

4. Double-click **run.bat** to play. That's all you need to do the next time you open this copy!

If you'd like to run it in the terminal or see the full error when it closes, use this command from the same folder.

```powershell
.\.venv\Scripts\python.exe game\main.py
```

**Using VS Code?** With the Python extension installed, press **Ctrl+Shift+P**, choose **Python: Select Interpreter** and select `.venv\Scripts\python.exe`. Open `game/main.py` and choose **Run Python File in Terminal**. Close the game before running it again.

### If you're stuck

- **PowerShell can't find `py`** — Close and reopen your terminal after installing the Python Install Manager. If `python --version` already shows 3.12, you can use `python -m venv .venv` for the first command.
- **Can't find requirements.txt** — Type `dir`. If you don't see `requirements.txt` and `run.bat` together, go back to step 2 under Getting the files.
- **No module named …** — Run the second setup command again. Make sure it finishes without an error, then try `run.bat`.
- **Where did my Clan go?** The source and Windows versions keep separate saves. Try opening the version you originally played. On Windows the source still uses `%LOCALAPPDATA%\Wilder Worlds Source 0.1.03\core-only\saves`. I kept the old folder name so the game could still find your Clans.

### macOS and Linux

I've tested this Alpha on Windows. If you have Python 3.12 and the packages are available for your system, open a terminal in the folder containing `run.sh` and try the following.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
sh run.sh
```

After setup, use `sh run.sh` to play.

## Found a bug?

Please let me know in the [Wilder Worlds Discord](https://discord.gg/26ccZuJUK)! Include your version, whether you're playing from source or using the Windows download, and what you clicked right before it happened. If you get an error, a screenshot of the whole thing helps a ton!!

[Where to find things in the code](source/CODE_MAP.md) · [Download checksums](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.07-alpha/SHA256SUMS.txt) · [Credits](CREDITS.md) · [License](LICENSE.md)
