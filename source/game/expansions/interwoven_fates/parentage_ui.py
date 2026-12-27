from copy import deepcopy
from hashlib import sha256
import json
import random

from . import parentage_records as records, parentage_covers as covers
from .ui import QPRWindow, player_cat


def discovery(actor, plan, game):
    findings = plan["findings"].get(actor.ID)
    if not (
        isinstance(findings, dict)
        and findings.get("level") == "plan"
        and type(findings.get("moon")) is int
        and plan["onset"] // 4 <= findings["moon"] <= game.clan.age
    ):
        findings = None
    witnesses = plan.get("witnesses")
    witness = witnesses.get(actor.ID) if isinstance(witnesses, dict) else None
    if not (
        isinstance(witness, dict)
        and witness.get("resolution") in ("pending", "kept", "exposed", "superseded")
        and type(witness.get("tick")) is int
        and plan["onset"] <= witness["tick"] <= records.tick(game)
        and (
            witness.get("method") == "inquiry" and findings
            or witness.get("method") == "evidence"
            and type(plan.get("birth_tick")) is int
            and plan["onset"] <= plan["birth_tick"] <= witness["tick"]
        )
    ):
        witness = None
    return findings, witness


def family_story(actor, plan, family, game):
    mother, father, carer = (str(cat.name) for cat in family)
    stage = plan["stage"]
    parents = f"{mother} and {father}"
    finding, witness = discovery(actor, plan, game)
    if stage == "cancelled":
        return [
            f"The plan to hide the birth fell through for {parents}.",
            f"{carer} had offered to nurse the litter.",
        ]
    if stage == "failed":
        return [
            f"The birth didn’t go as {parents} had hoped.",
            f"The story they’d agreed on with {carer} went unused.",
        ]
    if plan["kit_ids"]:
        litter = "a kit" if len(plan["kit_ids"]) == 1 else "a litter"
        lines = [
            f"{mother} returned to camp with {carer} and {litter}.",
            f"The parents are {parents}.",
        ]
    else:
        lines = [
            f"{parents} were expecting kits when the secret came out."
            if stage == "exposed"
            else f"{parents} are expecting kits."
        ]
    lines.append(f"{carer} agreed to nurse the litter.")
    if stage == "exposed":
        lines.append(
            "You told the Clan who the parents are."
            if plan.get("exposed_by") == actor.ID
            else "The Clan knows who the parents are now."
        )
        return lines
    subject = "the kit was" if len(plan["kit_ids"]) == 1 else "the kits were"
    tense = "They told the Clan" if stage == "hidden" else "They plan to say"
    lines.append(f'{tense} {subject} {plan["claim"]}.')
    if finding and finding.get("reaction") == "support":
        lines.append("You promised to help care for the litter and keep the secret.")
    elif witness and witness["resolution"] == "kept":
        lines.append("You decided to keep this to yourself.")
    elif witness and witness["resolution"] == "pending":
        history = (finding or {}).get("history", ())
        if "personal concealed parentage" in history:
            lines.append("You remember what it took to hide a litter.")
        elif "personal secret relationship" in history:
            lines.append("You know what it’s like to meet someone in secret.")
        elif "past vigils and grief" in history:
            lines.append("You think of the last vigil and hope the kits will be safe.")
        lines.append("Will you tell the Clan?")
    return lines


def known_cases(actor, owner, game):
    result = []
    for mother in owner.all_cats.values():
        for plan in records.plans(mother)["plans"].values():
            if plan["world"] != str(game.clan.name) or plan["onset"] > records.tick(
                game
            ):
                continue
            participants = {
                plan[key] for key in ("mother_id", "father_id", "caregiver_id")
            }
            if actor.ID in participants or any(discovery(actor, plan, game)):
                result.append((mother, deepcopy(plan)))
    return sorted(
        result, key=lambda row: (row[1]["onset"], row[1]["key"]), reverse=True
    )


def available_on_profile(target, game):
    from scripts.cat.cats import Cat
    from .native import available

    if not available(game) or target is not player_cat(game):
        return False
    try:
        from .cross_clan_pregnancy import questions
        from .family_plans import aside
        return bool(aside(target, Cat, game) or next(questions(target, Cat, game), None)
                    or known_cases(target, Cat, game))
    except ValueError:
        return True


