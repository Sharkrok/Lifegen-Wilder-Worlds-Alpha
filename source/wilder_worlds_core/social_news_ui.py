from copy import deepcopy
from html import escape
from . import social_news as news
from .services import optional_callback

META = "_ww_social_news"


def choice(text, destination):
    return dict(text=text, next_scene=destination)


def menu(options):
    choices = {}
    if "news" in options:
        choices["news"] = choice("What has been happening?", "news")
    if "personal" in options:
        choices["personal"] = choice("How are you doing?", "personal")
    if "plans" in options:
        choices["plans"] = choice("What are your plans this week?", "plans")
    if "company" in options:
        choices["company"] = choice("About the Gathering...", "company")
    if "lesson" in options:
        choices["lesson"] = choice(options["lesson"]["label"], "lesson")
    if "arrival" in options:
        choices["arrival"] = choice(options["arrival"]["label"], "arrival")
    ordinary = choice("Talk for a while.", "ordinary")
    result = {META: dict(menu=True)}
    if len(choices) <= 3:
        return dict(
            intro=["[You have a moment to talk.]"],
            intro_choices={**choices, "ordinary": ordinary},
            **result,
        )

    items = list(choices.items())
    pages = [items[index : index + 2] for index in range(0, len(items), 2)]
    for index, page in enumerate(pages):
        scene = "intro" if index == 0 else "topics_" + str(index)
        destination = "topics_" + str(index + 1) if index + 1 < len(pages) else "intro"
        result[scene] = [
            "[You have a moment to talk. Topics "
            + str(index + 1)
            + " of "
            + str(len(pages))
            + ".]"
        ]
        result[scene + "_choices"] = {
            **dict(page),
            "more": choice(
                "More topics" if destination != "intro" else "First topics", destination
            ),
            "ordinary": ordinary,
        }
    return result


def effects(*values, amount=1):
    return {
        "relationships": [
            dict(
                cats_from=["t_c"],
                cats_to=["y_c"],
                values=list(values),
                mutual=True,
                amount=amount,
            )
        ]
    }


def _tone(speaker, player):
    if speaker is None or player is None:
        return "neutral"
    bond = getattr(speaker, "relationships", {}).get(player.ID)
    like, trust = getattr(bond, "like", 0), getattr(bond, "trust", 0)
    if like < 0 or trust < 0:
        return "guarded"
    if like >= 25 and trust >= 35:
        return "close"
    return "neutral"


