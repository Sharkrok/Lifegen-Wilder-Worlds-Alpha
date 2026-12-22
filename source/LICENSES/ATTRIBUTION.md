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

## LifeGen coat artwork

Sunshine, Soot and Honey were part of an earlier private Wilder Worlds preview.
Their coat atlases were rendered from the official LifeGen palette and mask
recipes at [commit 8bafd2f](https://github.com/sedgestripe/clangen/tree/8bafd2f1e96474c858ce0ec6b94c03e149a639bd),
then arranged for LifeGen v0.7.7.5's original sprite layout. The original
LifeGen artists and contributors retain credit. The sprite artwork is licensed
under Creative Commons Attribution-NonCommercial 4.0 International. The
matching upstream license and contributor credits are included alongside this
file.

The coat-related name prefixes and available appearance descriptions come from
[LifeGen development commit fff4918](https://github.com/sedgestripe/clangen/tree/fff491820c1bb0eef63227b2507336607fcb4f24).
The Honey appearance description and older-layout tint assignments are Wilder
Worlds compatibility additions. The original source licenses remain applicable.

The Alpha variants use artwork from LifeGen development fff4918, including
eyes, coats, markings, plants, wild accessories and collars. The original
LifeGen and ClanGen artists retain credit. See LifeGen-fff4918-credits.json
and LifeGen-v0.7.7.5-LICENSE.md. Art is licensed under CC BY-NC 4.0.
Wilder Worlds rearranged the poses for the Alpha and retained legacy entries.
The new coat sheets use the development renderer's output.

## Location artwork

- **Source** — https://github.com/sedgestripe/clangen/tree/fff491820c1bb0eef63227b2507336607fcb4f24/resources/images/patrol_art/backgrounds
- **License** — CC BY-NC 4.0
- **Credits** — See LifeGen-fff4918-credits.json and LifeGen-v0.7.7.5-LICENSE.md. Original LifeGen and ClanGen artists retain credit.
- **Adaptations** — Wilder Worlds assigns the unchanged illustrations to compatible locations and renames the files.

## Clan symbols

- **Source** — LifeGen fff491820c1bb0eef63227b2507336607fcb4f24
- **License** — CC BY-NC 4.0
- **Credit** — Original LifeGen and ClanGen artists; see LifeGen-fff4918-credits.json.

## Custom SVG icons

The original LifeGen icons retain their upstream artist credits and CC BY-NC 4.0 terms. Wilder Worlds removed nonvisual metadata from the following icons from [LifeGen commit 605e457](https://github.com/sedgestripe/clangen/tree/605e457496a6698899d2489af8912f206b87f925). The original and edited file hashes are retained in private development records.

- `resources/fonts/custom_icon_src/arrow_double_left.svg`
- `resources/fonts/custom_icon_src/arrow_up.svg`
- `resources/fonts/custom_icon_src/cat_head.svg`
- `resources/fonts/custom_icon_src/cotc.svg`
- `resources/fonts/custom_icon_src/darkforest.svg`
- `resources/fonts/custom_icon_src/five-sided_die.svg`
- `resources/fonts/custom_icon_src/greenleaf.svg`
- `resources/fonts/custom_icon_src/herb.svg`
- `resources/fonts/custom_icon_src/leafbare.svg`
- `resources/fonts/custom_icon_src/leaffall.svg`
- `resources/fonts/custom_icon_src/left_arrow.svg`
- `resources/fonts/custom_icon_src/log.svg`
- `resources/fonts/custom_icon_src/magnify.svg`
- `resources/fonts/custom_icon_src/mouse.svg`
- `resources/fonts/custom_icon_src/newleaf.svg`
- `resources/fonts/custom_icon_src/other_clans.svg`
- `resources/fonts/custom_icon_src/paw.svg`
- `resources/fonts/custom_icon_src/right_arrow.svg`
- `resources/fonts/custom_icon_src/scratches.svg`
- `resources/fonts/custom_icon_src/starclan.svg`
- `resources/fonts/custom_icon_src/tilde.svg`
- `resources/fonts/custom_icon_src/unmute.svg`
- `resources/fonts/custom_icon_src/your_clan.svg`

## LifeGen development license

The license at development commit fff4918 is byte-for-byte identical to [LifeGen-v0.7.7.5-LICENSE.md](LifeGen-v0.7.7.5-LICENSE.md). That copy covers both revisions. Their separate contributor credits are retained.