def signature(plan):
    return sha256(
        json.dumps(plan, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def decide(
    actor,
    mother,
    plan,
    action,
    owner,
    game,
    *,
    expected_tick,
    expected_signature,
    rng=random,
):
    from .native import available

    current = records.find(mother, plan["key"])
    if (
        not available(game)
        or game.clan.your_cat is not actor
        or records.tick(game) != expected_tick
        or owner.all_cats.get(actor.ID) is not actor
        or owner.all_cats.get(mother.ID) is not mother
        or current is None
        or current["world"] != str(game.clan.name)
        or current["onset"] > expected_tick
        or signature(current) != expected_signature
    ):
        raise ValueError("The family decision changed. Reopen Family secrets.")
    finding, witness = discovery(actor, current, game)
    if (
        current["stage"] not in ("planned", "hidden")
        or not isinstance(witness, dict)
        or witness.get("resolution") != "pending"
        or not records.present(actor, owner, game)
    ):
        return "This discovery has already been resolved."
    if action not in ("keep", "expose", "support"):
        raise ValueError("This family decision is unavailable.")
    with records.atomic(owner, game, rng):
        if action == "expose":
            return (
                "You tell the Clan who the parents are."
                if covers.expose(current, actor, owner, game)
                else "You can’t tell the Clan right now."
            )
        if action == "support" and not (
            finding
            and finding.get("level") == "plan"
            and str(actor.status.rank) == "medicine cat"
        ):
            raise ValueError(
                "Only the medicine cat who uncovered this plan can offer this help."
            )
        witness["resolution"] = "kept"
        if finding is not None and finding.get("reaction") == "pending":
            finding["reaction"] = "support" if action == "support" else "refuse"
        records.save(mother, current)
        text = (
            f'{records.name(actor)} promises, "I won’t tell. If you need help with the litter, come find me."'
            if action == "support"
            else f"{records.name(actor)} decides to keep the family’s secret."
        )
        records.emit(
            owner,
            game,
            [actor],
            "Parentage confidence kept",
            text,
            dict(plan_key=plan["key"], support=action == "support"),
            observers=[actor],
        )
    if action == "support":
        return "You offer to help with the litter. The secret stays private."
    return "You decide to keep this private."


class ParentageWindow(QPRWindow):
    def __init__(self, target, *, resume=None, gathering_partner=None):
        self.gathering_partner = gathering_partner
        self.index = resume.get("case_index", 0) if resume else 0
        self.case = None
        from scripts.cat.cats import Cat
        from scripts.game_structure import game
        from .family_plans import aside
        from .cross_clan_pregnancy import questions

        self.reply_to = resume.get("reply_to") if resume else None
        talking = aside(target, Cat, game) or self.reply_to
        self.compact = gathering_partner is not None or (
            bool(talking or next(questions(target, Cat, game), None)) and not known_cases(target, Cat, game)
        )
        self.shift = (70 if talking else 160) if self.compact else 0
        rect = (100, 50 + self.shift // 2, 600, 590 - self.shift)
        self.open_window(target, rect, "Family secrets", resume=resume)

    def capture_display(self):
        return dict(super().capture_display(), case_index=self.index, reply_to=self.reply_to)

    def focus_context(self):
        return (self.case[1]["key"], signature(self.case[1])) if self.case else None

    def companions(self, other, venue):
        from wilder_worlds_core import feature_ui

        for cat, x in ((self.actor, 35), (other, 455)):
            self.widgets.append(feature_ui.portrait(self.window, cat, x, 12, 100))
        place = {"Gathering": "At the Gathering", "border": "At the border"}.get(venue, "In private")
        for y, line in ((44, f"With {other.name}"), (74, place)):
            self.widgets.append(feature_ui.text(
                self.window, (135, y, 320, 32), feature_ui.safe(line), centered=True
            ))

    def draw(self):
        if not self.admit_frame():
            return
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.keyboard_focus = None
        self.case = self.question = self.aside = None
        shift = self.shift
        top = 42
        lines = []
        try:
            from .cross_clan_pregnancy import questions
            from .family_plans import aside, gathering_aside

            if self.gathering_partner is not None:
                # Never open unrelated family records on another cat's Gathering profile.
                cases, pending = [], []
                self.aside = deepcopy(gathering_aside(self.actor, self.gathering_partner, Cat, game))
                if not self.aside and not self.reply_to and not self.message:
                    self.close()
                    return
            else:
                cases = known_cases(self.actor, Cat, game)
                pending = list(questions(self.actor, Cat, game))
                self.aside = deepcopy(aside(self.actor, Cat, game))
            count = len(cases) + len(pending)
            self.index %= max(1, count)
            if self.aside:
                page = self.aside["page"]
                other = Cat.all_cats[self.aside["partner"]]
                self.companions(other, self.aside["venue"])
                top = 116
                lines.append(page["prompt"].format(partner=str(other.name)))
                for n, item in enumerate(page["replies"]):
                    self.button((30, 364 - shift + n * 39, 540, 33), item["label"].replace("’", "'"), item["id"])
            elif self.reply_to and self.message:
                other = Cat.all_cats.get(self.reply_to["partner"])
                if other:
                    self.companions(other, self.reply_to["venue"])
                    top = 116
                if count:
                    self.button((165, 412 - shift, 240, 34), "Continue", "continue")
            elif self.index >= len(cases) and pending:
                self.question, story, partner = pending[self.index - len(cases)]
                lines.append(story["prompt"])
                self.button((20, 394 - shift, 260, 34), "Keep it private", "quiet")
                self.button((300, 394 - shift, 260, 34), "Lie about it", "lie")
                self.button((20, 438 - shift, 260, 34), "Tell both Clans", "tell")
                if count > 1:
                    self.button((300, 438 - shift, 260, 34), "Next family", "next")
            elif cases:
                self.index = min(self.index, len(cases) - 1)
                mother, plan = self.case = cases[self.index]
                family = covers.actors(plan, Cat)
                if any(cat is None for cat in family):
                    raise ValueError("A retained family participant is unavailable.")
                if count > 1:
                    lines.append(f"Family {self.index + 1} of {count}")
                lines.extend(family_story(self.actor, plan, family, game))
                findings, witness = discovery(self.actor, plan, game)
                if (
                    plan["stage"] in ("planned", "hidden")
                    and witness
                    and witness["resolution"] == "pending"
                ):
                    self.button((20, 400, 260, 30), "Keep the secret", "keep")
                    self.button((300, 400, 260, 30), "Tell the Clan", "expose")
                    if (
                        findings
                        and findings.get("level") == "plan"
                        and str(self.actor.status.rank) == "medicine cat"
                    ):
                        self.button(
                            (20, 445, 260, 30), "Help protect the kits", "support"
                        )
                if count > 1:
                    self.button((300, 445, 260, 30), "Next family", "next")
            elif not self.message:
                lines.append(
                    "You haven’t learned any family secrets yet."
                )
        except ValueError as error:
            lines.append(str(error))
        if self.question and self.message:
            lines = [self.message, "", *lines]
            self.message = ""
        self.draw_text(lines, 360 - shift - top, top=top)
        self.button((165, 485 - shift, 240, 30), "Close", "close")
        self.draw_keyboard_hint(528 - shift)

    def activate(self, action):
        if action == "close":
            self.close()
            return True
        if action == "continue" and self.reply_to:
            self.reply_to = None
            self.message = ""
        elif action == "next":
            self.index += 1
            from scripts.cat.cats import Cat
            from scripts.game_structure import game

        elif self.aside is not None:
            from scripts.cat.cats import Cat
            from scripts.game_structure import game
            from scripts.game_structure.game.switches import Switch, switch_set_value
            from .family_plans import respond
            try:
                with records.atomic(Cat, game, random):
                    self.message = respond(self.actor, Cat, game, self.aside, action)
                if self.message:
                    other = Cat.all_cats[self.aside["partner"]]
                    self.reply_to = dict(
                        partner=other.ID, venue=self.aside["venue"]
                    )
                switch_set_value(Switch.saved_clan, False)
            except ValueError as error:
                self.message = str(error)
        elif self.question is not None:
            from scripts.cat.cats import Cat
            from scripts.game_structure import game
            from scripts.game_structure.game.switches import Switch, switch_set_value
            from .cross_clan_pregnancy import answer

            try:
                with records.atomic(Cat, game, random):
                    self.message = answer(self.actor, Cat, game, self.question, action, self.started_tick)
                switch_set_value(Switch.saved_clan, False)
            except ValueError as error:
                self.message = str(error)
        elif self.case is not None:
            from scripts.cat.cats import Cat
            from scripts.game_structure import game

            try:
                self.message = decide(
                    self.actor,
                    *self.case,
                    action,
                    Cat,
                    game,
                    expected_tick=self.started_tick,
                    expected_signature=signature(self.case[1]),
                )
                from scripts.game_structure.game.switches import (
                    Switch,
                    switch_set_value,
                )

                switch_set_value(Switch.saved_clan, False)
            except ValueError as error:
                self.message = str(error)
        self.draw()
        return True
