# Wilder Worlds attribution and licenses

Wilder Worlds Alpha is an unofficial, noncommercial fan game derived from LifeGen v0.7.7.5 and ClanGen. The source code is distributed under the Mozilla Public License 2.0 where that license applies. The original game sprites and artwork are distributed under Creative Commons Attribution-NonCommercial 4.0, subject to any separate notices applying to particular materials.

- [Original LifeGen source, v0.7.7.5](https://github.com/sedgestripe/clangen/tree/605e457496a6698899d2489af8912f206b87f925)
- [ClanGen source](https://github.com/ClanGenOfficial/clangen)
- [Mozilla Public License 2.0](https://www.mozilla.org/en-US/MPL/2.0/)
- [Creative Commons Attribution-NonCommercial 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

LifeGen and ClanGen creators, contributors and music credits are preserved verbatim in `LifeGen-v0.7.7.5-CREDITS.json`, with the original license in `LifeGen-v0.7.7.5-LICENSE.md`. The game also displays these credits. `MENU_ARTWORK_ATTRIBUTION.json` records the retained upstream menu images and their artist credits.

Wilder Worlds changes the game code, dialogue, event data, interface themes and gameplay resources. The additional fourth- and fifth-level favourite markers and button images are recoloured versions of the original LifeGen artwork. Their source artwork remains credited to the upstream creators and the adaptations retain the applicable CC BY-NC 4.0 terms.

The published Warrior Cats cover illustrations that appeared in earlier Wilder Worlds menus have been removed from the distribution prepared after Alpha v0.1.09 Hotfix 1. No permission to redistribute those illustrations was established. The retained menu images are the credited upstream LifeGen artwork.

## Earlier code acknowledgements

Two upstream modules carried acknowledgements to external authors that were missing from the comment-stripped release. The acknowledgements have been restored, and their earlier implementations were replaced with new code using the standard Python Future interface and Pydantic's schema-generation interface respectively.

- `scripts/game_structure/propagating_thread.py`: the earlier LifeGen implementation credited the [Stack Overflow answer by ArtOfWarfare and community contributors](https://stackoverflow.com/a/31614591). Stack Overflow publishes its [applicable contribution licenses](https://stackoverflow.com/help/licensing) by revision date.
- `scripts/models/util.py`: the earlier implementation credited [FunkMonkey's Pydantic discussion contribution](https://github.com/pydantic/pydantic/discussions/4168#discussioncomment-9547600).

## Fonts and runtime libraries

The Noto Sans fonts retain their original SIL Open Font License in `resources/fonts/OFL.txt`. See `THIRD_PARTY_NOTICES.md`, `third-party/` and `SOURCE_AVAILABILITY.json` for the bundled runtime components, their licenses and source locations. The `third-party-source/` directory supplies the source archives for pygame-ce and libxmp, both licensed under the LGPL. Recipients may modify or replace those libraries consistent with their licenses, including by running the editable game source with a compatible local installation of the libraries.

The Warriors franchise and third-party works retain their respective owners' rights. This fan project does not claim official affiliation, sponsorship or endorsement.
