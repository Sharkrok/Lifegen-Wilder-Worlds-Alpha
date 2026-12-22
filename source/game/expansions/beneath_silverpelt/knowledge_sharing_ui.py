from html import escape
from . import knowledge_sharing as sharing
from .actions import BusyAction, StaleAction
from .archive import date_label


def draw(view):
    if view.mode == "share-confirm":
        request = view.pending_share
        if request is None:
            view.mode = "knowledge"
            return draw(view)
        row = request.observation
        if request.mode == "private":
            (listener,) = request.recipients
            audience = f"Tell only {listener.name} [#{listener.ID}]"
            lines = ["This stays between the two of you."]
        else:
            audience = f"Tell the Clanmates here ({len(request.recipients)})"
            names = ", ".join(str(cat.name) for cat in request.recipients)
            lines = [
                "<b>Who’ll hear it</b><br>" + escape(names),
                "Only these cats will hear you.",
            ]
        view.text((20, 91, 650, 48), "<b>" + escape(audience) + "</b>")
        lines += [
            "First noticed " + date_label(row["moon"], row.get("ww_tick")),
            escape(row["description"]),
        ]
        if view.notice:
            lines.append(escape(view.notice))
        view.body = view.text((20, 144, 650, 312), "<br><br>".join(lines))
        view.button((240, 475, 200, 35), "Cancel", "share:cancel")
        view.button(
            (460, 475, 210, 35),
            "Tell them",
            "share:confirm",
            enabled=view.share is not None,
        )
        return
    from .knowledge import render, render_experiences
    from .solo_signs import render as render_training
    from wilder_worlds_core.social_news import render as render_news

    view.pending_share = None
    experiences = "<br><br>".join(
        part
        for part in (
            render_training(view.player, view.clock),
            render_experiences(view.player, view.clock.moon),
            render_news(view.player, view.clock.moon, important_only=True),
        )
        if part
    )
    body = render(
        view.snapshot,
        view.player.ID,
        view.clock.moon,
        tick=view.clock.tick,
        show_empty=not bool(experiences),
        just_shared=getattr(view, "just_shared", None),
    )
    view.just_shared = None
    if experiences:
        body += "<br><br>" + experiences
    if view.notice:
        view.text((20, 520, 510, 55), escape(view.notice))
    view.knowledge_sources = {}
    view.knowledge_targets = {}
    view.knowledge_list = view.knowledge_audience = None
    arcs = [
        *view.snapshot["completed"],
        *([view.snapshot["active"]] if view.snapshot["active"] else []),
    ]
    for arc in arcs:
        for row in arc.get("knowledge", []):
            if row.get("observer") == view.player.ID and row.get("private") is True:
                label = (
                    str(len(view.knowledge_sources) + 1)
                    + ". "
                    + arc["quest"]["title"]
                    + " - "
                    + date_label(row["moon"], row.get("ww_tick"))
                )
                view.knowledge_sources[label] = (arc["id"], row["key"])
    if not view.knowledge_sources:
        view.body = view.text((20, 91, 650, 424), body)
        return
    if sharing.available(view.player):
        for cat in view.owner.all_cats_list:
            if cat is view.player:
                continue
            try:
                present = sharing.audience(
                    view.clan, (cat,), view.snapshot, view.player, "private", cat.ID
                )
            except ValueError:
                continue
            if present:
                view.knowledge_targets[str(cat.name) + " [#" + cat.ID + "]"] = (
                    "private",
                    cat.ID,
                )
        try:
            present = sharing.audience(
                view.clan, view.owner.all_cats_list, view.snapshot, view.player, "clan"
            )
        except ValueError:
            present = ()
        if present:
            view.knowledge_targets["Clanmates here - review names"] = ("clan", None)
    if not view.knowledge_targets:
        view.body = view.text(
            (20, 91, 650, 424),
            body + "<br><br>There’s no one here to tell right now.",
        )
        return

    extra_height = 45 if len(view.knowledge_sources) > 2 else 0
    view.body = view.text((20, 91, 650, 190 - extra_height), body)
    view.text(
        (20, 282 - extra_height, 650, 31),
        "Choose what to share and who to tell.",
    )
    view.knowledge_list = view.selection(
        (20, 315 - extra_height, 650, 70 + extra_height), view.knowledge_sources
    )
    view.knowledge_audience = view.selection(
        (20, 395, 410, 120), view.knowledge_targets
    )
    view.button(
        (450, 435, 220, 35),
        "Check before telling",
        "share:review",
        enabled=bool(
            view.knowledge_sources and view.knowledge_targets and view.share is not None
        ),
    )


def handle(view, action):
    draft = view.capture_display() if action == "review" else view.knowledge_return
    view.knowledge_return = None
    if action == "cancel":
        view.pending_share = None
        view.mode = "knowledge"
        view.notice = ""
        return draft
    try:
        if action == "review":
            source = view.knowledge_list.get_single_selection()
            target = view.knowledge_audience.get_single_selection()
            if (
                source not in view.knowledge_sources
                or target not in view.knowledge_targets
            ):
                view.notice = "Choose an observation and who to tell first."
                return draft
            arc, key = view.knowledge_sources[source]
            mode, listener = view.knowledge_targets[target]
            view.pending_share = sharing.capture(
                view.owner,
                view.game,
                arc,
                key,
                mode,
                listener_id=listener,
                expected=view.snapshot,
            )
            if view.pending_share is None:
                view.notice = "You’ve already told them."
                return draft
            view.knowledge_return = draft
            view.mode = "share-confirm"
            view.notice = ""
        elif (
            action == "confirm"
            and view.pending_share is not None
            and view.share is not None
        ):
            shared = view.share(view.pending_share)
            view.pending_share = None
            view.mode = "knowledge"
            if shared:
                view.just_shared = shared[sharing.FIELD][-1]["id"]
                view.notice = ""
                # Leave the new answer in view instead of restoring the old scroll position.
                return None
            view.notice = "You’ve already told them."
            return draft
    except (BusyAction, StaleAction) as error:
        view.notice = str(error)
    except (ValueError, RuntimeError):
        view.notice = (
            "The observation or audience changed. Review the journal before sharing."
        )
    else:
        return None
    view.pending_share = None
    view.mode = "knowledge"
    return draft
