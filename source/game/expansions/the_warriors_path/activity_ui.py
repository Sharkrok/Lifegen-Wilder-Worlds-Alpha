from functools import wraps
from html import escape, unescape
import re

from wilder_worlds_core.hearing_jurisdiction import current_group
from . import activities, activity_native, apprentice_search, time_slots
from wilder_worlds_core import feature_ui as ui
from wilder_worlds_core.services import rank


def plan_choices(row, game, *, owner=None):

    role = rank(game.clan.your_cat)
    choices = {}
    if role in activities.WARRIORS:
        choices.update(
            {
                "Training: " + label: ("training", label, "daytime")
                for label, _ in activity_native.drills(game)
            }
        )
        choices.update(
            {
                "Dawn training: " + label: ("training", label, "dawn")
                for label, _ in activity_native.drills(game)
            }
        )
        if len(row["participants"]) <= 6:
            choices.update(
                {
                    "Hunting practice": ("hunting", "hunting practice"),
                    "Border patrol": ("border", "border patrol"),
                }
            )
        owner = owner or getattr(game, "cat_class", None)
        if owner is not None and row["leader"] == game.clan.your_cat.ID:
            from .training_checks import scheduled, FOCUS

            pupils = [
                owner.all_cats[i]
                for i, m in row["mentors"].items()
                if m == row["leader"]
            ]
            if scheduled(game, game.clan.your_cat, pupils, row=row, owner=owner):
                choices[
                    "Group training progress check"
                    if len(pupils) > 1
                    else "Training progress check"
                ] = ("hunting", FOCUS, "daytime")
    elif role == "medicine cat" and len(row["participants"]) <= 6:
        choices["Herb gathering"] = ("med", "herb gathering and practical medicine")
    if role == "medicine cat":
        choices["Patient rounds"] = ("camp", "patient rounds in the medicine den")
    choices["Camp duties"] = ("camp", "supervised Clan duties")
    return choices


def activity_report(row, game):
    """Read a completed patrol from the player's side of the camp entrance."""
    from wilder_worlds_core import hub_reports, patrol_accounts, patrol_evidence

    summary = row.get("summary", "")
    if summary and row.get("kind") == "training" and row.get("status") == "completed":
        from .mentor_outings import lesson_report

        return lesson_report(row, game.clan.your_cat), True
    if (not summary or row.get("status") != "completed" or not row.get("native_patrol")
            or row.get("kind") not in ("hunting", "med", "border")):
        return summary, True

    viewer = game.clan.your_cat
    intro = row.get("intro")
    if viewer.ID not in row["participants"]:
        unseen = "You haven’t heard how this patrol went.", False
        book = getattr(game.clan, "_ww_journal", None)
        record = getattr(book, "records", {}).get(row.get("journal_patrol_uid"), {})
        public = record.get("patrol", {}).get("public_report")
        if (row.get("private") or not isinstance(public, dict)
                or public.get("group") != current_group(viewer, game.clan)
                or public.get("patrol_id") != row["native_patrol"]
                or not patrol_evidence.can_share(public)
                or not (viewer.ID in row.get("report_recipients", ()) or hub_reports.known(record, viewer))):
            return unseen
        try:
            patrol_evidence.review(public)
            account = patrol_accounts.text(public)
        except ValueError:
            return unseen
        # A stand-in account can omit a secret, a private conversation or an
        # eyewitness's perspective. Don't put any of those details back.
        if (account != public["outcome"] or public.get("public_outcome")
                or public.get(patrol_accounts.FIELD) or account not in summary):
            return escape(account), False
        if isinstance(intro, str) and patrol_accounts.SECOND_PERSON.search(intro):
            intro = None

    outcome = row.get("outcome")
    if isinstance(outcome, list) and len(outcome) > 1 and isinstance(outcome[1], str) and outcome[1]:
        results = outcome[1]
        if row.get("native_relationships"):
            results = results.removeprefix("Relationships changed.").lstrip()
        if summary.endswith(" " + outcome[1]):
            summary = summary[:-(len(outcome[1]) + 1)] + ("<br><br>" + results if results else "")
    if isinstance(intro, str) and intro.strip() and intro.strip() not in summary:
        # Keep the original lead-in and any collection or injury results.
        start = outcome[0] if isinstance(outcome, list) and outcome else None
        at = summary.find(start) if isinstance(start, str) and start else -1
        if at > 0:
            summary = summary[:at] + intro.strip() + "<br><br>" + summary[at:]
        else:
            summary = intro.strip() + "<br><br>" + summary
    if row.get("hunt_memory"):
        summary += activity_native.hunt_recollection(row, viewer, recap=True)
    return summary, True


def schedule_rows(value, game, *, past=False):
    from wilder_worlds_core.allegiance import contact_appointments
    from wilder_worlds_core.refuge_tasks import appointments_for
    from wilder_worlds_core.refuge_move import appointments as refuge_moves
    from wilder_worlds_core.refuge_family import appointments as refuge_family_times

    local = (
        value.get("previous", []) + value.get("previous_personal", [])
        if past
        else value["plans"] + value.get("personal_outings", [])
    )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "interwoven-fates.arrival-reports"
    arrivals = (
        runtime.get(key)(game.clan.your_cat, game, previous=past)
        if key in getattr(runtime, "capabilities", ())
        else []
    )
    return (
        arrivals
        + local
        + contact_appointments(game.clan.your_cat, game, previous=past)
        + appointments_for(game.clan.your_cat, game, previous=past)
        + refuge_moves(game.clan.your_cat, game, previous=past)
        + refuge_family_times(game.clan.your_cat, game, previous=past)
    )


def activity_title(row):
    if row["focus"].casefold() == "herb gathering and practical medicine":
        return "Herb gathering" if row["kind"] == "med" else "Medicine den duties"
    return row["focus"].title()


def not_chosen(row):
    return bool(
        row.get("optional")
        and (
            row["status"] == "planned"
            and not time_slots.reserved(row)
            or row["status"] == "cancelled"
            and row.get("reason") == "You did not reserve this optional plan."
        )
    )


def depart(screen, game, row, *, close):

    if "assessment_transit" in row and row["status"] == "planned":
        raise activities.ActivityError(
            "This herb group has already departed on its own outing."
        )
    from .training_checks import FOCUS

    if (
        row["kind"] == "assessment"
        and row.get("assessment_actor") == game.clan.your_cat.ID
    ):
        close()
        from .assessment_ui import open_window

        open_window(screen, game)
        return
    if row["kind"] == "hunting" and row["focus"] == FOCUS:
        close()
        from .assessment_ui import open_window

        open_window(screen, game, assignment=(row["id"], row["revision"]))
        return
    from scripts.screens import all_screens
    from scripts.screens.enums import GameScreen

    from scripts.game_structure.game.switches import Switch, switch_set_value
    from wilder_worlds_core.patrol_authority import pending_patrol

    target = all_screens.get_screen(GameScreen.PATROL)
    for name in ("start_patrol_thread", "proceed_patrol_thread"):
        worker = getattr(target, name, None)
        if worker is not None and worker.is_alive():
            raise activities.ActivityError("Wait for the current patrol to finish.")
    cached = pending_patrol(target, game)
    if row["status"] == "active":
        pending = (cached or {}).get("patrol_obj")
        binding = getattr(pending, activity_native.BOUND, None) or {}
        if (not cached or cached.get("patrol_stage") != "patrol_events"
                or binding.get("id") != row["id"] or binding.get("revision") != row["revision"]):
            raise activities.ActivityError(
                "The earlier outing is unavailable. Reload the last completed save."
            )
        context = cached.get("_ww_patrol_context")
        if context:
            switch_set_value(Switch.patrol_category, context[-1])
        close()
        screen.change_screen(GameScreen.PATROL)
        return
    if cached is not None and cached.get("patrol_stage") == "patrol_events":
        raise activities.ActivityError(
            "Return to Patrols to finish your current outing first."
        )
    target.in_progress_data = None
    game._ww_activity_to_open = (
        game.clan,
        game.clan.your_cat,
        row["id"],
        row["revision"],
    )
    switch_set_value(Switch.patrol_category, "clangen")
    close()
    screen.change_screen(GameScreen.PATROL)


