# Where to find things in Wilder Worlds

I put the game in [game/](game/) so you can open the whole project without having to dig through the Windows files. If you want to change something on a screen, start with the screen itself. Several screens also load Wilder Worlds features at the bottom of the file.

| I want to work on… | Start here |
| --- | --- |
| Neighboring Clans and names | [Clan setup](game/wilder_worlds_core/neighbor_setup.py), [Name dice](game/wilder_worlds_core/saved_names.py) and [Name lists](game/wilder_worlds_core/name_collection.py) |
| What the MC knows | [Events](game/wilder_worlds_core/personal_feed.py), [Conversations](game/wilder_worlds_core/camp_whispers.py), [Family reunions](game/wilder_worlds_core/parent_encounters.py) and [Dark Forest news](game/expansions/echoes_and_embers/forest_news.py) |
| Startup | [main.py](game/main.py) loads [init.py](game/init.py) first. Keep that import first so the game can find its files and saves. |
| Main menu and launch notes | [StartScreen.py](game/scripts/screens/StartScreen.py) opens [changelog.py](game/scripts/ui/windows/changelog.py). Edit [changelog.txt](game/changelog.txt) for the wording. The popup appears once per build if enabled. |
| Settings and credits | [SettingsScreen.py](game/scripts/screens/SettingsScreen.py), [Mod Info](game/resources/credits_text.json) and [Clan settings](game/scripts/screens/ClanSettingsScreen.py) |
| Making a Clan | [MakeClanScreen.py](game/scripts/screens/MakeClanScreen.py), [starting preferences](game/wilder_worlds_core/starting_preferences_ui.py) and [family backgrounds](game/wilder_worlds_core/initial_parentage.py) |
| Your cat's profile | [ProfileScreen.py](game/scripts/screens/ProfileScreen.py) and [profile panels](game/wilder_worlds_core/profile_panels.py) |
| Wardrobe and accessory ownership | [Wardrobe](game/wilder_worlds_core/wardrobe.py) and [cosmetic inventory](game/wilder_worlds_core/cosmetic_inventory.py) |
| Conversations | [TalkScreen.py](game/scripts/screens/TalkScreen.py), [LifeGen dialogue](game/resources/lang/en/lifegen_talk/), [WW dialogue](game/dialogue/) and [who knows what](game/wilder_worlds_core/social_news.py) |
| Events and skips | [EventsScreen.py](game/scripts/screens/EventsScreen.py), [weekly clock](game/integration/quarter_moon/clock.py), [skip controls](game/integration/quarter_moon/events_ui.py) and [Journal](game/integration/core_features/journal.py) |
| Patrols | [PatrolScreen.py](game/scripts/screens/PatrolScreen.py), [patrol controls](game/wilder_worlds_core/patrol_authority_ui.py) and [patrol text](game/resources/lang/en/patrols/) |
| Saves | [First save](game/wilder_worlds_core/first_save.py), [manual saves](game/wilder_worlds_core/manual_save.py) and [restoring interrupted saves](game/wilder_worlds_core/save_transaction.py) |
| Artwork and menus | [Sprites](game/sprites/), [menu art](game/resources/menus/), [images](game/resources/images/) and [UI elements](game/scripts/ui/) |
| In-game help | [Player guide](game/wilder_worlds_core/player_guide.py) |

## Which expansion is it in?

- [The Warrior's Path](game/expansions/the_warriors_path/) covers training, activities and assessments.
- [Beyond the Borders](game/expansions/beyond_the_borders/) covers territory and expeditions.
- [Echoes of the Clans](game/expansions/echoes_of_the_clans/) covers Gatherings and diplomacy.
- [Interwoven Fates](game/expansions/interwoven_fates/) covers cross-Clan relationships, private visits and families.
- [Beneath Silverpelt](game/expansions/beneath_silverpelt/) covers omens and spirits.
- [Echoes and Embers](game/expansions/echoes_and_embers/) covers Dark Forest dreams and training.
- [A Thousand Moons](game/expansions/a_thousand_moons/) covers grief, vigils and memories.

## Comparing the Windows download with the source

The Python files in `game/` match the files under `_internal/wilder-worlds/source/` in the Windows ZIP. You'll find the resources and sprites right under `_internal/`. The Windows game reads the launch notes from `_internal/changelog.txt`.

[contributor_launcher.py](launcher/contributor_launcher.py) starts the packaged game. [core_source_snapshot.py](game/core_source_snapshot.py) checks the copy the launcher runs against the readable files. [check_build.py](game/check_build.py) is for an isolated save check. To play, use [main.py](game/main.py).

[Files changed since v0.1.08](docs/CHANGED_FILES.md) lists the changes in 09.
