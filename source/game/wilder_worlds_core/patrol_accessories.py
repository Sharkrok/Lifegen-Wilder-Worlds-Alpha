from copy import deepcopy
from .record_copy import copy_json_record
from functools import wraps
from hashlib import sha256
from html import escape, unescape
import random
import re
from uuid import uuid4

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .object_graph import Graph
from .twoleg_food import tick

RECEIPT = "ww_patrol_accessory_receipt"
TROPHY_TEXT = (
    "Hissing, p_l bowls the kittypet over, and with a ripping sound, the bat-wing harness tears loose. "
    "The plump cat's crying increases in volume as they flee. p_l brings the costume back to camp to boast."
)
DECLINED_TEXT = (
    "app1 tries to give app2 a shell, but {PRONOUN/app2/subject} {VERB/app2/do/does}n't want it. "
    "The crestfallen app1 keeps the shell and slinks off."
)
SPECS = {
    "general/border.json": (
        (
            "gen_bord_kittybat",
            "antag_success_outcomes",
            0,
            "2d545cb771bb3bce68142137c8b7878503895b54cdbf999cd4f2b54af5297238",
            "p_l",
            ("BATHARNESS",),
            "bat_trophy",
            TROPHY_TEXT,
        ),
    ),
    "general/medcat.json": (
        (
            "gen_med_romance_greenleaf2",
            "success_outcomes",
            1,
            "2414d9ed64044e383710d8907ad308c9115f54d8595f29dff0c3b683a436c3e3",
            "p_l",
            None,
            "flower_kept",
            None,
        ),
        (
            "gen_med_gatheringjuniper_greenleaf2",
            "success_outcomes",
            1,
            "e568c27fe80c821574ded22d989cd877b6c637daf0660cbb81396ad52205462d",
            "app1",
            ("JUNIPER",),
            "juniper_greenleaf",
            None,
        ),
        (
            "gen_med_gatheringjuniper_newleaf2",
            "success_outcomes",
            1,
            "c242c34724789e1871d9d9e80d9b7cc772248b3d368775ad9207ab39b7405553",
            "app1",
            ("JUNIPER",),
            "juniper_newleaf",
            None,
        ),
        (
            "gen_med_gatheringcatmint_leaf-fall3",
            "success_outcomes",
            2,
            "de21723e2dc5e3a8a8e3db457ca71067e2141fbac480d9f436994f998c230eff",
            ("patrol", "-s_c"),
            ("DRY CATMINT",),
            "wilted_catmint_helpers",
            None,
        ),
    ),
    "beach/training/any.json": (
        (
            "bch_train_shellhunt1",
            "success_outcomes",
            2,
            "6e7ab34ef4ba04b36472f4513638a724bae8d7cd81ad6a0e456735e20b8ecd2a",
            "app2",
            ("SNAILSHELL",),
            "shell_accepted",
            None,
        ),
        (
            "bch_train_shellhunt1",
            "fail_outcomes",
            0,
            "51d203cfdcd4c768fea91bdfdb460a53bbf1164a304a0170206b8d0f4ed0621a",
            "app1",
            ("SNAILSHELL",),
            "shell_kept",
            DECLINED_TEXT,
        ),
    ),
}

FLOWER_GIFT = (
    "POPPY",
    "ORANGE POPPY",
    "CYAN POPPY",
    "WHITE POPPY",
    "PINK POPPY",
    "DAISIES",
    "DIANTHUS",
    "BLEEDING HEARTS",
    "FRANGIPANI",
    "BLUE GLORY",
    "CATNIP FLOWER",
    "BLANKET FLOWER",
    "ALLIUM",
    "LACELEAF",
    "PURPLE GLORY",
)
CROWNS = (
    "POPPYCROWN",
    "DANDELIONCROWN",
    "PURPLEFLOWERCROWN",
    "BLUEFLOWERCROWN",
    "YELLOWFLOWERCROWN",
)