def conversation(fact, *, speaker=None, player=None, owner=None, game=None):
    tone = _tone(speaker, player)
    close = tone == "close"
    guarded = tone == "guarded"
    meta = dict(
        fact=deepcopy(fact),
        pledged=False,
        reveal="confidence" if fact["private"] else "intro",
        replies=[],
    )
    block = {META: meta}
    if fact["private"]:
        block.update(
            intro=["Can we talk? Just us." if close else "Will you keep this between us?"],
            intro_choices={
                "promise": choice("I won't tell anyone.", "confidence"),
                "listen": choice("Only if you want to tell me.", "confidence"),
                "decline": choice("Can we talk later?", "leave"),
            },
            confidence=[fact["statement"]],
            confidence_choices={
                "support": choice("I'm glad you told me.", "support"),
                "space": choice("I'll give you some space.", "space"),
            },
            support=["I knew I could tell you." if close else "Thanks for hearing me out."],
            space=["Thank you."],
            leave=["All right."],
            support_scene_effects=effects("trust", "comfort", amount=2),
        )
        meta["replies"] = ["support", "space"]
        if fact.get("topic") == "border_hunt":
            kind = fact.get("hunt_kind")
            if kind in ("bitten", "fatal_attack", "chased"):
                response = "Stay here with me for a bit." if close else "Are you all right?"
                answer = "I'd like that." if close else "I'm still a bit shaken."
            elif kind == "stop":
                response, answer = "I'm glad you waited.", "So am I. That was too close."
            elif fact.get("hunter"):
                response = "I don't want to lose you over a rabbit." if close else "Was it worth the risk?"
                answer = "I know. I'll think twice next time." if close else "No. I should've let it go."
            else:
                response, answer = "That's a lot of trouble over one rabbit.", "Tell me about it."
            block["confidence_choices"]["support"] = choice(response, "support")
            block["support"] = [answer]
            block["source_choices"] = deepcopy(block["confidence_choices"])
            block["confidence_choices"]["source"] = choice("Where were you?", "source")
            block["source"] = [fact["source_text"]]
            meta["questions"] = ["source"]
        if fact.get("topic") == "camp_argument":
            response, answer, values = {
                "injured": (
                    "You shouldn't have been hurt for trying to help.",
                    "I just wanted them to stop arguing.",
                    ("comfort", "trust"),
                ),
                "aggressor": (
                    "You need to make things right with them.",
                    "I know. They were trying to help.",
                    ("respect",),
                ),
                "opponent": (
                    "That sounds like a lot to take in.",
                    "It all happened so fast.",
                    ("comfort", "like"),
                ),
            }[fact["role"]]
            block["confidence_choices"]["support"] = choice(response, "support")
            block["support"] = [answer]
            block["support_scene_effects"] = effects(*values)
            block["source_choices"] = deepcopy(block["confidence_choices"])
            block["confidence_choices"]["source"] = choice("What happened exactly?", "source")
            block["source"] = [fact["source_text"]]
            meta["questions"] = ["source"]
        if fact.get("topic") == "conduct_observation":
            block["confidence_choices"]["source"] = choice(
                "How much did you see yourself?", "source"
            )
            block["confidence_choices"]["careful"] = choice(
                "That alone does not tell us what they intended.", "careful"
            )
            block["source"] = [fact["source_text"]]
            block["careful"] = [
                "We should be careful about what we claim to know. Thank you for listening."
            ]
            block["careful_scene_effects"] = effects("respect", "trust")
            block["source_choices"] = {
                key: deepcopy(value)
                for key, value in block["confidence_choices"].items()
                if value["next_scene"] != "source"
            }
            meta["questions"] = ["source"]
            meta["replies"].append("careful")
    else:
        block.update(
            intro=[fact["statement"]],
            intro_choices={
                "source": choice("How did you hear about it?", "source"),
                "thanks": choice("I'm glad you told me." if close else "Thanks for telling me.", "thanks"),
                "think": choice("Give me a moment.", "think"),
            },
            source=[fact["source_text"]],
            thanks=["I'd want you to tell me, too." if close else "Mm." if guarded else "Of course."],
            think=["I'll stay with you." if close else "All right." if guarded else "Take your time."],
            thanks_scene_effects=effects("like", "trust"),
        )
        meta["questions"] = ["source"]
        meta["replies"] = ["thanks", "think"]
        topic = fact.get("topic")
        if fact.get("kind") == "patrol" and not fact.get("chain") and fact.get("account"):
            lead = (
                "I wanted you to hear this from me." if close and fact["firsthand"]
                else "I was there." if fact["firsthand"]
                else "I thought you'd want to know what the patrol found." if close
                else "Here's what I heard from the patrol." if not guarded
                else "This is all I heard."
            )
            block["intro"] = [lead + " " + fact["account"]]
        if topic == "assessment_catch":
            if fact.get("firsthand"):
                block["intro_choices"]["thanks"]["text"] = "You must be proud of that catch."
                block["thanks"] = ["I am!"]
            else:
                block["intro_choices"]["thanks"]["text"] = "That sounds like a good catch."
                block["thanks"] = ["It does, doesn't it?"]
            block["thanks_scene_effects"] = effects("like", "respect")
        if topic == "congratulations":
            own = fact.get("firsthand") and speaker is not None and speaker.ID == fact["origin"]["subject"]
            if own:
                label, answer = "I'm glad they came to see you.", "It meant a lot to me."
            else:
                label, answer = "That was kind of them.", "It was."
                if fact.get("firsthand"):
                    label, answer = "That was kind of you both.", "I'm glad we went over."
            block["intro_choices"]["thanks"]["text"] = label
            block["thanks"] = [answer]
            block["thanks_scene_effects"] = effects("like", "comfort")
        if topic == "nursery_birth":
            block["intro_choices"]["thanks"]["text"] = "I hope the kits are doing well."
            block["thanks"] = ["Thank you." if fact.get("firsthand") else "So do I."]
            block["thanks_scene_effects"] = effects("like", "comfort")
        if topic == "starting_family":
            block["intro_choices"]["thanks"]["text"] = (
                "Tell me more about them sometime." if close else "I'm glad you told me."
            )
            block["thanks"] = ["I will. There's plenty more." if close else "So am I."]
            block["thanks_scene_effects"] = effects("comfort", "trust")
        if topic == "family_reunion":
            own = fact.get("firsthand") and fact.get("subject") == fact.get("speaker")
            block["intro_choices"]["thanks"]["text"] = (
                ("I'm so glad you're all home." if close else "I'm glad you made it back.")
                if own
                else "I hope the family settles in well."
            )
            block["thanks"] = (
                ["It's good to be back." if not close else "I missed you."] if own else ["Me too."]
            )
            block["thanks_scene_effects"] = effects("comfort", "trust")
        if topic == "assessment":
            subject = fact.get("subject")
            own = (
                fact.get("firsthand")
                and subject in fact.get("actors", ())
                and subject == fact.get("speaker")
            )

            if fact.get("passed") and not fact.get("training_check"):
                block["intro_choices"]["thanks"]["text"] = (
                    ("You did it!" if close else "Congratulations.") if own else "That's good news!"
                )
                block["thanks"] = (
                    ["I couldn't wait to tell you!" if close else "Thanks!"] if own else ["It is!"]
                )
            else:
                block["intro_choices"]["thanks"]["text"] = (
                    "I hope the next practice goes well."
                )
                block["thanks"] = ["I hope so, too."]
        if topic in ("role", "litter", "death"):
            label, answer, values = {
                "role": ("Congratulations.", "Thank you.", ("like", "respect")),
                "litter": (
                    "I hope the kits settle in well.",
                    "I hope so too.",
                    ("like", "comfort"),
                ),
                "death": (
                    "Will you sit with me a while?" if close else "I'm sorry to hear that.",
                    "Of course. I'm here." if close else "I wish I had better news.",
                    ("comfort",),
                ),
            }[topic]
            if topic == "role" and (
                fact.get("kind") != "ceremony" or not fact.get("firsthand")
            ):
                label, answer = "I wish them well.", "So do I."
            elif topic == "role" and close:
                label, answer = "Look at you! I'm so proud of you.", "That means a lot, coming from you."
            block["intro_choices"]["thanks"]["text"] = label
            block["thanks"] = [answer]
            block["thanks_scene_effects"] = effects(*values)
    if all(value is not None for value in (speaker, player, owner, game)):
        from .milestone_replies import attach

        attach(block, fact, speaker, player, owner, game)
    if not fact["private"]:
        block["source_choices"] = {
            key: deepcopy(value)
            for key, value in block["intro_choices"].items()
            if value["next_scene"] != "source"
        }
        if fact.get("firsthand"):
            block["intro_choices"]["source"]["text"] = "What did you see?"
            if topic == "congratulations":
                block["intro_choices"]["source"]["text"] = "What happened when you spoke?"
            elif topic == "border_report":
                block["intro_choices"]["source"]["text"] = "Who told the Clan?"
    return block


