from copy import deepcopy
from html import escape
from . import possession as rules

MODES = ("possession_list", "possession_case", "possession_preview")

CONSEQUENCES = dict(
    observe="Watch for another inconsistent action. Your observations remain private, and the encounter may reduce your trust in the leader.",
    examine="A medicine cat examines the leader. Sufficient evidence or a ghost-sensitive witness may convince the Clan that a spirit is controlling the body. This can make the possession public.",
    council="Ask the adult Clan members to support removal. A majority removes the impostor from office, strips the remaining lives and keeps the body under guard for rescue. The deputy must make the normal leadership journey; no lives are granted here.",
    subdue="Attempt to restrain the impostor. Success keeps the body under guard and prevents ordinary duties. The deputy acts while the leader remains in office. The struggle can fail.",
    rescue="Ask the available spirit guides to retrieve the true leader. A successful rescue returns control of the body. Restraint improves the chance; failure leaves the possession in place.",
    ritual="Ask the available medicine cats to hold a vigil and drive out the spirit. Restraint improves the chance; failure leaves the possession in place.",
    resist="Fight the intruding spirit from inside your own mind. You may regain control; failure leaves you trapped. You can struggle once per moon. You cannot order the Clan’s investigation while another spirit controls your body.",
)


def restrained(screen):
    leader = screen._ww_den.leader
    row = rules.read(leader) if leader is not None else None
    return (
        row
        if row is not None and row["stage"] in rules.ACTIVE and row["isolated"]
        else None
    )


def voice(screen, native):
    if restrained(screen) is not None:
        helper = screen.helper_cat
        if helper is not None and not helper.dead and not helper.not_working():
            return helper
    return native


def den_notice(screen):
    if restrained(screen) is None:
        return
    leader = screen._ww_den.leader
    actor = voice(screen, leader)
    text = f"{leader.name} is held under guard. "
    text += (
        f"{actor.name} speaks for the Clan."
        if actor is not leader
        else "There is no available cat to speak for the Clan."
    )
    for name in ("clan_notice_text", "outsider_notice_text"):
        screen.screen_elements[name].set_text(escape(text))


def entry(window):
    from scripts.cat.cats import Cat

    if window.mode == "leadership" and rules.visible(window.actor, Cat, window.game):
        window.button(
            (35, 201, 620, 30), "Investigate changes in the leader", "possession_list"
        )


def current(window):
    from scripts.cat.cats import Cat

    host = Cat.all_cats.get(window.identifier)
    if host is None or not any(
        cat is host for cat, row in rules.visible(window.actor, Cat, window.game)
    ):
        raise ValueError(
            "This investigation is no longer available in your current Clan."
        )
    return Cat, host, rules.read(host)


def draw(window):
    from scripts.cat.cats import Cat
    from scripts.events_module.text_adjust import shorten_text_to_fit

    if window.mode == "possession_list":
        window.pages_by_view.setdefault("possession_list", 0)
        rows = rules.visible(window.actor, Cat, window.game)
        window.text(
            (20, 55, 650, 70),
            "Review changes you have witnessed or been told about. Opening an investigation does not share your private observations."
            if rows
            else "You have no open investigation into a leader in your current Clan.",
        )
        for i, (host, row) in enumerate(window.page_rows(rows, 5)):
            label = f"Changes in {host.name}"
            window.button(
                (35, 135 + i * 52, 620, 30),
                shorten_text_to_fit(label, 580, 16, font_type="clangen"),
                "possession_case",
                host.ID,
                tooltip=label,
            )
        return
    owner, host, row = current(window)
    if window.mode == "possession_case":
        lines = [str(host.name)]
        if window.actor.ID in row["identity_known_ids"]:
            spirit = owner.all_cats.get(row["possessor_id"])
            if spirit is not None:
                lines.append(f"You know the intruding spirit as {spirit.name}.")
        lines += [
            event["text"]
            for event in row["events"]
            if window.actor.ID in event["recipients"]
        ]
        window.text((20, 55, 650, 225), "\n\n".join(lines))
        actions = rules.options(window.actor, host, owner, window.game)
        for i, action in enumerate(actions):
            window.button(
                (25 + i % 2 * 325, 294 + i // 2 * 43, 315, 30),
                rules.LABELS[action],
                "possession_preview",
                action,
            )
        if not actions:
            window.text(
                (20, 295, 650, 90),
                "There is no available approach right now. An approach already tried this moon can be tried again next moon.",
            )
    else:
        source = window.source
        window.text(
            (20, 55, 650, 330),
            rules.LABELS[source["action"]] + "\n\n" + CONSEQUENCES[source["action"]],
        )
        window.button((25, 403, 315, 30), "Confirm approach", "possession_commit")
        window.button((350, 403, 315, 30), "Back", "possession_case", host.ID)


def act(window, action, arg):
    if not action.startswith("possession_"):
        return False
    if action == "possession_list":
        window.mode, window.source = "possession_list", None
    elif action == "possession_case":
        window.identifier = arg
        current(window)
        window.mode, window.source = "possession_case", None
    elif action == "possession_preview":
        owner, host, row = current(window)
        if arg not in rules.options(window.actor, host, owner, window.game):
            raise ValueError("This approach is no longer available.")

        window.source = dict(
            action=arg,
            row=deepcopy(row),
            people={
                cat.ID: (
                    cat.dead,
                    cat.in_camp,
                    cat.not_working(),
                    str(cat.status.rank),
                    str(cat.status.group_ID),
                    rules.skill(cat, {"GHOST", "STAR", "DREAM"}),
                )
                for cat in owner.all_cats.values()
                if rules.member(cat, row["group"])
            },
        )
        window.mode = "possession_preview"
    elif action == "possession_commit":
        if window.mode != "possession_preview" or not isinstance(window.source, dict):
            raise ValueError("Review this approach before confirming it.")
        owner, host, row = current(window)
        source = deepcopy(window.source)
        act(window, "possession_preview", source["action"])
        if window.source != source:
            raise ValueError("The investigation changed. Review the approach again.")
        rules.act(window.actor, host, source["action"], owner, window.game)
        window.changed()
        if rules.read(host)["stage"] in rules.ACTIVE:
            window.mode, window.source = "possession_case", None
        else:
            window.mode, window.source = "possession_list", None
    else:
        raise ValueError("This investigation control is unavailable.")
    window.notice = ""
    window.draw()
    return True