STANDARD = {
    "beach/training/any.json": (
        (
            "bch_train_shellhunt1",
            "success_outcomes",
            0,
            "65f995f6ed28efd2b742c41044cfc4b823838b3bcea045031055f1bd48494b30",
            (),
            ("app1",),
            ("SEAWEED",),
        ),
    ),
    "lifegen/app.json": (
        (
            "lifegen_app1",
            "success_outcomes",
            3,
            "e0889b1877e3ba1ac0e031f71addc90526ced5095200e1246f4fc0cb3a6366a2",
            (),
            ("r_c:0",),
            FLOWER_GIFT,
        ),
    ),
    "lifegen/general.json": (
        (
            "LG_halloween_SQ2",
            "success_outcomes",
            0,
            "3e2e66ae62df80c84e300f414829cddba16ef0f4402a4a91624474f19ff7713f",
            ("y_c",),
            ("y_c",),
            None,
        ),
        (
            "LG_halloween_SQ2",
            "success_outcomes",
            1,
            "1db1b2c40c636e8aebd075c7e402df5863650e134aef75bff6cb8909d04fdd0e",
            ("y_c",),
            ("y_c",),
            None,
        ),
    ),
    "lifegen/date.json": (
        (
            "date_flower",
            "success_outcomes",
            0,
            "b8531890cdd81c1bb4f4037bb8216f3c3808f777f1dd8c4ff70136f564e0aa74",
            ("p_l",),
            ("r_c",),
            FLOWER_GIFT,
        ),
        (
            "shunned_poly_date_J1",
            "success_outcomes",
            0,
            "9f539b453f4c3911282ad7bde19ac4ed3e809e1612d67e28e6e555c50f52221b",
            ("p_l", "o_c1", "r_c"),
            ("patrol",),
            CROWNS,
        ),
        (
            "poly_date_SQ1",
            "success_outcomes",
            3,
            "5cabd853899644e84531a4e10428dbde6f58c4654c6731abbfa42d2a21c174ab",
            ("p_l", "o_c1", "r_c"),
            ("patrol", "-r_c"),
            ("FLOWER MOSS",),
        ),
    ),
}


def corrected(rows, location):
    if location not in SPECS and location not in STANDARD:
        return rows
    import i18n
    from .accessory_milestones import FLOWERS

    result = copy_json_record(rows)
    for identifier, field, index, expected, holder, items, key, text in SPECS.get(
        location, ()
    ):
        matches = [row for row in result if row["patrol_id"] == identifier]
        if len(matches) != 1:
            raise ValueError("Reviewed accessory patrol identity needs review")
        outcome = matches[0][field][index]
        if i18n.config.get("locale") == "en":
            known = {expected} | (
                {sha256(text.encode()).hexdigest()} if text is not None else set()
            )
            if sha256(outcome["text"].encode()).hexdigest() not in known:
                raise ValueError("Reviewed accessory outcome wording needs review")
            if text is not None:
                outcome["text"] = text
        block = dict(
            cats=[holder] if isinstance(holder, str) else list(holder),
            accessory=list(items) if items is not None else sorted(FLOWERS),
            ww_inventory_only=True,
            ww_reward=key,
        )
        if not isinstance(holder, str):
            block["ww_multiple_holders"] = True
        if outcome.get("accessory") not in (None, [], [block]):
            raise ValueError(
                "Reviewed accessory outcome already has a different reward"
            )
        outcome["accessory"] = [block]
    for identifier, field, index, expected, previous, holders, items in STANDARD.get(
        location, ()
    ):
        matches = [row for row in result if row["patrol_id"] == identifier]
        if len(matches) != 1:
            raise ValueError("Reviewed personal gift patrol identity needs review")
        outcome = matches[0][field][index]
        if (
            i18n.config.get("locale") == "en"
            and sha256(outcome["text"].encode()).hexdigest() != expected
        ):
            raise ValueError("Reviewed personal gift wording needs review")
        if items is None:
            from scripts.cat.pelts import Pelt

            options = sorted(
                item for item in Pelt.collar_accessories if "_BELL_" in item
            )
            previous_options = ["COLLAR"]
            if not options:
                raise ValueError("The haunting needs an existing belled collar")
        else:
            options = previous_options = list(items)
        blocks = outcome.get("accessory") or []
        if blocks:
            if (
                len(blocks) != 1
                or tuple(blocks[0].get("cats", ())) not in (previous, holders)
                or blocks[0].get("accessory") not in (previous_options, options)
            ):
                raise ValueError("Reviewed personal gift reward needs review")
            blocks[0]["cats"] = list(holders)
            blocks[0]["accessory"] = options
        else:
            outcome["accessory"] = [dict(cats=list(holders), accessory=options)]
    return result


