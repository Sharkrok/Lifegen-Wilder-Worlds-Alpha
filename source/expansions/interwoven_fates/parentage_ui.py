from copy import deepcopy
from hashlib import sha256
import json
import random

from . import parentage_records as records, parentage_covers as covers
from .ui import QPRWindow, player_cat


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
            if (
                actor.ID in participants
                or actor.ID in plan["witnesses"]
                or plan["findings"].get(actor.ID, {}).get("level") == "plan"
            ):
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
        return bool(known_cases(target, Cat, game))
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
        or signature(current) != expected_signature
    ):
        raise ValueError("The family decision changed. Reopen Family secrets.")
    witness = current["witnesses"].get(actor.ID)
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
                "The Clan learns the true parentage."
                if covers.expose(current, actor, owner, game)
                else "The disclosure is unavailable."
            )
        finding = current["findings"].get(actor.ID)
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
        text = f"{records.name(actor)} keeps the litter’s staged parentage private."
        if action == "support":
            text += " They agree to help protect and care for the kits."
        records.emit(
            owner,
            game,
            [actor],
            "Parentage confidence kept",
            text,
            dict(plan_key=plan["key"], support=action == "support"),
            observers=[actor],
        )
    return "The secret remains private."


class ParentageWindow(QPRWindow):
    def __init__(self, target, *, resume=None):
        self.index = resume.get("case_index", 0) if resume else 0
        self.case = None
        self.open_window(target, (100, 50, 600, 590), "Family secrets", resume=resume)

    def capture_display(self):
        return dict(super().capture_display(), case_index=self.index)

    def focus_context(self):
        return (self.case[1]["key"], signature(self.case[1])) if self.case else None

    def draw(self):
        if not self.admit_frame():
            return
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.keyboard_focus = None
        self.case = None
        lines = []
        try:
            cases = known_cases(self.actor, Cat, game)
            if cases:
                self.index = min(self.index, len(cases) - 1)
                mother, plan = self.case = cases[self.index]
                family = covers.actors(plan, Cat)
                if any(cat is None for cat in family):
                    raise ValueError("A retained family participant is unavailable.")
                lines += [
                    f"Case {self.index + 1} of {len(cases)}",
                    "",
                    "Biological parents: "
                    + " and ".join(str(cat.name) for cat in family[:2]),
                    "Nursing caregiver: " + str(family[2].name),
                    "Plan: " + plan["stage"].replace("_", " "),
                    "Preparation: " + plan["strategy"].replace("_", " "),
                    "",
                    "Cover story: the kits were " + plan["claim"] + ".",
                ]
                findings = plan["findings"].get(self.actor.ID)
                witness = plan["witnesses"].get(self.actor.ID)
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
                if len(cases) > 1:
                    self.button((300, 445, 260, 30), "Next known plan", "next")
            else:
                lines.append(
                    "You have no recorded staged-parentage plans or discoveries."
                )
        except ValueError as error:
            lines.append(str(error))
        self.draw_text(lines, 345)
        self.button((165, 485, 240, 30), "Close", "close")
        self.draw_keyboard_hint(528)

    def activate(self, action):
        if action == "close":
            self.close()
            return True
        if action == "next":
            self.index += 1
            from scripts.cat.cats import Cat
            from scripts.game_structure import game

            self.index %= max(1, len(known_cases(self.actor, Cat, game)))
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
