"""Choices a leader makes before an ordinary Clan ceremony."""
from .hearing_jurisdiction import current_group, shunned
from .patrol_authority import command
from .services import history_beginning, rank
from .sneaking import present

KEY = "ww_upcoming_ceremony"
HONORS = ("kindness", "courage", "patience", "loyalty", "quick thinking", "determination")


def plan(cat):
    return (cat.history.beginning or {}).get(KEY) or {}


def led(cat, owner, game):
    actor = game.clan.your_cat
    return (command(owner, game) == "leader" and cat is not actor
            and present(actor, owner, game) and present(cat, owner, game)
            and current_group(cat, game.clan) == current_group(actor, game.clan)
            and not shunned(cat, cat.status.group_ID))


def mentors(cat, owner, game):
    return [c for c in owner.all_cats.values()
            if c is not cat and rank(c) in ("warrior", "leader", "deputy")
            and present(c, owner, game) and c.status.group_ID == cat.status.group_ID
            and not shunned(c, c.status.group_ID) and not c.not_working()]


def save(cat, owner, game, *, mentor=None, suffix="", honor=""):
    if not led(cat, owner, game) or rank(cat) not in ("kitten", "apprentice"):
        raise ValueError("That ceremony is no longer available.")
    suffix = suffix.strip().lower()
    if mentor is not None:
        if rank(cat) != "kitten" or mentor not in mentors(cat, owner, game):
            raise ValueError("Choose an available mentor.")
    if suffix or honor:
        if rank(cat) != "apprentice" or honor and honor not in HONORS:
            raise ValueError("Choose a warrior apprentice and a quality to honor.")
        if suffix and (not suffix.isalpha() or len(suffix) > 14 or suffix in ("star", "paw", "kit")):
            raise ValueError("Use up to 14 letters. Leave kit, paw and star for their own ceremonies.")
    record = history_beginning(cat)
    if not (suffix or honor or mentor):
        record.pop(KEY, None)
        return
    record[KEY] = dict(leader=game.clan.your_cat.ID, group=str(cat.status.group_ID),
                       mentor=mentor.ID if mentor else None, suffix=suffix, honor=honor)


def active(cat, owner, game):
    row = plan(cat)
    if (row and row.get("leader") == game.clan.your_cat.ID
            and row.get("group") == str(cat.status.group_ID) and led(cat, owner, game)):
        return row
    return {}


def preferred_teacher(cat, owner, game):
    if not plan(cat).get("mentor") or rank(cat) != "apprentice":
        return None
    teacher = owner.all_cats.get(active(cat, owner, game).get("mentor"))
    if teacher and teacher in mentors(cat, owner, game) and cat.is_valid_mentor(teacher):
        return teacher.ID


def promote(cat, owner, game, speaker):
    if not plan(cat):
        return None
    row = active(cat, owner, game)
    history_beginning(cat).pop(KEY, None)
    if not row or speaker is not game.clan.your_cat:
        return None
    if rank(cat) == "apprentice":
        teacher = owner.all_cats.get(row.get("mentor"))
        if teacher and teacher in mentors(cat, owner, game) and cat.is_valid_mentor(teacher):
            if cat.mentor != teacher.ID:
                cat.update_mentor(teacher.ID)
    elif rank(cat) == "warrior":
        if row.get("suffix"):
            cat.change_name(new_prefix=cat.name.prefix, new_suffix=row["suffix"])
        return row.get("honor") or None