def install_patrol(owner):
    if owner.__dict__.get("_ww_item_sessions", False):
        return
    native = owner.add_patrol_cats

    @wraps(native)
    def add(self, *args, **kwargs):
        result = native(self, *args, **kwargs)
        self._ww_item_session = uuid4().hex
        self._ww_item_result = None
        return result

    owner.add_patrol_cats = add
    owner._ww_item_sessions = True


def choices(block):
    from scripts.cat.pelts import Pelt
    from scripts.game_structure.game.settings import game_setting_get

    all_items = set(Pelt.all_lifegen_accessories) | set(Pelt.all_clangen_accessories)
    selected = set(
        Pelt.all_lifegen_accessories
        if game_setting_get("lifegen_sprite_changes")
        else Pelt.all_clangen_accessories
    )
    possible = set(block["accessory"]) & all_items

    return sorted(possible & selected or possible)


def checkpoint(outcome, patrol, game, owner):
    graph = Graph()
    for value in (
        outcome,
        patrol,
        game.clan,
        game.clan.herb_supply,
        game.clan.freshkill_pile,
        *game.clan.all_other_clans,
    ):
        graph.object(value)
    graph.visit(game.cur_events_list)
    for store in getattr(game.clan.herb_supply, "_storage_groups", {}).values():
        for entries in store.values():
            for entry in entries:
                graph.object(entry)
    for cat in owner.all_cats.values():
        for value in (
            cat,
            cat.status,
            cat.pelt,
            cat.history,
            cat.personality,
            cat.inheritance,
            cat.skills,
            cat.skills.primary,
            cat.skills.secondary,
            *cat.relationships.values(),
        ):
            graph.object(value)
    return graph


def gift_donors(outcome, patrol, recipient, owner, game, reward=None):
    from .automatic_patrol_gifts import specification, participants
    from .gift_participants import patrol_pair, patrol_scene

    spec = specification(outcome, patrol)
    if spec is not None:
        pairs = participants(spec, patrol, getattr(patrol, "chosen_lifegen_cats", ()), owner) or ()
        return [giver for giver, receiver in pairs if receiver is recipient]
    scene = patrol_scene(outcome, patrol)
    if scene in ("medicine", "shell") or reward in ("flower_kept", "shell_accepted"):
        pair = patrol_pair("medicine" if scene == "medicine" or reward == "flower_kept" else "shell", patrol, owner, game)
        return [pair[0]] if pair is not None and pair[1] is recipient else []
    event = patrol.patrol_event
    if (event.patrol_id == "date_flower" and event.success_outcomes[0] is outcome
            and recipient is patrol.random_cat and patrol.patrol_leader is not recipient):
        return [patrol.patrol_leader]
    return []


def gift_options(donors, cat, possible, game):
    from .accessory_talk import familiar, gift_pool

    player = game.clan.your_cat
    giver = next((giver for giver in donors if giver is not player and familiar(giver, cat)), None)
    return gift_pool(giver, cat, possible, player) if giver is not None else possible


def gift_outcome(donors, cat, item, game):
    from .accessory_talk import gift_reaction, gift_effect

    for giver in donors:
        if giver is not game.clan.your_cat:
            gift_effect(giver, cat, gift_reaction(giver, cat, item, game.clan.your_cat))


def award(patrol, targets, source, game, owner, outcome=None):
    import i18n

    origin = groups(game.clan).get(
        current_group(patrol.patrol_leader, game.clan), game.clan
    )
    notices = []
    for block, cat, possible in targets:
        donors = gift_donors(outcome, patrol, cat, owner, game, block['ww_reward']) if outcome is not None else []
        possible = [item for item in possible if item not in cat.pelt.inventory] or possible
        item = random.choice(
            gift_options(donors, cat, possible, game)
        )
        added = item not in cat.pelt.inventory
        if added:
            cat.pelt.inventory.append(item)
            gift_outcome(donors, cat, item, game)
        name, label = (
            escape(str(cat.name)),
            escape(str(i18n.t("cat.accessories." + item, count=1))),
        )
        text = (
            f"Added to {name}'s inventory: {label}."
            if added
            else f"{name} already has {label} in their inventory."
        )
        key = (
            f"patrol_accessory|{patrol._ww_item_session}|{block['ww_reward']}|{cat.ID}"
        )
        people = list(dict.fromkeys([*patrol.patrol_cats, cat]))
        plain = unescape(re.sub(r"<[^>]+>", "", source + " " + text))
        brook_record_life(
            people,
            tick(game) // 4,
            origin.name,
            "Patrol accessory received",
            plain,
            dict(
                patrol=patrol.patrol_event.patrol_id,
                recipient=cat.ID,
                accessory=item,
                givers=[giver.ID for giver in donors],
                added_to_inventory=added,
                ww_tick=tick(game),
                session=patrol._ww_item_session,
            ),
            key=key,
        )
        notices.append(text)
    return " ".join(notices)