def selection(dialogue, game):
    from .talk_replies import KEY

    beginning = news.history(dialogue.you)
    return dict(
        talks=list(game.clan.talks),
        book=deepcopy(beginning.get(KEY)) if beginning is not None else None,
        had_book=beginning is not None and KEY in beginning,
        was_none=dialogue.you.history.beginning is None,
    )


def restore_selection(dialogue, game, saved):
    from .talk_replies import KEY

    game.clan.talks[:] = saved["talks"]
    beginning = news.history(dialogue.you)
    if beginning is None:
        return
    if saved["had_book"]:
        if dialogue.you.history.beginning is None:
            dialogue.you.history.beginning = {}
        dialogue.you.history.beginning[KEY] = deepcopy(saved["book"])
    else:
        beginning.pop(KEY, None)
        if saved["was_none"] and not beginning:
            dialogue.you.history.beginning = None


def actors(dialogue, fact, owner):
    result = {"y_c": dialogue.you, "t_c": dialogue.cat}
    for index, ident in enumerate(
        dict.fromkeys([*fact.get("actors", ()), *fact.get("chain", ())])
    ):
        if ident in owner.all_cats:
            result["r_c:" + str(index)] = owner.all_cats[ident]
    return result


def install_dialogue(cls, game, owner):
    if cls.__dict__.get("_ww_social_news_installed", False):
        return
    native_choose, native_effects = cls.choose_dialogue, cls.handle_scene_effects

    def choose(dialogue, possible, flirt=False):
        import i18n
        from scripts.game_structure.game.switches import Switch, switch_get_value

        enabled = (
            not flirt
            and not getattr(dialogue, "debug", False)
            and i18n.config.get("locale") == "en"
            and switch_get_value(Switch.talk_category) == "talk"
        )
        offered = (
            news.options(dialogue.cat, dialogue.you, owner, game) if enabled else {}
        )
        activity = (
            optional_callback(game, "native.social.activity.offer") if enabled else None
        )
        if (
            activity is not None
            and (plan := activity(dialogue.cat, dialogue.you)) is not None
        ):
            offered["plans"] = plan
        company = (
            optional_callback(game, "native.social.company.offer") if enabled else None
        )
        if (
            company is not None
            and (observation := company(dialogue.cat, dialogue.you)) is not None
        ):
            offered["company"] = observation
        lesson = (
            optional_callback(game, "native.social.lesson.offer") if enabled else None
        )
        if (
            lesson is not None
            and (account := lesson(dialogue.cat, dialogue.you)) is not None
        ):
            offered["lesson"] = account
        if enabled:
            from .arrival_accounts import offer as arrival_offer

            if (
                arrival := arrival_offer(dialogue.cat, dialogue.you, owner, game)
            ) is not None:
                offered["arrival"] = arrival
        before = selection(dialogue, game) if offered else None
        key, block = native_choose(dialogue, possible, flirt)
        if not offered:
            return key, block
        from .talk_replies import plain
        from dialogue.talk_responses import PROTECTED_KEYS

        check = dict(block)
        check.pop("_ww_supplemental_response_id", None)
        if not plain(key, check, PROTECTED_KEYS):
            return key, block
        dialogue._ww_news_offer = dict(
            options=offered,
            key=key,
            block=block,
            actors=dialogue.cat_dict,
            selection=selection(dialogue, game),
            response=getattr(dialogue, "_ww_response_id", None),
        )
        restore_selection(dialogue, game, before)
        key = "ww_social_topics"
        dialogue.cat_dict = {"y_c": dialogue.you, "t_c": dialogue.cat}
        dialogue.dialogue_cat_dict[key] = dialogue.cat_dict
        return key, menu(offered)

    def apply(dialogue, scene, block, cast):
        meta = block.get(META)
        if not isinstance(meta, dict) or meta.get("menu"):
            return native_effects(dialogue, scene, block, cast)
        if "activity" in meta:
            return
        if "arrival" in meta:
            from .arrival_accounts import apply as arrival_apply

            return arrival_apply(
                dialogue, scene, block, cast, native_effects, owner, game
            )
        if "lesson" in meta:
            provider = optional_callback(game, "native.social.lesson.apply")
            return (
                provider(dialogue, scene, block, cast, native_effects)
                if provider is not None
                else None
            )
        if "company" in meta:
            provider = optional_callback(game, "native.social.company.apply")
            return (
                provider(dialogue, scene, block, cast, native_effects)
                if provider is not None
                else None
            )
        fact = meta.get("fact")
        if fact is None:
            return
        speaker, player = dialogue.cat, dialogue.you
        ident = news.conversation_id(speaker, player, game, fact)
        receipt = news.memory(player, ident)
        if scene == meta["reveal"]:
            if receipt is not None:
                return
            if news.resolve(speaker, player, owner, game, fact) is None:
                return
        elif scene in meta.get("questions", ()):
            if (
                receipt is None
                or receipt["reply"] is not None
                or scene in receipt.get("questions", ())
            ):
                return
        elif scene in meta["replies"]:
            if receipt is None or receipt["reply"] is not None:
                return
        else:
            return
        from .leadership_journey import savepoint
        import random

        context = meta.get("reply_contexts", {}).get(scene)
        if context is not None:
            from .milestone_replies import valid

            if not valid(context, fact, speaker, player, owner, game):
                return
        with savepoint(owner, game, random):
            native_effects(dialogue, scene, block, cast)
            changed = (
                news.heard(speaker, player, owner, game, fact, pledged=meta["pledged"])
                if scene == meta["reveal"]
                else news.question(speaker, player, game, fact, scene)
                if scene in meta.get("questions", ())
                else news.reply(speaker, player, game, fact, scene, context=context)
            )
            if not changed:
                raise ValueError("The conversation could not be recorded.")
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)

    cls.choose_dialogue, cls.handle_scene_effects = choose, apply
    cls._ww_social_news_installed = True


