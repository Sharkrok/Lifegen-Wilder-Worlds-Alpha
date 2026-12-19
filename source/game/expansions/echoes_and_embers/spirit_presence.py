from functools import wraps

MESSAGE = "This soul has faded. Only memories and life history remain."
KEY = "ww_embers_faded_silence"


def unavailable(cat):
    if cat is None:
        return False
    if getattr(cat, "faded", False):
        return True
    history = getattr(cat, "history", None)
    data = (history.beginning or {}) if history is not None else {}
    return bool(
        data.get("brook_soul_lost")
        or getattr(cat, "dead", False)
        and data.get("brook_spirit_residence") == "faded"
    )


def conversation(first, second):
    return unavailable(first) or unavailable(second)


def profile_refresh(screen, game):
    elements = getattr(screen, "profile_elements", {})
    if conversation(screen.the_cat, game.clan.your_cat):
        for key in ("talk", "insult", "flirt"):
            button = elements.get(key)
            if button is not None:
                button.disable()
                button.set_tooltip(MESSAGE)
    if unavailable(screen.the_cat):
        button = getattr(screen, "exile_cat_button", None)
        if button is not None:
            button.disable()
            button.set_text("Faded - history only")
            button.set_tooltip(MESSAGE)


def profile_event(screen, event, game):
    button = getattr(event, "ui_element", None)
    if button is None:
        return False
    if unavailable(screen.the_cat) and button is getattr(
        screen, "exile_cat_button", None
    ):
        return True
    if conversation(screen.the_cat, game.clan.your_cat):
        return any(
            button is getattr(screen, "profile_elements", {}).get(key)
            for key in ("talk", "insult", "flirt")
        )
    return False


def install_dialogue(cls, game):
    if getattr(cls, "_ww_embers_spirit_presence", False):
        raise ValueError("Spirit dialogue presence already installed")
    native_choose = cls.choose_dialogue
    native_effects = cls.handle_scene_effects

    @wraps(native_choose)
    def choose(self, *args, **kwargs):
        if conversation(self.cat, self.you):
            self.cat_dict = {"t_c": self.cat, "y_c": self.you}
            return KEY, {"intro": ["[" + MESSAGE + "]"]}
        return native_choose(self, *args, **kwargs)

    @wraps(native_effects)
    def effects(self, current_scene, dialogue_object, cat_dict):
        if conversation(self.cat, self.you) or any(
            unavailable(cat) for cat in cat_dict.values()
        ):
            return
        return native_effects(self, current_scene, dialogue_object, cat_dict)

    cls.choose_dialogue = choose
    cls.handle_scene_effects = effects
    cls._ww_embers_spirit_presence = True
