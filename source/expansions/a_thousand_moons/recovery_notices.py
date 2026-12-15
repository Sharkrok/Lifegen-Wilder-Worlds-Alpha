from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from html import escape
from wilder_worlds_core import death_episodes

_context = ContextVar("ww_lifespan_recovery_notice", default=None)
EVENT_KEY = "ww_grief_recovery"
PROGRESSION_KEY = "ww_grief_progression"


class RecoveryRoles(dict):
    pass


def install_events(event_factory):
    if event_factory.__dict__.get("_ww_lifespan_recovery_context", False):
        return
    native = event_factory.__init__

    @wraps(native)
    def initialize(self, *args, **kwargs):
        native(self, *args, **kwargs)
        context = getattr(self.cat_dict, "loss_context", None)
        if context is not None:
            fields = deepcopy(getattr(self, "_ww_event_unknown_fields", {}))
            key = getattr(self.cat_dict, "loss_key", EVENT_KEY)
            if key not in (EVENT_KEY, PROGRESSION_KEY):
                raise ValueError("Unsupported loss presentation context")
            fields[key] = deepcopy(context)
            self._ww_event_unknown_fields = fields

    event_factory.__init__ = initialize
    event_factory._ww_lifespan_recovery_context = True


def cause_for(cat, record, owner, known_episode):
    if not isinstance(record, dict):
        return None
    cause = owner.all_cats.get(str(record.get("grief_cat")))
    if cause is None:
        return None
    tag = record.get(death_episodes.GRIEF)
    try:
        saved = death_episodes.saved(cause)
        if tag is None:
            if not death_episodes.matches(cat, cause):
                return None
            tag = death_episodes.token(cause)
        else:
            prefix = str(cause.ID) + "@"
            if not isinstance(tag, str) or not tag.startswith(prefix):
                return None
            serial = tag[len(prefix) :]
            if serial.startswith("legacy:"):
                if (
                    saved is not None
                    or getattr(cause, "revives", 0) != 0
                    or tag != death_episodes.token(cause)
                ):
                    return None
            elif (
                not serial.isascii()
                or not serial.isdigit()
                or int(serial) < 1
                or saved is None
                or int(serial) > saved["serial"]
            ):
                return None
        if not known_episode(cat, cause, tag):
            return None
    except (ValueError, TypeError, KeyError):
        return None
    return cause


def text(cat, cause, record, *, losses=0):
    feeling = {
        "major": "heart-wrenching grief",
        "severe": "overwhelming grief",
        "minor": "quiet ache of grief",
    }.get(record.get("severity"), "grief")
    if losses >= 3:
        feeling = "all-too-familiar " + feeling
    elif losses >= 2:
        feeling = "familiar " + feeling
    return (
        escape(str(cat.name))
        + "'s "
        + feeling
        + " after "
        + escape(str(cause.name))
        + "'s death has begun to ease, though the loss still matters."
    )


def risk_text(cat, cause, record, *, losses=0):
    feeling = {
        "major": "heart-wrenching",
        "severe": "overwhelming",
        "minor": "a quiet, persistent ache",
    }.get(record.get("severity"), "painful")
    repeated = " The feeling is familiar after recent losses." if losses >= 2 else ""
    return (
        escape(str(cat.name))
        + "'s grief over "
        + escape(str(cause.name))
        + " remains "
        + feeling
        + "."
        + repeated
    )


def install(
    cls, *, owner, known_episode, event_factory=None, current_tick=None, known_loss=None
):
    if cls.__dict__.get("_ww_lifespan_recovery_notices", False):
        raise RuntimeError("Grief recovery presentation already installed")
    if not callable(known_episode):
        raise ValueError("Grief recovery requires an explicit death-knowledge adapter")
    if event_factory is not None:
        install_events(event_factory)
    native_handle = cls.handle_already_ill
    native_string = cls.get_valid_string_from_list
    native_risks = cls.give_risks

    def losses(cat):
        if current_tick is None:
            return 0
        from .grief_history import recent_count

        return recent_count(
            cat,
            current_tick(),
            owner=owner,
            known_episode=known_episode,
            known_loss=known_loss,
        )

    @wraps(native_string)
    def string(rows, cat):
        result = native_string(rows, cat)
        context = _context.get()
        if (
            context is not None
            and context["cat"] is cat
            and rows is cls.ILLNESS_HEALED_STRINGS.get("grief stricken")
        ):
            cause = cause_for(cat, context["grief"], owner, known_episode)
            if cause is not None:
                context["cause"] = cause
                return text(cat, cause, context["grief"], losses=losses(cat))
        return result

    @wraps(native_risks)
    def risks(cat, event_list, cat_dict, condition, *args, **kwargs):
        record = (
            deepcopy(cat.illnesses.get("grief stricken"))
            if condition == "grief stricken"
            else None
        )
        previous = cat.permanent_condition.get("lasting grief")
        start = len(event_list)
        result = native_risks(cat, event_list, cat_dict, condition, *args, **kwargs)
        current = cat.permanent_condition.get("lasting grief")
        if (
            record is not None
            and current is not None
            and current is not previous
            and len(event_list) > start
            and not cat.dead
        ):
            cause = cause_for(cat, record, owner, known_episode)
            if cause is not None:
                event_list[-1] += " " + risk_text(
                    cat, cause, record, losses=losses(cat)
                )
                cat_dict["ww_grief_cause"] = cause
                context = _context.get()
                if context is not None and context["cat"] is cat:
                    context.update(cause=cause, grief=record, kind=PROGRESSION_KEY)
        return result

    @wraps(native_handle)
    def handle(cat, *args, **kwargs):
        context = dict(
            cat=cat,
            grief=deepcopy(cat.illnesses.get("grief stricken")),
            cause=None,
            kind=EVENT_KEY,
        )
        token = _context.set(context)
        try:
            result = native_handle(cat, *args, **kwargs)
        finally:
            _context.reset(token)

        if (
            context["cause"] is not None
            and "grief stricken" not in cat.illnesses
            and not cat.dead
        ):
            roles = RecoveryRoles(result[1])
            roles["ww_grief_cause"] = context["cause"]
            roles.loss_key = context["kind"]
            roles.loss_context = dict(
                schema=1,
                recipient=str(cat.ID),
                cause=str(context["cause"].ID),
                episode=context["grief"].get(
                    death_episodes.GRIEF, death_episodes.token(context["cause"])
                ),
            )
            return result[0], roles
        return result

    cls.get_valid_string_from_list = staticmethod(string)
    cls.give_risks = staticmethod(risks)
    cls.handle_already_ill = staticmethod(handle)
    cls._ww_lifespan_recovery_notices = True
