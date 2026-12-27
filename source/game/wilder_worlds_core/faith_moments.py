"""Choose faith moments from the Clan roster and show only the player’s part."""
from functools import lru_cache

from dialogue.voices import confiding, disposition, temperament, upbringing

from .faith_words import SCENES
from .faith_development import living_clan
from .hearing_jurisdiction import current_group


def stargazing(speaker, listener):
    stance = disposition(speaker, listener)
    if stance == "hostile":
        return '{cat} glances down. “You can see the same stars from the other side of camp.”'
    if stance == "guarded":
        return 'You ask {cat} which star caught their eye. “I was just looking.” {cat} keeps a careful tail-length between you.'
    if speaker.moons < 6:
        return '“That star moved!” {cat} stands on tiptoe. “Quick, before it gets away!”'
    if listener.moons < 6:
        return '{cat} crouches low. “See those little stars? Put your paw up. You can fit all three on one pad.”'
    background = upbringing(speaker)
    voice = temperament(speaker)
    if confiding(speaker, listener):
        if background == "kittypet":
            return '“I could see that star from my window,” {cat} murmurs. “Sometimes I wonder if my humans still look for me there.”'
        if background in ("loner", "rogue"):
            return '“I used to sleep under the stars with one eye open.” {cat} rests a chin on your back. “I can shut both with you here.”'
        if stance == "devoted":
            return '“Pick a star for me,” {cat} whispers, warm against your ear. “If I go first, you’ll know where to find me.”'
        if voice == "quiet":
            return '“Some nights I come out here and talk to the stars.” {cat} edges closer. “Stay a little?”'
        return '“I always look for the same star,” {cat} admits. “On cloudy nights I worry. Silly, isn’t it?”'
    if background == "kittypet":
        return '“You can see so many more stars out here.” {cat} squints. “The streetlights used to drown them out.”'
    if background in ("loner", "rogue"):
        return '“See those two stars? Keep them on your left and you’ll find your way back.” {cat} flicks an ear. “On a clear night, anyway.”'
    if voice == "wry":
        return '“That little bunch of stars looks like a mouse.” {cat} tilts their head. “Or I’m hungry again.”'
    if voice == "blunt":
        return '“See the red star just past the fork in the branch?” {cat} nudges your shoulder. “Keep looking. You’ll see it.”'
    if voice == "quiet":
        return '{cat} makes room beside the den. “Best place in camp to watch the stars.”'
    return '“There’s the first star!” {cat} points with one ear. “I thought the clouds would never shift.”'


def words(key, main, other, player):
    if player is None or player.dead or (player is not main and player is not other):
        return None
    lines = SCENES[key]
    if player is other and len(lines) == 1:
        return None
    line = lines[int(player is other)]
    if other is None:
        if player.moons < 6:
            if key == "solo_sc_faith_lvl1_J1":
                return 'You whisper thanks for your supper. Then, a bit louder, you ask if there’s any more.'
            if key == "singlecat_sc_increase_E1":
                return 'You wake up purring. In your dream a cat with stars in their fur let you chase their tail.'
        return line
    speaker = main if player is other else other
    if len(lines) == 2:
        stance = disposition(speaker, player)
        if key == "twocat_sc_J1":
            line = stargazing(speaker, player)
        elif key == "sc_medcat_kit_rad1" and player is main:
            if stance in ("close", "devoted", "friendly"):
                line = '“Oh, little one. I wish I could.” {cat} curls a tail around you. “Want to sit here with me awhile?”'
            elif stance in ("guarded", "hostile") or temperament(speaker) == "blunt":
                line = '“No,” {cat} says. “Once a cat dies, there’s no herb that can wake them.”'
            line = '“Could you wake up a dead cat if you had every herb in the forest?” you ask. ' + line
        elif key == "twocat_df_J1" and min(speaker.moons, player.moons) >= 6:
            if confiding(speaker, player):
                line = ('“I’m frightened, all right?” {cat} drops their voice. “When you talk about those woods, I’m scared you’ll go looking for them.”'
                        if player is main else
                        '“I wish I could believe you.” {cat} swallows. “I’ve asked the stars for help so many times.”')
            elif stance == "hostile":
                line = '“Keep your precious dead to yourself.” {cat} shoulders past you.'
        elif key in ("sc_sam5", "df_sam6") and player is main and confiding(speaker, player):
            line = ('“When we’re both in StarClan,” {cat} whispers, “come find me first.”'
                    if key == "sc_sam5" else
                    '“If I went to the Dark Forest when I died, would you still want to see me in your dreams?” {cat} waits for your answer.')
        elif key in ("sc_sam7", "df_sam8") and stance in ("close", "devoted"):
            setup = ("You suggest that shooting stars are StarClan warriors chasing their tails."
                     if key == "sc_sam7" else
                     "You put on a fearsome Dark Forest growl, but it comes out as a squeak.")
            line = setup + ' One look at {cat} and you’re both shaking with muffled laughter.'
        elif key == "neutral_faith_J1" and upbringing(speaker) == "kittypet":
            line = ('“I used to hear my humans say thanks over dinner,” {cat} says. “I suppose I do it too, now.”'
                    if player is main else
                    '“My humans did that before dinner.” {cat} pauses. “Wonder who they were thanking.”')
    return line.format(cat=speaker.name)


