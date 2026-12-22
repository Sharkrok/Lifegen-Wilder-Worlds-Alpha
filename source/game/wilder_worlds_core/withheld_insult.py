from copy import deepcopy
from functools import wraps

FIELD = "insult_withheld"
PENDING = "_ww_pending_insult_action"
EVENT = "_ww_insult_event_before"
ATTRIBUTES = (
    "_like",
    "_comfort",
    "_trust",
    "no_longer_neutral",
    "_ww_weekly_social",
    "_ww_weekly_social_applying",
)
ABSENT = object()


SCENES = frozenset(("insult_1", "insult_2", "insult_sam1"))


def clock(game):
    from integration.quarter_moon.clock import Calendar, integer

    moon = integer(game.clan.age, "dialogue Clan moon")
    if getattr(game, "_ww_weekly_loop_enabled", False):
        return [
            "week",
            Calendar.load(moon, getattr(game.clan, "_ww_weekly_clock", None)).tick,
        ]
    return ["moon", moon]


def marked(possible):

    result = possible
    for key, block in possible.items():
        if key not in SCENES or not isinstance(block, dict) or FIELD in block:
            continue
        if result is possible:
            result = dict(possible)
        result[key] = dict(block, **{FIELD: True})
    return result


def relation(source, target):
    record = source.relationships.get(target.ID)
    if record is None:
        return dict(record=None, fields=None, serialized=None)
    if record.cat_from is not source or record.cat_to is not target:
        return None
    return dict(
        record=record,
        fields={
            key: deepcopy(getattr(record, key))
            for key in ATTRIBUTES
            if hasattr(record, key)
        },
        serialized=deepcopy(record.to_dict()),
    )


def same_relation(source, target, snapshot):
    if snapshot is None:
        return False
    current = relation(source, target)
    return (
        current is not None
        and current["record"] is snapshot["record"]
        and current["fields"] == snapshot["fields"]
        and current["serialized"] == snapshot["serialized"]
    )


def restore_relation(source, target, before):
    record = before["record"]
    if record is None:
        source.relationships.pop(target.ID, None)
        return

    for key in ATTRIBUTES:
        if key in before["fields"]:
            setattr(record, key, deepcopy(before["fields"][key]))
        elif hasattr(record, key):
            delattr(record, key)


def action_result(game, player, speaker, existing):
    state = getattr(game.clan, "_ww_journal", None)
    if state is None or state.error:
        return None
    with state.lock:
        sequence = state.extra.get("interaction_sequence")
        rows = [
            (uid, row)
            for uid, row in state.records.items()
            if uid not in existing
            and row.get("interaction_sequence") == sequence
            and row.get("category") == "Insult action result"
            and row.get("interaction") == {"action": "insult"}
            and row.get("cats") == sorted((str(player.ID), str(speaker.ID)))
        ]
        if len(rows) != 1:
            return None
        uid, row = rows[0]
        return dict(state=state, uid=uid, row=deepcopy(row))


def valid(pending, game, registry, player, speaker):
    if (
        not isinstance(pending, dict)
        or game.clan is not pending["clan"]
        or player is not pending["player"]
        or speaker is not pending["speaker"]
        or game.clan.your_cat is not player
        or registry.get(str(player.ID)) is not player
        or registry.get(str(speaker.ID)) is not speaker
        or (player.status.group_ID, speaker.status.group_ID) != pending["groups"]
        or getattr(speaker, "insulted", ABSENT) != pending["after_flag"]
    ):
        return False
    if clock(game) != pending["clock"]:
        return False
    if not all(
        same_relation(a, b, snap)
        for (a, b), snap in zip(
            ((player, speaker), (speaker, player)), pending["after"]
        )
    ):
        return False
    result = pending["result"]
    if result is not None:
        state = getattr(game.clan, "_ww_journal", None)
        if state is not result["state"]:
            return False
        with state.lock:
            if state.records.get(result["uid"]) != result["row"]:
                return False
    return True


def withhold(pending, response=None):
    player, speaker = pending["player"], pending["speaker"]
    for (a, b), before in zip(
        ((player, speaker), (speaker, player)), pending["before"]
    ):
        restore_relation(a, b, before)
    if pending["before_flag"] is ABSENT:
        if hasattr(speaker, "insulted"):
            delattr(speaker, "insulted")
    else:
        speaker.insulted = pending["before_flag"]
    result = pending["result"]
    if result is not None:
        state = result["state"]
        with state.lock:
            row = deepcopy(result["row"])
            row["category"] = "Insult withheld"
            row["text"] = response or "You held back. No insult was delivered."
            row["interaction"] = dict(row["interaction"], delivered=False)
            row.pop("insult_context_before", None)

            state.records[result["uid"]] = row
            state.dirty = True