def visit_name(row, owner):
    partner = owner.all_cats.get(row["partner"])
    return str(partner.name) if partner else row.get("names", {}).get(row["partner"], "a friend")


def visit_prompt(row, owner, *, past=False):
    name = visit_name(row, owner)
    if row["status"] == "completed":
        return ""
    if row["status"] == "cancelled":
        return "You called off the visit."
    if row["status"] == "active":
        return "You can pick up where you left off."
    if past:
        return "You didn’t meet that week."
    if time_slots.reserved(row):
        return "You’ve made plans to meet " + name + ". You can still change your mind before you leave."
    when = "at dusk" if row["period"] == "dusk" else "tonight"
    return "Would you like to meet " + name + " " + when + "?"


def report_destination(row):
    destination = row.get("destination")
    if (row["status"] == "completed" and row["kind"] in ("hunting", "med", "border")
            and not row.get("refuge_task") and isinstance(destination, dict)
            and isinstance(destination.get("name"), str)):
        return destination["name"]


def description(row, owner, *, past=False):
    leader = owner.all_cats.get(row["leader"])
    name = (
        str(leader.name)
        if leader
        else row.get("names", {}).get(row["leader"], "The recorded group leader")
    )
    names = ", ".join(
        str(owner.all_cats[i].name)
        for i in row["participants"]
        if i != row["leader"] and i in owner.all_cats
    )
    if missed_visit(row):
        return "You didn’t get to meet " + visit_name(row, owner) + "."
    if row["status"] == "completed":
        place = report_destination(row) if past else None
        return name + " — " + row["focus"] + (" • " + place if place else " (finished)")
    if past and not_chosen(row):
        return name + " — " + row["focus"] + " (not booked at week end)"
    if row["status"] == "cancelled":
        return name + " — " + row["focus"] + " (cancelled)"
    if "assessment_transit" in row and row["status"] == "planned":
        return (
            name
            + " is already out with the herb group. Their gathering trip is still underway."
        )
    if past:
        return (
            name
            + " — "
            + row["focus"]
            + (
                " (not booked at week end)"
                if row.get("optional") and not time_slots.reserved(row)
                else " (not completed)"
            )
        )
    if row["kind"] == "meeting":
        return visit_prompt(row, owner, past=past)
    if row["kind"] == "training":
        when = " at dawn" if row["period"] == "dawn" else ""
        return (
            name
            + " is taking "
            + (names or "the group")
            + " to the hollow"
            + when
            + " for "
            + row["focus"].lower()
            + "."
        )
    if row["kind"] == "assessment":
        if row["focus"] == "training progress check":
            return (
                name
                + " is checking training progress at "
                + row["destination"]["name"]
                + "."
            )
        return (
            name
            + " is giving a final warrior assessment at "
            + row["destination"]["name"]
            + "."
        )
    if row["kind"] == "rest":
        return name + " is resting or attending to existing duties."
    if row.get("companions"):
        return f"{name} and {names} · {row['focus']}"
    if row["kind"] == "camp":
        return name + (
            " is supervising " + names + " in camp."
            if names
            else " has duties in camp."
        )
    return (
        name
        + " is leading the "
        + activities.outing_label(row)
        + (": " + names if names else ".")
    )


def missed_visit(row):
    return (row["kind"] == "meeting" and row["status"] == "completed"
            and row.get("meeting", {}).get("met") is False)


def status_label(row, owner, game, *, past=False):
    if missed_visit(row):
        return "Missed"

    if past and not_chosen(row):
        return "Not chosen"
    if row["status"] != "planned":
        return {
            "active": "In progress",
            "completed": "Completed",
            "cancelled": "Cancelled",
        }[row["status"]]
    if "assessment_transit" in row:
        return "Out gathering herbs"
    optional = row.get("optional") and not time_slots.reserved(row)
    if past:
        if (
            optional
            and row["requests"].get(game.clan.your_cat.ID, {}).get("status")
            == "declined"
        ):
            return "Not booked"
        return "Not chosen" if optional else "Not completed"
    player = game.clan.your_cat
    if optional:
        if row["requests"].get(player.ID, {}).get("status") == "declined":
            return "Not booked"
        return (
            "Unavailable" if activities.request_error(owner, game, row) else "Available"
        )
    if player.ID in row["participants"]:
        requested = row["requests"].get(player.ID, {}).get("status") == "approved"
        return "Booked" if requested or row.get("optional") else "Assigned"
    return "Scheduled"


def next_personal(value, player, group):
    if not value:
        return None
    candidates = [
        row for row in value["plans"] + value.get("personal_outings", [])
        if row["group"] == group and player.ID in row["participants"]
        and row["status"] in ("planned", "active") and time_slots.reserved(row)
    ]
    return min(candidates, key=lambda row: (row["status"] != "active", time_slots.PERIODS.index(row["period"]), row["id"]), default=None)


def agenda_text(owner, game, value):
    player = game.clan.your_cat
    row = next_personal(value, player, current_group(player, game.clan))
    if row:
        leader = owner.all_cats.get(row["leader"])
        partner = " with " + str(leader.name) if leader and leader is not player else ""
        action = "Continue" if row["status"] == "active" else "Next: " + time_slots.LABELS[row["period"]] + " —"
        return f"{action} {activity_title(row)}{partner}."
    free = [time_slots.LABELS[period] for period in time_slots.PERIODS if time_slots.occupant(player, period, game) is None]
    if free:
        return "No outstanding duties. Free time: " + ", ".join(free) + "."
    return "You've finished your plans for the week. You can advance when ready."


def needs_reminder(owner, game, value):
    from wilder_worlds_core.play_options import auto_train

    player = game.clan.your_cat
    group = current_group(player, game.clan)
    # The weekly simulation already runs assigned lessons. Don't stop the
    # skip for an invitation to a different group when a lesson is booked.
    training = auto_train() and any(
        row["kind"] == "training" and row["status"] == "planned"
        and row["group"] == group and player.ID in row["participants"]
        and not row.get("mentor_lesson")
        and (not row.get("optional") or time_slots.reserved(row))
        and not activities.request_error(owner, game, row)
        for row in value["plans"]
    )
    for row in value["plans"]:
        if row["group"] != group or row["kind"] in ("rest", "camp"):
            continue
        if row["status"] == "active" and player.ID in row["participants"]:
            return True
        if player.ID not in row["participants"] or not time_slots.reserved(row):
            continue
        if training and (
            player.ID not in row["participants"]
            or row["kind"] == "training" and not row.get("mentor_lesson")
        ):
            continue
        if row["status"] == "planned" and not activities.request_error(
            owner, game, row
        ):
            answer = row["requests"].get(player.ID)
            if answer is None or answer["status"] == "approved":
                return True
    return False