def install_talk(cls, game, owner):
    if cls.__dict__.get("_ww_social_topics_installed", False):
        return
    native_event, native_choices, native_adjust, native_refresh = (
        cls.handle_event,
        cls.create_choice_buttons,
        cls.adjust_text,
        cls.refresh_current_scene,
    )

    def bind(screen):
        from .name_cards import set_context

        people = list({cat.ID: cat for cat in screen.cat_dict.values()}.values())
        if screen.dialogue_box is not None:
            set_context(screen.dialogue_box, people, whole=False)
        for widget in screen.choice_display.values():
            if hasattr(widget, "html_text"):
                set_context(widget, people, whole=False)

    def open_topic(screen, destination):
        dialogue = screen.dialogue_class
        offer = dialogue._ww_news_offer
        if destination == "ordinary":
            restore_selection(dialogue, game, offer["selection"])
            key, block, cast = offer["key"], offer["block"], offer["actors"]
            dialogue._ww_response_id = offer["response"]
        elif destination == "arrival":
            from .arrival_accounts import open_topic as arrival_topic

            value = arrival_topic(
                dialogue.cat, dialogue.you, owner, game, offer["options"][destination]
            )
            key = "ww_social_arrival"
            block = value["block"]
            cast = actors(dialogue, dict(actors=value["actors"]), owner)
        elif destination in ("plans", "company", "lesson"):
            topic = {"plans": "activity", "company": "company", "lesson": "lesson"}[
                destination
            ]
            provider = optional_callback(game, "native.social." + topic + ".open")
            value = (
                provider(dialogue.cat, dialogue.you, offer["options"][destination])
                if provider
                else dict(
                    block={
                        META: {},
                        "intro": ["This conversation is no longer available."],
                    },
                    actors=[],
                )
            )
            key = "ww_social_" + destination
            block = value["block"]
            cast = actors(dialogue, dict(actors=value["actors"]), owner)
        else:
            fact = news.resolve(
                dialogue.cat, dialogue.you, owner, game, offer["options"][destination]
            )
            key = "ww_social_" + destination
            block = (
                conversation(
                    fact,
                    speaker=dialogue.cat,
                    player=dialogue.you,
                    owner=owner,
                    game=game,
                )
                if fact
                else {
                    META: {},
                    "intro": ["I would rather keep that to myself for now."],
                }
            )
            cast = actors(dialogue, fact or {}, owner)
            for identifier in block[META].get("reference_actors", ()):
                if identifier in owner.all_cats:
                    index = sum(key.startswith("r_c:") for key in cast)
                    cast["r_c:" + str(index)] = owner.all_cats[identifier]
        dialogue.cat_dict = cast
        dialogue.dialogue_cat_dict[key] = cast
        screen.chosen_text_key = key
        screen.chosen_text_value = block
        screen.chosen_text_object = {key: block}
        screen.cat_dict = cast
        screen.current_scene = "intro"
        screen._last_adjusted = None
        native_refresh(screen)
        bind(screen)

    def event(screen, event):
        import pygame_gui

        meta = screen.chosen_text_value.get(META)
        if isinstance(meta, dict) and event.type == pygame_gui.UI_BUTTON_START_PRESS:
            for key, button in screen.choice_buttons.items():
                if event.ui_element is button:
                    if meta.get("menu"):
                        destination = screen.choice_destinations[key]
                        if (
                            destination == "ordinary"
                            or destination
                            in screen.dialogue_class._ww_news_offer["options"]
                        ):
                            open_topic(screen, destination)
                            return
                        return native_event(screen, event)
                    if "activity" in meta:
                        destination = screen.choice_destinations[key]
                        if destination == "weekly":
                            provider = optional_callback(
                                game, "native.social.activity.review"
                            )
                            try:
                                if provider is None:
                                    raise ValueError(
                                        "These plans are no longer available."
                                    )
                                provider(screen, meta["activity"])
                            except ValueError as error:
                                screen.chosen_text_value["weekly"] = [str(error)]
                            else:
                                return
                        provider = optional_callback(game, "native.social.activity.act")
                        if provider is not None:
                            provider(
                                screen.dialogue_class.cat,
                                screen.dialogue_class.you,
                                destination,
                                screen.chosen_text_value,
                            )
                    if meta.get("lesson_action"):
                        provider = optional_callback(
                            game, "native.social.lesson.scene-act"
                        )
                        if provider is not None:
                            destination = screen.choice_destinations[key]
                            try:
                                provider(
                                    screen.dialogue_class,
                                    destination,
                                    screen.chosen_text_value,
                                )
                            except ValueError as error:
                                screen.chosen_text_value[destination] = [str(error)]
                                screen.chosen_text_value.pop(
                                    destination + "_choices", None
                                )
                    if meta.get("conference"):
                        provider = optional_callback(game, "native.social.lesson.act")
                        if provider is not None:
                            destination = screen.choice_destinations[key]
                            try:
                                provider(
                                    screen.dialogue_class.cat,
                                    screen.dialogue_class.you,
                                    destination,
                                    screen.chosen_text_value,
                                )
                            except ValueError as error:
                                screen.chosen_text_value[destination] = [str(error)]
                                screen.chosen_text_value.pop(
                                    destination + "_choices", None
                                )
                                meta["conference_finished"] = True
                    if key == "promise":
                        meta["pledged"] = True
        return native_event(screen, event)

    def choices(screen):
        meta = screen.chosen_text_value.get(META)
        if (
            isinstance(meta, dict)
            and not meta.get("menu")
            and (
                screen.current_scene == meta.get("reveal")
                or screen.current_scene in meta.get("questions", ())
            )
        ):
            screen.dialogue_class.handle_scene_effects(
                screen.current_scene, screen.chosen_text_value, screen.cat_dict
            )
        result = native_choices(screen)
        if isinstance(meta, dict):
            bind(screen)
        return result

    def adjust(screen, text):
        if META in screen.chosen_text_value:
            return escape(text)
        return native_adjust(screen, text)

    def refresh(screen):
        screen._last_adjusted = None
        result = native_refresh(screen)
        if META in screen.chosen_text_value:
            bind(screen)
        return result

    (
        cls.handle_event,
        cls.create_choice_buttons,
        cls.adjust_text,
        cls.refresh_current_scene,
    ) = event, choices, adjust, refresh
    cls._ww_social_topics_installed = True
