from html import escape
from copy import deepcopy

from . import native as host, cross_clan_records as records, joining_trials as rules
from . import joining_state, joining_native
from . import courtship
from .ui import QPRWindow, player_cat


def witness_prompt(choice):
    first, second = choice["cats"]
    place = f" at {choice['place']}" if choice["place"] else ""
    sighting = f"You saw {first.name} and {second.name} together{place}."
    reaction = choice["reaction"]
    if reaction == "breakup":
        response = f"You told {first.name} it was over. That was between the two of you. Do you want both Clans to know why?"
    elif reaction == "argument":
        response = f"You and {first.name} had a fight about it. What would it be like to hear the whole Clan arguing over it, too?"
    elif reaction == "welcome":
        response = f"You still want {first.name} beside you in the nest. But do you want the Clans to hear about this from you?"
    elif choice["relatives"]:
        kin = next(cat for cat in choice["cats"] if cat.ID in choice["relatives"])
        response = f"{kin.name} is kin. If you tell both Clans, will they ever trust you again?"
    else:
        response = "Word will reach both Clans if you speak up. If you say nothing, another cat might still spot them."
    return [sighting, "", response]


def clan_name(game, group):
    destination = (
        (game.clan.displayname or game.clan.name)
        if group == "1"
        else next(
            (
                str(clan.name)
                for clan in game.clan.all_other_clans
                if str(clan.group_ID) == group
            ),
            "the receiving Clan",
        )
    )
    if not destination.endswith("Clan"):
        destination += "Clan"
    return destination


