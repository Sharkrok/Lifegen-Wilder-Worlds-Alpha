from html import escape
from hashlib import sha256
from .hearing_jurisdiction import current_group, member, official
from .leadership_journey import tick, change
from .services import optional_callback, rank
from .object_graph import Graph

KEY = "ww_leadership_decisions"
META = "_ww_leadership_decision"
PERIOD = 8
AMBITIOUS = frozenset(("ambitious", "arrogant", "bossy", "smug", "shameless"))


def audience(owner, game, group):
    away = optional_callback(game, "native.camp.away_on_journey")
    provider = optional_callback(game, "native.camp.physical-presence")
    physical = provider() if provider is not None else None
    return [
        cat
        for cat in owner.all_cats.values()
        if member(cat, group)
        and cat.moons >= 1
        and getattr(cat, "in_camp", False)
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and (physical(cat) if physical is not None else not (away and away(cat)))
    ]


def opinion(cat, leader, chosen, candidates, *, mentored, kinship):
    if cat is leader or cat is chosen or cat.moons < 6:
        return ("neutral", "", ())
    relation = cat.relationships.get(chosen.ID)
    trust, respect, like = (
        getattr(relation, key, 0) for key in ("trust", "respect", "like")
    )
    if min(trust, respect) <= -20:
        return (
            "oppose",
            f"has little confidence in {chosen.name}’s judgment",
            (("trust", -2), ("respect", -2)),
        )
    principled = getattr(cat.personality, "lawfulness", 8) >= 12
    if kinship and principled:
        return (
            "oppose",
            f"questions appointing the leader’s {kinship} while other qualified warriors were available",
            (("trust", -3), ("respect", -2)),
        )
    if not mentored and principled:
        return (
            "oppose",
            f"worries that {chosen.name} has not mentored an apprentice",
            (("respect", -2),),
        )
    if (
        cat.ID in candidates
        and str(cat.personality.trait).lower() in AMBITIOUS
        and trust < 30
        and like < 40
    ):
        return (
            "oppose",
            "had hoped to be chosen and feels passed over",
            (("respect", -1),),
        )
    if trust >= 30 and respect >= 20:
        return (
            "support",
            f"trusts {chosen.name}’s ability to serve",
            (("trust", 1), ("respect", 1)),
        )
    return ("neutral", "has not taken a side", ())


def _rows(leader):
    data = (leader.history.beginning or {}).get(KEY, [])
    return data if isinstance(data, list) else []


def record(
    owner,
    game,
    leader,
    chosen,
    candidates,
    *,
    mentored,
    selection=None,
    announcement=None,
):

    group = current_group(chosen, game.clan)
    if (
        group is None
        or leader is None
        or owner.all_cats.get(str(leader.ID)) is not leader
        or owner.all_cats.get(str(chosen.ID)) is not chosen
        or leader is not official(owner, game.clan, group, "leader")
        or rank(leader) != "leader"
        or chosen is not official(owner, game.clan, group, "deputy")
        or rank(chosen) != "deputy"
    ):
        return None
    now = tick(game)
    key = f"deputy|{group}|{leader.ID}|{chosen.ID}|{now}"
    existing = next(
        (
            row
            for row in _rows(leader)
            if isinstance(row, dict) and row.get("key") == key
        ),
        None,
    )
    if existing is not None:
        return existing
    candidates = tuple(dict.fromkeys(str(i) for i in candidates))
    family = (selection or {}).get("family")
    kinship = None
    if (
        isinstance(family, dict)
        and family.get("clan") is game.clan
        and family.get("leader") is leader
        and family.get("group") == group
        and family.get("tick") == now
        and any(kind is None for kind in family.get("kinships", {}).values())
    ):
        kinship = family.get("kinships", {}).get(chosen.ID)
    people = audience(owner, game, group)
    graph = Graph()
    graph.object(leader.history)
    graph.object(announcement)
    for cat in people:
        graph.object(cat)
        for relation in cat.relationships.values():
            graph.object(relation)
    try:
        reactions = []
        for cat in people:
            stance, reason, deltas = opinion(
                cat, leader, chosen, candidates, mentored=mentored, kinship=kinship
            )
            text = (
                f"{cat.name} {reason} after {leader.name} appoints {chosen.name} as deputy."
                if reason
                else ""
            )
            changes = change(cat, leader, deltas, text) if deltas else {}
            reactions.append(
                dict(
                    cat=cat.ID,
                    name=str(cat.name),
                    stance=stance,
                    reason=reason,
                    changes=changes,
                )
            )
        row = dict(
            schema=1,
            key=key,
            world=str(game.clan.name),
            group=group,
            leader=leader.ID,
            subject=chosen.ID,
            tick=now,
            kind="deputy",
            mentored=bool(mentored),
            kinship=kinship,
            candidates=list(candidates),
            names={leader.ID: str(leader.name), chosen.ID: str(chosen.name)},
            audience=[cat.ID for cat in people],
            reactions=reactions,
            discussed={},
        )
        from .event_records import at_meeting

        player = at_meeting(game, group)
        if player is not None and player.ID not in row["audience"]:
            row["audience"].append(player.ID)
        if leader.history.beginning is None:
            leader.history.beginning = {}
        leader.history.beginning.setdefault(KEY, []).append(row)
        if announcement is not None:
            voiced = [item for item in reactions if item["stance"] != "neutral"]
            comments = [f"{item['name']} {item['reason']}." for item in voiced[:4]]
            if len(voiced) > 4:
                comments.append(
                    f"{len(voiced) - 4} other Clanmates also voice opinions about the appointment."
                )
            if comments:
                announcement.text = (
                    announcement.text.rstrip() + " " + " ".join(comments)
                )
            announcement.cats_involved = list(
                dict.fromkeys(
                    [
                        *announcement.cats_involved,
                        leader.ID,
                        chosen.ID,
                        *(
                            item["cat"]
                            for item in reactions
                            if item["stance"] != "neutral"
                        ),
                    ]
                )
            )
            announcement.types = list(dict.fromkeys([*announcement.types, "relation"]))
        return row
    except BaseException:
        graph.restore()
        raise


