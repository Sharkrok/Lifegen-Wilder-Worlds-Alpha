"""Leader's den controls. Do not put a secret party on the public board."""
import random
from html import escape

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.patrol_authority import command, tick
from wilder_worlds_core import feature_ui as ui
from . import clan_intrigue, clan_raids, envoys, intrigue_state as state


def draw(win, previous):
    owner, game = win.owner, win.game
    leader = game.clan.your_cat
    group = current_group(leader, game.clan)
    book = state.read(owner, game)
    targets = [g for g in groups(game.clan) if g != group]
    win.button((480, 586, 188, 32), "Close", ("close",))
    if not targets:
        win.text(win, (28, 255, 640, 70), "There are no other Clans to visit.")
        return
    target = getattr(win, "envoy_target", None)
    if target not in targets:
        target = win.envoy_target = targets[0]
    win.button((28, 242, 152, 32), "Previous Clan", ("envoy", "clan", -1))
    win.button((516, 242, 152, 32), "Next Clan", ("envoy", "clan", 1))
    win.text(win, (186, 240, 324, 38), "<b>" + escape(state.label(game, target)) + "</b>", centered=True)
    if getattr(win, "dispatch_report", None):
        win.text(win, (34, 303, 630, 40), "<b>Patrol report</b>")
        win.text(win, (34, 350, 630, 180), escape(win.dispatch_report))
        win.button((28, 586, 190, 32), "Back to patrols", ("envoy", "return"))
        ui.focus(win.actions, previous)
        return
    if getattr(win, "plotting", False) and envoys.can_plot(leader, group, target, book, owner, game):
        draw_plot(win, leader, group)
    else:
        win.plotting = False
        ready = official(owner, game.clan, target, "leader") is not None
        used = book.get("envoys", {}).get(group) == tick(game)
        reasons = envoys.purposes(owner, game, group, target)
        lead, send = [envoys.party_for(owner, game, group, value) for value in (True, False)]
        reason = ("A patrol has already carried your message this week." if used else
                  "There’s no leader to receive a message." if not ready else
                  "Lead the patrol yourself or send Clanmates. Hover over a button to see who would go." if reasons else
                  "No urgent business. Send word for a missing kit, a cough in camp or a border dispute.")
        win.text(win, (28, 284, 636, 61), reason)
        if ready and not used:
            for i, (key, label) in enumerate(reasons.items()):
                y = 342 + i * 40
                win.text(win, (28, y, 315, 38), escape(ui.fitted(label, 300)))
                for x, title, party, go in ((348, "Lead patrol", lead, True), (514, "Send patrol", send, False)):
                    tip = envoys.names(party) if party else "Too few healthy cats are available."
                    btn = win.button((x, y, 154, 32), title, ("envoy", "send", target, key, go), tooltip=tip)
                    if not party:
                        btn.disable()
        if clan_raids.evil(leader):
            btn = win.button((28, 466, 194, 33), "Secret mission", ("envoy", "plot"))
            if not envoys.can_plot(leader, group, target, book, owner, game):
                btn.disable()
                win.text(win, (235, 459, 435, 63), "Requires a hostile Clan with kits, two willing friends and six moons since your last raid.", small=True)
    win.text(win, (28, 522, 638, 58), escape(win.notice), small=True)
    ui.focus(win.actions, previous)


def draw_plot(win, leader, group):
    crew = envoys.accomplices(leader, group, win.owner, win.game)
    win.text(win, (28, 283, 640, 55), "Take kits from the enemy nursery. Choose two allies and a story to tell your Clan. If caught, cats could be hurt or killed.")
    start = win.crew_page * 6
    for i, cat in enumerate(crew[start:start + 6]):
        win.button((28 + 215 * (i % 3), 345 + 37 * (i // 3), 207, 32),
                   ui.fitted(("+ " if cat.ID in win.accomplices else "") + str(cat.name), 185), ("envoy", "ally", cat.ID),
                   selected=cat.ID in win.accomplices)
    for i, (key, (title, story)) in enumerate(envoys.COVERS.items()):
        win.button((28 + 215 * i, 429, 207, 32), ("+ " if win.cover == key else "") + title, ("envoy", "story", key),
                   selected=win.cover == key, tooltip=story)
    win.button((28, 475, 140, 32), "Back", ("envoy", "cancel"))
    if len(crew) > 6:
        win.button((179, 475, 178, 32), "More allies", ("envoy", "more", len(crew)))
    raid = win.button((416, 475, 249, 32), "Lead secret raid", ("envoy", "raid", win.envoy_target))
    if len(win.accomplices) != 2 or not win.cover:
        raid.disable()
    if not win.notice:
        win.notice = "Going with you: " + (", ".join(str(c.name) for c in crew if c.ID in win.accomplices) or "No one yet.")


def handle(win, action):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    game, owner = win.game, win.owner
    if command(owner, game) != "leader" or win.mode != "envoys":
        raise ValueError("Only the current leader can give this order.")
    group = current_group(game.clan.your_cat, game.clan)
    key = action[1]
    win.notice = ""
    win.dispatch_report = None
    if key == "clan":
        targets = [g for g in groups(game.clan) if g != group]
        win.envoy_target = targets[(targets.index(win.envoy_target) + action[2]) % len(targets)]
        win.plotting = False
    elif key in ("plot", "cancel"):
        win.plotting = key == "plot"
        win.accomplices, win.cover, win.crew_page = [], None, 0
    elif key == "more":
        win.crew_page = (win.crew_page + 1) % ((action[2] + 5) // 6)
    elif key == "story":
        win.cover = action[2]
    elif key == "ally":
        if action[2] in win.accomplices:
            win.accomplices.remove(action[2])
        elif len(win.accomplices) < 2:
            win.accomplices.append(action[2])
        else:
            win.notice = "Choose a selected ally again to leave them behind."
    elif key in ("send", "raid") and action[2] == win.envoy_target:
        book = state.read(owner, game)
        if key == "send":
            with state.atomic(owner, game, random):
                report = envoys.dispatch(book, owner, game, group, *action[2:], random)
                state.write(book, owner, game)
            win.dispatch_report = report
        else:
            allies = [owner.all_cats.get(i) for i in win.accomplices]
            request = envoys.plot(game.clan.your_cat, group, action[2], allies, win.cover,
                                  book, owner, game, random)
            outcome = clan_intrigue.run_raid(book, request, owner, game)
            win.notice = ("You slip home unseen. The kits are in your nursery." if outcome["success"]
                          else "The guards spotted your party. See Events for the outcome.")
            win.plotting = False
        switch_set_value(Switch.saved_clan, False)
        saved = getattr(win.screen, "save_button", None)
        if saved is not None:
            saved.reset_save()
    win.draw()
