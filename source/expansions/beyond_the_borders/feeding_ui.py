from functools import wraps


def admitted(cats, owner):
    return (
        bool(cats)
        and len({id(cat) for cat in cats}) == len(cats)
        and all(
            cat is not None
            and owner.all_cats.get(str(cat.ID)) is cat
            and not cat.dead
            and not getattr(cat, "faded", False)
            and cat.status.alive_in_your_cat_group
            for cat in cats
        )
    )


def install(cls):
    if getattr(cls, "_ww_residence_feeding_window", False):
        return
    from scripts.game_structure import game
    from scripts.cat.cats import Cat
    from integration.quarter_moon.clock import Calendar
    from integration.quarter_moon.acute_boundary import world_lock
    from .residence_resources import key

    original_init, original_update, original_event = (
        cls.__init__,
        cls.update,
        cls.process_event,
    )
    original_list, original_feed = cls.update_cats_list, cls.handle_feeding

    def frame():
        clan = getattr(game, "clan", None)
        try:
            clock = (
                Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
                if clan
                else None
            )
        except (ValueError, TypeError):
            clock = None
        return (
            clan,
            getattr(clan, "your_cat", None),
            getattr(game, "_wilder_worlds_runtime", None),
            getattr(clan, "freshkill_pile", None),
            clock,
            key(game),
        )

    def current(window):
        if not window.alive():
            return False
        if getattr(window, "_ww_food_frame", None) != frame():
            window.kill()
            return False
        return True

    @wraps(original_init)
    def initialize(window, *args, **kwargs):
        original_init(window, *args, **kwargs)
        window._ww_food_frame = frame()

    @wraps(original_list)
    def list_cats(window):
        game.clan.freshkill_pile.update_total_amount()
        return original_list(window)

    @wraps(original_update)
    def update(window, time_delta):
        if getattr(window, "_ww_food_frame", None) is None:
            return original_update(window, time_delta)
        lock = world_lock(game)
        if not lock.acquire(blocking=False):
            window.kill()
            return
        try:
            if not current(window):
                return
            return original_update(window, time_delta)
        finally:
            lock.release()

    @wraps(original_event)
    def event(window, event):
        if not window.alive():
            return True
        lock = world_lock(game)
        if not lock.acquire(blocking=False):
            window.kill()
            return True
        try:
            if not current(window):
                return True
            return original_event(window, event)
        finally:
            lock.release()

    @wraps(original_feed)
    def feed(cats_to_feed):
        cats = list(cats_to_feed)
        lock = world_lock(game)
        if not lock.acquire(blocking=False):
            return False
        try:
            if not admitted(cats, Cat):
                return False
            game.clan.freshkill_pile.update_total_amount()
            original_feed(cats)
            return True
        finally:
            lock.release()

    cls.__init__ = initialize
    cls.update_cats_list = list_cats
    cls.update = update
    cls.process_event = event
    cls.handle_feeding = staticmethod(feed)
    cls._ww_residence_feeding_window = True