def current(owner, game, *, key=None):
    player = getattr(game.clan, "your_cat", None)
    group = current_group(player, game.clan)
    if group is None:
        return None
    leader = official(owner, game.clan, group, "leader")
    deputy = official(owner, game.clan, group, "deputy")
    if (
        leader is None
        or deputy is None
        or rank(leader) != "leader"
        or rank(deputy) != "deputy"
        or owner.all_cats.get(str(leader.ID)) is not leader
        or owner.all_cats.get(str(deputy.ID)) is not deputy
    ):
        return None
    now = tick(game)
    for row in reversed(_rows(leader)):
        if (
            not isinstance(row, dict)
            or row.get("schema") != 1
            or row.get("kind") != "deputy"
            or row.get("world") != str(game.clan.name)
            or row.get("group") != group
            or row.get("leader") != str(leader.ID)
            or row.get("subject") != str(deputy.ID)
            or type(row.get("tick")) is not int
            or not 0 <= now - row["tick"] < PERIOD
            or not isinstance(row.get("key"), str)
            or key is not None
            and row["key"] != key
            or not isinstance(row.get("audience"), list)
            or not isinstance(row.get("reactions"), list)
            or any(not isinstance(i, str) for i in row["audience"])
            or any(
                not isinstance(item, dict)
                or not isinstance(item.get("cat"), str)
                or item.get("stance") not in ("oppose", "support", "neutral")
                or not isinstance(item.get("reason"), str)
                for item in row["reactions"]
            )
            or not isinstance(row.get("names"), dict)
            or any(
                not isinstance(row["names"].get(i), str) for i in (leader.ID, deputy.ID)
            )
            or not isinstance(row.get("discussed"), dict)
            or any(
                not isinstance(i, str)
                or not isinstance(people, list)
                or any(not isinstance(p, str) for p in people)
                for i, people in row["discussed"].items()
            )
        ):
            continue
        return row
    return None


def advance(owner, game):
    row = current(owner, game)
    opposed = (
        [
            r
            for r in row["reactions"]
            if r.get("stance") == "oppose"
            and member(owner.all_cats.get(r["cat"]), row["group"])
            and not owner.all_cats[r["cat"]].status.is_lost(row["group"])
            and not owner.all_cats[r["cat"]].status.is_exiled(row["group"])
        ]
        if row
        else []
    )
    known = row and str(game.clan.your_cat.ID) in row["audience"]
    from .clan_wars import active
    from .leader_counsel_facts import food

    war = active(game.clan, current_group(game.clan.your_cat, game.clan))
    supply = food(owner, game) if known and len(opposed) >= 2 and war is None else None
    urgent = war is not None or (supply is not None and supply["short"])
    if getattr(game.clan, "focus", "") == "leader" and (
        not known or len(opposed) < 2 or urgent
    ):
        game.clan.focus = ""
        game.clan.focus_moons = 0
        game.clan.focus_cat = None
    if (
        not urgent
        and known
        and len(opposed) >= 2
        and getattr(game.clan, "focus", "") in ("", "leader", "valentines")
    ):
        game.clan.focus = "leader"
        game.clan.focus_cat = owner.all_cats[row["leader"]]
        game.clan.focus_moons = (tick(game) - row["tick"]) // 4 + 1
        return True
    return False


