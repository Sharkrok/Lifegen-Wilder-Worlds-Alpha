from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps

_physical = ContextVar("aid_trip_physical_health", default=False)


@contextmanager
def physical_health():
    token = _physical.set(True)
    try:
        yield
    finally:
        _physical.reset(token)


def away(cat, owner, game):
    if "echoes-and-embers" not in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    ):
        return False
    if getattr(game, "clan", None) is None:
        return False
    from .vengeance_aid_travel import present
    from .vengeance_relief_travel import present as force_present

    return present(cat, owner, game) or force_present(cat, owner, game)


def native_away(cat):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return away(cat, Cat, game)


def install_cat(owner, game):
    from wilder_worlds_core.services import register_optional_callbacks

    register_optional_callbacks(
        game, {"native.camp.absence.aid-petition": lambda cat: away(cat, owner, game)}
    )
    original = owner.not_working

    @wraps(original)
    def not_working(cat):
        return (not _physical.get() and away(cat, owner, game)) or original(cat)

    owner.not_working = not_working


def sprite(original):
    @wraps(original)
    def render(*args, **kwargs):
        with physical_health():
            return original(*args, **kwargs)

    return render


def pool(cats, anchor, owner, game):
    return (
        []
        if away(anchor, owner, game)
        else [c for c in cats if not away(c, owner, game)]
    )


def native_pool(cats, anchor):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return pool(cats, anchor, Cat, game)


def install_camp(cls):
    original = cls.choose_cat_positions

    @wraps(original)
    def choose(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        self.cats_in_camp = [c for c in self.cats_in_camp if not native_away(c)]
        return result

    cls.choose_cat_positions = choose


def lifegen_events(original):
    @wraps(original)
    def generate(*args, **kwargs):
        from scripts.game_structure import game

        if native_away(game.clan.your_cat):
            return None
        return original(*args, **kwargs)

    return generate


def install_outings(cls):
    original = cls.setup_patrol

    @wraps(original)
    def setup(self, patrol_cats, patrol_type):
        if any(native_away(c) for c in patrol_cats):
            raise RuntimeError("A selected cat is away on an aid journey.")
        return original(self, patrol_cats, patrol_type)

    cls.setup_patrol = setup
    original_proceed = cls.proceed_patrol

    @wraps(original_proceed)
    def proceed(self, *args, **kwargs):
        supporting = (
            getattr(getattr(self, "patrol_event", None), "chosen_lifegen_cats", None)
            or ()
        )
        if hasattr(supporting, "values"):
            supporting = supporting.values()
        if any(native_away(c) for c in [*self.patrol_cats, *supporting]):
            return (
                "This outing cannot continue while a selected cat is away on an aid journey.",
                "",
                [],
                None,
            )
        return original_proceed(self, *args, **kwargs)

    cls.proceed_patrol = proceed


def install_short_event(cls):
    original = cls.execute_event

    @wraps(original)
    def execute(self, *args, **kwargs):
        if any(
            native_away(c)
            for c in (self.main_cat, self.random_cat, getattr(self, "victim_cat", None))
            if c is not None
        ):
            return None
        return original(self, *args, **kwargs)

    cls.execute_event = execute


def install_profile(cls, game):
    validate, effect, handle, build = (
        cls.validate_talk,
        cls.affect_relationship,
        cls.handle_event,
        cls.build_profile,
    )

    def blocked(self):
        return native_away(game.clan.your_cat) or native_away(self.the_cat)

    @wraps(validate)
    def valid(self, cat_to, cat_from):
        return (
            False
            if native_away(cat_from) or native_away(cat_to)
            else validate(self, cat_to, cat_from)
        )

    @wraps(effect)
    def apply(self, *args, **kwargs):
        return None if blocked(self) else effect(self, *args, **kwargs)

    @wraps(handle)
    def event(self, event):
        import pygame_gui

        if event.type == pygame_gui.UI_BUTTON_START_PRESS and blocked(self):
            if any(
                event.ui_element is getattr(self, "profile_elements", {}).get(k)
                for k in ("talk", "flirt", "insult")
            ):
                return None
        return handle(self, event)

    @wraps(build)
    def profile(self, *args, **kwargs):
        result = build(self, *args, **kwargs)
        if blocked(self):
            for key in ("talk", "flirt", "insult"):
                button = getattr(self, "profile_elements", {}).get(key)
                if button is not None:
                    button.disable()
                    button.set_tooltip(
                        "This conversation must wait until the cats return from their aid journey."
                    )
        return result

    cls.validate_talk, cls.affect_relationship, cls.handle_event, cls.build_profile = (
        valid,
        apply,
        event,
        profile,
    )


def install_dialogue(cls):
    load, choose, effects = (
        cls.load_texts,
        cls.choose_dialogue,
        cls.handle_scene_effects,
    )
    message = "The petitioner is away on an aid journey. This conversation must wait until they return."

    def blocked(self):
        return native_away(self.you) or native_away(self.cat)

    @wraps(load)
    def texts(self):
        return (
            {"aid_journey_absence": {"intro": [message]}}
            if blocked(self)
            else load(self)
        )

    @wraps(choose)
    def select(self, *args, **kwargs):
        if blocked(self):
            self.cat_dict = {"y_c": self.you, "t_c": self.cat}
            return "aid_journey_absence", {"intro": [message]}
        return choose(self, *args, **kwargs)

    @wraps(effects)
    def apply(self, current_scene, dialogue_object, cat_dict):
        if blocked(self) or any(
            native_away(c) for c in cat_dict.values() if c is not None
        ):
            return None
        return effects(self, current_scene, dialogue_object, cat_dict)

    cls.load_texts, cls.choose_dialogue, cls.handle_scene_effects = texts, select, apply
