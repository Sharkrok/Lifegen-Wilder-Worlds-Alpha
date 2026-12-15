from dataclasses import dataclass
from html import escape
from types import SimpleNamespace

from .border_patrol_cast import available
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .services import optional_callback, rank


@dataclass(frozen=True)
class Scene:
    ranks: tuple[str, ...]
    text: str
    log: str = ""
    effects: tuple[dict[str, int], ...] = ()
    gathering: bool = False
    follow_up: bool = False
    local_leader: bool = False
    escort: bool = False


SCENES = {
    (
        "general3",
        "A heated argument with a o_c_n patrol leaves you ruffled, claws itching for a fight.",
    ): Scene(
        ("warrior", "deputy", "leader"),
        "A heated argument with r_c:1 of o_c_n leaves you ruffled, claws itching for a fight.",
        "{player} and {contact} argued at the border.",
        ({"like": -5, "trust": -4}, {"like": -5, "trust": -4}),
    ),
    (
        "general11",
        "You meet the o_c_n mediator on the border to discuss how to best foster peace between your Clans.",
    ): Scene(
        ("mediator",),
        "You meet r_c:1, a mediator from o_c_n, at the border to discuss how to keep peace between your Clans.",
        "{player} and {contact} discussed keeping peace at the border.",
        ({"trust": 5, "respect": 4}, {"trust": 5, "respect": 4}),
    ),
    (
        "general14",
        "After o_c_n's deputy accuses r_c:0 of crossing their border, you carefully but quickly get to the bottom of what happened.",
    ): Scene(
        ("deputy",),
        "When r_c:1, the o_c_n deputy, accuses r_c:0 of crossing the border, you hear both accounts and help settle the dispute.",
        "{player} heard {contact} out and helped settle a border dispute.",
        ({"respect": 3}, {"trust": 4, "respect": 3}),
    ),
    (
        "cool64",
        "The o_c_n mediator visits you in the nursery, and you delight them with your jokes, successfully diffusing some of the tensions between the two Clans.",
    ): Scene(
        ("mediator",),
        "When r_c:1, a mediator from o_c_n, visits the nursery, your jokes coax a purr out of them.",
        "{contact} visited the nursery, and {player} made them laugh.",
        ({"like": 4, "comfort": 3}, {"like": 5, "comfort": 3}),
    ),
    (
        "general17",
        "You stand up against untrue allegations presented by the o_c_n leader, prepared to defend your Clan with your life.",
    ): Scene(
        ("leader",),
        "You challenge r_c:1, the leader of o_c_n, over false accusations against your Clan.",
        "{player} challenged {contact} over accusations against their Clan.",
        ({"like": -4, "trust": -6}, {"respect": 2, "like": -3}),
    ),
    (
        "neurotic19",
        "You accompany r_c:0 to o_c_n to resolve a border dispute. With so many unfamiliar eyes on your pelt, you stumble over your words, but the arrival of the other Clan's mediator puts you more at ease.",
    ): Scene(
        ("mediator",),
        "You accompany r_c:0 to o_c_n to resolve a border dispute. You stumble over your words until r_c:1, the other Clan’s mediator, helps you finish explaining.",
        "{contact} helped {player} explain their side of a border dispute.",
        ({"comfort": 6, "trust": 4}, {"like": 2, "respect": 2}),
    ),
    (
        "neurotic21",
        "You delicately navigate a conversation with some o_c_n representatives, struggling to stand your ground while not upsetting the other cats.",
    ): Scene(
        ("leader", "deputy", "mediator"),
        "You and r_c:1 of o_c_n have a difficult conversation about the border. You hold your ground and listen to their concerns. When you part, r_c:1 agrees to bring your proposal back to their Clan.",
        "{player} and {contact} heard each other out over a difficult border proposal.",
        ({"respect": 3, "trust": 2}, {"respect": 4, "trust": 2}),
    ),
    (
        "stable103",
        "You tag along with r_c:0 to a meeting between c_n and o_c_n - a privilege that the mediator reminds you apprentices don't normally get. It's a new experience that you treasure, and you intend to make the most of it.",
    ): Scene(
        ("mediator", "leader", "deputy"),
        "You accompany r_c:0 to a meeting with o_c_n. Though you came along to listen, r_c:1 asks what you think of the proposal. You answer carefully, grateful to be included.",
        "{contact} invited {player} to speak at a meeting between Clans.",
        ({"trust": 4, "comfort": 3}, {"respect": 3, "like": 2}),
        escort=True,
    ),
    (
        "general14",
        "You're chosen to help r_c:0 with a mediation this moon over at o_c_n. r_c:0 thanks you for keeping {PRONOUN/r_c:0/object} safe as you travel through the other Clan's territory.",
    ): Scene(
        ("mediator", "deputy", "warrior"),
        "You escort r_c:0 to a mediation with o_c_n. r_c:1 meets you at the border and shows you where to wait while the discussion takes place. Before you head home, r_c:1 thanks you for keeping the visit peaceful.",
        "{player} and {contact} helped keep a mediation visit peaceful.",
        ({"trust": 3, "respect": 2}, {"trust": 2, "respect": 3}),
        escort=True,
    ),
    (
        "rare138",
        "The leader of o_c_n visits camp, but no one will tell you why.",
    ): Scene(
        ("leader",),
        "When r_c:1, the leader of o_c_n, visits camp, they pause to greet you. They slip away to speak with your leader before you can ask what brought them here.",
        "{contact} stopped to greet {player} during a visit to camp.",
        ({"comfort": 2, "respect": 2}, {"like": 2}),
    ),
    (
        "general11",
        "During a Gathering, you strike up a friendly conversation with a warrior from o_c_n.",
    ): Scene(
        ("warrior",),
        "At the Gathering, you strike up a friendly conversation with r_c:1 of o_c_n and end up trading stories until your delegations head home.",
        "{player} and {contact} traded stories at the Gathering.",
        ({"like": 4, "comfort": 3}, {"like": 4, "comfort": 3}),
        gathering=True,
    ),
    (
        "general12",
        "During a Gathering, you and a warrior from o_c_n get into a heated debate.",
    ): Scene(
        ("warrior",),
        "At the Gathering, you and r_c:1 of o_c_n get into a heated debate. Even after you lower your voices, neither of you gives ground.",
        "{player} and {contact} got into a heated debate at the Gathering.",
        ({"like": -3, "trust": -2}, {"like": -3, "trust": -2}),
        gathering=True,
    ),
    (
        "unabashed116",
        "During a Gathering, you boast about your hunting skills to apprentices from other Clans.",
    ): Scene(
        ("apprentice",),
        "At the Gathering, you boast about your hunting skills to r_c:1 of o_c_n. When r_c:1 asks how big the prey really was, you admit you might have stretched the truth.",
        "{player} boasted about hunting to {contact} at the Gathering.",
        ({"respect": 2}, {"trust": -2}),
        gathering=True,
    ),
    (
        "unabashed62",
        "At the full moon Gathering, you enthusiastically greet everycat, completely unashamed of your excitement.",
    ): Scene(
        (
            "leader",
            "deputy",
            "medicine cat",
            "warrior",
            "mediator",
            "apprentice",
            "medicine cat apprentice",
        ),
        "At the Gathering, you greet r_c:1 of o_c_n so enthusiastically that they laugh and make room for you to sit.",
        "{contact} made room for {player} after a cheerful greeting at the Gathering.",
        ({"like": 3, "comfort": 2}, {"like": 3, "comfort": 2}),
        gathering=True,
    ),
    (
        "general5",
        "r_c:0 asks you to stay by {PRONOUN/r_c:0/poss} side before the Gathering begins while {PRONOUN/r_c:0/subject} {VERB/r_c:0/greet/greets} the other leaders.",
    ): Scene(
        ("leader",),
        "At the Gathering, r_c:0 asks you to help greet the other Clans. You introduce yourself to r_c:1, the leader of o_c_n, who asks you to pass on a warm greeting to your delegation.",
        "{player} exchanged greetings with {contact} on behalf of their Clan at the Gathering.",
        ({"respect": 3, "trust": 2}, {"respect": 2, "trust": 3}),
        gathering=True,
        local_leader=True,
    ),
    (
        "general13",
        "At the Gathering, you keep an eye on r_c:0 and the o_c_n warrior {PRONOUN/r_c:0/subject} bickered with last moon. This time, they avoid each other.",
    ): Scene(
        ("warrior",),
        "At the Gathering, you keep an eye on r_c:0 and r_c:1 of o_c_n. You remember their argument over the border at a previous Gathering. This time they keep their distance.",
        follow_up=True,
    ),
}

