"""Private announcements and the two places a visitor can pick up news."""
from wilder_worlds_core import df_meetings, sneaking
from wilder_worlds_core.hearing_jurisdiction import current_group

KEY = "ww_forest_whispers"
COMMAND = "dark_forest_commander"
DEPUTY = "dark_forest_deputy"
GRADUATION = "dark_forest_graduation"
RECRUIT = "dark_forest_recruitment"


def publish(game, event, source="member"):
    viewer = game.clan.your_cat
    if source == "member" and not df_meetings.member(viewer):
        return
    event._ww_event_unknown_fields = {"ww_forest_viewer": viewer.ID}
    game.cur_events_list.append(event)


def reports(game, owner):
    viewer = game.clan.your_cat
    moon = getattr(game.clan, "age", None)
    if moon is None or df_meetings.member(viewer):
        return
    seen = (viewer.history.beginning or {}).get(KEY, {}).get("heard", ())
    found = set()
    for cat in owner.all_cats.values():
        if not df_meetings.member(cat):
            continue
        for row in reversed((cat.history.beginning or {}).get("brook_life_events", ())):
            if not isinstance(row, dict) or row.get("moon") != moon:
                continue
            kind = row.get("kind")
            if kind not in (COMMAND, DEPUTY, GRADUATION, RECRUIT):
                continue
            key = row.get("key")
            if not key or key in found or key in seen or row.get("clan") != str(game.clan.name):
                continue
            found.add(key)
            ids = row["involved"][:1 if kind == COMMAND else 2]
            if not ids or viewer.ID in ids or any(i not in owner.all_cats for i in ids):
                continue
            if kind in (DEPUTY, RECRUIT) and len(ids) != 2:
                continue
            yield row, [owner.all_cats[i] for i in ids]


def met(viewer, other, game):
    data = viewer.history.beginning or {}
    if other.ID in data.get("ww_kit_contacts", ()):
        return True
    if any(item.get("joined") and other.ID in (pupil, item.get("mentor"))
           for pupil, item in data.get("ww_witnessed_training", {}).items()):
        return True
    if any(getattr(actor.relationships.get(target.ID), "log", None)
           for actor, target in ((viewer, other), (other, viewer))):
        return True
    return df_meetings.known(viewer, other, game)


def ceremony(game, owner):
    for row, actors in reports(game, owner):
        if (row["kind"] != RECRUIT and row["details"].get("forest_tick") == df_meetings.clock(game).tick
                and all(df_meetings.member(c) and met(game.clan.your_cat, c, game) for c in actors)):
            return row, actors


def conversation(game, owner, speakers, stories=None):
    for row, actors in reports(game, owner) if stories is None else stories:
        if not any(cat is speaker for cat in actors for speaker in speakers):
            return row, actors


def camp_pair(game, owner):
    viewer = game.clan.your_cat
    if (viewer.dead or viewer.moons < 6 or df_meetings.member(viewer)
            or not sneaking.in_camp(viewer, owner, game)):
        return []
    home = current_group(viewer, game.clan)
    return [c for c in owner.all_cats.values() if c is not viewer and not c.dead
            and c.moons >= 6 and df_meetings.member(c) and current_group(c, game.clan) == home
            and sneaking.in_camp(c, owner, game)]


def offer(game, owner):
    from itertools import combinations
    viewer = game.clan.your_cat
    data = viewer.history.beginning or {}
    last = data.get(KEY, {})
    if last.get("moon") == game.clan.age:
        return None
    candidates = camp_pair(game, owner)
    if len(candidates) < 2:
        return None
    stories = list(reports(game, owner))
    if not stories:
        return None
    for pair in combinations(candidates, 2):
        story = conversation(game, owner, pair, stories)
        if story:
            state = dict(moon=game.clan.age, page="whispers", speakers=[c.ID for c in pair],
                         key=story[0]["key"], heard=last.get("heard", []),
                         text="“Keep your voice down. Do you want the whole camp to hear?”\n\nTwo cats are talking on the other side of the brambles. A gap between the stems is just wide enough to put an ear to.")
            if viewer.history.beginning is None:
                viewer.history.beginning = {}
            viewer.history.beginning[KEY] = state
            return state


def share(game, story, speakers=(), *, camp=False):
    from scripts.event_class import Single_Event
    row, actors = story
    kind = row["kind"]
    first = str(actors[0].name)
    second = str(actors[-1].name)
    if speakers:
        question, answer = {
            COMMAND: ("“Who commands the Dark Forest now?”", f"“{first}. You should’ve heard them all chanting that name.”"),
            DEPUTY: (f"“Since when does {first} give orders?”", f"“Since {second} named a deputy. You missed the ceremony.”"),
            GRADUATION: (f"“Shall I wake {first} for the apprentices' lesson?”", "“You missed the ceremony, then. That's a warrior of the Dark Forest you're talking about.”"),
            RECRUIT: (f"“Who followed {first} into the Dark Forest?”", f"“{second}. Another recruit. Keep that to yourself.”"),
        }[kind]
        place = "Through a gap in the brambles" if camp else "From behind the oak"
        text = f"{place}, you hear {speakers[0].name} whisper, {question}\n{speakers[1].name} glances around. {answer}"
    else:
        text = {
            COMMAND: f"From the roots of the oak you watch the cats of the Dark Forest bow their heads. “Who commands us now?” A chorus answers, “{first}!”",
            DEPUTY: f"From the roots of the oak you see {second} call {first} forward. “From tonight, {first} stands beside me as deputy of the Dark Forest.”",
            GRADUATION: f"You crouch beneath the oak as the cats of the Dark Forest hail {first} as a warrior. " + (f"{second} is the first to call out the new warrior’s name." if len(actors) > 1 else "Their cries shake the branches above you."),
        }[kind]
    viewer = game.clan.your_cat
    state = viewer.history.beginning.setdefault(KEY, {})
    state.setdefault("heard", []).append(row["key"])
    event = Single_Event(text, ["misc"] if speakers else ["ceremony", "misc"],
                         [c.ID for c in (*actors, *speakers)])
    publish(game, event, "heard" if speakers else "witnessed")
    return text


def listen(game, owner, state, index):
    if index or game.clan.age != state["moon"]:
        state.pop("page", None)
        return
    available = {c.ID: c for c in camp_pair(game, owner)}
    pair = [available[i] for i in state["speakers"] if i in available]
    story = next((item for item in reports(game, owner) if item[0]["key"] == state["key"]), None)
    if (len(pair) == 2 and pair[0] is not pair[1] and story
            and not any(c is actor for c in pair for actor in story[1])):
        state.update(page="heard", text=share(game, story, pair, camp=True),
                     teacher=pair[0].ID, pupil=pair[1].ID)
    else:
        state.update(page="heard", text="By the time you ease closer, the voices have fallen silent.")