def actor(owner, game, key, role):
    row = current(owner, game, key=key)
    return owner.all_cats.get(row[role]) if row else None


def dialogue(row, speaker):
    reaction = next(
        (item for item in row["reactions"] if item["cat"] == speaker.ID), None
    )
    if reaction is None:
        return None
    stance = reaction["stance"]
    reason = escape(reaction["reason"]).replace(
        escape(row["names"][row["subject"]]), "r_c:1"
    )
    premise = "r_c:0 appointed r_c:1 as deputy."
    if speaker.ID == row["leader"]:
        intro = [
            premise,
            "I stand by the appointment. We needed a cat to fill the vacant office.",
        ]
        question = "What do you want the new deputy to do?"
        answer = [
            "Help organize our duties and stand beside the Clan. That is the work the office needs."
        ]
    else:
        intro = [
            premise,
            {
                "oppose": "When the appointment was announced, I had concerns about the choice.",
                "support": "I was pleased when the appointment was announced.",
                "neutral": "I did not take a side when the appointment was announced.",
            }[stance],
        ]
        question = "Why did you feel that way?"
        answer = ["I wanted to see how r_c:1 handled the work before judging."]
        for prefix, replacement in (
            ("has little confidence in ", "At the time, I had little confidence in "),
            ("questions appointing ", "I questioned appointing "),
            ("worries that ", "I was worried that "),
            (
                "had hoped to be chosen and feels passed over",
                "I had hoped to be chosen, and I felt passed over",
            ),
            ("trusts ", "I trusted "),
        ):
            if reason.startswith(prefix):
                answer = [replacement + reason[len(prefix) :] + "."]
                break
    block = dict(
        frequency=2,
        cats={
            "y_c": {},
            "t_c": {},
            "r_c:0": {"rank": ["leader"], "recorded_leader_decision": row["key"]},
            "r_c:1": {"rank": ["deputy"], "recorded_deputy_decision": row["key"]},
        },
        intro=intro,
        intro_choices={
            "choice1": dict(text=question, next_scene="reason"),
            "choice2": dict(text="I understand your point.", next_scene="agree"),
            "choice3": dict(text="I see it differently.", next_scene="different"),
        },
        reason=answer,
        agree=["I’m glad we can talk about it."],
        different=["We can disagree. I still want to see how this choice works out."],
        agree_scene_effects={
            "relationships": [
                dict(
                    cats_from=["t_c"],
                    cats_to=["y_c"],
                    values=["like", "trust"],
                    mutual=True,
                    amount=2,
                )
            ]
        },
        different_scene_effects={
            "relationships": [
                dict(
                    cats_from=["t_c"],
                    cats_to=["y_c"],
                    values=["respect"],
                    mutual=True,
                    amount=1,
                )
            ]
        },
    )
    block[META] = dict(key=row["key"], tick=row["tick"])
    return block


def prepare(data, speaker, player, owner, game, *, legacy_keys=(), inject=True):
    prepared = {
        key: block
        for key, block in data.items()
        if key not in legacy_keys and META not in block
    }
    row = current(owner, game)
    if (
        row is None
        or speaker.moons < 6
        or player.moons < 6
        or not member(speaker, row["group"])
        or not member(player, row["group"])
        or speaker.ID not in row["audience"]
    ):
        return prepared
    block = dialogue(row, speaker)
    if block is None:
        return prepared
    key = "ww_leadership_" + sha256(row["key"].encode()).hexdigest()[:12]
    if not inject and key not in data:
        return prepared
    prepared[key] = block
    if (
        game.clan.focus == "leader"
        and speaker.ID not in row["discussed"].get(player.ID, [])
        and not player.not_working()
        and not speaker.not_working()
    ):
        return {key: block}
    return prepared


def heard(block, speaker, player, owner, game):
    meta = block.get(META)
    if not isinstance(meta, dict) or player is not game.clan.your_cat:
        return False
    row = current(owner, game, key=meta.get("key"))
    if (
        row is None
        or row["tick"] != meta.get("tick")
        or speaker.ID not in row["audience"]
        or not member(speaker, row["group"])
        or not member(player, row["group"])
    ):
        return False
    people = row["discussed"].setdefault(player.ID, [])
    changed = player.ID not in row["audience"] or speaker.ID not in people
    if player.ID not in row["audience"]:
        row["audience"].append(player.ID)
    if speaker.ID not in people:
        people.append(speaker.ID)
    return changed