def install(profile_owner, dialogue_owner, game, cat_owner):
    if getattr(profile_owner, "_ww_withheld_insult_installed", False):
        return
    native_event = profile_owner.handle_event
    native_action = profile_owner.affect_relationship
    native_choose = dialogue_owner.choose_dialogue

    @wraps(native_event)
    def event(self, value):
        speaker = getattr(self, "the_cat", None)
        prior = getattr(self, EVENT, ABSENT)
        setattr(self, EVENT, (speaker, getattr(speaker, "insulted", ABSENT)))
        try:
            return native_event(self, value)
        finally:
            if prior is ABSENT:
                delattr(self, EVENT)
            else:
                setattr(self, EVENT, prior)

    @wraps(native_action)
    def action(self, talk_type=""):
        setattr(game, PENDING, None)
        player = getattr(getattr(game, "clan", None), "your_cat", None)
        speaker = getattr(self, "the_cat", None)
        registry = cat_owner.all_cats
        if (
            talk_type != "insult"
            or player is None
            or speaker is None
            or player is speaker
            or registry.get(str(player.ID)) is not player
            or registry.get(str(speaker.ID)) is not speaker
        ):
            return native_action(self, talk_type)
        before = (relation(player, speaker), relation(speaker, player))
        if any(row is None for row in before):
            return native_action(self, talk_type)
        event_before = getattr(self, EVENT, None)
        before_flag = (
            event_before[1]
            if event_before is not None and event_before[0] is speaker
            else getattr(speaker, "insulted", ABSENT)
        )
        state = getattr(game.clan, "_ww_journal", None)
        existing = (
            set(state.records) if state is not None and not state.error else set()
        )
        pending = dict(
            clan=game.clan,
            player=player,
            speaker=speaker,
            before=before,
            groups=(player.status.group_ID, speaker.status.group_ID),
            clock=clock(game),
            before_flag=before_flag,
        )
        result = native_action(self, talk_type)
        pending.update(
            after=(relation(player, speaker), relation(speaker, player)),
            after_flag=getattr(speaker, "insulted", ABSENT),
            result=action_result(game, player, speaker, existing),
        )
        setattr(game, PENDING, pending)
        return result

    @wraps(native_choose)
    def choose(self, possible_dialogue, flirt=False):
        pending = getattr(game, PENDING, None)
        setattr(game, PENDING, None)
        player, speaker = getattr(self, "you", None), getattr(self, "cat", None)
        from scripts.game_structure.game.switches import Switch, switch_get_value

        matching = (
            isinstance(pending, dict)
            and pending["player"] is player
            and pending["speaker"] is speaker
            and flirt is False
            and switch_get_value(Switch.talk_category) == "insult"
        )
        source = marked(possible_dialogue)
        prepared = source
        ready = matching and valid(pending, game, cat_owner.all_cats, player, speaker)
        if matching and not ready:
            prepared = {
                key: block
                for key, block in source.items()
                if block.get(FIELD) is not True
            }
        prior_talks = tuple(game.clan.talks)
        key, block = native_choose(self, prepared, flirt)
        if ready and block.get(FIELD) is not True and valid(pending, game, cat_owner.all_cats, player, speaker):
            from .clan_stories import delivered_insult

            reaction = delivered_insult(player, speaker, game)
            if reaction:
                forgiven, text = reaction
                if forgiven:
                    withhold(pending, text)
                self.cat_dict = {"t_c": speaker, "y_c": player}
                return key, {"intro": [text]}
        if not ready or block.get(FIELD) is not True:
            return key, block
        if valid(pending, game, cat_owner.all_cats, player, speaker):
            withhold(pending)
            return key, block

        if tuple(game.clan.talks) == prior_talks + (key,):
            game.clan.talks.pop()
        alternatives = {k: b for k, b in source.items() if b.get(FIELD) is not True}
        return native_choose(self, alternatives, flirt)

    profile_owner.handle_event = event
    profile_owner.affect_relationship = action
    dialogue_owner.choose_dialogue = choose
    profile_owner._ww_withheld_insult_installed = True
