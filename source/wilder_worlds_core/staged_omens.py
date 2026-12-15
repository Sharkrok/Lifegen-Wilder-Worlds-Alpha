from functools import wraps
from hashlib import sha256
from html import escape

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group, member
from .object_graph import Graph
from .services import optional_callback
from . import omen_observations

RESOURCE = "events/lifegen_events/moon_events/living/general_no_kit.json"
EVENT = "rare63"
TEXT = (
    "There's an uneasiness in the camp today. A blue butterfly was found torn up "
    "in the clearing. No one seems to know anything, but everycat agrees it "
    "probably isn't a good sign..."
)
HISTORY = "brook_symbolic_schemes"
SCHEMERS = frozenset(
    (
        "ambitious",
        "sneaky",
        "cunning",
        "manipulative",
        "vengeful",
        "bloodthirsty",
        "cold",
        "shameless",
        "secretive",
    )
)
COOLDOWN_MOONS = 6
VISIBLE_SIGN = (
    "A torn blue butterfly lay in the camp clearing. Its meaning was unclear."
)


def present(owner, game):
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    away = optional_callback(game, "native.camp.away_on_journey")
    return [
        cat
        for cat in owner.all_cats.values()
        if member(cat, group)
        and not getattr(cat, "faded", False)
        and not getattr(cat, "example", False)
        and cat.in_camp
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and not cat.status.is_shunned(group)
        and (physical(cat) if physical is not None else not (away and away(cat)))
    ]


def symbol(cat):
    accessories = getattr(getattr(cat, "pelt", None), "accessory", ()) or ()
    if isinstance(accessories, str):
        accessories = [accessories]
    labels = [
        str(getattr(value, "value", value)).casefold().replace("_", " ")
        for value in accessories
    ]
    if any("blue" in label and "butterfly" in label for label in labels):
        return "their blue butterfly accessory"
    name = str(cat.name).casefold()
    if "butterfly" in name:
        return "the butterfly in their name"
    if "blue" in name:
        return "the blue in their name"
    return None


def candidates(owner, game):
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    if player.dead or player.moons < 1 or group is None:
        return []
    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    roster = present(owner, game)
    if player not in roster:
        return []
    targets = [(cat, meaning) for cat in roster if (meaning := symbol(cat))]
    pairs = []
    for culprit in roster:
        if (
            culprit is player
            or culprit.moons < 12
            or culprit.not_working()
            or str(culprit.personality.trait).casefold() not in SCHEMERS
            or culprit.status.is_shunned(group)
        ):
            continue
        prior = (culprit.history.beginning or {}).get(HISTORY, ())
        if any(
            isinstance(row, dict)
            and type(row.get("moon")) is int
            and 0 <= now.moon - row["moon"] < COOLDOWN_MOONS
            for row in prior
        ):
            continue
        for target, meaning in targets:
            relation = culprit.relationships.get(target.ID)
            if target is not culprit and getattr(relation, "like", 0) <= -20:
                pairs.append((culprit, target, meaning))
    return pairs


def publish(event, owner, game, rng):
    pairs = candidates(owner, game)
    observers = present(owner, game)
    if game.clan.your_cat not in observers:
        return False
    pairs = [pair for pair in pairs if pair[0] in observers and pair[1] in observers]
    if not pairs:
        return False
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    stream = rng.getstate()
    saved = switch_get_value(Switch.saved_clan)
    graph = Graph()
    graph.object(event)
    try:
        culprit, target, meaning = rng.choice(pairs)
        for cat in observers:
            graph.object(cat.history)
        graph.object(culprit.history)
        now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
        row = dict(
            moon=now.moon,
            ww_tick=now.tick,
            clan_group=current_group(culprit, game.clan),
            event_key=EVENT,
            culprit_id=str(culprit.ID),
            target_id=str(target.ID),
            symbol="torn blue butterfly",
            meaning=meaning,
            motive="discredit a disliked Clanmate",
            fabricated=True,
            evidence="The culprit deliberately tore and placed the butterfly in the clearing.",
            revealed_to_clan=False,
        )
        if culprit.history.beginning is None:
            culprit.history.beginning = {}
        culprit.history.beginning.setdefault(HISTORY, []).append(row)
        observations = [
            omen_observations.remember(cat, owner, game, VISIBLE_SIGN)
            for cat in observers
            if cat.moons >= 1
        ]
        row["observation_source"] = dict(
            world=str(game.clan.name), group=row["clan_group"], tick=now.tick
        )
        row["observed_by"] = [observation["observer"] for observation in observations]
        player = game.clan.your_cat
        event.text = (
            "Cats gather around a torn blue butterfly in the camp clearing. "
            f"{escape(str(player.name))} studies the scattered pieces, but cannot tell "
            "how they came to be there or whether they mean anything."
        )

        event.cats_involved = [player.ID]
        event._brook_symbolic_scheme = True
        switch_set_value(Switch.saved_clan, False)
    except BaseException:
        graph.restore()
        rng.setstate(stream)
        switch_set_value(Switch.saved_clan, saved)
        raise
    return True


def install(events):
    if getattr(events, "_ww_staged_omens_installed", False):
        return
    original_load = events.load_lang_resource

    @wraps(original_load)
    def load(location, *args, **kwargs):
        rows = original_load(location, *args, **kwargs)
        if str(location).replace("\\", "/") == RESOURCE and isinstance(rows, dict):
            entry = rows.get(EVENT)
            if (
                isinstance(entry, dict)
                and entry.get("event") == TEXT
                and not candidates(events.Cat, events.game)
            ):
                return {key: row for key, row in rows.items() if key != EVENT}
        return rows

    def wrap_generator(original):
        @wraps(original)
        def generate(*args, **kwargs):
            before = {id(event) for event in events.game.cur_events_list}
            result = original(*args, **kwargs)
            for event in list(events.game.cur_events_list):
                if id(event) in before or event.text != TEXT:
                    continue
                try:
                    committed = publish(event, events.Cat, events.game, events.random)
                except BaseException:
                    discard(event, kwargs.get("shown"))
                    raise
                if not committed:
                    discard(event, kwargs.get("shown"))
            return result

        return generate

    def discard(event, shown):
        if event in events.game.cur_events_list:
            events.game.cur_events_list.remove(event)
        signature = sha256(TEXT.encode()).hexdigest()
        if shown is not None and signature in shown:
            shown.remove(signature)

    events.load_lang_resource = load
    events.generate_lifegen_events = wrap_generator(events.generate_lifegen_events)

    handlers = getattr(events, "_ww_narrative_handlers", None)
    if handlers is not None:
        handlers["generate_lifegen_events"] = wrap_generator(
            handlers["generate_lifegen_events"]
        )
    events._ww_staged_omens_installed = True