GATHERING_WITNESSES = {
    "affair133": "At a gathering, you can't help but notice how often r_c:0's gaze drifts to a certain cat from another Clan.",
    "affair137": "During the gathering, your heart sinks as you see r_c:0 sit closely beside another cat, their whiskers brushing and their gazes locked in a way that's hard to misinterpret.",
}


def witness_scene(key, text):
    return key in GATHERING_WITNESSES and GATHERING_WITNESSES[key] == text


def witness_candidates(game, owner):
    capability = "interwoven-fates.gathering-witness-candidates"
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return (
        runtime.get(capability)(game, owner)
        if runtime is not None and capability in runtime.capabilities
        else []
    )


def publish_witness(game, owner, plan, rng):
    capability = "interwoven-fates.gathering-witness"
    return game._wilder_worlds_runtime.get(capability)(game, owner, *plan, rng)


def scene(key, text):
    return SCENES.get((key, text))


def _clan_name(world, group):
    clan = groups(world)[group]
    name = str(getattr(clan, "displayname", None) or clan.name).removesuffix("Clan")
    return SimpleNamespace(name=name)


def _gathering_roster(game, player, home):
    attendance = optional_callback(game, "gathering.flavor_attendance")
    delegates = attendance() if attendance is not None else {}
    if any(
        row["id"] == str(player.ID) and row["role"] == rank(player)
        for row in delegates.get(home, ())
    ):
        return delegates
    return {}


