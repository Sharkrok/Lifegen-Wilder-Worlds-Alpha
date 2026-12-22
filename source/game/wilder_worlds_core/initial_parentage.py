from contextvars import ContextVar
from copy import deepcopy
from functools import wraps

from . import social_news as news
from .services import history_beginning, rank

KEY = "ww_initial_family"
LITTERMATES = "ww_starting_littermates"
ACTIVE = ContextVar("ww_initial_family_context", default=False)
ONE = frozenset(("birth_one_parent", "birth_one_parent_outsider"))
ADOPTED = frozenset(("birth_one_adoptive_parent", "birth_two_adoptive_parents"))
UNNAMED = frozenset(("birth_no_parents", "birth_alone", *ADOPTED))


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row)
        != {
            "schema",
            "world",
            "actor",
            "group",
            "kind",
            "selected_tick",
            "parents",
            "public",
            "adopters",
            "members",
            "names",
            "state",
            "birth_tick",
            "seal",
        }
        or type(row["schema"]) is not int
        or row["schema"] != 1
        or any(
            not isinstance(row[key], str) or not row[key]
            for key in ("world", "actor", "kind")
        )
        or not row["kind"].startswith("birth_")
        or row["group"] is not None
        and not isinstance(row["group"], str)
        or type(row["selected_tick"]) is not int
        or row["selected_tick"] < 0
        or row["state"] not in ("prepared", "born")
        or not isinstance(row["names"], dict)
    ):
        return False
    for key in ("parents", "public", "adopters", "members"):
        value = row[key]
        if (
            not isinstance(value, list)
            or any(not isinstance(i, str) or not i for i in value)
            or len(value) != len(set(value))
        ):
            return False
    if (
        len(row["parents"]) != 2
        or not set(row["public"]) <= set(row["parents"])
        or row["actor"] not in row["members"]
        or set(row["parents"]) & set(row["members"])
        or set(row["adopters"]) & set(row["parents"] + row["members"])
        or set(row["names"]) != set(row["parents"] + row["adopters"] + row["members"])
        or any(
            not isinstance(value, str) or not value for value in row["names"].values()
        )
    ):
        return False
    expected = (
        []
        if row["kind"] in UNNAMED
        else row["parents"][:1]
        if row["kind"] in ONE
        else row["parents"]
    )
    if row["public"] != expected:
        return False
    if row["state"] == "prepared":
        if row["birth_tick"] is not None or row["members"] != [row["actor"]]:
            return False
    elif type(row["birth_tick"]) is not int or row["birth_tick"] < row["selected_tick"]:
        return False
    return row["seal"] == news.seal(
        {key: value for key, value in row.items() if key != "seal"}
    )


def read(cat, game=None):
    row = (news.history(cat) or {}).get(KEY)
    if row is None:
        return None
    if (
        not valid(row)
        or row["actor"] != cat.ID
        or game is not None
        and row["world"] != str(game.clan.name)
    ):
        raise ValueError(
            "The saved starting family needs review. Its original record has been preserved."
        )
    return row


def eligible(cat, other=None, *, adoptive=False, owner=None, game=None):
    if (
        cat is None
        or cat.dead
        or cat.faded
        or getattr(cat, "example", False)
        or cat.moons < 24
        or "apprentice" in rank(cat)
        or not adoptive
        and cat.no_kits
    ):
        return False
    if not adoptive and other is not None:
        from .young_parenthood import compatible_parents

        if (
            other.moons < 24
            or "apprentice" in rank(other)
            or not compatible_parents(cat, other)
        ):
            return False
    if (
        not adoptive
        and other is None
        and cat.mate
        and owner is not None
        and game is not None
    ):
        from scripts.clan_package.settings import get_clan_setting

        if mate_for(cat, owner, game, get_clan_setting("same sex birth")) is None:
            return False
    return True


def mate_for(first, owner, game, same_sex):
    from .birth_narration import conceivable_mate

    for identifier in reversed(first.mate):
        other = owner.all_cats.get(identifier)
        if (
            other is None
            or other.moons < 24
            or "apprentice" in rank(other)
            or first.ID not in other.mate
            or not conceivable_mate(first, other, game, same_sex)
        ):
            continue
        if other.dead or eligible(other, first):
            return other
    return None


def parent_group(parent):
    return (
        parent.status.get_last_living_group() if parent.dead else parent.status.group_ID
    )