def refresh_entry(screen, route, owner, game):
    from wilder_worlds_core.hub_ui import NURSERY_BUTTON
    from wilder_worlds_core.medicine_catalogue import button
    from wilder_worlds_core.camp_spacing import shortcut_rects

    control = getattr(screen, "_ww_activity_button", None)
    if control is not None:
        control.kill()
    player = game.clan.your_cat
    available = (
        current_group(player, game.clan) is not None
        and not player.dead and not player.faded
        and not activities.outing_age_error(player)
    )
    screen._ww_open_clan_activities = (
        (
            lambda: setattr(
                screen, "_ww_activity_window", WeeklyActivities(screen, owner, game)
            )
        )
        if available
        else None
    )
    screen._ww_activity_button = None
    if available:
        rect = (
            shortcut_rects(game)["activities"]
            if route == "camp"
            else NURSERY_BUTTON
        )
        from .assessment_ui import important, label

        assessment = important(game)
        from .meeting_ui import pending

        meeting = pending(game)
        screen._ww_activity_button = button(
            rect,
            "Private visit"
            if meeting
            else label(game)
            if assessment
            else "Clan activities",
        )
        screen._ww_activity_button.set_tooltip(
            "Continue or end your private visit before advancing the week."
            if meeting
            else "Review or continue your " + label(game).lower() + "."
            if assessment
            else "Review this week’s plans, ask to join an outing, or read last week’s reports."
        )


def request_key(row):
    from wilder_worlds_core.camp_social_invites import choices

    return row["partner"], row["tick"], row["words"], tuple(choices(row).items())


