from html import escape
import random

from . import affectionate_gifts as gifts
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .object_graph import Graph
from .sneaking import history, present
from .twoleg_food import tick

SCENES = frozenset(("nesting", "trinket", "flower", "kit_flower", "small_feather"))
FEATHERS = frozenset(
    (
        "RED FEATHERS",
        "BLUE FEATHERS",
        "JAY FEATHERS",
        "GULL FEATHERS",
        "SPARROW FEATHERS",
    )
)
TRINKETS = frozenset(("HEARTCHARMS", "VINE", "PINECONE"))
RECEIPT = "ww_monthly_accessory_receipt"


def pool(scene, recipient, *, match_eyes=True):
    from scripts.cat.pelts import Pelt
    from scripts.game_structure.game.settings import game_setting_get
    from .accessory_milestones import FLOWERS

    stock = set(
        Pelt.all_lifegen_accessories
        if game_setting_get("lifegen_sprite_changes")
        else Pelt.all_clangen_accessories
    )
    choices = stock & (
        FEATHERS
        if scene in ("nesting", "small_feather")
        else TRINKETS
        if scene == "trinket"
        else FLOWERS
    )
    if scene == "flower" and match_eyes:
        eyes = str(recipient.pelt.eye_colour).lower()
        themes = (
            (
                ("blue", "cyan", "ice"),
                {"CYAN POPPY", "BLUE GLORY", "BLUEBELLS", "FORGET ME NOTS"},
            ),
            (
                ("yellow", "gold", "amber", "copper"),
                {"DAISY", "DAISIES", "PRAIRIE FIRE"},
            ),
            (("green", "hazel"), {"CLOVER", "LILYPAD"}),
            (
                ("pink", "purple", "lavender"),
                {"PINK POPPY", "PURPLE GLORY", "LAVENDER"},
            ),
        )
        for colors, flowers in themes:
            if any(color in eyes for color in colors) and choices & flowers:
                choices &= flowers
                break
    return sorted(choices)


def publish(pair, text, involved, game, owner, *, shown=None, signature=None):
    from .close_gifts import close_ties
    from .accessory_talk import familiar, gift_pool, gift_reaction, gift_effect

    giver, recipient, scene = pair
    if scene not in SCENES:
        return False
    group = current_group(recipient, game.clan)
    if (
        not present(giver, owner, game)
        or not present(recipient, owner, game)
        or group != current_group(giver, game.clan)
        or not close_ties(giver, recipient)
    ):
        return False
    key = f"monthly_accessory|{tick(game)}|{scene}|{giver.ID}|{recipient.ID}"
    if any(
        row.get("key") == key for row in history(recipient).get("brook_life_events", ())
    ):
        return False
    player = game.clan.your_cat
    choices = pool(scene, recipient, match_eyes=giver is player or not familiar(giver, recipient))
    if not choices:
        return False
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from scripts.event_class import Single_Event
    import i18n

    graph = Graph()
    graph.visit(game.cur_events_list)
    graph.visit(shown)
    for cat in (giver, recipient):
        for value in (cat, cat.pelt, cat.history, *cat.relationships.values()):
            graph.object(value)
    stream, saved = random.getstate(), switch_get_value(Switch.saved_clan)
    try:
        choices = [item for item in choices if item not in recipient.pelt.inventory] or choices
        item = random.choice(gift_pool(giver, recipient, choices, player))
        added = item not in recipient.pelt.inventory
        gifts.apply(giver, recipient, scene)
        reaction = gift_reaction(giver, recipient, item, player) if added else None
        gift_effect(giver, recipient, reaction)
        if added:
            recipient.pelt.inventory.append(item)
        label = escape(str(i18n.t("cat.accessories." + item, count=1)))
        name = escape(str(recipient.name))
        notice = (
            f"Added to {name}'s inventory: {label}."
            if added
            else f"{name} already has {label} in their inventory."
        )
        brook_record_life(
            [giver, recipient],
            tick(game) // 4,
            groups(game.clan)[group].name,
            "Monthly accessory gift",
            text + " " + notice,
            dict(
                giver=giver.ID,
                recipient=recipient.ID,
                accessory=item,
                preference=reaction,
                scene=scene,
                added_to_inventory=added,
                ww_tick=tick(game),
            ),
            key=key,
        )
        source = Single_Event(
            text.rstrip() + "\n\n" + notice,
            "alert",
            list(dict.fromkeys([*involved, giver.ID, recipient.ID])),
        )
        source._ww_event_unknown_fields = {RECEIPT: key}
        game.cur_events_list.insert(0, source)
        if shown is not None and signature is not None and signature not in shown:
            shown.append(signature)
        switch_set_value(Switch.saved_clan, False)
        return True
    except BaseException:
        graph.restore()
        random.setstate(stream)
        switch_set_value(Switch.saved_clan, saved)
        raise
