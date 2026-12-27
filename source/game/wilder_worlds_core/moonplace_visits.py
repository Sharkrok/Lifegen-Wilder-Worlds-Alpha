from dataclasses import dataclass

from integration.quarter_moon.clock import Calendar
from .clan_relations import FOUNDING_GROUP, groups, score
from .clan_wars import at_war_with
from .hearing_jurisdiction import current_group, member, registered
from .services import foreign_population, optional_callback, rank


KEY = "ww_moonplace_attendance"


GREETING_EFFECTS = {
    "general": ("greeted {visitor}", {"comfort": 1}, {"comfort": 1}),
    "gracious": (
        "smiled at {visitor}",
        {"like": 2, "comfort": 2},
        {"like": 2, "comfort": 1},
    ),
    "mellow": ("nodded to {visitor}", {"comfort": 2}, {"comfort": 1}),
    "logical": (
        "quizzed {visitor} about herbs",
        {"respect": 2},
        {"respect": 1, "trust": 1},
    ),
    "amiable": (
        "struck up a conversation with {visitor}",
        {"like": 3, "comfort": 2},
        {"like": 2, "comfort": 2},
    ),
    "stoic": ("dipped their head to {visitor}", {"respect": 1}, {"respect": 1}),
    "wary": ("watched {visitor} closely", {"comfort": -1}, {"trust": -1}),
    "cunning": ("gave {visitor} a sly smile", {"comfort": -1}, {"like": 1}),
    "proud": (
        "greeted {visitor} with their head held high",
        {"respect": 1},
        {"respect": 1},
    ),
    "bloodthirsty": (
        "met {visitor} with a fierce look",
        {"comfort": -2},
        {"comfort": -1},
    ),
    "friendly": (
        "greeted {visitor} warmly",
        {"like": 3, "comfort": 2},
        {"like": 3, "comfort": 2},
    ),
    "unfriendly": (
        "gave {visitor} a cold look",
        {"like": -1, "comfort": -2},
        {"like": -2},
    ),
    "war": (
        "let {visitor} pass without a greeting",
        {"comfort": -2, "trust": -1},
        {"comfort": -1},
    ),
}


@dataclass(frozen=True)
class MedicineGreeting:
    text: str
    tone: str
    group: str
    guests: tuple


@dataclass(frozen=True)
class Appointment:
    world: object
    actor: object
    group: str
    clock: Calendar
    kind: str
    guides: tuple


def medicine_rank(cat):
    return rank(cat) in ("medicine cat", "medicine cat apprentice")


def medicine_mentor(owner, actor):
    mentor = owner.all_cats.get(actor.mentor)
    return (
        mentor
        if present(owner, mentor, str(actor.status.group_ID))
        and rank(mentor) == "medicine cat"
        else None
    )


def local_medicine(owner, actor):
    group = str(actor.status.group_ID)
    return [
        cat
        for cat in owner.all_cats.values()
        if cat is not actor and present(owner, cat, group) and medicine_rank(cat)
    ]


def guest_available(owner, cat, group):
    return present(owner, cat, group) and medicine_rank(cat)


def clan_label(clan):
    return str(getattr(clan, "displayname", clan.name)).removesuffix("Clan") + "Clan"


def visitor_clan_label(game):
    world = game.clan
    clan = groups(world).get(current_group(world.your_cat, world), world)
    return clan_label(clan)