def install_events(module, game, owner):
    if getattr(module, "_ww_recorded_leadership_focus", False):
        return
    native = module.generate_dialogue_focus

    def generate():
        if advance(owner, game):
            return
        return native()

    module.generate_dialogue_focus = generate
    module._ww_recorded_leadership_focus = True


def install_selector(module, game):
    if getattr(module, "_ww_recorded_decision_actors", False):
        return
    native = module._validate_cat

    def validate(role, blocks, possible, your_cat, the_cat):
        spec = blocks.get(role, {})
        fields = [
            (field, target)
            for field, target in (
                ("recorded_leader_decision", "leader"),
                ("recorded_deputy_decision", "subject"),
            )
            if field in spec
        ]
        if not fields:
            return native(role, blocks, possible, your_cat, the_cat)
        if len(fields) != 1:
            return []
        field, target = fields[0]
        chosen = actor(module.Cat, game, spec[field], target)
        if chosen is None:
            return []
        revised = dict(spec)
        revised.pop(field)
        shadow = dict(blocks)
        shadow[role] = revised
        return native(
            role, shadow, [cat for cat in possible if cat is chosen], your_cat, the_cat
        )

    module._validate_cat = validate
    module._ww_recorded_decision_actors = True
    from integration.core_features import dialogue_known_victim

    original = dialogue_known_victim.offscreen_role

    def offscreen(role, blocks):
        spec = blocks.get(role, {})
        return (
            original(role, blocks)
            or role.startswith("r_c:")
            and any(
                field in spec
                for field in ("recorded_leader_decision", "recorded_deputy_decision")
            )
        )

    dialogue_known_victim.offscreen_role = offscreen


def install_dialogue(cls, game, owner):
    if getattr(cls, "_ww_recorded_leadership_dialogue", False):
        return
    native_load, native_choose, native_effects = (
        cls.load_texts,
        cls.choose_dialogue,
        cls.handle_scene_effects,
    )

    def category():
        from scripts.game_structure.game.switches import Switch, switch_get_value

        return switch_get_value(Switch.talk_category)

    def keys():
        if game.clan.focus != "leader":
            return ()
        from scripts.game_structure.localization import load_lang_resource

        return load_lang_resource("lifegen_talk/focuses/leader.json").keys()

    def load(dialogue):
        data = native_load(dialogue)
        if category() in ("insult", "flirt"):
            return data
        return prepare(
            data, dialogue.cat, dialogue.you, owner, game, legacy_keys=keys()
        )

    def choose(dialogue, possible, *args, **kwargs):
        if category() in ("insult", "flirt"):
            return native_choose(dialogue, possible, *args, **kwargs)
        prepared = prepare(
            possible,
            dialogue.cat,
            dialogue.you,
            owner,
            game,
            legacy_keys=keys(),
            inject=False,
        )
        key, block = native_choose(dialogue, prepared, *args, **kwargs)
        if key in prepared and META in prepared[key]:
            block = prepared[key]
            row = current(owner, game, key=block[META]["key"])
            if row is None:
                raise ValueError(
                    "The deputy appointment changed before this conversation."
                )
            actors = {
                "y_c": dialogue.you,
                "t_c": dialogue.cat,
                "r_c:0": owner.all_cats[row["leader"]],
                "r_c:1": owner.all_cats[row["subject"]],
            }
            dialogue.cat_dict = actors
            dialogue.dialogue_cat_dict[key] = actors
        return key, block

    def effects(dialogue, scene, block, actors):
        result = native_effects(dialogue, scene, block, actors)
        if scene == "intro" and heard(block, dialogue.cat, dialogue.you, owner, game):
            from scripts.game_structure.game.switches import Switch, switch_set_value

            switch_set_value(Switch.saved_clan, False)
        return result

    cls.load_texts, cls.choose_dialogue, cls.handle_scene_effects = (
        load,
        choose,
        effects,
    )
    cls._ww_recorded_leadership_dialogue = True


def install_talk(cls):
    if getattr(cls, "_ww_recorded_leadership_heard", False):
        return
    native = cls.create_choice_buttons

    def choices(screen):

        if screen.current_scene == "intro" and META in screen.chosen_text_value:
            screen.dialogue_class.handle_scene_effects(
                "intro", screen.chosen_text_value, screen.cat_dict
            )
        return native(screen)

    cls.create_choice_buttons = choices
    cls._ww_recorded_leadership_heard = True