def draw(win, previous):
    from . import feature_ui as ui
    from scripts.ui.scale import ui_scale
    from scripts.game_structure.screen_settings import MANAGER
    import pygame, pygame_gui

    owner, game = win.owner, win.game
    young = sorted((c for c in owner.all_cats.values()
                    if rank(c) in ("kitten", "apprentice") and led(c, owner, game)),
                   key=lambda c: (c.moons, c.ID), reverse=True)
    cat = owner.all_cats.get(getattr(win, "young_id", None))
    if cat not in young:
        cat = young[0] if young else None
    win.young_id = cat.ID if cat else None
    win.details = win.text(win, (25, 237, 646, 58), ui.safe(win.notice or (
        "Choose a kit’s mentor or an apprentice’s warrior name. Leave either open for the usual ceremony."
        if young else "There aren’t any kits or warrior apprentices here to plan for yet.")))
    if cat:
        row = active(cat, owner, game)
        win.button((35, 308, 95, 34), "Previous", ("plan_cat", young[young.index(cat)-1].ID))
        win.text(win, (136, 304, 428, 44), ui.safe(f"{cat.name} · {cat.moons} moons · {young.index(cat)+1}/{len(young)}"), centered=True)
        win.button((570, 308, 95, 34), "Next", ("plan_cat", young[(young.index(cat)+1)%len(young)].ID))
        if rank(cat) == "kitten":
            pool = mentors(cat, owner, game)
            start = getattr(win, "teacher_page", 0) * 6
            teacher = owner.all_cats.get(row.get("mentor"))
            title = f"Mentor chosen · {teacher.name}" if teacher in pool else "Who should train this kit?"
            win.text(win, (25, 355, 650, 40), ui.safe(title), centered=True)
            for i, c in enumerate(pool[start:start+6]):
                win.button((46 + i%3*206, 406 + i//3*49, 195, 36), ui.fitted(str(c.name), 179),
                           ("plan_mentor", c.ID), selected=c is teacher, tooltip=str(c.name))
            from .warrior_code import keeps
            from .early_training import offer
            win.button((46, 514, 195, 34), "Previous mentors", ("plan_page", -1), enabled=start>0)
            win.button((458, 514, 195, 34), "More mentors", ("plan_page", 1), enabled=start+6<len(pool))
            if not keeps(game.clan, "six") and cat.moons in (4, 5):
                eligible = teacher in pool and offer(cat, owner.all_cats, game, nominated=teacher)
                win.button((252, 514, 195, 34), "Early ceremony", ("plan_early",),
                           selected=bool(row.get("early")), enabled=bool(eligible or row.get("early")),
                           tooltip="Name this apprentice next week if still ready. Click again to wait."
                           if eligible or row.get("early") else
                           "Choose a healthy mentor without an apprentice. The kit needs practice, good health and time before six moons.")
        else:
            win.text(win, (48, 357, 264, 38), ui.safe(f"Warrior name · {cat.name.prefix}…"))
            win.suffix = pygame_gui.elements.UITextEntryLine(
                relative_rect=ui_scale(pygame.Rect(320, 355, 260, 36)), manager=MANAGER, container=win)
            win.widgets.append(win.suffix)
            win.suffix.set_text_length_limit(14)
            win.suffix.set_text(row.get("suffix", ""))
            win.text(win, (30, 399, 635, 36), "What do you want to honor?", centered=True)
            win.quality = row.get("honor", "")
            for i, trait in enumerate(HONORS):
                win.button((46+i%3*206, 443+i//3*45, 195, 35), trait.capitalize(),
                           ("plan_trait", trait), selected=trait==win.quality)
            win.button((262, 536, 175, 34), "Save choice", ("plan_name",))
        win.button((106, 587, 230, 34), "Use normal ceremony", ("plan_clear",))
    win.button((370, 587, 205, 34), "Back to den", ("close",))
    ui.focus(win.actions, previous, fallback=("close",))


def handle(win, action):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    key, *args = action
    win.notice = ""
    if key == "plan_cat":
        win.young_id, win.teacher_page = args[0], 0
    elif key == "plan_page":
        win.teacher_page = max(0, getattr(win, "teacher_page", 0) + args[0])
    elif key == "plan_trait":
        win.quality = "" if win.quality == args[0] else args[0]
        for button, item in win.actions.items():
            if item[0] == "plan_trait":
                button.select() if item[1] == win.quality else button.unselect()
        return
    else:
        cat = win.owner.all_cats.get(win.young_id)
        if not cat:
            raise ValueError("Choose a cat again.")
        data = {}
        if key == "plan_early":
            from .early_training import offer
            row = active(cat, win.owner, win.game)
            teacher = win.owner.all_cats.get(row.get("mentor"))
            if row.get("early"):
                row.pop("early")
                win.notice = f"{cat.name} will wait for the usual ceremony."
            elif teacher and offer(cat, win.owner.all_cats, win.game, nominated=teacher):
                row["early"] = True
                win.notice = f"{cat.name} will start next week if you, the kit and {teacher.name} are ready."
            else:
                raise ValueError("This kit and mentor aren’t ready for an early ceremony.")
            switch_set_value(Switch.saved_clan, False)
            win.draw()
            return
        if key == "plan_mentor":
            if args[0] not in win.owner.all_cats:
                raise ValueError("Choose a mentor again.")
            data["mentor"] = win.owner.all_cats[args[0]]
        elif key == "plan_name":
            data = dict(suffix=win.suffix.get_text(), honor=win.quality)
        save(cat, win.owner, win.game, **data)
        win.notice = f"Saved for {cat.name}." if plan(cat) else "The Clan will choose as usual."
        switch_set_value(Switch.saved_clan, False)
    win.draw()