def familiar_greeting(actor, guests, moon, war):
    """A private aside only changes the bond with the healer who spoke."""
    from .healer_exchange import RECEIPT

    last = (actor.history.beginning or {}).get(RECEIPT)
    if isinstance(last, dict) and type(last.get("moon")) is int and 0 <= moon - last["moon"] <= 6:
        friend = next((cat for cat in guests if cat.ID == last.get("contact")), None)
        if friend:
            herb = str(last.get("given", "herbs")).replace("_", " ")
            if war:
                return friend, "stoic", f"{friend.name} lowers their voice. “Whatever our warriors say, I haven’t forgotten the {herb}.”"
            if last.get("choice") == "swap" and isinstance(last.get("received"), str):
                return friend, "friendly", f"“Did the {last['received'].replace('_', ' ')} reach your den safely?” {friend.name} asks. “I worried about that bundle coming loose.”"
            return friend, "gracious", f"{friend.name} touches noses with you. “Thank you for the {herb}. It was a relief to carry that bundle home.”"
    for guest in guests:
        relation = guest.relationships.get(actor.ID)
        if not relation:
            continue
        if relation.like < -15 or relation.trust < -20:
            lines = (
                f"“Don’t ask how many nests are full,” {guest.name} warns. “You’ll get no news for your leader here.”",
                f"{guest.name} draws a tail across the space beside them. You find somewhere else to sit.",
            )
            return guest, "wary", lines[(moon // 6) % len(lines)]
        if min(relation.like, relation.trust) > 20:
            if war:
                return guest, "stoic", f"You meet {guest.name}’s gaze. A small nod is all either of you dares offer tonight."
            lines = (
                f"{guest.name} leaves a space beside them. “Tonight you’re going to tell me how you are, before you tell me about your patients.”",
                f"“You’ve got moss in your whiskers.” {guest.name} brushes it free. “Did they let you get any sleep?”",
                f"You and {guest.name} trade stories about impossible patients. Neither of you needs to mention a name.",
            )
            return guest, "friendly", lines[(moon // 6) % len(lines)]


def quiet_meeting(clock, greeting):
    """Between major visits, share practical news without rolling a disaster."""
    season = clock.moon // 6
    opening = (
        "You shake the grit from your paws. The half-moon has only just cleared the trees.",
        "For once you can hear your own pawsteps. You slow down, savouring the last stretch of the walk.",
        "The path feels shorter than it did as a kit. You still catch your breath at the first sight of the Moonplace.",
        "You’ve spent the walk here rehearsing a question. Now that you’ve arrived it feels too small to ask.",
        "By the time you reach the Moonplace, your paws ache. The familiar scents make the long walk worthwhile.",
    )[clock.moon % 6 - 1]
    lines = [opening]
    if greeting:
        lines.append(greeting.text)
        if greeting.tone not in ("war", "wary", "unfriendly", "bloodthirsty"):
            guest = greeting.guests[0]
            lines.append((
                f"“How do you keep moss dry?” {guest.name} asks. By the time you’ve explained, you have two new ideas to try at home.",
                f"{guest.name} shows you a stubborn knot of dried stems. The two of you tease it apart without losing a single leaf.",
                f"“When I was learning, I kept getting the scents mixed up,” {guest.name} admits. You trade stories in low voices.",
                f"“What do you do when a patient won’t rest?” {guest.name} asks. You answer with a question of your own. “Is the patient your leader?”",
                f"You compare the first signs of a cough with {guest.name}. You’re both careful to leave names out of it.",
            )[(clock.moon + season) % 5])
    lines.append((
        "You close your eyes. For a while the only sound is your own breath. You let it slow before you get to your paws again.",
        "You ask StarClan to watch over the cats you’ve left at home. When you open your eyes, the moon has travelled halfway across the sky.",
        "For once, you let yourself rest without searching every shadow for a sign. You wake with your thoughts a little clearer.",
        "You wake with the smell of rain in your nose. For a moment you lie still, trying to hold on to the last scraps of sleep.",
    )[(clock.moon + season) % 4])
    return [line if line.startswith("[") else f"[{line}]" for line in lines]


def reflection(actor, clock):
    """Keep thoughts in narration, so the guide does not appear to say them."""
    return f"[{_thought(actor, clock)}]"


def _thought(actor, clock):
    from .den_life import KEY as DEN

    recent = (actor.history.beginning or {}).get(DEN)
    if isinstance(recent, list) and recent and isinstance(recent[-1], dict):
        note = recent[-1]
        if type(note.get("tick")) is int and 0 <= clock.tick - note["tick"] <= 3:
            if note.get("kind") == "patient":
                return "On the way home you keep thinking of the last patient who wanted a quiet word. You’ll check their nest first."
            if note.get("kind") == "code":
                return "You think of the promise you made to care for every cat. It sounds simple here, so far from the border."
    if rank(actor) == "medicine cat apprentice":
        return "You try to remember every detail of the night. Do the older medicine cats ever worry that they’ve missed something?"
    return (
        "You pick your way home, turning the night over in your mind. What will you say when your leader asks?",
        "By the time you reach camp, you’re listening for familiar coughs again. You know each one as well as a voice.",
        "You linger for a moment. It’s a long walk home, and longer still before you can talk to the other healers again.",
    )[(clock.moon // 6) % 3]


def medicine_greeting(owner, game, guest_ids, templates, rng):
    world = game.clan
    resident = current_group(world.your_cat, world)
    if resident is None:
        return None
    clans = groups(world)
    guests_by_group = {}
    for identifier in dict.fromkeys(guest_ids):
        guest = owner.all_cats.get(identifier)
        if guest is None:
            continue
        group = str(guest.status.group_ID)
        if (
            group != resident
            and group in clans
            and guest_available(owner, guest, group)
        ):
            guests_by_group.setdefault(group, []).append(guest)
    visiting = [group for group in clans if group in guests_by_group]
    if not visiting:
        return None
    group = rng.choice(visiting)
    clan = clans[group]
    guests = tuple(guests_by_group[group])

    temperament = clan.temperament
    if isinstance(temperament, str):
        temperament = (temperament,)
    tones = ["general", *temperament]
    war = at_war_with(world, resident, group)
    if war:
        tones.append("war")
    personal = familiar_greeting(world.your_cat, guests, world.age, war)
    if personal:
        speaker, tone, line = personal
        return MedicineGreeting(f"[{line}]", tone, group, (speaker,))
    relation = score(world, resident, group)
    if relation > 16:
        tones.append("friendly")
    elif relation < 7:
        tones.append("unfriendly")
    count = "one_med" if len(guests) == 1 else "multi_med"
    pool = [
        (tone, text)
        for tone in dict.fromkeys(tones)
        if tone in GREETING_EFFECTS
        for text in templates.get(
            f"general_greeting_{count}"
            if tone == "general"
            else f"general_greeting_{tone}_{count}",
            (),
        )
    ]
    if not pool:
        return None

    tone, text = rng.choice(pool)
    names = [str(cat.name) for cat in guests]
    if len(names) > 2:
        names = ", ".join(names[:-1]) + ", and " + names[-1]
    else:
        names = " and ".join(names)
    return MedicineGreeting(
        text.replace("o_c_m", names).replace("o_cn", clan_label(clan)),
        tone,
        group,
        guests,
    )


def apply_medicine_greeting(owner, actor, greeting):
    from scripts.events_module.consequences import change_relationship_values
    from .object_graph import Graph

    if str(actor.status.group_ID) == greeting.group or any(
        not guest_available(owner, guest, greeting.group) for guest in greeting.guests
    ):
        raise ValueError("A Moonplace guest is no longer available.")
    action, visitor_changes, guest_changes = GREETING_EFFECTS[greeting.tone]
    before = Graph()
    before.visit(actor.relationships)
    for guest in greeting.guests:
        before.object(actor.relationships.get(guest.ID))
        before.visit(guest.relationships)
        before.object(guest.relationships.get(actor.ID))
    try:
        for guest in greeting.guests:
            text = f"{guest.name} {action.format(visitor=actor.name)} at the Moonpool."
            change_relationship_values([guest], [actor], participants=(guest, actor), **visitor_changes, log=text)
            change_relationship_values([actor], [guest], participants=(guest, actor), **guest_changes, log=text)
    except BaseException:
        before.restore()
        raise


def attendance(actor, *, through):
    beginning = actor.history.beginning
    if beginning is None:
        return ()
    if not isinstance(beginning, dict):
        raise ValueError("Moonplace visitor history needs review.")
    rows = beginning.get(KEY, [])
    if not isinstance(rows, list):
        raise ValueError("Moonplace attendance needs review.")
    previous = -1
    for row in rows:
        if (
            not isinstance(row, dict)
            or type(row.get("version")) is not int
            or row["version"] != 1
            or row.get("actor") != actor.ID
            or not isinstance(group := row.get("group"), str)
            or not group
            or not group.isascii()
            or not group.isdecimal()
            or group.startswith("0")
            or row.get("kind") not in ("apprentice", "medicine")
            or ("source" in row and row["source"] != "npc")
            or not isinstance(row.get("guide"), str)
            or not row["guide"]
        ):
            raise ValueError("Moonplace attendance record needs review.")
        tick = Calendar(row.get("moon"), row.get("week")).tick
        if not previous < tick <= through.tick:
            raise ValueError("Moonplace attendance chronology needs review.")
        previous = tick
    return tuple(rows)


def guide_available(guide):
    if not guide.dead or guide.faded or str(guide.status.group) != "starclan":
        return False
    beginning = guide.history.beginning
    return (
        beginning is None
        or isinstance(beginning, dict)
        and not (
            beginning.get("brook_soul_lost")
            or beginning.get("brook_spirit_residence") == "faded"
        )
    )


def present(owner, actor, group):
    return (
        member(actor, group)
        and owner.all_cats.get(actor.ID) is actor
        and actor.in_camp
        and not actor.not_working()
        and not actor.status.is_shunned(group)
    )


def visitor_group(owner, game, actor):
    world = game.clan
    if (
        world is None
        or world.your_cat is not actor
        or getattr(game, "_ww_weekly_turn_processing", False)
    ):
        return None
    group = current_group(actor, world)
    return group if present(owner, actor, group) else None


def visit_kind(actor):
    rank = actor.status.rank
    if rank.is_any_medicine_rank():
        return "medicine"
    if rank.is_any_apprentice_rank():
        return "apprentice"
    return None


def profile_kind(game, actor):
    if actor is game.clan.your_cat and current_group(actor, game.clan) is not None:
        return visit_kind(actor)
    return None


def schedule_group(player, world):
    group = current_group(player, world)
    if group is not None:
        return group
    if player.dead:
        previous = player.status.get_last_living_group()
        if registered(world, previous):
            return previous
    return FOUNDING_GROUP


def contact_blocked(game):
    blocked = optional_callback(game, "native.moonplace.contact_blocked")
    return blocked is not None and blocked()


def due_kind(actor, clock):
    kind = visit_kind(actor)
    if kind is None or (kind == "medicine" and clock.moon % 6 != 0 and clock.week != 2):
        return None
    for row in attendance(actor, through=clock):
        if row["moon"] == clock.moon and row["week"] == clock.week:
            return None
        if row["kind"] == kind and (kind == "apprentice" or row["moon"] == clock.moon):
            return None
    return kind


def registered_guides(owner):
    return tuple(
        cat
        for cat in owner.all_cats_list
        if owner.all_cats.get(cat.ID) is cat and guide_available(cat)
    )


def npc_guide_available(guide):
    return guide_available(guide) and rank(guide) not in ("newborn", "kitten")


def appointment(owner, game, actor):
    group = visitor_group(owner, game, actor)
    if group is None or contact_blocked(game):
        return None
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    kind = due_kind(actor, clock)
    if kind is None:
        return None
    guides = registered_guides(owner)
    return Appointment(clan, actor, group, clock, kind, guides) if guides else None


def available(owner, game, actor):
    try:
        return appointment(owner, game, actor) is not None
    except ValueError:
        return False


def current_visit(owner, game, frame):
    clan, actor, clock, guide = frame
    group = visitor_group(owner, game, actor)
    if (
        game.clan is not clan
        or group is None
        or owner.all_cats.get(guide.ID) is not guide
        or not guide_available(guide)
    ):
        return False
    try:
        if (
            contact_blocked(game)
            or Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)) != clock
        ):
            return False
        rows = attendance(actor, through=clock)
    except ValueError:
        return False
    return bool(
        rows
        and "source" not in rows[-1]
        and (rows[-1]["moon"], rows[-1]["week"], rows[-1]["guide"], rows[-1]["group"])
        == (clock.moon, clock.week, guide.ID, group)
    )


def record(owner, game, prepared, guide, greeting=None):
    from integration.quarter_moon.acute_boundary import world_lock
    from scripts.game_structure.game.switches import Switch, switch_set_value

    actor = prepared.actor
    with world_lock(game):
        current = appointment(owner, game, actor)
        if (
            current is None
            or current.world is not prepared.world
            or current.group != prepared.group
            or current.clock != prepared.clock
            or current.kind != prepared.kind
            or not any(guide is item for item in prepared.guides)
            or not any(guide is item for item in current.guides)
        ):
            raise ValueError(
                "Moonplace attendance changed before it could be recorded."
            )
        updated = history_with_visit(
            actor, guide, current.group, current.clock, current.kind
        )
        if greeting is not None and current.kind == "medicine":
            if greeting.group not in groups(current.world):
                raise ValueError("The visiting Clan is no longer available.")
            apply_medicine_greeting(owner, actor, greeting)
        actor.history.beginning = updated
        from .event_records import finish_prompt

        finish_prompt(game, actor.ID, current.clock.tick, "moonplace",
                      "You visited the Moonplace under the half-moon.")
        switch_set_value(Switch.saved_clan, False)


def history_with_visit(actor, guide, group, clock, kind, *, npc=False):
    entry = dict(
        version=1,
        actor=actor.ID,
        guide=guide.ID,
        group=group,
        kind=kind,
        moon=clock.moon,
        week=clock.week,
    )
    if npc:
        entry["source"] = "npc"
    return {
        **(actor.history.beginning or {}),
        KEY: [*attendance(actor, through=clock), entry],
    }


def record_npc_visits(owner, game, clock):

    clan = game.clan
    if (
        clock.week != 2
        or not getattr(game, "_ww_weekly_turn_processing", False)
        or clan is None
        or clan.your_cat is None
    ):
        return
    if Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)) != clock:
        raise ValueError("The Moonplace schedule no longer matches the current week.")
    guides = sorted(
        (
            cat
            for cat in registered_guides(owner)
            if rank(cat) not in ("newborn", "kitten")
        ),
        key=lambda cat: cat.ID,
    )
    if not guides or contact_blocked(game):
        return

    player = clan.your_cat
    group = schedule_group(player, clan)
    player_guide = next((guide for guide in guides if guide is player), None)
    updates = []
    for actor in sorted(owner.all_cats.values(), key=lambda cat: cat.ID):
        if actor is player or not present(owner, actor, group):
            continue
        try:
            kind = due_kind(actor, clock)
        except ValueError:
            continue
        if kind is not None:
            guide = player_guide or guides[(clock.tick + len(updates)) % len(guides)]
            updates.append(
                (
                    actor.history,
                    actor.history.beginning,
                    history_with_visit(actor, guide, group, clock, kind, npc=True),
                )
            )
    try:
        for history, _, after in updates:
            history.beginning = after
    except BaseException:
        for history, before, _ in updates:
            history.beginning = before
        raise


def medicine_guests(owner, game, rng):

    from .population_transaction import creating

    world = game.clan
    actor = world.your_cat
    resident = current_group(actor, world)
    if resident is None:
        return []
    candidates = []
    with creating(owner, game, rng) as lease:
        for group, clan in groups(world).items():
            if group == resident:
                continue
            roster = [
                cat
                for cat in owner.all_cats.values()
                if member(cat, group) and medicine_rank(cat)
            ]
            if group != FOUNDING_GROUP and not any(
                rank(cat) == "medicine cat" for cat in roster
            ):
                roster.extend(
                    foreign_population(
                        actor,
                        clan,
                        "medicine cat",
                        1,
                        owner,
                        game,
                        rng,
                        transaction=lease,
                    )
                )
            candidates.extend(
                cat.ID for cat in roster if guest_available(owner, cat, group)
            )
    return candidates


def denied(screen):

    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale
    from scripts.ui.theme import get_text_box_theme

    screen.set_bg(None)
    screen.back_button = UISurfaceImageButton(
        ui_scale(pygame.Rect((25, 25), (105, 30))),
        "buttons.back",
        get_button_dict(ButtonStyles.SQUOVAL, (105, 30)),
        object_id="@buttonstyles_squoval",
        manager=MANAGER,
    )
    screen._ww_moonplace_notice = UITextBoxTweaked(
        "A Moonpool visit is unavailable for this cat right now.",
        ui_scale(pygame.Rect((155, 190), (490, 80))),
        manager=MANAGER,
        object_id=get_text_box_theme("#text_box_30_horizcenter"),
    )
