# Lifegen Wilder Worlds | Alpha v0.1.08

Created by Sharkrok dba Kelpclaw Studios · Based on LifeGen v0.7.7.5 and ClanGen

[**Play on Windows**](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.08-alpha/Lifegen-Wilder-Worlds-0.1.08-Alpha-Windows-x64.zip) · [**Play on Mac**](#playing-on-mac) · [**Download the source**](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.08-alpha/Lifegen-Wilder-Worlds-v0.1.08-Source.zip) · [What's new](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/tag/v0.1.08-alpha) · [Wilder Worlds Discord](https://discord.gg/26ccZuJUK)

**Updating from 07?** Save and close the game, back up your Clans and extract 08 into a new folder. You may see fewer cats in Relationships. If two cats have never met, their scores can reset. Family, mates, mentors and cats you’ve met keep their ties. [Read the full update](game/changelog.txt).

The extra profile details removed in 08 came from **Buttergen by Tropicaluwu**. If you miss them, you can play with them in Buttergen!

[Download Buttergen (ZIP)](https://github.com/Tropicaluwu/Buttergen/archive/refs/heads/stable.zip) · [How to play](https://github.com/Tropicaluwu/Buttergen) · [Join Buttergen’s Discord](https://discord.gg/Kxdvk5eXC9)

**If you're just here to play on Windows**, the [Windows ZIP](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.08-alpha/Lifegen-Wilder-Worlds-0.1.08-Alpha-Windows-x64.zip) has everything you need. Extract it, keep the `_internal` folder next to `Lifegen Wilder Worlds.exe` and double-click the game.

## I want to run the game from source

### Getting the files

1. [Download the source ZIP](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.08-alpha/Lifegen-Wilder-Worlds-v0.1.08-Source.zip) and extract the whole thing. On Windows, right-click it and select **Extract All**. A short folder like `C:\Games\WWSource` helps if you get a file length error.
2. Open the folder containing **run.bat**, **requirements.txt** and **game**. If you used the green **Code** button on GitHub, open **source** first.
3. If you're using VS Code, use **File → Open Folder** and select that folder. The file that starts the game is **game/main.py**. You can leave the `launcher` folder alone.

### First time on Windows

You'll need **64-bit Python 3.12** and an internet connection for setup. If you don’t have Python, install the [Python Install Manager](https://www.python.org/downloads/windows/) first.

1. In the folder with `requirements.txt`, click the address bar at the top of File Explorer, type `powershell` and press **Enter**. In VS Code you can use **Terminal → New Terminal** instead. Type `Test-Path .\requirements.txt` and press **Enter**. If you see **False**, go back to the folder with `run.bat` and try again. Once you see **True**, keep that window open.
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

### If you're stuck on Windows

- **PowerShell can't find `py`** — Close and reopen your terminal after installing the Python Install Manager. If `python --version` already shows 3.12, you can use `python -m venv .venv` for the first command.
- **Can't find requirements.txt** — Type `dir`. If you don't see `requirements.txt` and `run.bat` together, go back to step 2 under Getting the files.
- **No module named …** — Run the second setup command again. Make sure it finishes without an error, then try `run.bat`.
- **Where did my Clan go?** If you normally double-click the Windows game, open that copy again. Running from source uses a different saves folder. To find those Clans on Windows, open File Explorer and paste this path into the address bar, then press **Enter**.

   `%LOCALAPPDATA%\Wilder Worlds Source 0.1.03\core-only\saves`

  The 0.1.03 in the folder name is normal. Newer versions still use it.

### Playing on Mac

You'll need the **Source ZIP**, Python 3.12 and an internet connection for the first setup. You can keep any other versions of Python you already have. I haven’t tried 08 on a Mac yet. Please let me know how it goes!

1. Download the **Source ZIP** linked at the top of this page. Double-click the ZIP in Finder to extract it if Safari hasn't already done that.
2. Open the extracted folder. Look for `ww-mac.sh`, `requirements.txt` and the `game` folder together. If you used the green **Code** button on GitHub, open **source** first.
3. Press **Command + Space**, type **Terminal** and press **Return**. Type `cd` followed by **one space**. Drag the folder containing `requirements.txt` from Finder into Terminal and press **Return**. You can do this even if the folder name has spaces!
4. Enter `python3.12 --version`. If you see `Python 3.12` followed by another number, you're ready. If Terminal says `command not found`, get the **macOS 64-bit universal2 installer** from [Python's 3.12 downloads](https://www.python.org/downloads/release/python-31210/#files). Open the downloaded package, follow the prompts, then reopen Terminal and repeat step 3.

**Missing the helper?** [Download WW-Mac-setup.zip](https://github.com/Sharkrok/Lifegen-Wilder-Worlds-Alpha/releases/download/v0.1.08-alpha/WW-Mac-setup.zip), extract it and put `ww-mac.sh` beside `requirements.txt`.

**First time playing or just downloaded an update?** Copy this line into Terminal and press **Return**.

```sh
sh ww-mac.sh setup
```

The [Mac setup helper](ww-mac.sh) puts the packages for this copy of the game in its own folder called `.venv-ww312`. It checks that the game can load them before it says **Setup finished**. If you see an error instead, check the tips below before trying to play.

**To play**, run this from the same folder.

```sh
sh ww-mac.sh
```

Next time you play, just repeat step 3 and run that last command. You can leave your older `.venv` folder alone.

#### If something goes wrong on Mac

- **`No such file or directory` or missing `requirements.txt`** — Type `ls` and press Return. If you see a folder called `source`, type `cd source` and press Return. Look for both `ww-mac.sh` and `requirements.txt` before running setup. Both files come with the 08 Source ZIP.
- **`metadata-generation-failed` for `pygame-ce`** — Check `python3.12 --version` in the same Terminal window. Run `sh ww-mac.sh setup` instead of installing the packages one at a time. The helper looks for a copy of pygame-ce that’s ready to run on your Mac. If you see `No matching distribution found`, send the details below.
- **`ModuleNotFoundError: No module named 'platformdirs'`** — Setup may have stopped early, or your Mac may be opening the game with a different copy of Python. Run `sh ww-mac.sh setup` again, wait for **Setup finished**, then use `sh ww-mac.sh` in that same folder. Opening `main.py` directly can use a different Python.
- **Still stuck?** Send the first error and a few lines above it in the [Wilder Worlds Discord](https://discord.gg/26ccZuJUK). If you see `metadata-generation-failed`, scroll up a little. The useful part is usually above that line. Please include the game version, the command you ran and what these three commands print. Feel free to crop your username and folder path out of screenshots!

```sh
python3.12 --version
sw_vers -productVersion
uname -m
```

### Linux

Open Terminal in the folder containing `requirements.txt` and `run.sh`. With Python 3.12 installed, run these commands in order. Stop if one gives you an error.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
sh run.sh
```

After setup, use `sh run.sh` to play.

## Found a bug?

Please let me know in the [Wilder Worlds Discord](https://discord.gg/26ccZuJUK)! Include your version, whether you're playing from source or using the Windows download, and what you clicked right before it happened. If you get an error, a screenshot of the whole thing helps a ton!!

[Update notes](game/changelog.txt) · [Where to find things in the code](CODE_MAP.md) · [Files changed since v0.1.07](docs/CHANGED_FILES.md) · [Credits and licenses](LICENSES/)
