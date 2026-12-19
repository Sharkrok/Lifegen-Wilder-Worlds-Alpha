from html import escape

from . import feature_ui as ui
from . import homecoming
from .name_cards import set_context


def draw(view, focus, rows):
    index = min(max(0, getattr(view, "petition_index", 0)), max(0, len(rows) - 1))
    view.petition_index = index
    view.petition = request = rows[index] if rows else None
    panel = ui.panel(view, (20, 234, 660, 274))
    view.widgets.append(panel)
    context = []
    body = "There's no one waiting at the border."
    if request:
        context = [request.cat, request.sponsor, *request.kits]
        name, friend = str(request.cat.name), str(request.sponsor.name)
        body = f"{friend} wants you to hear {name} out."
        if request.stage == "asked":
            body += f'\n\n{friend} says, "I know why you might say no. But will you at least come with me and listen?"'
        elif request.stage == "heard":
            body = (f'{name} stops a tail-length short of the scent line. "I miss waking up with everyone. '
                    'Would you let me come home?"'
                    f'\n\n{friend} nudges your shoulder. "I’ll vouch for them. If you need time, I can keep an eye on them for a moon."')
        elif request.due > request.tick:
            left = request.due - request.tick
            body = f"{friend} is checking on {name}. Come back in {left} more week{'s' if left != 1 else ''} to decide."
        else:
            body = f'{friend} catches you on the way out of camp. "It’s been a moon. I still trust {name}. Can I go and get them?"'
        if request.kits:
            body += "\n\nThe kits will come too. " + ", ".join(str(k.name) for k in request.kits) + f" will stay with {name}."
        if request.trial:
            body += f"\n\nThe council requires a moon outside under watch, then {request.trial[2]} moons of probation in camp."
        labels = dict(meet="Meet at the border", wait="Wait a moon", decline="Say no",
                      welcome="Start probation" if request.trial else "Welcome home")
        choices = request.choices()
        for i, key in enumerate(choices):
            x = 350 - len(choices) * 111 + 222 * i
            view.button((x, 518, 213, 36), labels[key], ("home_answer", key))
    if view.notice:
        body = view.notice + "\n\n" + body
    view.details = view.text(panel, (14, 8, 630, 251), escape(body).replace("\n", "<br>"))
    if context:
        set_context(view.details, context, whole=False)
    if len(rows) > 1:
        view.button((20, 567, 130, 36), "Previous", ("home_page", -1), enabled=index > 0)
        view.text(view, (153, 571, 104, 30), f"{index + 1} / {len(rows)}", centered=True)
        view.button((260, 567, 130, 36), "Next", ("home_page", 1), enabled=index + 1 < len(rows))
    view.button((480, 567, 200, 36), "Close", ("close",))
    view.text(view, (22, 609, 650, 22), "Nobody crosses the border until you say yes.",
              small=True, centered=True)
    ui.focus(view.actions, focus, fallback=("mode", "home"))


def handle(view, action):
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import Switch, switch_set_value

    if action[0] == "home_page":
        view.petition_index += action[1]
        view.notice = ""
    else:
        view.notice = homecoming.answer(view.petition, action[1], view.owner, view.game, Single_Event)
        switch_set_value(Switch.saved_clan, False)
        save = getattr(view.screen, "save_button", None)
        if save is not None:
            save.reset_save()
    view.draw()
