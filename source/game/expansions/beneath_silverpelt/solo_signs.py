"""Things the player noticed on the way back from training."""

from dataclasses import dataclass
from html import escape

from wilder_worlds_core.hearing_jurisdiction import current_group, shunned
from wilder_worlds_core.services import optional_callback, rank
from wilder_worlds_core.social_news import seal, tick
from .false_signs import selected
from .knowledge_sharing import available


KEY = "ww_training_signs"
SIGNS = {
    "OMEN": (
        "Three pale feathers stand on end in the mud. All three point back toward camp.",
        "There's another feather in the same spot. This time it points away from camp.",
        "A bird must have shaken out its wings here.",
        "Where did the wind come from? Tomorrow, try standing there with your eyes closed.",
        "The patrol follows the line of feathers and finds a gap under the brambles. "
        "You take turns slipping through without stirring the thorns.",
    ),
    "PROPHET": (
        "Just as you turn for home, you hear your own voice say, “Wait for the third call.” "
        "Your mouth is closed.",
        "Two jays call as you pass. You wait until the wood goes quiet. "
        "Then a third voice answers from across the stream.",
        "I must have been thinking out loud.",
        "If you hear it again, listen for what comes after. A warning ought to tell us what to do.",
        "You tell the others about the third call. By the time you reach camp, "
        "you've worked out three calls of your own for when a patrol gets separated.",
    ),
    "CLAIRVOYANT": (
        "For a heartbeat you can see the far side of the ridge. A hare ducks under a root. "
        "Then the slope is back in front of you.",
        "At the top of the ridge, you find a tuft of hare fur caught under a root.",
        "I know that ridge. That's where hares hide.",
        "Maybe you caught its scent before you knew it was there. What else did you notice?",
        "You describe the hare. The others close their eyes and try to place each sound "
        "beyond the ridge before you climb it together.",
    ),
}


@dataclass(frozen=True)
class Sighting:
    world: object
    player: object
    group: str
    patrol: str
    event: str
    week: int
    skill: str
    prior: str
    audience: tuple
    group_lesson: bool

    def choices(self):
        if self.group_lesson:
            return ("tell",)
        choices = ["keep", "explain"]
        if not self.prior:
            choices.append("wait")
        if self.audience:
            choices.append("ask")
        return tuple(choices)


def entries(cat):
    history = cat.history.beginning
    if history is not None and not isinstance(history, dict):
        raise ValueError("This cat's history needs review.")
    rows = (history or {}).get(KEY, [])
    if not isinstance(rows, list):
        raise ValueError("The training notes need review.")
    seen = set()
    for row in rows:
        if (not isinstance(row, dict) or row.get("schema") != 1
                or type(row.get("tick")) is not int or row["tick"] < 0
                or not all(isinstance(row.get(k), str) and row[k]
                           for k in ("world", "group", "observer", "event", "patrol", "text"))
                or not isinstance(row.get("prior"), str)
                or row.get("skill") not in SIGNS
                or row.get("choice") not in ("keep", "explain", "ask", "wait", "tell")
                or not isinstance(row.get("listeners"), list)
                or not all(isinstance(c, str) and c for c in row["listeners"])
                or len(set(row["listeners"])) != len(row["listeners"])
                or row["observer"] in row["listeners"]
                or (row["choice"] in ("ask", "tell")) != bool(row["listeners"])
                or cat.ID not in (row["observer"], *row["listeners"])
                or row["patrol"] in seen
                or row.get("id") != seal({k: v for k, v in row.items() if k != "id"})):
            raise ValueError("A training note needs review. The original was left alone.")
        seen.add(row["patrol"])
    return rows


def render(player, clock):
    try:
        rows = entries(player)
    except ValueError as problem:
        return escape(str(problem))
    lines = []
    for row in reversed(rows):
        if row["tick"] <= clock.tick:
            moon, week = divmod(row["tick"], 4)
            lines.append(f"<b>Moon {moon}, week {week + 1}</b><br>" + escape(row["text"]))
    return "<b>On the training trail</b><br><br>" + "<br><br>".join(lines) if lines else ""


def paths_for(player):
    if player.moons < 12 or rank(player) not in ("leader", "deputy", "warrior", "medicine cat"):
        return []
    return [key for key in SIGNS if (rank(player) != "medicine cat" or key == "PROPHET")
            and player.skills.meets_skill_requirement(key, 1)]


def practice(game, people):
    player = game.clan.your_cat
    return (selected(game) and player in people and len(people) in (1, 3, 4, 5, 6)
            and all(c.moons >= 12 and rank(c) in ("leader", "deputy", "warrior")
                    for c in people) and bool(paths_for(player)))