REALMS = {"df": "dark_forest", "ur": "unknown_residence", "sc": "starclan"}
AGES = {"young adult", "adult", "senior adult", "senior", "adolescent"}
KITS = {
    "twocat_sc_J1", "solo_df_young_J1", "solo_sc_faith_lvl1_J1",
    "kit_to_adult_df_J1", "kit_to_adult_df_J2", "kit_to_adult_sc_J1",
    "questioningSC_H1", "leader_kittenapp_H1", "parent/child_H1",
    "kitten_sc_ant1", "kitten_sc_twocat_ant1", "kitten_df_ant1",
    "sc_medcat_kit_rad1", "sc_sam1", "df_sam2", "df_sam3-J1",
    "df_sam7", "sc_sam6", "gen_neg_sam1", "singlecat_sc_increase_E1",
    "multicat_sc_decrease_E1",
}
TAUNTS = {"df_dislike_mocking_H1-SQ", "df_dislike_mocking_H2", "df_dislike_mocking_H3"}
PRIVATE = {"sc_sam5", "df_sam6", "app_df_twocat_ant1", "medapp_sc_twocat_ant1",
           "mentor/app_influence_H1", "mentor/app_influence_H2", "df_sam8"}
DISTANT = {"hostile", "guarded"}


@lru_cache(maxsize=2)
def catalogue(directory):
    from scripts.events_module.short.short_event_generation import get_event_dicts
    return tuple(get_event_dicts("faith.json"))


def eligible(cat, block, filters):
    if block.get("residence"):
        if not cat.dead or str(cat.status.group) not in {REALMS[r] for r in block["residence"]}:
            return False
    elif cat.dead or cat.moons < 1 or not living_clan(cat) or cat.no_faith:
        return False
    low, high = sorted(block["min_max_faith"])
    if not low <= cat.get_effective_faith() <= high:
        return False
    if "shunned" in block and cat.status.is_shunned(cat.status.group_ID) != block["shunned"]:
        return False
    if ("df" in block or "df_status" in block) and not cat.joined_df:
        return False
    if "not_skill" in block and filters.event_for_cat({"skill": block["not_skill"]}, cat):
        return False
    criteria = {k: block[k] for k in ("age", "status", "skill", "trait", "cluster") if k in block}
    if criteria.get("status") and set(criteria["status"]) <= AGES:
        criteria["age"] = criteria.pop("status")
    return filters.event_for_cat(criteria, cat)


def pair_allowed(row, main, other, filters):
    key = row["event_id"]
    if main.ID == other.ID or (other.moons < 6 and key not in KITS):
        return False
    if not other.dead and main.status.group_ID != other.status.group_ID:
        return False
    if not eligible(other, row["r_c"], filters):
        return False
    if key == "gen_pos_sam1" and main.df_mentor != other.ID:
        return False
    # Alternatives within one scale (e.g. enjoys or cherishes), alongside
    # mandatory family, apprenticeship or mate ties.
    ties = row["m_c"].get("relationship_status", ())
    required = [t for t in ties if not t.endswith("_only")]
    if required and not filters.filter_relationship_type([main, other], required):
        return False
    tiers = {t[:-5] for t in ties if t.endswith("_only")}
    if tiers:
        bond = main.relationships.get(other.ID)
        if not bond or tiers.isdisjoint(bond.get_reltype_tiers()):
            return False
    if other.dead:
        return True
    outward = disposition(main, other)
    inward = disposition(other, main)
    if key in TAUNTS:
        return outward in DISTANT
    if key in PRIVATE:
        speaker, listener = ((main, other) if key.startswith("mentor/") else (other, main))
        return confiding(speaker, listener) and not {outward, inward} & DISTANT
    if key in {"twocat_df_J1", "twocat_sc_J1", "sc_medcat_kit_rad1",
               "df_upstandingparent_shunnedkit_rad1", "neutral_faith_J1"}:
        return True
    return not {outward, inward} & DISTANT