class JoiningWindow(QPRWindow):
    def private_visit_button(self):
        from scripts.game_structure import game

        if self.actor is not None and self.actor.moons >= 6 and not self.actor.dead:
            self.button((420, 485, 150, 30), "Private visits", "private_visit")

    def __init__(self, target, *, resume=None):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        self.revision = None
        self.result_feedback = (
            resume.get("result_feedback") if resume is not None else None
        )
        self.departure_plan = (
            deepcopy(resume.get("departure_plan")) if resume is not None else None
        )
        self.arrival_plan = None
        self.trial_notice = ""
        self.transferred = resume is not None and resume.get("transferred", False)
        self.bond_changed = resume is not None and resume.get("bond_changed", False)
        self.witness_mode = resume["witness_mode"] if resume is not None else False
        self.witness_index, self.witness_key = 0, None
        self.restored_witness = resume["witness"] if resume is not None else None
        self.is_hub = target is player_cat(game)
        self.subject = target
        self.hub_page = resume.get("hub_page", 0) if resume is not None else 0
        if self.is_hub and resume is not None and (identifier := resume.get("subject")):
            try:
                self.subject = next(
                    (
                        cat
                        for cat in saved_contacts(target, Cat, game.clan.age)
                        if cat.ID == identifier
                    ),
                    target,
                )
            except ValueError:
                pass
        self.open_window(target, (100, 50, 600, 590), "Cross-Clan Bonds", resume=resume)

    def capture_display(self):
        view = super().capture_display()
        view["transferred"] = self.transferred
        view["bond_changed"] = self.bond_changed
        view["witness_mode"] = self.witness_mode
        view["witness"] = (
            (self.witness_key, self.revision)
            if self.witness_mode and self.witness_key is not None
            else None
        )
        view["hub_page"] = self.hub_page
        view["subject"] = self.subject.ID if self.subject is not self.actor else None
        view["result_feedback"] = (
            dict(self.result_feedback) if self.result_feedback is not None else None
        )
        view["departure_plan"] = deepcopy(self.departure_plan)
        return view

    def focus_context(self):
        return (
            self.subject.ID,
            self.hub_page,
            self.witness_mode,
            self.witness_key if self.witness_mode else None,
            self.revision,
            self.result_feedback is not None,
            self.departure_plan is not None,
        )

    def context_is_current(self):
        from scripts.cat.cats import Cat

        return (
            super().context_is_current()
            and Cat.all_cats.get(str(self.subject.ID)) is self.subject
        )

    def draw_overview(self, owner, moon):
        try:
            contacts = saved_contacts(self.actor, owner, moon)
        except ValueError as error:
            self.show_text([str(error)])
            return
        if not contacts:
            from .cross_clan_witnesses import last_decision

            try:
                account = last_decision(self.actor, owner.all_cats.get, moon)
            except ValueError as error:
                self.show_text([str(error)])
                return
            if account:
                self.show_text([account, "", "There’s nothing else to decide right now."])
            else:
                self.show_text([
                    "You have no cross-Clan bonds or secret meetings to follow up on right now.",
                    "",
                    "To meet a potential mate, open Choose Mate and select Cross-Clan cats.",
                ])
            return
        per_page = 8
        pages = (len(contacts) + per_page - 1) // per_page
        self.hub_page = min(self.hub_page, pages - 1)
        start = self.hub_page * per_page
        self.draw_text(
            [
                "Choose a cat to see your relationship, check on a trial or talk about what you saw.",
                "",
                f"Page {self.hub_page + 1} of {pages}",
            ],
            110,
        )
        from scripts.events_module.text_adjust import shorten_text_to_fit
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale_value

        for index, cat in enumerate(contacts[start : start + per_page]):
            button = self.button(
                (20 + 280 * (index % 2), 175 + 52 * (index // 2), 260, 30),
                "",
                ("open_contact", cat.ID),
            )
            name = str(cat.name)
            font = MANAGER.get_theme().get_font(button.combined_element_ids)
            if font.size(name)[0] > ui_scale_value(240):
                button.set_text(shorten_text_to_fit(name, 240, 16, font_type="clangen"))
                button.set_tooltip(escape(name), wrap_width=ui_scale_value(320))
            else:
                button.set_text(name)
        if self.hub_page > 0:
            self.button((20, 400, 260, 30), "Previous page", "previous_contacts")
        if self.hub_page + 1 < pages:
            self.button((300, 400, 260, 30), "Next page", "next_contacts")
        self.button((165, 485, 240, 30), "Close", "close")
        self.private_visit_button()
        self.draw_keyboard_hint(528)

    def draw(self):
        if not self.admit_frame():
            return
        from scripts.game_structure import game
        from scripts.cat.cats import Cat
        from scripts.clan_package.settings import get_clan_setting

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions, self.revision = [], {}, None
        self.keyboard_focus = None
        self.trial_notice = ""
        if self.result_feedback is not None:
            self.draw_result()
            return
        if self.departure_plan is not None:
            self.draw_departure()
            return
        lines = []
        try:
            actor, subject = self.actor, self.subject
            if actor is subject:
                self.draw_overview(Cat, game.clan.age)
                return
            pair = courtship.player_bond(
                records.find(actor, subject), actor, subject, game.clan.age
            )
            from .cross_clan_witnesses import pending

            witnessed = pending(actor, subject, Cat.all_cats.get, game.clan.age)
            if self.restored_witness is not None:
                restored = self.restored_witness
                self.restored_witness = None
                index = next(
                    (
                        i
                        for i, choice in enumerate(witnessed)
                        if (choice["key"], choice["revision"]) == restored
                    ),
                    None,
                )
                if index is None:
                    self.witness_mode = False
                    self.message = "Things have changed since you saw them together."
                    if pair is None:
                        self.show_text([])
                        return
                else:
                    self.witness_index = index
            ended = pair is not None and pair["stage"] == "ended"
            if self.witness_mode or (pair is None or ended) and witnessed:
                self.witness_mode = True
                self.draw_witnesses(witnessed, lines, has_bond=pair is not None and not ended)
                self.show_text(lines)
                return
            if ended:
                self.show_text([f"You and {subject.name} are no longer mates."])
                return
            if pair is None:
                if not courtship.valid(actor, subject, romance=True):
                    raise ValueError(
                        "There is no saved joining-trial plan for this pair."
                    )
                pair = courtship.new_acquaintance(actor, subject, game.clan.age)
            self.revision = pair.get("revision", 0)
            if (
                pair["stage"] in ("friends", "secret_meetings")
                and pair.get("trials") is None
            ):
                lines += [
                    str(actor.name) + " and " + str(subject.name),
                    "",
                    "You can become mates and still live in separate Clans. If you ask to live together, both Clans will find out. Any mates you already have may hear about it, too.",
                ]
                if courtship.can_promise(pair, actor, subject):
                    self.button(
                        (85, 400, 400, 30), ("Become mates" if pair["revealed"] else "Become secret mates"), "promise"
                    )
                else:
                    lines.append(
                        "You both need to be at least 14 moons old, able to become mates and close enough to trust each other."
                    )
                self.show_text(lines)
                return
            if pair.get("trials") is None:
                lines += [
                    str(actor.name) + " and " + str(subject.name),
                    "",
                    "Which Clan would you like to live in together?",
                ]
                if pair["stage"] == "secret_mates":
                    if pair["revealed"]:
                        lines.append("Both Clans know about the bond.")
                    else:
                        lines.append(
                            "Asking to live together will tell both Clans you’re mates. If either of you has another mate, they may find out, too."
                        )
                self.request_buttons(game, actor, pair, lines)
                self.show_text(lines)
                return
            trial = joining_state._trial(pair, game.clan.age)
            incoming = Cat.all_cats.get(trial["incoming_id"])
            if incoming is None:
                raise ValueError(
                    "The joining cat is unavailable. Their saved trials have been retained."
                )
            destination = clan_name(game, trial["destination"])
            if trial.get("complete") and pair.get("stage") == "united":
                heading = f"{incoming.name} joined {destination}."
            elif trial.get("declined_by_cat"):
                heading = f"{incoming.name} chose to stay in their home Clan."
            elif trial.get("rejected"):
                heading = f"{destination} turned {incoming.name} away."
            elif trial.get("complete"):
                heading = f"{incoming.name}’s joining trials are complete."
            else:
                heading = f"{incoming.name} wants to join {destination}."
            lines += [heading, ""]
            leader = Cat.all_cats.get(trial["leader_id"])
            lines.append(
                f"Trial leader: {leader.name}"
                if leader is not None
                else "Trial leader: the previous Clan leadership"
            )
            if not trial.get("complete") and not trial.get("approved"):
                from .joining_automatic import pause_notice

                automatic = get_clan_setting("auto trial", default=True)
                mode = "Auto-trial" if automatic else "Manual"
                lines.append(
                    f"Trial control: {mode}. Change this in Clan Settings > Relationships."
                )
                if automatic:
                    lines.append(
                        "Auto-trial waits for a later moon skip after the first notice for a task."
                    )
                if notice := pause_notice(trial, game.clan.age):
                    self.trial_notice = notice
            lines.append("")
            reason = None
            if (
                not trial.get("complete")
                and not trial.get("approved")
                and trial["next"] < 3
            ):
                from .joining_opportunities import admission

                reason = admission(
                    game,
                    pair,
                    incoming.history.beginning,
                    manual=True,
                    auto_enabled=True,
                )
            stamps = (
                trial.get("last_attempt"),
                pair.get("last_trial_attempt"),
                (incoming.history.beginning or {}).get("brook_trial_attempt_moon"),
            )
            if not trial.get("complete") and not trial.get("approved") and any(
                type(value) is int and value == game.clan.age for value in stamps
            ):
                self.trial_notice = (
                    f"{incoming.name} has already attempted a trial this moon."
                )
            for index, task in enumerate(trial["tasks"]):
                status = (
                    "passed"
                    if task["passed"]
                    else "skipped"
                    if task.get("skipped")
                    else "failed"
                    if task.get("attempted")
                    else "pending"
                )
                if status == "pending" and index == trial["next"]:
                    if reason == "waiting_for_opportunity":
                        status = "waiting for opportunity"
                    elif reason == "ready" and not incoming.not_working():
                        status = "available"
                lines.append(
                    f"{index + 1}. {task['title']} ({task['difficulty']}) - {status}"
                )
            lines.append("")
            if trial.get("approved") and not trial.get("complete"):
                from .joining_transfer import preview

                self.arrival_plan = preview(game, actor, subject, pair, Cat)
                if self.arrival_plan is not None:
                    lines += [
                        "Arrival: "
                        + self.arrival_plan["period"].title()
                        + " at "
                        + self.arrival_plan["location"]["name"]
                        + "."
                    ]
                else:
                    lines += [
                        "There’s no safe time to travel yet. Your place is still open."
                    ]
                lines.append(
                    f"{destination} has offered {incoming.name} a place. It’s up to {incoming.name} whether to go."
                )
                lines.append(
                    "Kits under six moons may be able to go with their parent. The journey needs a free stretch of time after other activities, healthy travelers and a leader to welcome them."
                )
                lines.append(
                    "Cats keep their training and rank when they move, except deputies, who return to warrior duties."
                )
                if self.arrival_plan is not None:
                    self.button((20, 400, 260, 30), "Join the Clan", "join")
                self.button((300, 400, 260, 30), "Stay in home Clan", "stay")
            elif trial.get("complete"):
                self.request_buttons(game, actor, pair, lines)
            elif trial["next"] == 3:
                self.button((165, 400, 240, 30), "Ask the leader", "judge")
            else:
                if incoming.not_working():
                    lines.append(
                        "The joining cat is unavailable to attempt another trial right now."
                    )
                elif reason == "ready":
                    self.button(
                        (20, 400, 260, 30),
                        "Review final trial"
                        if trial["next"] == 2
                        else "Review next trial",
                        "preview",
                    )
                elif reason == "already_attempted_this_moon":
                    pass
                elif reason == "waiting_for_opportunity":
                    lines.append(
                        "Watch Events for a chance to take this trial."
                    )
                if trial["next"] == 2 and all(
                    task["passed"] for task in trial["tasks"][:2]
                ):
                    lines += [
                        "Two trials passed. Passing the third guarantees a place, but there’s a risk of injury. Asking now costs a little respect, and the leader might say no."
                    ]
                    self.button(
                        (300, 400, 260, 30), "Ask the leader now", "skip_third"
                    )
            if not trial.get("complete") and not trial.get("approved"):
                self.button((20, 445, 260, 30), "Withdraw request", "withdraw")
        except (ValueError, KeyError, TypeError) as error:
            lines.append(str(error))
        self.show_text(lines)

    def draw_text(self, lines, height, *, show_message=True):
        import pygame
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale

        text = escape("\n".join(lines)).replace("\n", "<br>")
        if self.message and self.witness_mode and show_message:
            result = escape(self.message).replace("\n", "<br>")
            text = result + ("<br><br>" + text if text else "")
        elif self.message and show_message:
            text = (
                "<b>Latest result</b><br>"
                + escape(self.message).replace("\n", "<br>")
                + "<br><br>"
                + text
            )
        if self.trial_notice:
            text = "<b>" + escape(self.trial_notice) + "</b><br><br>" + text
        if self.result_feedback is not None:
            text = (
                "<b>" + escape(self.result_feedback["heading"]) + "</b><br><br>" + text
            )
        self.body_text = UITextBoxTweaked(
            text,
            ui_scale(pygame.Rect(15, 42, 550, height)),
            object_id="#text_box_30_horizleft",
            container=self.window,
        )
        self.widgets.append(self.body_text)

    def draw_result(self):
        result = self.result_feedback
        self.draw_text([result["task"], "", result["text"]], 385, show_message=False)
        self.button((165, 445, 240, 30), "Back to trials", "back_to_trials")
        self.button((165, 485, 240, 30), "Close", "close")
        self.private_visit_button()
        self.draw_keyboard_hint(528)

    def draw_departure(self):
        from .joining_briefing import lines

        self.revision = self.departure_plan["revision"]
        body = ["Joining trial briefing", "", *lines(self.departure_plan)]
        if self.message:
            body = [self.message, "", *body]
        self.draw_text(body, 345, show_message=False)
        self.button((165, 400, 240, 30), "Begin this trial", "begin_trial")
        self.button((165, 445, 240, 30), "Back to trials", "back_from_briefing")
        self.button((165, 485, 240, 30), "Close", "close")
        self.draw_keyboard_hint(528)

    def draw_witnesses(self, choices, lines, *, has_bond):
        self.witness_key = None
        if choices:
            choice = choices[self.witness_index % len(choices)]
            self.witness_key = choice["key"]
            self.revision = choice["revision"]
            if len(choices) > 1:
                lines += [f"Meeting {self.witness_index % len(choices) + 1} of {len(choices)}", ""]
            lines.extend(witness_prompt(choice))
            self.button((20, 400, 260, 30), "Tell both Clans", "expose_witness")
            self.button((300, 400, 260, 30), "Keep their secret", "keep_witness")
            if len(choices) > 1:
                self.button((20, 445, 260, 30), "Next meeting", "next_witness")
        elif not self.message:
            lines.append("There’s nothing else to decide about this cat.")
        if has_bond:
            self.button((300, 445, 260, 30), "Your bond with this cat", "back_bond")

    def request_buttons(self, game, actor, pair, lines):
        from .joining_requests import destinations

        choices = destinations(pair, actor, self.subject, game.clan.age)
        if not pair["revealed"] and (pair.get("ww_weekly_meeting") or {}).get("keep_private") == actor.ID:
            lines.append(f"You promised {self.subject.name} to keep this quiet. Revealing your bond or asking to move will break that promise.")
        for index, destination in enumerate(choices):
            label = (
                "Partner joins your Clan"
                if destination == str(actor.status.group_ID)
                else "Join your partner's Clan"
            )
            self.button(
                (20 + 280 * index, 400, 260, 30), label, ("request", destination)
            )
        if pair["stage"] == "secret_mates":
            cooldowns = pair.get("transfer_cooldowns", {})
            for incoming, partner in ((actor, self.subject), (self.subject, actor)):
                group = str(partner.status.group_ID)
                remaining = cooldowns.get(incoming.ID + "|" + group, 0) - game.clan.age
                if incoming.status.is_leader:
                    lines.append(f"{incoming.name} can’t move away while leading the Clan.")
                elif remaining > 0:
                    unit = "moon" if remaining == 1 else "moons"
                    lines.append(
                        f"{incoming.name} can ask to join {clan_name(game, group)} "
                        f"again in {remaining} {unit}."
                    )
        if (
            pair["stage"] == "secret_mates"
            and not pair.get("stay_separate")
            and courtship.valid(actor, self.subject)
        ):
            self.button(
                (20, 445, 260, 30),
                "Stay in separate Clans"
                if pair["revealed"]
                else "Reveal bond and stay apart",
                "reveal_separate",
            )

    def show_text(self, lines):
        if not self.witness_mode and self.subject is not self.actor:
            from scripts.game_structure import game
            from scripts.cat.cats import Cat
            from .cross_clan_witnesses import pending

            try:
                if pending(self.actor, self.subject, Cat.all_cats.get, game.clan.age):
                    self.button((300, 445, 260, 30), "What you saw", "witness")
            except (ValueError, TypeError, KeyError):
                pass
        self.draw_text(lines, 345)
        if self.is_hub and self.subject is not self.actor:
            self.button((20, 485, 130, 30), "Back to Bonds", "back_to_contacts")
        self.button((165, 485, 240, 30), "Close", "close")
        self.private_visit_button()
        self.draw_keyboard_hint(528)

    def activate(self, action):
        from scripts.game_structure import game

        if action == "private_visit":
            from scripts.screens.enums import GameScreen

            origin = game.all_screens[game.current_screen]
            game._ww_private_visit_target = self.subject.ID
            self.close()
            origin.change_screen(GameScreen.CAMP)
            return True
        if action == "close":
            self.close()
            return True
        if action == "back_from_briefing":
            self.departure_plan = None
            self.message = ""
            self.draw()
            return True
        if action == "back_to_trials" and self.result_feedback is not None:
            self.result_feedback = None
            self.message = ""
            self.draw()
            from scripts.game_structure.game.settings import game_setting_get

            if game_setting_get("keybinds"):
                self.focus_action("close")
            return True
        if self.is_hub:
            from scripts.cat.cats import Cat
            from scripts.game_structure.game.settings import game_setting_get

            previous_subject = self.subject
            if action in ("previous_contacts", "next_contacts", "back_to_contacts"):
                if action == "previous_contacts":
                    self.hub_page = max(0, self.hub_page - 1)
                elif action == "next_contacts":
                    self.hub_page += 1
                self.subject = self.actor
            elif isinstance(action, tuple) and action[0] == "open_contact":
                try:
                    self.subject = next(
                        cat
                        for cat in saved_contacts(self.actor, Cat, game.clan.age)
                        if cat.ID == action[1]
                    )
                except (StopIteration, ValueError):
                    self.subject = self.actor
            if action in ("previous_contacts", "next_contacts", "back_to_contacts") or (
                isinstance(action, tuple) and action[0] == "open_contact"
            ):
                self.witness_mode, self.witness_index, self.restored_witness = (
                    False,
                    0,
                    None,
                )
                self.message = ""
                self.draw()
                if game_setting_get("keybinds") and action == "back_to_contacts":
                    self.focus_action(("open_contact", previous_subject.ID))
                return True
        if action in ("witness", "back_bond", "next_witness"):
            if action == "next_witness":
                self.witness_index += 1
            else:
                self.witness_mode = action == "witness"
            self.draw()
            return True
        try:
            if action in ("expose_witness", "keep_witness"):
                from .cross_clan_witness_native import resolve

                result = resolve(
                    game,
                    self.actor,
                    self.witness_key,
                    action == "expose_witness",
                    expected_clan=self.clan,
                    expected_tick=self.started_tick,
                    expected_revision=self.revision,
                )
            elif isinstance(action, tuple) and action[0] == "request":
                from .joining_requests import request

                result = request(
                    game,
                    self.actor,
                    self.subject,
                    action[1],
                    expected_clan=self.clan,
                    expected_tick=self.started_tick,
                    expected_revision=self.revision,
                )
            elif action == "promise":
                from .courtship_native import promise

                result = promise(
                    game,
                    self.actor,
                    self.subject,
                    expected_clan=self.clan,
                    expected_tick=self.started_tick,
                    expected_revision=self.revision,
                )
            elif action == "withdraw":
                from .joining_requests import withdraw

                result = withdraw(
                    game,
                    self.actor,
                    self.subject,
                    expected_clan=self.clan,
                    expected_tick=self.started_tick,
                    expected_revision=self.revision,
                )
            elif action == "reveal_separate":
                from .cross_clan_disclosure import reveal

                result = reveal(
                    game,
                    self.actor,
                    self.subject,
                    stay_separate=True,
                    expected_clan=self.clan,
                    expected_tick=self.started_tick,
                    expected_revision=self.revision,
                )
            elif action in ("join", "stay"):
                from .joining_transfer import finish

                result = finish(
                    game,
                    self.actor,
                    self.subject,
                    decline=action == "stay",
                    expected_clan=self.clan,
                    expected_tick=self.started_tick,
                    expected_revision=self.revision,
                    expected_arrival=self.arrival_plan if action == "join" else None,
                )
            else:
                if action == "begin_trial" and self.departure_plan is None:
                    raise ValueError("Review the current trial plan before beginning.")
                result = joining_native.act(
                    game,
                    self.actor,
                    self.subject,
                    "attempt" if action == "begin_trial" else action,
                    expected_clan=self.clan,
                    expected_tick=self.started_tick,
                    expected_revision=self.revision,
                    expected_departure=self.departure_plan
                    if action == "begin_trial"
                    else None,
                )
            status = result["status"]
            if status == "trial_prepared":
                self.departure_plan = deepcopy(result["plan"])
                self.message = ""
                self.draw()
                return True
            if action == "begin_trial":
                self.departure_plan = None
            if status in (
                "attempted",
                "judged",
                "joined",
                "declined",
                "requested",
                "withdrawn",
                "promised",
                "exposed",
                "kept_secret",
                "staying_separate",
            ):
                from scripts.game_structure.game.switches import (
                    Switch,
                    switch_set_value,
                )

                switch_set_value(Switch.saved_clan, False)
                trial = result["pair"].get("trials")
                if status in ("exposed", "kept_secret", "promised", "staying_separate", "requested"):
                    self.bond_changed = True
                if status in ("exposed", "kept_secret"):
                    self.message = result["message"]
                elif status == "promised":
                    self.message = "You’re mates now. You each stay with your own Clan."
                elif status == "staying_separate":
                    self.message = "Each cat will stay in their own Clan."
                elif status in ("requested", "declined", "judged"):
                    self.message = result["message"]
                elif status == "withdrawn":
                    self.message = "You’ve called off the move. You can still look back on the trials."
                elif status == "joined":
                    self.transferred = True
                    if result["new_home"] is not None:
                        from scripts.screens.Screens import Screens

                        Screens.update_heading_text(result["new_home"])
                    self.message = result["message"]
                elif status == "attempted":
                    task = trial["tasks"][trial["next"] - 1]
                    self.message = task.get(
                        "result_text", "You can check the result in your list of trials."
                    )
                    if result.get("message"):
                        self.message += "\n\n" + result["message"]
                    self.result_feedback = dict(
                        heading="Trial passed" if task["passed"] else "Trial failed",
                        task=task["title"],
                        text=self.message,
                    )
            else:
                self.message = {
                    "medicine_request_unavailable": "The herb trial needs an available medicine cat and suitable growing herbs.",
                    "trial_team_unavailable": "The cats going on this trial need a time when they’re all free. Check their duties and visits.",
                    "trial_location_unavailable": "The receiving Clan has no suitable known destination for this trial right now.",
                    "trial_plan_changed": "The trial team, time, route or circumstances changed. Review the current plan before beginning.",
                    "leader_unavailable": "The receiving Clan needs an available leader to supervise these trials.",
                    "arrival_unavailable": "The Clan is still holding your place. Wait until the leader and travelers are well and have time to meet safely.",
                    "arrival_plan_changed": "The travel plans changed. Check the new arrangements before you go. Your place is still open.",
                    "participants_unavailable": "The joining cats cannot proceed right now.",
                    "applicant_unavailable": "The joining cat is unavailable to attempt another trial right now.",
                    "request_unavailable": "A new request is unavailable. Review the current trials and cooldown above.",
                    "pair_ineligible": "This pair cannot currently request a shared home.",
                    "promise_unavailable": "This pair cannot make a cross-Clan promise right now.",
                    "already_decided": "You’ve already decided what to do about this meeting.",
                    "already_revealed": "Both Clans have already heard.",
                    "bond_ended": "You’re no longer mates. The move is off.",
                    "already_attempted_this_moon": "A trial has already been attempted this moon.",
                }.get(
                    status,
                    "The trials cannot proceed right now. Review the saved progress above.",
                )
        except (ValueError, OSError) as error:
            if action == "begin_trial":
                self.departure_plan = None
            self.message = str(error)
        self.draw()
        return True


def saved_contacts(actor, owner, moon):

    from .cross_clan_witnesses import mapping, pending

    contacts = {}
    for identifier in actor.mate:
        other = owner.all_cats.get(identifier)
        if other is not None and not other.dead and not other.faded:
            pair = courtship.player_bond(records.find(actor, other), actor, other, moon)
            if pair is not None and pair["stage"] == "secret_mates":
                contacts[identifier] = other
    for saved in records.mapping(actor).values():
        if not isinstance(saved, dict) or not isinstance(saved.get("cats"), list):
            raise ValueError("The retained cross-Clan records need review.")
        for identifier in saved["cats"]:
            if not isinstance(identifier, str):
                raise ValueError("The retained cross-Clan records need review.")
            if (
                identifier == actor.ID
                or (other := owner.all_cats.get(identifier)) is None
                or other.faded
            ):
                continue
            pair = records.find(actor, other)
            if pair is not None and pair["stage"] != "ended" and (
                pair.get("trials") is not None
                or not other.dead
                and pair["stage"] in ("friends", "secret_meetings", "secret_mates")
            ):
                contacts[identifier] = other
    for row in mapping(actor).values():
        if not isinstance(row, dict) or not isinstance(row.get("cats"), list):
            raise ValueError("Saved witness knowledge needs review.")
        for identifier in row["cats"]:
            if not isinstance(identifier, str):
                raise ValueError("Saved witness knowledge needs review.")
            other = owner.all_cats.get(identifier)
            if other is not None and pending(actor, other, owner.all_cats.get, moon):
                contacts[identifier] = other
                break
    return sorted(contacts.values(), key=lambda cat: (str(cat.name).casefold(), cat.ID))


def available_on_profile(target, game):
    if not host.available(game):
        return False
    actor = player_cat(game)
    if actor is None or target is None:
        return False
    from scripts.cat.cats import Cat
    from .cross_clan_witnesses import pending

    try:
        if actor is target:
            return (
                not actor.dead
                and not actor.faded
                and (
                    actor.moons >= 14
                    and not actor.status.is_outsider
                    or bool(saved_contacts(actor, Cat, game.clan.age))
                )
            )
        pair = courtship.player_bond(
            records.find(actor, target), actor, target, game.clan.age
        )
        return bool(
            pair is not None
            and pair["stage"] != "ended"
            and (
                pair.get("trials") is not None
                or pair.get("stage") in ("friends", "secret_meetings", "secret_mates")
            )
            or pending(actor, target, Cat.all_cats.get, game.clan.age)
        )
    except ValueError:
        return True