def _offer(patrol, owner, game):
    world = game.clan
    player = world.your_cat
    group = current_group(player, world)
    uid = getattr(patrol, "_ww_patrol_record", None)
    journal = getattr(world, "_ww_journal", None)
    if (not selected(game) or not group or not uid or not journal or journal.error
            or getattr(game, "_ww_weekly_turn_processing", False)
            or not patrol.patrol_event or "training" not in patrol.patrol_event.types):
        return None
    now = tick(game)
    record = journal.records.get(uid, {})
    result = record.get("patrol", {})
    event = patrol.patrol_event.patrol_id
    party = tuple(patrol.patrol_cats)
    if (record.get("uid") != uid or result.get("path") != "proceed"
            or result.get("id") != event or "patrol_result" not in record.get("types", ())
            or record.get("moon") != world.age or (record.get("week") or 0) != now % 4
            or len(party) not in (1, 3, 4, 5, 6) or player not in party
            or len({cat.ID for cat in party}) != len(party)
            or any(cat.ID not in record["cats"] for cat in party)):
        return None

    away = optional_callback(game, "native.camp.away_on_journey")

    def here(cat):
        return (available(cat) and owner.all_cats.get(cat.ID) is cat
                and current_group(cat, world) == group and not shunned(cat, group)
                and not cat.status.is_lost(group) and not cat.status.is_exiled(group)
                and not (away and away(cat)))

    if (not any(cat is player for cat in party) or patrol.patrol_leader not in party
            or not all(here(cat) for cat in party)):
        return None
    paths = paths_for(player)
    if not paths:
        return None
    history = [row for row in entries(player) if row["world"] == str(world.name)
               and row["observer"] == player.ID and row["group"] == group]
    if any(row["patrol"] == uid or row["tick"] >= now for row in history):
        return None
    previous = history[-1] if history else None
    recent = previous and now - previous["tick"] <= 12 and previous["skill"] in paths
    if len(party) > 1:
        if (not recent or previous["choice"] != "ask"
                or patrol.patrol_statuses.get("normal adult", 0) != len(party)):
            return None
        return Sighting(world, player, group, uid, event, now, previous["skill"],
                        previous["id"], tuple(c for c in party if c is not player), True)
    again = recent and previous["choice"] == "wait"
    if previous and not again and now - previous["tick"] < 4:
        return None
    healers = tuple(cat for cat in owner.all_cats.values() if cat is not player
                    and rank(cat) == "medicine cat" and cat.in_camp and here(cat)
                    and not cat.not_working())
    # A second sighting is intentional. Otherwise give each scene a season off.
    recent_paths = {row["skill"] for row in history if now - row["tick"] <= 12}
    path = previous["skill"] if again else next((key for key in paths if key not in recent_paths), None)
    if not path:
        return None
    return Sighting(world, player, group, uid, event, now, path,
                    previous["id"] if again else "", healers, False)


def offer(patrol, owner, game):
    try:
        return _offer(patrol, owner, game)
    except (ValueError, KeyError, TypeError):
        # A damaged saved note must not interrupt a completed patrol.
        return None


def scene(request):
    first, second = SIGNS[request.skill][:2]
    if request.group_lesson:
        return "You remember the last time you trained alone. " + first
    return second if request.prior else first


def answer(request, choice, patrol, owner, game, healer=None):
    if (request is None or request != offer(patrol, owner, game)
            or choice not in request.choices()
            or (choice == "ask" and not any(cat is healer for cat in request.audience))):
        raise ValueError("The patrol or the cats here have changed. Check again.")
    actor = request.player
    listeners = ()
    sign = SIGNS[request.skill]
    if choice == "tell":
        listeners = request.audience
        response = sign[4]
    elif choice == "ask":
        listeners = (healer,)
        bond = getattr(healer, "relationships", {}).get(actor.ID)
        if getattr(bond, "trust", 0) >= 35:
            reaction = "settles beside you, tail brushing yours"
        elif getattr(bond, "like", 0) < -20:
            reaction = "pauses mid-sort, ears twitching"
        else:
            reaction = "listens until you're done"
        response = f'You find a quiet spot back in camp. {healer.name} {reaction}. “{sign[3]}”'
    elif choice == "explain":
        response = sign[2]
    elif choice == "wait":
        response = "You'll watch for another sign next time you train alone."
    else:
        response = "You tuck the thought away. For now it's yours alone."
    row = dict(schema=1, world=str(request.world.name), group=request.group,
               patrol=request.patrol, event=request.event, tick=request.week,
               observer=actor.ID, skill=request.skill, choice=choice, prior=request.prior,
               listeners=[c.ID for c in listeners], text=scene(request) + " " + response)
    # Prepare every note before changing anyone's history. Listeners hear an
    # account from the player, never a firsthand prophecy or a second reward.
    writes = []
    for cat in (actor, *listeners):
        note = dict(row)
        if cat is not actor:
            detail = sign[0] if request.group_lesson else scene(request)
            note["text"] = f"{actor.name} told you what happened on a solo outing. " + detail
        note["id"] = seal(note)
        old = entries(cat)
        if any(r["patrol"] == request.patrol for r in old):
            raise ValueError("That patrol is already in the training notes.")
        writes.append((cat, [*old, note]))
    for cat, notes in writes:
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = notes
    return response