class WeeklyActivities:
    def __init__(self, screen, owner, game, saved=None, *, advancing=False):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.owner, self.game = screen, owner, game
        self.identity = (
            game.clan,
            game.clan.your_cat,
            game._wilder_worlds_runtime,
            activities.tick(game),
        )
        values = saved or (False, None, "")
        self.past, self.selected, self.notice = values[:3]
        self.meetings = values[5] if len(values) > 5 else False
        self.advancing = values[3] if len(values) > 3 else advancing
        activity_native.ensure(game, owner)
        own = next_personal(activities.current(game), game.clan.your_cat, current_group(game.clan.your_cat, game.clan))
        if saved is None and own is not None:
            self.selected = own["id"]
        self.period = (
            values[4]
            if len(values) > 4
            else own["period"]
            if own is not None
            else "daytime"
        )
        controller = self

        class ActivityWindow(GameWindow):
            def process_event(window, event):
                from scripts.game_structure.game.settings import game_setting_get

                if (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and game_setting_get("keybinds")
                ):
                    controller.dismiss(event)
                    return True
                return super().process_event(event)

            def kill(window):
                alive = window.alive()
                super().kill()
                if alive:
                    switch_set_value(Switch.window_open, False)
                    if getattr(controller, "_focus_on_close", True):
                        controller.return_focus()

        self.window = ActivityWindow(ui_scale(pygame.Rect(40, 25, 720, 650)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.widgets, self.actions = [], {}
        self.draw()

    def current(self):
        return self.identity == (
            self.game.clan,
            self.game.clan.your_cat,
            self.game._wilder_worlds_runtime,
            activities.tick(self.game),
        )

    def close(self, *, focus=True):
        self._focus_on_close = focus
        self.window.kill()

    def dismiss(self, event):

        if getattr(event, "_ww_activity_dismissed", False):
            return
        event._ww_activity_dismissed = True
        if getattr(self, "circle_menu", None) is not None:
            self.circle_menu = None
            self.draw(focus=("circle", "open"))
        elif getattr(self, "mentoring", False):
            self.mentoring = False
            self.notice = ""
            self.draw(focus=("mentor", "open"))
        else:
            self.close()

    def return_focus(self):
        button = getattr(self.screen, "_ww_activity_button", None)
        if button is None:
            button = getattr(self.screen, "_ww_childhood_button", None)
        if button is not None and button.alive():
            from scripts.game_structure.screen_settings import MANAGER

            MANAGER.set_focus_set(button.get_focus_set())

    def save(self):
        return (
            self.past,
            self.selected,
            self.notice,
            self.advancing,
            self.period,
            self.meetings,
        )

    def text(self, rect, value, *, container=None, heading=False, small=False):
        widget = ui.text(
            container or self.window, rect, value, heading=heading, small=small
        )
        self.widgets.append(widget)
        return widget

    def button(
        self,
        rect,
        label,
        action,
        enabled=True,
        *,
        container=None,
        style=None,
        selected=False,
        tooltip=None,
    ):
        widget = ui.button(
            container or self.window,
            rect,
            label,
            enabled=enabled,
            style=style,
            selected=selected,
            tooltip=tooltip,
        )
        self.widgets.append(widget)
        self.actions[widget] = action
        return widget

    def search_portrait(self, scene, cat, x, y, size):
        import pygame
        from pygame_gui.elements import UIImage
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from wilder_worlds_core.name_cards import bind_sprite

        rect = ui_scale(pygame.Rect(x, y, size, size))
        image = UIImage(rect, pygame.transform.scale(cat.sprite, rect.size),
                        manager=MANAGER, container=scene)
        bind_sprite(image, cat)
        self.widgets.append(image)

    def draw_search(self):
        invitation = self.search_ticket
        cats = self.owner.all_cats
        self.row_buttons = {}
        scene = ui.panel(self.window, (20, 60, 660, 526))
        self.widgets.append(scene)
        when = time_slots.LABELS[invitation.period]
        if self.search_result:
            self.text((24, 26, 610, 48), "<b>Back in camp</b>  •  " + when, container=scene)
            party = activities.current(self.game)["personal_outings"]
            members = next(row["participants"] for row in party if row["id"] == self.selected)
            for index, identifier in enumerate(members):
                x = (660 - 152 * len(members)) // 2 + 152 * index
                self.search_portrait(scene, cats[identifier], x + 24, 70, 104)
                self.widgets.append(ui.text(
                    scene, (x, 178, 152, 40), ui.safe(cats[identifier].name), centered=True,
                ))
            self.details = self.text((24, 234, 612, 182), ui.safe(self.search_result), container=scene)
            self.button((194, 436, 272, 42), "View schedule", ("search_back",), container=scene)
        else:
            self.button((515, 9, 165, 32), "Back", ("search_back",))
            self.search_portrait(scene, cats[invitation.friend], 22, 40, 116)
            friend = ui.safe(cats[invitation.friend].name)
            missing = ui.safe(cats[invitation.missing].name)
            self.text((154, 18, 484, 44), f"<b>{friend}</b>  •  {when}", container=scene)
            self.details = self.text(
                (154, 66, 484, 138),
                f'“Psst! Have you seen {missing}? We were going to practice stalking '
                'by the entrance. I’ve been waiting here for ages. There are pawprints '
                'heading out of camp. Will you come with me?”',
                container=scene,
            )
            options = []
            if invitation.can_fetch:
                name = cats[invitation.mentor].name
                options.append(("fetch", "Get my mentor", f"Ask {name} to come along."))
            options.extend([
                ("trail", "Follow the trail", "Slip out together without telling anyone."),
                ("back", "Turn back", "Stay in camp and send a patrol for help."),
            ])
            for index, (key, label, hint) in enumerate(options):
                y = 220 + index * 74
                self.button((24, y, 214, 42), label, ("search_choice", key), container=scene)
                self.text((255, y - 4, 380, 68), ui.safe(hint), container=scene)
            self.text((24, 458, 612, 50), f"Each choice uses {when}. Go back to leave it free.", container=scene)
        ui.focus(self.actions, ("search_back",))

    def draw_requests(self, requests):
        from wilder_worlds_core.camp_social_invites import choices

        self.row_buttons = {}
        self.details = None
        reading = getattr(self, "reading_request", None)
        if reading or getattr(self, "visit_reply", ""):
            selected = next(((cat, row) for cat, row in requests if request_key(row) == reading), None)
            if selected:
                cat, row = selected
                self.details = self.text((26, 65, 640, 140), f"<b>{escape(str(cat.name))}</b><br>{escape(row['words'])}")
                for n, (action, label) in enumerate(choices(row).items()):
                    self.button((50, 225 + n * 50, 590, 36), label, ("answer", reading, action))
            else:
                reply = getattr(self, "visit_reply", "") or "That request has changed. Check the list again."
                self.details = self.text((26, 65, 640, 480), escape(reply))
            back = bool(requests or self.secret_invite)
            route = ("requests",) if back else ("plans",)
            self.button((20, 606, 185, 32), "Back to requests" if back else "Back to plans", route)
            ui.focus(self.actions, None, fallback=route)
            return
        if self.secret_invite:
            sender = self.owner.all_cats[self.secret_invite["sender"]]
            when = time_slots.LABELS[self.secret_invite["period"]]
            self.text((24, 58, 458, 78), f"<b>A secret invitation • {when}</b><br>{escape(str(sender.name))} wants to sneak out with you.")
            self.button((500, 79, 175, 34), "Read invitation", ("whisper",))
        elif any(row.get("bedside") for _, row in requests):
            self.text((24, 58, 655, 75), "<b>Medicine den visits</b><br>Talk or sit quietly together. Asking to rest won’t hurt anyone’s feelings.")
        else:
            self.text((24, 58, 655, 65), "<b>Requests this week</b><br>Choose Reply to answer here. Reading a request costs no time.")
        for index, (cat, row) in enumerate(requests):
            y = 140 + index * 154
            top = y + (18 if row.get("bedside") else 0)
            self.text((26, top, 458, 126), f"<b>{escape(str(cat.name))}</b><br>{escape(row['words'])}")
            if row.get("bedside"):
                for n, (action, label) in enumerate(choices(row).items()):
                    self.button((500, y + 34 * n, 175, 30), label, ("answer", request_key(row), action))
                self.button((500, y + 102, 175, 30), "View profile", ("sender", cat.ID))
            else:
                self.button((500, y + 4, 175, 34), "Reply", ("read_request", request_key(row)))
                self.button((500, y + 48, 175, 34), "View profile", ("sender", cat.ID))
        self.button((20, 606, 170, 32), "Back to plans", ("plans",))
        ui.focus(self.actions, None, fallback=("plans",))

    def draw(self, *, focus=None):
        from scripts.ui.generate_button import ButtonStyles

        previous_focus = focus or ui.focused(self.actions)
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        if getattr(self, "circle_menu", None) is not None:
            from .friend_circles_ui import draw

            draw(self, previous_focus)
            return
        if getattr(self, "mentoring", False):
            from .mentor_planner import draw

            draw(self, previous_focus)
            return
        if getattr(self, "planning", False):
            from .outing_planner import draw

            draw(self)
            return
        self.text((22, 5, 288, 40), "<b>Clan activities</b>", heading=True)
        from wilder_worlds_core.patrol_authority import command

        if getattr(self, "search_ticket", None):
            self.draw_search()
            return
        from wilder_worlds_core import camp_social_invites

        from . import secret_company

        requests = camp_social_invites.requests(self.owner, self.game)
        self.secret_invite = secret_company.pending(self.owner, self.game)
        count = len(requests) + bool(self.secret_invite)
        if (count or getattr(self, "visit_reply", "")) and getattr(self, "show_requests", False):
            self.draw_requests(requests)
            return
        self.show_requests = False
        from .mentor_activities import pupils

        can_teach = bool(pupils(self.owner, self.game))
        self.button((20, 49, 214, 32), "Mentor Activities", ("mentor", "open"), can_teach,
                    tooltip="Plan a lesson for this week." if can_teach else "You don’t have an apprentice to teach.")
        self.button((243, 49, 214, 32), "Plan outing", ("planner", "open"), not self.advancing,
                    tooltip="Choose a time, see who’s free and invite Clanmates.")
        self.button((466, 49, 214, 32), f"Requests ({count})", ("requests",), bool(count),
                    tooltip="Answer invitations from other cats." if count else "No unanswered requests this week.")
        for i, hint in enumerate(("Teach your apprentice", "Invite Clanmates", "Answer invitations")):
            self.text((30 + i * 223, 82, 200, 24), hint, small=True)
        if command(self.owner, self.game):
            self.button(
                (515, 9, 165, 32),
                "Patrol duties",
                ("patrol_duties",),
                tooltip="Staff the Clan’s border and hunting patrols. Leaders can replace unstarted deputy orders.",
            )
        for index, (label, mode, style) in enumerate(
            (
                ("This week", "current", ButtonStyles.MENU_LEFT),
                ("Private visits", "meetings", ButtonStyles.MENU_MIDDLE),
                ("Last week", "past", ButtonStyles.MENU_RIGHT),
            )
        ):
            selected = (
                "past" if self.past else "meetings" if self.meetings else "current"
            ) == mode
            self.button(
                (20 + index * 220, 109, 220, 32),
                label,
                ("tab", mode),
                not selected,
                style=style,
            )
        schedule_ok = True
        try:
            value = activities.current(self.game)
            group = current_group(self.game.clan.your_cat, self.game.clan)
            all_rows = schedule_rows(value, self.game, past=self.past)
            if self.meetings and not self.advancing and activities.meeting_provider(self.game, "options"):
                self.button((314, 9, 170, 32), "Group visits", ("circle", "open"),
                            tooltip="Meet friends from several Clans at Fourtrees.")
            if not self.past and not self.meetings and not self.advancing:
                ticket = apprentice_search.offer(self.owner, self.game)
                if ticket:
                    self.button(
                        (314, 9, 170, 32), "Friend calls", ("search_open", ticket),
                        tooltip="Hear what your friend has to say before you decide.",
                    )
            from .day_plans import visible

            bookings = {item["id"] for item in all_rows if item["kind"] == "assessment"}
            self.rows = [
                row
                for row in all_rows
                if (
                    row["group"] == group
                    or self.game.clan.your_cat.ID in row["participants"]
                    and row["status"] == "completed"
                )
                and row["period"] == self.period
                and (not self.meetings or row["kind"] in ("meeting", "friends"))
                and row.get("review_booking") not in bookings
                and visible(row, self.game.clan.your_cat, group)
            ]
            self.rows.sort(
                key=lambda row: (
                    self.game.clan.your_cat.ID not in row["participants"],
                    row["status"] != "active",
                    row["status"] != "planned",
                    bool(activities.request_error(self.owner, self.game, row))
                    if not self.past
                    else False,
                    row["period"],
                    row["id"],
                )
            )
            if not self.past:
                self.game._ww_activity_reviewed = self.identity
            subtitle = (
                "Reports from the week you just completed."
                if self.past
                else "Meet a friend at dusk or night. Choose Group visits to bring others to Fourtrees."
                if self.meetings and not self.advancing and activities.meeting_provider(self.game, "options")
                else "Choose dusk or night to meet a mate or a trusted friend across the border."
                if self.meetings
                else agenda_text(self.owner, self.game, value)
            )
        except activities.ActivityError as error:
            self.rows = []
            subtitle = str(error)
            schedule_ok = False
        for index, period in enumerate(time_slots.PERIODS):
            booked = (
                time_slots.occupant(self.game.clan.your_cat, period, self.game)
                if not self.past and schedule_ok
                else None
            )
            state = (
                ("Used" if booked["status"] == "completed" else "Booked")
                if booked
                else "Free"
            )
            label = time_slots.LABELS[period] + ("" if self.past else ": " + state)
            self.button(
                (20 + index * 165, 146, 165, 30),
                label,
                ("period", period),
                enabled=schedule_ok,
                selected=self.period == period,
                tooltip=booked["focus"]
                if booked
                else "Choose an activity, or leave this time free.",
            )
        self.overview = self.text((282, 186, 396, 46), escape(subtitle), small=True)
        left = ui.panel(self.window, (20, 188, 246, 367))
        # The report tab has no departure or scheduling controls below it.
        detail_height = 318 if self.past else 226
        right = ui.inset(self.window, (278, 237, 402, detail_height))
        self.widgets.extend((left, right))
        self.text(
            (12, 8, 220, 30),
            "<b>"
            + ("Last week’s reports" if self.past else "Activities &amp; invitations")
            + "</b>",
            container=left,
        )
        # Let a long party take more room instead of cutting off the last name.
        entries = []
        height = 0
        for row in self.rows:
            names = []
            recorded = row.get("names", {})
            participants = row.get("attended", [row["leader"]]) if missed_visit(row) else row["participants"]
            for ident in dict.fromkeys((row["leader"], *participants)):
                cat = self.owner.all_cats.get(ident)
                name = str(cat.name) if cat else recorded.get(ident, "Unknown")
                pair = f"{names[-1]}, {name}" if names else ""
                if pair and ui.fitted(pair, 172) == pair:
                    names[-1] = pair
                else:
                    names.append(ui.fitted(name, 172))
            size = 92 + 16 * (len(names) - 1)
            entries.append((row, names, height, size))
            height += size + 6
        listing = ui.scroll(left, (8, 43, 230, 314), max(314, height))
        self.widgets.append(listing)
        self.list_panel = listing
        if self.selected not in {row["id"] for row in self.rows}:
            self.selected = self.rows[0]["id"] if self.rows else None
        self.row_buttons = {}
        for row, names, top, size in entries:
            title = activity_title(row)
            if row["kind"] == "meeting":
                title = ("Missed " if missed_visit(row) else "Visit ") + visit_name(row, self.owner)
            label = ui.fitted(title, 169)
            frame = ui.inset(
                listing, (2, top, 205, size),
                fill="#d1c4ab" if row["id"] == self.selected else "#beae87",
            )
            self.widgets.append(frame)
            control = self.button(
                (9, 7, 187, 30),
                label,
                ("select", row["id"]),
                container=frame,
                selected=row["id"] == self.selected,
                tooltip=description(row, self.owner, past=self.past),
            )
            self.row_buttons[row["id"]] = control
            place = report_destination(row) if self.past else None
            self.text(
                (8, 39, 189, size - 43),
                "<br>".join(map(escape, names))
                + "<br>"
                + escape(
                    ui.fitted(place, 172) if place else
                    row["period"].title() + " • " + status_label(row, self.owner, self.game, past=self.past)
                ),
                container=frame, small=True,
            )
        if not self.rows:
            self.text(
                (12, 58, 218, 210),
                "No activities were recorded."
                if self.past
                else "No one can meet you then. You can get to know cats from other Clans at Gatherings."
                if self.meetings
                else "No group is planned for this time. Talk to Clanmates in camp, arrange an outing, or leave it free.",
                container=left,
            )
        row = next((row for row in self.rows if row["id"] == self.selected), None)
        self.revision = row["revision"] if row else None
        detail = "Select an activity to see its leader, participants and next step."
        error = ""
        assigned = approved = active = continuing = camp_duty = False
        if row is not None:
            people = [
                self.owner.all_cats[i]
                for i in row["participants"]
                if i in self.owner.all_cats
            ]
            leader = self.owner.all_cats.get(row["leader"])
            name = (
                str(leader.name)
                if leader
                else row.get("names", {}).get(row["leader"], "Unavailable")
            )
            self.activity_heading = self.text(
                (14, 8, 374, 34),
                "<b>Private visit</b>" if row["kind"] == "meeting" else "<b>" + escape(activity_title(row)) + "</b>",
                container=right,
            )
            status = (
                status_label(row, self.owner, self.game, past=self.past)
                + " • "
                + row["period"].title()
            )
            assigned = self.game.clan.your_cat.ID in row[
                "participants"
            ] and time_slots.reserved(row)
            self.text((14, 42, 374, 32), escape(status), container=right)
            if row["kind"] == "sneaking":
                detail = "<b>Secret outing</b><br>" + escape(row["destination"]["name"])
                if len(people) > 1:
                    detail += "<br>With " + " and ".join(escape(str(c.name)) for c in people if c.ID != row["leader"])
            elif row.get("refuge_contact"):
                recipient = self.owner.all_cats.get(row["recipient"])
                recipient_name = (
                    str(recipient.name) if recipient else row["names"][row["recipient"]]
                )
                detail = "<b>Private audience with</b><br>" + escape(recipient_name)
                detail += "<br><br>Night was used for this conversation and the journey. Only the two participants heard this request."
            elif row.get("refuge_move"):
                detail = "<b>Arrival</b><br>" + escape(row["destination"]["name"])
                detail += "<br><br>You spent Night travelling here and being received by the leader. Your Clan membership changed on arrival."
            elif row.get("refuge_task"):
                detail = "<b>Task participants</b><br>" + escape(
                    ", ".join(str(cat.name) for cat in people)
                )
                detail += "<br><br><b>Destination</b><br>" + escape(
                    row["destination"]["name"]
                )
            elif row["kind"] == "meeting":
                detail = escape(visit_prompt(row, self.owner, past=self.past))
            elif row.get("companions"):
                detail = "<b>Spending time together</b><br>" + escape(", ".join(str(c.name) for c in people))
            else:
                detail = (
                    "<b>"
                    + (
                        "Assigned cat"
                        if row["kind"] in ("camp", "rest") and len(people) == 1
                        else "Session leader"
                    )
                    + "</b><br>"
                    + escape(name)
                )
                if len(people) != 1 or people[0] is not leader:
                    detail += "<br><br><b>Participants</b><br>" + escape(
                        ", ".join(str(cat.name) for cat in people)
                    )
            destination = row.get("destination")
            if (isinstance(destination, dict) and destination.get("name") and not row.get("refuge_task")
                    and row["kind"] in ("med", "hunting", "border")):
                detail += "<br><br><b>Destination</b><br>" + escape(str(destination["name"]))
            answer = row["requests"].get(self.game.clan.your_cat.ID)
            error = (
                activities.request_error(self.owner, self.game, row)
                if not self.past
                else ""
            )
            if self.notice and self.notice != row.get("summary"):
                detail += "<br><br><b>" + escape(self.notice) + "</b>"
            elif answer and row.get("companions"):
                if row["status"] == "planned":
                    detail += "<br><br>" + escape(answer["text"])
            elif answer and row["kind"] != "meeting" and leader is not self.game.clan.your_cat:
                detail += "<br><br><b>Invitation</b><br>" + escape(answer["text"])
            if row.get("reason") and not (self.past and not_chosen(row)):
                detail += "<br><br>" + escape(row["reason"])
            for key, callback in getattr(
                self.game, "_ww_optional_callbacks", {}
            ).items():
                if key.startswith("weekly.activity.briefing.") and (
                    briefing := callback(row)
                ):
                    detail += "<br><br><b>Patrol briefing</b><br>" + escape(briefing)
            report, show_changes = activity_report(row, self.game)
            if report:
                if row["kind"] in ("meeting", "sneaking"):
                    detail += ("<br><br>" if detail else "") + row["summary"].replace("\n", "<br>")
                else:
                    if self.past:
                        detail = report + "<br><br>" + detail
                    else:
                        detail += "<br><br><b>Activity report</b><br>" + report
            if note := apprentice_search.lesson_note(row, self.game):
                detail += "<br><br><b>On the way home</b><br>" + ui.safe(note)
            changes = []
            for identifier, text in (row.get("native_relationships", {}) if show_changes else {}).items():
                cat = self.owner.all_cats.get(identifier)
                changes.append((escape(str(cat.name)) + ": " if cat else "") + text)
            for identifier, effect in (row.get("effects", {}) if show_changes else {}).items():
                cat = self.owner.all_cats.get(identifier)
                if cat and effect.get("experience"):
                    changes.append(
                        escape(str(cat.name))
                        + f": experience {effect['experience']:+g}."
                    )
                for other, values in effect.get("relationships", {}).items():
                    target = self.owner.all_cats.get(other)
                    changed = ", ".join(
                        ("affection" if field == "like" else field) + f" {amount:+g}"
                        for field, amount in values.items()
                        if amount
                    )
                    if cat and target and changed:
                        changes.append(
                            escape(
                                str(cat.name)
                                + " toward "
                                + str(target.name)
                                + ": "
                                + changed
                                + "."
                            )
                        )
            if changes:
                detail += "<br><br><b>What changed</b><br>" + "<br>".join(changes)
            if (
                error
                and row["status"] == "planned"
                and row["kind"] not in ("camp", "rest")
            ):
                detail += (
                    "<br><br><b>"
                    + (
                        "Why unavailable"
                        if row["kind"] == "meeting"
                        else "Before you can join"
                    )
                    + "</b><br>"
                    + escape(error)
                )
            existing = time_slots.occupant(
                self.game.clan.your_cat, row["period"], self.game, exclude=row["id"]
            )
            if not error and existing is not None and existing["status"] == "planned":
                detail += (
                    "<br><br>Approval will replace your "
                    + time_slots.LABELS[row["period"]]
                    + " plan. The earlier plan stays in place if permission is refused."
                )
            active = (
                not self.past
                and row["status"] == "planned"
                and row["kind"] not in ("camp", "rest")
            )
            approved = bool(answer and answer["status"] == "approved")
            continuing = not self.past and row["status"] == "active" and assigned
            camp_duty = (
                not self.past
                and row["kind"] == "camp"
                and row["status"] == "planned"
                and assigned
            )
        from . import progress_orders

        oversight = bool(
            row
            and not self.past
            and progress_orders.available(row, self.owner, self.game)
        )
        if row and row.get(progress_orders.KEY):
            detail += "<br><br><b>Training review request</b><br>" + escape(
                progress_orders.describe(row)
            )
            detail += "<br>Withdraw this request before changing temporary supervision."
        self.details = self.text((14, 74, 374, detail_height - 82), detail, container=right)
        if row:
            from wilder_worlds_core.name_cards import set_context

            set_context(self.details, people, whole=False)
        can_go = (
            continuing or camp_duty or active and not error and (approved or assigned)
        )
        if oversight:
            self.button(
                (290, 478, 378, 34),
                "Withdraw review request"
                if row.get(progress_orders.KEY)
                else "Request training progress review",
                ("progress_order",),
                tooltip="Keep the group and time as planned. Their lesson leader will watch each apprentice and report back before graduation.",
            )
        elif can_go:
            label = (
                "Spend time together"
                if row.get("companions")
                else "Continue assessment"
                if row["kind"] == "assessment"
                else "Leave camp"
                if row["kind"] == "meeting"
                else "Return to patrol"
                if continuing
                else "Do assigned duties"
                if camp_duty
                else "Attend outing"
                if assigned
                else "Go with the group"
            )
            self.button((290, 478, 378, 34), label, ("go",))
        elif active:
            answered = bool(row["requests"].get(self.game.clan.your_cat.ID))
            label = (
                "Plan a visit"
                if row["kind"] == "meeting"
                else "Ask your mentor to join"
                if activities.apprentice(self.game.clan.your_cat)
                else "Ask to join this group"
            )
            self.button(
                (290, 478, 378, 34), label, ("ask",), not answered and not error
            )
        if row and not self.past and "mentor_lesson" not in row:
            from . import mentor_cover

            if any(
                mentor_cover.can_edit(row, self.owner, self.game, pupil.ID)
                for pupil in mentor_cover.pupils(row, self.owner, self.game)
            ):
                self.button(
                    (278, 565, 402, 32),
                    "Review mentor cover"
                    if row.get("mentor_cover")
                    else "Arrange mentor cover",
                    ("mentor_cover",),
                )
        if (
            row
            and not self.past
            and ("mentor_lesson" in row or row.get("arranged"))
            and row["status"] == "planned"
            and time_slots.reserved(row)
            and self.game.clan.your_cat.ID in row["participants"]
        ):
            self.button((20, 565, 246, 32), "Cancel extra outing", ("withdraw",))
        elif (
            row
            and not self.past
            and row["status"] == "planned"
            and time_slots.reserved(row)
            and self.game.clan.your_cat.ID in row["participants"]
            and (
                row["kind"] == "meeting"
                or not activities.apprentice(self.game.clan.your_cat)
            )
            and (
                row["kind"] == "meeting" or row["leader"] != self.game.clan.your_cat.ID
            )
        ):
            self.button(
                (20, 565, 246, 32),
                "Cancel visit"
                if row["kind"] == "meeting"
                else "Leave this group",
                ("withdraw",),
            )
        self.button((20, 606, 130, 32), "Close", ("close",))
        from scripts.game_structure.game.settings import game_setting_get

        keys = game_setting_get("keybinds")
        if self.advancing:
            self.button((430, 606, 250, 32), "Advance the week", ("advance",))
            if keys:
                self.text((170, 606, 245, 32), "PgUp/PgDn to read details.", small=True)
        else:
            notice = "Play one day. Events cover the rest of the week."
            if keys:
                notice += " PgUp/PgDn to read details."
            self.text((175, 603, 500, 34), notice, small=keys)
        if previous_focus is not None:
            fallback = ("select", self.selected) if self.rows else ("close",)
            ui.focus(
                self.actions,
                previous_focus,
                fallback=fallback,
                reveal=lambda widget: (
                    ui.reveal(self.list_panel, widget)
                    if widget in self.row_buttons.values()
                    else None
                ),
            )

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.screens.enums import GameScreen

        if not self.current():
            self.close()
            return True
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.dismiss(event)
            return True
        if self.details is not None and ui.page_details(event, self.details):
            return True
        keyboard_action = ui.keyboard(
            event,
            self.actions,
            reveal=lambda widget: (
                ui.reveal(self.mentor_lists[widget], widget)
                if getattr(self, "mentoring", False) and widget in self.mentor_lists
                else ui.reveal(self.list_panel, widget)
                if widget in self.row_buttons.values()
                else None
            ),
        )
        element = getattr(event, "ui_element", None)
        if keyboard_action is None and (
            event.type != pygame_gui.UI_BUTTON_START_PRESS
            or element not in self.actions
        ):
            return True
        action = keyboard_action or self.actions[element]
        if keyboard_action is None and not element.is_enabled:
            return True
        try:
            if action[0] == "circle":
                from .friend_circles_ui import handle

                handle(self, action[1:])
                return True
            if action[0] == "planner":
                from .outing_planner import handle

                handle(self, action)
                return True
            if action[0] == "whisper":
                from .outing_planner import secret_map

                open_map = secret_map(self)
                if open_map and self.secret_invite:
                    self.close(focus=False)
                    open_map(self.screen, invite=self.secret_invite)
                return True
            if action[0] in ("requests", "plans", "read_request"):
                self.visit_reply = ""
                self.reading_request = action[1] if action[0] == "read_request" else None
                self.show_requests = action[0] != "plans"
                self.draw()
                return True
            if action[0] == "answer":
                from integration.core_features import spend_time
                from wilder_worlds_core import camp_social_invites

                self.reading_request = None
                target = next((cat for cat, row in camp_social_invites.requests(self.owner, self.game)
                               if request_key(row) == action[1] and action[2] in camp_social_invites.choices(row)), None)
                if target is None:
                    self.visit_reply = "That request has changed. Check the list again."
                else:
                    clan = self.game.clan
                    try:
                        invitation = spend_time.Invitation(clan, clan.your_cat, target, spend_time.calendar(self.game))
                        self.visit_reply = spend_time.commit(self.game, invitation, action[2])
                        if getattr(self.screen, "save_button", None):
                            self.screen.save_button.reset_save()
                    except (ValueError, RuntimeError) as error:
                        self.visit_reply = str(error)
                self.draw()
                return True
            if action[0] == "sender":
                from scripts.game_structure.game.switches import Switch, switch_set_value
                from wilder_worlds_core import camp_social_invites

                if any(cat.ID == action[1] for cat, _ in camp_social_invites.requests(self.owner, self.game)):
                    self.close(focus=False)
                    switch_set_value(Switch.cat, action[1])
                    self.screen.change_screen(GameScreen.PROFILE)
                else:
                    self.draw()
                return True
            if action[0] == "search_open":
                if action[1] != apprentice_search.offer(self.owner, self.game):
                    raise activities.ActivityError("Your friend is no longer waiting here.")
                self.search_ticket = action[1]
                self.search_result = None
                self.notice = ""
                self.draw()
                return True
            if action[0] == "search_back":
                self.search_ticket = None
                self.draw()
                return True
            if action[0] == "search_choice":
                ticket = self.search_ticket
                self.search_ticket = None
                self.selected, self.search_result = apprentice_search.choose(
                    self.owner, self.game, ticket, action[1]
                )
                self.period = ticket.period
                self.search_ticket = ticket
                self.screen.save_button.reset_save()
                self.draw()
                return True
            if action[0] == "patrol_duties":
                from .patrol_planning_ui import open_window

                open_window(
                    self.screen, self.owner, self.game, advancing=self.advancing
                )
                return True
            if action[0] == "mentor_cover":
                from .mentor_cover_ui import open_window

                open_window(self)
                return True
            if action[0] == "progress_order":
                from . import progress_orders

                row = activities.plan(self.game, self.selected, self.revision)
                if row.get(progress_orders.KEY):
                    self.notice = progress_orders.withdraw(
                        self.owner, self.game, self.selected, self.revision
                    )
                else:
                    progress_orders.request(
                        self.owner, self.game, self.selected, self.revision
                    )
                    self.notice = "The supervisor has a training review request for this group. NPC-only reviews resolve at the week skip and are reported after the group returns."
                activity_native.dirty()
                self.draw(focus=("select", self.selected))
                return True
            if action[0] == "mentor":
                from .mentor_planner import handle

                handle(self, action)
                return True
            if action[0] == "close":
                self.close()
                return True
            if action[0] == "select":
                self.selected = action[1]
                self.notice = ""
                self.draw(focus=action)
                return True
            if action[0] == "advance":
                self.screen._ww_activity_advance_confirmed = self.identity
                self.close(focus=False)
                self.screen._begin_time_advance()
                return True
            if action[0] == "tab":
                self.past = action[1] == "past"
                self.meetings = action[1] == "meetings"
                if self.meetings and self.period not in ("dusk", "night"):
                    self.period = "night"
                self.notice = ""
                self.selected = None
                self.draw(focus=action)
                return True
            if action[0] == "period":
                self.period = action[1]
                if not self.past and not self.meetings and self.period in ("dusk", "night"):
                    from .day_plans import roster

                    roster(self.owner, self.game, self.period, notice=True)
                self.selected = None
                self.notice = ""
                self.draw(focus=action)
                return True
            if action[0] == "ask":
                answer = activity_native.request(self.selected, self.revision)
                self.notice = "" if activities.plan(self.game, self.selected)["kind"] == "meeting" else answer["text"]
            elif action[0] == "withdraw":
                activities.withdraw(self.owner, self.game, self.selected, self.revision)
                activity_native.dirty()
                self.notice = "That time is free again."
            elif action[0] == "go":
                personal = next(
                    (
                        row
                        for row in self.rows
                        if row["id"] == self.selected and row["kind"] == "assessment"
                    ),
                    None,
                )
                if personal is not None:
                    self.close()
                    from .assessment_ui import open_window

                    open_window(self.screen, self.game)
                    return True
                row = activities.plan(self.game, self.selected, self.revision)
                from .training_checks import FOCUS

                if (
                    row["kind"] == "hunting"
                    and row["focus"] == FOCUS
                    and row["status"] == "planned"
                ):
                    self.close()
                    from .assessment_ui import open_window

                    open_window(
                        self.screen, self.game, assignment=(row["id"], row["revision"])
                    )
                    return True
                if row["kind"] == "training" and row["status"] == "planned":
                    from .lesson_briefing import open_window

                    open_window(
                        self.screen,
                        self.owner,
                        self.game,
                        row,
                        close_origin=lambda: self.close(focus=False),
                    )
                    return True
                if (
                    row["status"] == "planned"
                    and self.game.clan.your_cat.ID in row["participants"]
                    and row["kind"] not in ("camp", "rest")
                    and not row["requests"].get(self.game.clan.your_cat.ID)
                ):
                    answer = activity_native.request(row["id"], row["revision"])
                    if answer["status"] != "approved":
                        self.notice = answer["text"]
                        self.draw(focus=action)
                        return True
                    row = activities.plan(self.game, self.selected)
                if row["kind"] == "meeting":
                    activity_native.meeting_action(
                        self.game, self.owner, row["id"], row["revision"]
                    )
                    from .meeting_ui import open_window

                    open_window(self.screen, self.owner, self.game, row)
                    return True
                elif row["kind"] == "camp":
                    _, self.notice = activity_native.camp_work(
                        self.game, self.owner, row["id"], row["revision"]
                    )
                else:
                    depart(
                        self.screen,
                        self.game,
                        row,
                        close=lambda: self.close(focus=False),
                    )
                    return True
            self.screen.save_button.reset_save()
        except (ValueError, RuntimeError) as error:
            self.notice = str(error)
        self.draw(focus=action)
        return True


def install(screen_class, route):
    if screen_class.__dict__.get("_ww_weekly_activity_ui", False):
        return
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from scripts.game_structure.game.switches import Switch, switch_get_value
    from wilder_worlds_core.medicine_catalogue import button
    from wilder_worlds_core.camp_spacing import shortcut_rects

    if route == "camp":
        original_positions = screen_class.choose_cat_positions

        @wraps(original_positions)
        def positions(screen, *args, **kwargs):
            result = original_positions(screen, *args, **kwargs)
            away = {
                cat.ID
                for cat in screen.cats_in_camp
                if activity_native.native_away(cat)
            }
            screen.cats_in_camp = [
                cat for cat in screen.cats_in_camp if cat.ID not in away
            ]
            for identifier in away:
                screen.taken_spaces.pop(identifier, None)
            return result

        screen_class.choose_cat_positions = positions
    if route == "events":
        original_done = screen_class.timeskip_done

        @wraps(original_done)
        def done(screen):
            result = original_done(screen)
            refresh_entry(screen, route, Cat, game)
            return result

        screen_class.timeskip_done = done
        original_advance = screen_class._begin_time_advance

        @wraps(original_advance)
        def advance(screen):
            identity = (
                game.clan,
                game.clan.your_cat,
                game._wilder_worlds_runtime,
                activities.tick(game),
            )
            from .meeting_ui import pending, open_window as open_meeting

            if (visit := pending(game)) is not None:
                open_meeting(screen, Cat, game, visit)
                return
            activity_native.ensure(game, Cat)
            from .patrol_planning import needs_review

            if needs_review(Cat, game):
                from .patrol_planning_ui import open_window as open_planning

                open_planning(screen, Cat, game, advancing=True)
                return
            from .assessment_ui import important, open_window
            from .assessment_choices import session

            assessment = session(game.clan.your_cat)
            if (
                assessment is not None
                and assessment["status"] == "active"
                or important(game)
                and getattr(game, "_ww_assessment_reviewed", None) != identity
            ):
                open_window(screen, game, advancing=True)
                return
            confirmed = (
                getattr(screen, "_ww_activity_advance_confirmed", None) == identity
                or getattr(game, "_ww_activity_reviewed", None) == identity
            )
            screen._ww_activity_advance_confirmed = None
            if not confirmed and not activities.outing_age_error(game.clan.your_cat):
                value = activity_native.ensure(game, Cat)
                if needs_reminder(Cat, game, value):
                    screen._ww_activity_window = WeeklyActivities(
                        screen, Cat, game, advancing=True
                    )
                    return
            return original_advance(screen)

        screen_class._begin_time_advance = advance
    original_build, original_handle, original_exit = (
        screen_class.screen_switches,
        screen_class.handle_event,
        screen_class.exit_screen,
    )

    @wraps(original_build)
    def build(screen, *args, **kwargs):
        if getattr(game, "clan", None) is not None:
            activity_native.initialize(game)
        result = original_build(screen, *args, **kwargs)
        screen._ww_activity_window = None
        refresh_entry(screen, route, Cat, game)
        visit = getattr(game, "_ww_private_visit_target", None)
        if route == "camp" and visit is not None:
            game._ww_private_visit_target = None
            view = WeeklyActivities(screen, Cat, game)
            view.meetings = True
            view.period = "night"
            row = next(
                (
                    row
                    for row in activities.current(game)["plans"]
                    if row["kind"] == "meeting"
                    and row["partner"] == visit
                    and row["period"] == "night"
                ),
                None,
            )
            view.selected = row["id"] if row else None
            view.draw()
            screen._ww_activity_window = view
        if route == "camp":
            from .den_work import consume

            consume(screen, Cat, game)
            from wilder_worlds_core import spirit_visits, spirit_visits_ui

            seat = getattr(screen, "_spirit_seat", None)
            encounter = spirit_visits.visit(Cat, game) if seat else None
            previous = getattr(screen, "_camp_spirit", None)
            if previous:
                previous.close()
            screen._camp_spirit = spirit_visits_ui.Visitor(game, encounter, seat) if encounter else None
        return result

    @wraps(original_handle)
    def handle(screen, event):
        import pygame_gui

        visitor = getattr(screen, "_camp_spirit", None)
        if visitor and visitor.handle(game, event):
            return
        briefing = getattr(screen, "_ww_lesson_briefing", None)
        if briefing is not None and briefing.window.alive():
            return briefing.handle(event)
        window = getattr(screen, "_ww_activity_window", None)
        if window is not None and window.window.alive():
            return window.handle(event)
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and getattr(screen, "_ww_activity_button", None) is not None
            and getattr(event, "ui_element", None) is screen._ww_activity_button
            and not switch_get_value(Switch.window_open)
        ):
            worker = getattr(screen, "events_thread", None)
            if worker is None or not worker.is_alive():
                from .assessment_ui import important, open_window
                from .meeting_ui import pending, open_window as open_meeting

                if (visit := pending(game)) is not None:
                    open_meeting(screen, Cat, game, visit)
                elif important(game):
                    open_window(screen, game)
                else:
                    screen._ww_activity_window = WeeklyActivities(screen, Cat, game)
            return
        return original_handle(screen, event)

    @wraps(original_exit)
    def exit_screen(screen):
        visitor = getattr(screen, "_camp_spirit", None)
        if visitor:
            visitor.close()
            screen._camp_spirit = None
        briefing = getattr(screen, "_ww_lesson_briefing", None)
        if briefing is not None:
            briefing.close()
        screen._ww_lesson_briefing = None
        window = getattr(screen, "_ww_activity_window", None)
        if window is not None:
            window.close(focus=False)
        control = getattr(screen, "_ww_activity_button", None)
        if control is not None:
            control.kill()
        screen._ww_activity_button = screen._ww_activity_window = None
        screen._ww_open_clan_activities = None
        return original_exit(screen)

    (
        screen_class.screen_switches,
        screen_class.handle_event,
        screen_class.exit_screen,
    ) = build, handle, exit_screen
    if hasattr(screen_class, "display_change_prepare_rebuild") and hasattr(
        screen_class, "display_change_rebuild"
    ):
        prepare, rebuild = (
            screen_class.display_change_prepare_rebuild,
            screen_class.display_change_rebuild,
        )

        @wraps(prepare)
        def prepare_display(screen, state):
            window = getattr(screen, "_ww_activity_window", None)
            if window is not None and window.window.alive() and window.current():
                state["ww_week_activity"] = (window.identity, window.save())
                window.close(focus=False)
            return prepare(screen, state)

        @wraps(rebuild)
        def rebuild_display(screen, state):
            saved = state.pop("ww_week_activity", None)
            result = rebuild(screen, state)
            if saved is not None and saved[0] == (
                game.clan,
                game.clan.your_cat,
                game._wilder_worlds_runtime,
                activities.tick(game),
            ):
                if (
                    isinstance(saved[1], dict)
                    and saved[1].get("view") == "patrol-planning"
                ):
                    from .patrol_planning_ui import open_window

                    open_window(screen, Cat, game, saved=saved[1])
                else:
                    screen._ww_activity_window = WeeklyActivities(
                        screen, Cat, game, saved[1]
                    )
            return result

        (
            screen_class.display_change_prepare_rebuild,
            screen_class.display_change_rebuild,
        ) = prepare_display, rebuild_display
    screen_class._ww_weekly_activity_ui = True
    from .assessment_ui import install as install_assessment

    install_assessment(screen_class)
    from .meeting_ui import install as install_meetings

    install_meetings(screen_class)