def select(main, pool, clan, rows, filters, rng, seen):
    season = clan.current_season.lower().replace("-", "")
    frequency = filters.get_frequency()
    options = [row for row in rows if row["event_id"] in SCENES and row["event_id"] not in seen]
    rng.shuffle(options)
    options.sort(key=lambda row: (row["frequency"] < frequency, abs(row["frequency"] - frequency)))
    for row in options:
        key = row["event_id"]
        if main.moons < 6 and key not in KITS:
            continue
        if "war" in row.get("sub_type", ()) and not clan.war.get("at_war"):
            continue
        if row.get("season") and season not in {s.replace("-", "") for s in row["season"]}:
            continue
        if not eligible(main, row["m_c"], filters):
            continue
        if key == "gen_pos_sam1" and not main.df_mentor:
            continue
        if row.get("supplies") and (clan.age < 5 or not getattr(clan, "herb_supply", None)
                or not all(filters.event_for_herb_supply(s["trigger"], s["type"], len(pool))
                           for s in row["supplies"])):
            continue
        if "r_c" not in row:
            return row, None
        needs_spirit = bool(row["r_c"].get("residence"))
        for other in pool:
            if other.dead != needs_spirit:
                continue
            if pair_allowed(row, main, other, filters):
                return row, other
    return None, None

def resolve(row, main, other, game, event_class, reward, change):
    actors = {"m_c": main, "r_c": other}
    for role, cat in actors.items():
        if cat is not None and row[role].get("affected") and not cat.dead and not cat.no_faith:
            cat.faith = cat.get_effective_faith()
            reward(game, cat, "faith", row["faith_effect"])
            cat.faith = cat.get_effective_faith()
    for block in row.get("relationships", ()):
        source = [actors[k] for k in block["cats_from"]]
        target = [actors[k] for k in block["cats_to"]]
        effects = {("like" if k in ("platonic", "dislike") else k):
                   block["amount"] * (-1 if k == "dislike" else 1) for k in block["values"]}
        change(target, source, **effects)
        if block["mutual"]:
            change(source, target, **effects)
    text = words(row["event_id"], main, other, game.clan.your_cat)
    if text:
        ids = [cat.ID for cat in actors.values() if cat is not None]
        event = event_class(text, ["faith", "misc"], ids)
        event._ww_event_unknown_fields = {
            **getattr(event, "_ww_event_unknown_fields", {}),
            "ww_faith_viewer": str(game.clan.your_cat.ID),
        }
        game.cur_events_list.append(event)


def companions(main, owner, game):
    home = current_group(main, game.clan)
    if home is None:
        return []
    cats = [cat for cat in owner.all_cats_list
            if cat.ID != main.ID and not getattr(cat, "faded", False)
            and (cat.dead or current_group(cat, game.clan) == home)]
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is not None and "beneath-silverpelt" in runtime.selected:
        from expansions.beneath_silverpelt.event_presence import pool

        return pool(cats, main, owner, game)
    return cats


def generate(main, owner, game, event_class, rng):
    from integration.quarter_moon.rewards import apply
    from scripts.events_module import event_filters
    from scripts.events_module.consequences import change_relationship_values
    from scripts.events_module.short.short_event_generation import get_resource_directory

    if main.dead or main.moons < 1 or main.no_faith or current_group(main, game.clan) is None:
        return
    pool = companions(main, owner, game)
    rng.shuffle(pool)
    # Track repetitions within this batch without clearing unrelated short events.
    batch = getattr(game, "_ww_faith_batch", None)
    if batch is None or batch[0] is not game.cur_events_list or batch[1] != game.clan.age:
        batch = game._ww_faith_batch = (game.cur_events_list, game.clan.age, set())
    row, other = select(main, pool, game.clan, catalogue(get_resource_directory()),
                        event_filters, rng, batch[2])
    if row is not None:
        batch[2].add(row["event_id"])
        resolve(row, main, other, game, event_class, apply, change_relationship_values)
