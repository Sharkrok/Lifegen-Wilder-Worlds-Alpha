from functools import wraps
from . import records
from .availability import away

SEPARATED = "The journey keeps you apart. This conversation must wait until the travelers return."
SILENT = "You reach for the familiar starlight, but no ancestor answers. The path remains silent until the Clan finds another way."


def reason(first, second, owner, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if (
        runtime is None
        or "beneath-silverpelt" not in runtime.selected
        or getattr(game, "clan", None) is None
        or first is None
        or second is None
    ):
        return None
    if (
        owner.all_cats.get(first.ID) is not first
        or owner.all_cats.get(second.ID) is not second
    ):
        return None
    if not first.dead and second.dead and str(second.status.group) == "starclan":
        active = (
            records.read(owner.all_cats_list, str(game.clan.name), game.clan.age)[
                "active"
            ]
            or {}
        )
        if active.get("contact_blocked"):
            return SILENT
    if away(first, owner, game) != away(second, owner, game):
        return SEPARATED
    return None


def native_reason(first, second):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return reason(first, second, Cat, game)


def install_profile(cls, game):
    if getattr(cls, "_ww_silverpelt_conversations", False):
        return
    validate, effect, handle, build = (
        cls.validate_talk,
        cls.affect_relationship,
        cls.handle_event,
        cls.build_profile,
    )

    @wraps(build)
    def profile(self, *args, **kwargs):
        result = build(self, *args, **kwargs)
        message = native_reason(game.clan.your_cat, self.the_cat)
        if message:
            for key in ("talk", "flirt", "insult"):
                button = getattr(self, "profile_elements", {}).get(key)
                if button is not None:
                    button.set_tooltip(message)
        return result

    @wraps(validate)
    def valid(self, cat_to, cat_from):
        if native_reason(cat_from, cat_to):
            return False
        return validate(self, cat_to, cat_from)

    @wraps(effect)
    def apply(self, *args, **kwargs):
        if native_reason(game.clan.your_cat, self.the_cat):
            return None
        return effect(self, *args, **kwargs)

    @wraps(handle)
    def event(self, event):
        import pygame_gui

        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            buttons = getattr(self, "profile_elements", {})
            if any(
                event.ui_element is buttons.get(key)
                for key in ("talk", "flirt", "insult")
            ):
                if native_reason(game.clan.your_cat, self.the_cat):
                    return None
        return handle(self, event)

    cls.validate_talk, cls.affect_relationship, cls.handle_event = valid, apply, event
    cls.build_profile = profile
    cls._ww_silverpelt_conversations = True


def install_dialogue(cls):
    if getattr(cls, "_ww_silverpelt_conversations", False):
        return
    load, choose, effects = (
        cls.load_texts,
        cls.choose_dialogue,
        cls.handle_scene_effects,
    )

    @wraps(load)
    def texts(self):
        message = native_reason(self.you, self.cat)
        if message:
            return {"prophecy_silence": {"intro": [message]}}
        return load(self)

    @wraps(choose)
    def select(self, *args, **kwargs):
        message = native_reason(self.you, self.cat)
        if message:
            self.cat_dict = {"y_c": self.you, "t_c": self.cat}
            return "prophecy_silence", {"intro": [message]}
        result = choose(self, *args, **kwargs)
        from .encounters import deliver

        deliver(self.you, self.cat, self.cat_dict.values())
        return result

    @wraps(effects)
    def apply(self, current_scene, dialogue_object, cat_dict):
        if native_reason(self.you, self.cat):
            return None
        from .event_presence import native_pool

        participants = [cat for cat in cat_dict.values() if cat is not None]
        present = native_pool(participants, self.you)
        if any(not any(cat is value for value in present) for cat in participants):
            return None
        return effects(self, current_scene, dialogue_object, cat_dict)

    cls.load_texts, cls.choose_dialogue, cls.handle_scene_effects = texts, select, apply
    cls._ww_silverpelt_conversations = True
