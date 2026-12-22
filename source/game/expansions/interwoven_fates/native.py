from copy import deepcopy
from functools import wraps
import logging
from expansions.interwoven_fates import qpr, autonomy

KEY = "qpr_world"


def available(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return runtime is not None and "interwoven-fates" in runtime.selected


def reviewed_text(game, one, two, action):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "interwoven-fates.qpr-dialogue"
    if not available(game) or key not in runtime.capabilities:
        return None
    return runtime.get(key)(game, one, two, action)


def spoken_text(one, two, action, context=()):
    from scripts.game_structure import game

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "interwoven-fates.qpr-spoken"
    if not available(game) or key not in runtime.capabilities:
        return None
    return runtime.get(key)(one, two, action, context)


def register_setting():
    from scripts.game_structure.constants import DISPLAY_SETTINGS

    DISPLAY_SETTINGS["clan"]["relation"].setdefault(qpr.SETTING, False)
    from scripts.clan_package.settings import clan_settings as settings

    settings.clan_settings.setdefault(qpr.SETTING, False)
    settings.setting_lists.setdefault(qpr.SETTING, [False, True])
    import i18n

    i18n.add_translation(
        "settings." + qpr.SETTING, "Enable QPR relationships", locale="en"
    )
    i18n.add_translation(
        "settings." + qpr.SETTING + "_tooltip",
        "Allow consensual queerplatonic partnerships. Turning this off preserves existing bonds and pauses partnership actions.",
        locale="en",
    )


def enabled():
    from scripts.game_structure import game

    if not available(game):
        return False
    from scripts.clan_package.settings import get_clan_setting

    return get_clan_setting(qpr.SETTING, default=False) is True


def tick(game):
    from integration.quarter_moon.clock import Calendar

    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def related(one, two):
    return one.is_related(two, True)


def _reports(game, owner, events):
    from scripts.event_class import Single_Event

    messages = []
    for event in events:
        a, b = owner.all_cats[event["one"]], owner.all_cats[event["two"]]
        text = {
            "qpr_proposed": f"{a.name} asks {b.name} whether they would like to share a queerplatonic partnership.",
            "qpr_accepted": f"{a.name} and {b.name} choose a queerplatonic partnership, a close bond of their own.",
            "qpr_declined": f"{b.name} gently declines {a.name}’s partnership proposal. Their answer is respected.",
            "qpr_ended": f"{a.name} tells {b.name} that their queerplatonic partnership no longer feels right. They part with room to find their own paths.",
        }[event["kind"]]
        reviewed = None
        if event["kind"] != "qpr_proposed":
            try:
                qpr_text = reviewed_text
                reviewed = qpr_text(game, a, b, "autonomy")
            except (
                ImportError,
                OSError,
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ):
                pass
        if reviewed:
            text += " " + reviewed
        else:
            try:
                spoken = spoken_text
                action = {
                    "qpr_proposed": ("qpr_proposal", "pending"),
                    "qpr_accepted": ("qpr_accept", "accept"),
                    "qpr_declined": ("qpr_decline", "reject"),
                    "qpr_ended": ("qpr_end", "ended"),
                }[event["kind"]]
                speaker, listener = (
                    (b, a)
                    if event["kind"] in ("qpr_accepted", "qpr_declined")
                    else (a, b)
                )
                line = spoken(speaker, listener, action[0], (action[1],))
                if line:
                    text += " " + str(speaker.name) + ": " + line
            except (ImportError, OSError, ValueError, KeyError, TypeError):
                pass
        messages.append(Single_Event(text, ["relation", "misc"], [a.ID, b.ID]))
    return messages


def capture(game):
    if not available(game) or not getattr(game, "clan", None):
        return
    from scripts.cat.cats import Cat
    from integration.core_features import journal
    from wilder_worlds_core.clan_roster import members
    from wilder_worlds_core.player_clan import current as current_clan
    import random

    state = getattr(game.clan, "_ww_journal", None) or journal.load(
        game, from_save=False
    )
    if state.error or state.save_error:
        return
    home, _ = current_clan(game.clan)
    cats = [cat for cat in members(Cat, game.clan, home) if cat.in_camp]
    with state.lock:
        old = state.extra.get(KEY)
        current = tick(game)
        active = enabled()

        if (
            old is None
            or not active
            or isinstance(old, dict)
            and old.get("last_tick") == current
        ):
            value, _ = autonomy.advance(
                old,
                game.clan.name,
                current,
                cats,
                game.clan.your_cat.ID,
                enabled=active,
                related=related,
            )
            if value != old:
                state.extra[KEY] = value
                state.dirty = True
            return
        histories = {cat.ID: deepcopy(cat.history.beginning) for cat in cats}
        extra = deepcopy(state.extra)
        dirty = state.dirty
        feed = game.cur_events_list
        previous = list(feed)
        rng = random.getstate()
        try:
            value, events = autonomy.advance(
                old,
                game.clan.name,
                current,
                cats,
                game.clan.your_cat.ID,
                enabled=active,
                related=related,
            )
            messages = _reports(game, Cat, events) if events else []
            if game.cur_events_list is not feed:
                raise qpr.QPRError(
                    "The relationship event feed changed during QPR publication"
                )
            if value != old:
                state.extra[KEY] = value
                state.dirty = True
            feed.extend(messages)
        except Exception:
            for cat in cats:
                cat.history.beginning = histories[cat.ID]
            state.extra.clear()
            state.extra.update(extra)
            state.dirty = dirty
            feed[:] = previous
            game.cur_events_list = feed
            random.setstate(rng)
            raise


def install():
    register_setting()
    from .trial_settings import install as install_trial_settings

    install_trial_settings()
    from integration.core_features import journal

    if getattr(journal, "_ww_qpr_installed", False):
        return
    from scripts.game_structure import game
    from . import camp_moods, familiar_faces

    familiar_faces.register(game)
    camp_moods.register(game)
    original = journal.capture

    @wraps(original)
    def record(game):
        try:
            capture(game)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            logging.getLogger(__name__).warning(
                "QPR stories paused; saved records retained: %s", exc
            )
        return original(game)

    journal.capture = record
    journal._ww_qpr_installed = True


def remaining(game, one, two):
    state = getattr(game.clan, "_ww_journal", None)
    if state is None:
        return 0
    value = autonomy.decode(state.extra.get(KEY), game.clan.name, tick(game))
    return max(0, value["due"].get(autonomy.pair(one, two), 0) - tick(game))


def remember_choice(game, one, two):
    from integration.core_features import journal

    state = getattr(game.clan, "_ww_journal", None) or journal.load(
        game, from_save=False
    )
    if state.error or state.save_error:
        raise qpr.QPRError("The journal must be available before a partnership choice.")
    with state.lock:
        value = autonomy.decode(state.extra.get(KEY), game.clan.name, tick(game))
        value["due"][autonomy.pair(one, two)] = tick(game) + autonomy.COOLDOWN
        state.extra[KEY] = value
        state.dirty = True


def choose(game, one, two, action, *, expected_clan, expected_tick):

    from scripts.cat.cats import Cat
    from integration.core_features import journal

    if (
        game.clan is not expected_clan
        or tick(game) != expected_tick
        or one is not game.clan.your_cat
    ):
        raise qpr.QPRError("The active game changed. Reopen this partnership window.")
    if (
        Cat.all_cats.get(str(one.ID)) is not one
        or Cat.all_cats.get(str(two.ID)) is not two
    ):
        raise qpr.QPRError("The selected cats changed. Reopen this partnership window.")
    if not enabled():
        raise qpr.QPRError("QPR relationships are disabled.")
    state = getattr(game.clan, "_ww_journal", None) or journal.load(
        game, from_save=False
    )
    if state.error or state.save_error:
        raise qpr.QPRError("The journal must be available before a partnership choice.")
    autonomy.decode(state.extra.get(KEY), game.clan.name, tick(game))
    histories = [deepcopy(c.history.beginning) for c in (one, two)]
    extra = deepcopy(state.extra)
    dirty = state.dirty
    try:
        if action == "offer":
            link = qpr.read(one)["partners"].get(str(two.ID))
            if (
                remaining(game, one, two) > 0
                or link
                and link["status"] in ("declined", "ended")
                and game.clan.age - link["moon"] < 8
            ):
                raise qpr.QPRError("Give each other time before asking again.")
            qpr.offer(
                one,
                two,
                game.clan.age,
                enabled=True,
                clan=game.clan.name,
                related=related,
            )
            accepted = qpr.npc_accepts(two, one)
            qpr.respond(
                two,
                one,
                accepted,
                game.clan.age,
                enabled=True,
                clan=game.clan.name,
                related=related,
            )
            message = (
                "They accept your proposal."
                if accepted
                else "They decline your proposal. You respect their answer."
            )
        elif action in ("accept", "decline"):
            qpr.respond(
                one,
                two,
                action == "accept",
                game.clan.age,
                enabled=True,
                clan=game.clan.name,
                related=related,
            )
            message = (
                "You agree to share this bond."
                if action == "accept"
                else "You gently decline. Your answer is respected."
            )
        elif action == "end":
            qpr.end(one, two, game.clan.age, enabled=True, clan=game.clan.name)
            message = "You explain that you wish to end the partnership."
        else:
            raise qpr.QPRError("Unknown partnership choice.")
        remember_choice(game, one, two)
        try:
            qpr_text = reviewed_text
            line = qpr_text(game, one, two, action)
        except (ImportError, OSError, ValueError, KeyError, TypeError, AttributeError):
            line = None
        if line:
            return message + " " + line
        try:
            spoken = spoken_text
            actual = qpr.state(one, two)
            speech_action = (
                "qpr_accept"
                if actual == "active"
                else "qpr_decline"
                if actual == "declined"
                else "qpr_end"
            )
            flag = (
                "accept"
                if actual == "active"
                else "reject"
                if actual == "declined"
                else "ended"
            )
            speaker, listener = (
                (one, two) if action in ("end", "accept", "decline") else (two, one)
            )
            line = spoken(speaker, listener, speech_action, (flag,))
            if line:
                message += " " + str(speaker.name) + ": " + line
        except (ImportError, OSError, ValueError, KeyError, TypeError):
            pass
        return message
    except Exception:
        for cat, old in zip((one, two), histories):
            cat.history.beginning = old
        state.extra = extra
        state.dirty = dirty
        raise