# The home determines the playable group. Parentage is resolved once before the first save.
BACKGROUNDS = {
    "random": ("Random", "clancat", None, "Let the game choose your family in the Clan."),
    "clan": ("Clan-born", "clancat", "TWO_PARENTS", "Both of your parents belong to your Clan."),
    "one": ("One Clan parent", "clancat", "ONE_PARENT", "One parent belongs to the Clan."),
    "outside": ("Outsider parents", "clancat", "MIXED_OUTSIDER_PARENTS", "Neither parent belongs to the Clan."),
    "adopted": ("Adopted", "clancat", "ONE_ADOPTIVE_PARENT", "A Clan cat adopts you."),
    "found": ("Found as a kit", "clancat", "NO_PARENTS", "No one knows who your parents are."),
    "kittypet": ("Kittypet", "kittypet", "TWO_KITTYPET_PARENTS", "Live with your parents in a Twoleg home."),
    "loner": ("Loner", "loner", "TWO_LONER_PARENTS", "Live with loners beyond the border."),
    "rogue": ("Rogue", "rogue", "TWO_ROGUE_PARENTS", "Start life with a family of rogues."),
}


STARTING_CHOICES = {key: item for key, item in BACKGROUNDS.items() if key != "adopted"}


def starting_choice(choice):
    if choice == "adopted":  # Unfinished setup from a previous version.
        return "found"
    return choice if choice in STARTING_CHOICES else "random"


def starting_parents(choice, kind, types, native, generate, pick, owner, game):
    """Resolve an explicit start without letting a small roster change the player's choice."""
    route = BACKGROUNDS[choice][2]
    if route is None:
        return native(kind)
    kind = types[route]
    if choice not in ("clan", "one", "adopted"):
        return native(kind)

    from scripts.cat.enums import CatGroup
    from scripts.clan_package.settings import get_clan_setting

    if choice == "adopted":
        adopter = pick(adoptive=True) or generate(group=CatGroup.PLAYER_CLAN_ID)
        first = generate()
        second = generate(group=parent_group(first), mate=first)
        first.set_mate(second)
        return kind, first, second, [adopter.ID]

    first = pick() or generate(group=CatGroup.PLAYER_CLAN_ID)
    if choice == "one":
        # resolve() supplies the second, private biological parent.
        return kind, first, None, []
    second = mate_for(first, owner, game, get_clan_setting("same sex birth"))
    if second is None or second.dead or not second.status.alive_in_player_clan:
        second = pick(first) or generate(group=CatGroup.PLAYER_CLAN_ID, mate=first)
    if second.ID not in first.mate:
        first.set_mate(second)
    return kind, first, second, []


def resolve(owner, game, kind, birth_types, native, generate, pick=None):
    actor = game.clan.your_cat
    row = read(actor, game)
    if row is not None:
        if {actor.parent1, actor.parent2} != set(row["parents"]):
            raise ValueError("The starting biological parents changed after selection.")
        people = [owner.all_cats.get(i) for i in row["parents"]]
        if any(cat is None or cat.faded for cat in people):
            raise ValueError(
                "A recorded starting parent is unavailable; do not reroll this family."
            )
        return birth_types(row["kind"]), people[0], people[1], list(row["adopters"])
    choice = starting_choice(getattr(actor, "_ww_background", "random"))
    kind, first, second, adopters = starting_parents(
        choice, kind, birth_types, native, generate, pick, owner, game
    )
    if first is None:
        raise ValueError("The starting family has no actual biological parent.")
    if second is None:
        from scripts.cat.enums import CatGroup

        second = generate(group=CatGroup.LONER_GROUP_ID, mate=first, dead=False)
        second.in_camp = False
    if first is second or any(
        cat.moons < 24 or "apprentice" in rank(cat) or cat.faded
        for cat in (first, second)
    ):
        raise ValueError("A starting biological parent is not an eligible adult.")
    value = kind.value
    if value == "birth_two_parents":
        from .hearing_jurisdiction import current_group
        from .conception_sources import public_pair

        homes = [current_group(cat, game.clan) for cat in (first, second)]
        if (
            None not in homes
            and homes[0] != homes[1]
            and not public_pair(first, second, owner, game)
        ):
            kind = birth_types.ONE_PARENT
            value = kind.value
    if (
        value in ("birth_no_parents", "birth_alone")
        and not first.mate
        and not second.mate
    ):
        first.set_mate(second)
    public = (
        []
        if value in UNNAMED
        else [first.ID]
        if value in ONE
        else [first.ID, second.ID]
    )
    for cat in (first, second):
        if cat.ID not in public and not cat.dead:
            from .clan_relations import groups
            from .hearing_jurisdiction import member

            for group in groups(game.clan):
                if not member(cat, group):
                    cat.status.make_standing_unknown(group)
            cat.in_camp = False
    if BACKGROUNDS[choice][1] != "clancat":
        # Outside the Clan the name field holds the whole name, including for custom kits.
        actor.specsuffix_hidden = True
        actor.change_name(new_prefix=actor.name.prefix, new_suffix="")
    members = [actor.ID]
    actors = list(dict.fromkeys([first.ID, second.ID, *adopters, *members]))
    row = dict(
        schema=1,
        world=str(game.clan.name),
        actor=actor.ID,
        group=actor.status.group_ID,
        kind=value,
        selected_tick=news.tick(game),
        parents=[first.ID, second.ID],
        public=public,
        adopters=list(dict.fromkeys(adopters)),
        members=members,
        names={i: str(owner.all_cats[i].name) for i in actors},
        state="prepared",
        birth_tick=None,
    )
    row["seal"] = news.seal(row)
    if not valid(row):
        raise ValueError("The selected starting family cannot be recorded.")
    actor.parent1, actor.parent2 = row["parents"]
    history_beginning(actor)[KEY] = deepcopy(row)
    if choice != "random":
        actor.backstory = backstory(value, actor) or "clanborn"
    # The Clan can be saved and reopened between family selection and birth.
    count = getattr(actor, "_ww_littermates", None)
    if type(count) is int and 0 <= count <= 4:
        history_beginning(actor)[LITTERMATES] = count
    from .services import optional_callback

    genes = optional_callback(game, "native.initial_family.genes-selected")
    if genes is not None:
        genes(actor)
    actor.create_inheritance_new_cat()
    return kind, first, second, list(adopters)


