from functools import wraps
from html import escape


def install(ui):

    return


class FamilyGenes:
    def __init__(self, owner, *, resume=None):
        import pygame
        from scripts.game_structure import game
        from scripts.ui.scale import ui_scale
        from . import ui

        self.owner, self.ui, self.game = owner, ui, game
        self.clan = game.clan
        self.content = []
        self.prepared = None
        self.message = ""
        self.recovery = None
        if resume is not None:
            self.prepared, self.message = resume
        restore = ui.suspend_visibility([owner.window])

        def on_close():
            restore()
            if owner.window.alive():
                owner.draw()

        self.window = ui.gene_modal(
            ui_scale(pygame.Rect(60, 45, 680, 600)), "Family genes", on_close
        )
        self.draw()

    def button(self, rect, text, tooltip=None):
        widget = self.ui.GeneWindow.button(self, rect, text, tooltip)
        return widget

    def text(self, rect, text):
        return self.ui.GeneWindow.text(self, rect, text)

    def draw(self):
        from scripts.cat.cats import Cat
        from . import pedigree_runtime as runtime

        for widget in self.content:
            widget.kill()
        self.content = []
        intro = (
            "Review "
            + str(self.clan.displayname)
            + " families before adding inheritance-compatible coat genes. Existing appearances and biological/adoptive family links stay the same. Carrier assignments are a game initialization, not recovered biological facts."
        )
        self.text((15, 5, 630, 110), intro)
        body = (
            self.message
            or "Choose Review this save to see which families can be initialized. Nothing changes during review."
        )
        if self.prepared:
            plan = self.prepared["preview"]["plan"]
            conflicts = [r for r in plan["families"] if r["status"] == "conflict"]
            body += f"\n\nCats needing gene records: {len(plan['records'])}. Families left untouched: {len(conflicts)}."
            for row in conflicts:
                labels = [
                    str(Cat.all_cats[i].name) if i in Cat.all_cats else i
                    for i in row["cats"][:4]
                ]
                body += (
                    "\n"
                    + ", ".join(labels)
                    + (": " + row.get("reason", "Unresolved family"))
                )
        self.body_text = self.text((15, 120, 630, 265), body)
        self.review_button = self.button((15, 400, 205, 32), "Review this save")
        self.apply_button = self.button(
            (235, 400, 410, 32), "Back up and initialize genes"
        )
        if not self.prepared or not self.prepared["preview"]["plan"]["records"]:
            self.apply_button.disable()
        copies = runtime.recoveries(self.game) if self.game.clan is self.clan else []
        self.recovery = copies[0][0] if copies else None
        self.restore_button = self.button(
            (15, 445, 310, 32),
            "Undo last initialization",
            "Restores only gene records when the recovery copy still matches the current family.",
        )
        if self.recovery is None:
            self.restore_button.disable()
        self.back = self.button((455, 490, 190, 32), "Back to Genetics")

    def handle(self, event):
        import pygame_gui
        from . import pedigree_runtime as runtime

        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return True
        target = getattr(event, "ui_element", None)
        if target is self.back:
            self.close()
            return True
        try:
            if self.game.clan is not self.clan or not runtime.enabled(self.game):
                raise ValueError(
                    "The loaded Clan or enabled features changed. Reopen Genetics."
                )
            if target is self.review_button:
                self.prepared = runtime.review(self.game)
                self.message = "Review complete. Compatible families can be initialized; any listed conflict stays untouched."
            elif target is self.apply_button and self.apply_button.is_enabled:
                amount = len(self.prepared["preview"]["plan"]["records"])
                path = runtime.apply(self.game, self.prepared)
                self.prepared = None
                self.message = (
                    f"Initialized gene records for {amount} cats. A recovery copy was saved first. Use Save Game to keep these changes."
                    if path
                    else "These families already have the supported gene records."
                )
            elif target is self.restore_button and self.restore_button.is_enabled:
                runtime.restore(self.game, self.recovery)
                self.prepared = None
                self.message = "The previous gene records are restored. Later unrelated history is retained. Use Save Game to keep this change."
            self.draw()
        except (ValueError, OSError, TypeError, KeyError) as error:
            self.prepared = None
            self.message = str(error)
            self.draw()
        return True

    def close(self):
        self.window.kill()