def local_leader_cast(game, owner):
    world = game.clan
    player = world.your_cat
    home = current_group(player, world)
    leaders = [
        owner.all_cats.get(row["id"])
        for row in _gathering_roster(game, player, home).get(home, ())
        if row["role"] == "leader" and row["id"] != str(player.ID)
    ]
    leaders = [
        cat
        for cat in leaders
        if current_group(cat, world) == home and not getattr(cat, "example", False)
    ]
    if len(leaders) == 1:
        return {"y_c": player, "r_c:0": leaders[0]}
    return None


def escort_available(cat, game, owner):
    world = game.clan
    home = current_group(world.your_cat, world)
    return home is not None and available(cat, home, owner, world, None)


def choose_contact(entry, game, owner, choose):
    world = game.clan
    player = world.your_cat
    home = current_group(player, world)
    if home is None:
        return None
    visitors = {}
    if entry.gathering:
        for group, rows in _gathering_roster(game, player, home).items():
            if group == home:
                continue
            for row in rows:
                cat = owner.all_cats.get(row["id"])
                if (
                    row["role"] in entry.ranks
                    and not getattr(cat, "example", False)
                    and current_group(cat, world) == group
                ):
                    visitors.setdefault(group, []).append(cat)
    else:
        for cat in owner.all_cats_list:
            if rank(cat) not in entry.ranks:
                continue
            group = current_group(cat, world)
            if (
                group is not None
                and group != home
                and available(cat, group, owner, world, None)
            ):
                visitors.setdefault(group, []).append(cat)
    if not visitors:
        return None
    group = choose(list(visitors))
    return choose(visitors[group]), _clan_name(world, group)


def follow_up_cast(game, owner, choose):
    candidates = optional_callback(game, "gathering.mediator_quarrels")
    if candidates is None:
        return None
    player = game.clan.your_cat
    home = current_group(player, game.clan)
    if home is None:
        return None
    matches = []
    for local, visitor, foreign in candidates():
        local, visitor = owner.all_cats.get(local), owner.all_cats.get(visitor)
        if (
            current_group(local, game.clan) == home
            and current_group(visitor, game.clan) == foreign
        ):
            matches.append((local, visitor, foreign))
    if not matches:
        return None
    local, visitor, foreign = choose(matches)
    return {"y_c": player, "r_c:0": local, "r_c:1": visitor}, _clan_name(
        game.clan, foreign
    )


def apply(entry, player, contact):
    text = entry.log.format(
        player=escape(str(player.name)), contact=escape(str(contact.name))
    )
    relationships = (
        player.create_one_relationship(contact),
        contact.create_one_relationship(player),
    )
    for relationship, changes in zip(relationships, entry.effects, strict=True):
        relationship.link_relationship()
        for field, change in changes.items():
            setattr(
                relationship,
                field,
                max(-100, min(100, getattr(relationship, field) + change)),
            )
        relationship.log.append(text)