def littermate_count(actor, rng):
    """Only the player's first birth uses this choice. Keep the original odds for Random."""
    choice = history_beginning(actor).get(LITTERMATES)
    if type(choice) is int and 0 <= choice <= 4:
        return choice
    return 0 if rng.randint(1, 4) == 1 else rng.randint(1, 4)


def complete(kits, owner, game):
    actor = game.clan.your_cat
    row = read(actor, game)
    if row is None or row["state"] != "prepared" or actor not in kits:
        raise ValueError("The starting birth must use its recorded family once.")
    if any({kit.parent1, kit.parent2} != set(row["parents"]) for kit in kits):
        raise ValueError("The starting litter does not share its recorded parents.")
    from .found_parentage import capture

    capture(
        kits,
        dict(
            world=row["world"],
            tick=news.tick(game),
            age=0,
            source="native_initial_birth",
            parents=row["parents"],
            public=row["public"],
        ),
        owner,
        game,
    )
    result = deepcopy(row)
    result.update(
        state="born", birth_tick=news.tick(game), members=[kit.ID for kit in kits]
    )
    result["names"].update({kit.ID: str(kit.name) for kit in kits})
    result["seal"] = news.seal(
        {key: value for key, value in result.items() if key != "seal"}
    )
    if not valid(result):
        raise ValueError("The completed starting family is inconsistent.")
    history_beginning(actor)[KEY] = result
    history_beginning(actor).pop(LITTERMATES, None)


def prepare_world(owner, game):
    actor = getattr(game.clan, "your_cat", None)
    if actor is None or actor.moons not in (-1, 0) or actor.dead or actor.faded:
        return
    if (
        "ww_weekly_player_birth" in (news.history(actor) or {})
        or read(actor, game) is not None
    ):
        return
    from scripts import events

    native = getattr(events, "_ww_native_player_birth", events.generate_birth_event)
    from .found_parentage import transaction

    with transaction(owner, game):
        native(_ww_prepare_only=True)


def public_ids(parent1, parent2, beginning):
    row = beginning.get(KEY)
    if row is None:
        return None
    if not valid(row) or {parent1, parent2} != set(row["parents"]):
        return ()
    return (
        tuple(i for i in (parent1, parent2) if i in row["public"])
        if row["state"] == "prepared"
        else None
    )


def backstory(native_kind, actor):
    row = read(actor)
    if row is None:
        return None
    if not actor.status.group.is_any_clan_group():
        # Newborns have not explored the territory or left a former home yet.
        return {
            "birth_two_kittypet_parents": "current_kittypet3",
            "birth_two_loner_parents": "current_loner6",
            "birth_two_rogue_parents": "current_rogue3",
        }.get(native_kind)
    if native_kind == "birth_mixed_outsider_parents":
        return "outsider1"
    if native_kind in UNNAMED:
        return "abandoned2"
    if native_kind in ONE:
        return "outsider_roots1"
    return None


def install(namespace, game):
    def wrap(native):
        if getattr(native, "_ww_initial_family_context", False):
            return native

        @wraps(native)
        def birth(*args, **kwargs):
            actor = game.clan.your_cat
            row = read(actor, game)
            if row is not None and row["state"] == "born":
                return None
            token = ACTIVE.set(True)
            try:
                return native(*args, **kwargs)
            finally:
                ACTIVE.reset(token)

        birth._ww_initial_family_context = True
        return birth

    namespace["generate_birth_event"] = wrap(namespace["generate_birth_event"])
    if "_ww_native_player_birth" in namespace:
        namespace["_ww_native_player_birth"] = wrap(
            namespace["_ww_native_player_birth"]
        )
