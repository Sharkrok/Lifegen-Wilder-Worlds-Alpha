from html import escape
import re

from .leader_lives import counter, notice
from .death_episodes import record_conflict


def deaths(event, game, native_notice, randrange):
    if not game.clan:
        return
    targets = list(event.dead_cat_objects or [])
    if event.m_c.get("dies"):
        targets.append(event.main_cat)
    if event.r_c and event.r_c.get("dies"):
        targets.append(event.random_cat)
    targets = list(
        {cat.ID: cat for cat in targets if cat is not None and not cat.dead}.values()
    )

    changes = {
        cat.ID: dict(
            before=counter(cat, game).remaining if cat.status.is_leader else 0,
            after=None,
            leader=cat.status.is_leader,
            recorded=False,
        )
        for cat in targets
    }
    event._ww_life_changes = changes
    from .leader_mortality import death_tags

    tags = death_tags(event)
    body = "no_body" not in tags
    notices = []
    leaders = sum(row["leader"] for row in changes.values())
    conflict = "war" in (getattr(event, "sub_type", None) or ())
    for cat in targets:
        row = changes[cat.ID]
        if "birth_death" not in event.types:
            event.types.append("birth_death")
        if row["leader"]:
            lives = counter(cat, game)
            if "all_lives" in tags:
                lives.remaining = 0
            elif "some_lives" in tags and row["before"] > 3:
                lives.remaining -= randrange(2, row["before"] - 1)
            else:
                lives.remaining -= 1
            cat.die(body)
            row["after"] = counter(cat, game).remaining
            text = notice(cat, game, native_notice)
            notices.append((str(cat.name) + ": " if leaders > 1 else "") + text)
        else:
            cat.die(body)
            row["after"] = 0
        if conflict:
            record_conflict(cat)
    if notices:
        event.additional_event_text = " ".join(notices)


def outsider_death(cat, game, text, death_history, foreign_group, event_factory):

    lives = counter(cat, game)
    authority = lives.authority()
    if authority is not None and authority != "home":
        lives.remaining -= 1
    cat.history.add_death(death_text=death_history)
    cat.die(grief_allowed=False)
    if not cat.dead:
        return
    if foreign_group is None:
        if game.clan.your_cat.status.is_outsider:
            text = text.replace("your Clan", "you")
        game.cur_events_list.append(
            event_factory(text, "birth_death", cat_dict={"m_c": cat})
        )
        return

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    queue = "echoes-of-the-clans.queue-foreign-death"
    if (
        runtime is not None
        and queue in runtime.capabilities
        and runtime.get(queue)(cat, str(foreign_group))
    ):
        return
    import i18n

    clan = next(
        clan
        for clan in game.clan.all_other_clans
        if str(clan.group_ID) == str(foreign_group)
    )
    name = escape(i18n.t("general.clan", name=clan.name))
    text = f"{name} is mourning the death of {escape(str(cat.name))}."
    game.cur_events_list.append(
        event_factory(text, ["birth_death", "other_clans"], cat_dict={"m_c": cat})
    )


def misleading_outsider_notice(event):

    cat = getattr(event, "cat_dict", {}).get("m_c")
    if cat is None or cat.dead or "birth_death" not in event.types:
        return False
    text = event.text
    if not isinstance(text, str):
        return False
    return bool(
        re.fullmatch(
            r"A patrol crosses paths with .+ warriors, who tell of the passing of .+\."
            r"|.+ was a respected part of .+, and .+ death is a shock to all the surrounding Clans\.",
            text,
        )
    )


def history(event, cat, text, other_cat=None):
    row = getattr(event, "_ww_life_changes", {}).get(cat.ID)
    if row is None or row["recorded"]:
        return
    if (
        row["leader"]
        and not cat.dead
        and cat is event.main_cat
        and event.event_id == "gen_death_murder_anylead4"
        and other_cat is not None
    ):
        text = f"m_c lost a life in a dog attack after {other_cat.name} fled."
    lost = max(1, row["before"] - row["after"]) if row["leader"] else 1
    for _ in range(lost - 1):
        cat.history.add_death("multi_lives", other_cat=other_cat)
    cat.history.add_death(text, other_cat=other_cat)
    row["recorded"] = True