def install_outcome(owner, game, cats):
    if owner.__dict__.get("_ww_inventory_rewards", False):
        return
    native, native_accessories = owner.execute_outcome, owner._handle_accessories
    native_item = getattr(owner, "_PatrolOutcome__handle_accs", None)

    if native_item is not None:
        @wraps(native_item)
        def item_award(self, cat, possible):
            patrol = getattr(self, "_ww_gift_patrol", None)
            donors = gift_donors(self, patrol, cat, cats, game) if patrol is not None else []
            if donors:
                from scripts.cat.pelts import Pelt
                from scripts.game_structure.game.settings import game_setting_get

                categories = Pelt.lifegen_acc_categories if game_setting_get("lifegen_sprite_changes") else Pelt.clangen_acc_categories
                possible = [item for entry in possible for item in categories.get(entry, (entry,))]
                possible = gift_options(donors, cat, possible, game)
            item = native_item(self, cat, possible)
            if item:
                gift_outcome(donors, cat, item, game)
            return item

        owner._PatrolOutcome__handle_accs = item_award

    @wraps(native_accessories)
    def accessories(self, *args, **kwargs):
        original = self.accessory
        self.accessory = [
            block for block in original if not block.get("ww_inventory_only")
        ]
        self._ww_gift_patrol = args[0] if args else kwargs.get("patrol")
        try:
            return native_accessories(self, *args, **kwargs)
        finally:
            self.accessory = original
            self._ww_gift_patrol = None

    @wraps(native)
    def execute(self, patrol, chosen_lifegen_cats=None):
        blocks = [block for block in self.accessory if block.get("ww_inventory_only")]
        if not blocks:
            return native(self, patrol, chosen_lifegen_cats or [])
        session = getattr(patrol, "_ww_item_session", None)
        if not isinstance(session, str) or not session:
            raise ValueError("The item reward needs an actual native patrol session")
        cached = getattr(patrol, "_ww_item_result", None)
        if (
            cached is not None
            and cached[0] == session
            and cached[1] is patrol.patrol_event
            and cached[2] is self
        ):
            return cached[3]
        from scripts.events_module.consequences import gather_cat_objects
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )

        targets = []
        for block in blocks:
            holders = gather_cat_objects(cats, block["cats"], patrol, self.stat_cat)
            possible = choices(block)
            if (
                not holders
                or (len(holders) != 1 and not block.get("ww_multiple_holders"))
                or not possible
                or any(
                    cat.dead or cat.faded or cats.all_cats.get(cat.ID) is not cat
                    for cat in holders
                )
            ):
                raise ValueError(
                    "The accessory reward needs its actual living holder and native asset"
                )
            targets.extend(
                (block, cat, possible)
                for cat in sorted(holders, key=lambda cat: cat.ID)
            )
        graph = checkpoint(self, patrol, game, cats)

        herb_feed = game.herb_events_list
        herbs_before = list(herb_feed)
        stream, saved = random.getstate(), switch_get_value(Switch.saved_clan)
        try:
            result = native(self, patrol, chosen_lifegen_cats or [])
            text, feedback, relations, art = result
            notice = award(patrol, targets, text, game, cats, self)
            result = (text.rstrip() + "\n\n" + notice, feedback, relations, art)
            patrol._ww_item_result = (session, patrol.patrol_event, self, result)
            switch_set_value(Switch.saved_clan, False)
            return result
        except BaseException:
            graph.restore()
            herb_feed[:] = herbs_before
            game.herb_events_list = herb_feed
            random.setstate(stream)
            switch_set_value(Switch.saved_clan, saved)
            raise

    owner._handle_accessories = accessories
    owner.execute_outcome = execute
    owner._ww_inventory_rewards = True
