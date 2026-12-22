from copy import deepcopy
from functools import wraps

from .hearing_jurisdiction import current_group, member
from .services import history_beginning, optional_callback
from . import social_news as news

KEY = "ww_conception_sources"
BIRTH = "ww_birth_origin"


def book(cat):
    data = news.history(cat)
    if data is None:
        return None
    value = data.get(KEY, dict(schema=1, conceptions=[], births=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("conceptions"), list)
        or not isinstance(value.get("births"), list)
    ):
        return None
    return value


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row) != {"id", "source"}
        or not isinstance(row["source"], dict)
    ):
        return False
    s = row["source"]
    if (
        set(s)
        != {
            "schema",
            "world",
            "group",
            "tick",
            "mother",
            "other",
            "names",
            "public",
            "knowers",
            "evidence",
        }
        or type(s["schema"]) is not int
        or s["schema"] != 1
        or type(s["tick"]) is not int
        or s["tick"] < 0
        or any(
            not isinstance(s[key], str) or not s[key]
            for key in ("world", "group", "mother", "other", "evidence")
        )
        or s["mother"] == s["other"]
        or not isinstance(s["names"], dict)
        or set(s["names"]) != {s["mother"], s["other"]}
        or any(not isinstance(value, str) or not value for value in s["names"].values())
    ):
        return False
    for key in ("public", "knowers"):
        value = s[key]
        if (
            not isinstance(value, list)
            or any(
                not isinstance(i, str) or i not in (s["mother"], s["other"])
                for i in value
            )
            or len(value) != len(set(value))
        ):
            return False
    return (
        s["mother"] in s["knowers"]
        and set(s["public"]) <= set(s["knowers"])
        and row["id"] == news.seal(s)
    )


def valid_birth(row):
    if (
        not isinstance(row, dict)
        or set(row)
        != {"conception", "tick", "members", "names", "public", "disclosure", "seal"}
        or not valid(row["conception"])
        or type(row["tick"]) is not int
        or row["tick"] < row["conception"]["source"]["tick"]
        or not isinstance(row["members"], list)
        or not row["members"]
        or any(not isinstance(i, str) or not i for i in row["members"])
        or len(row["members"]) != len(set(row["members"]))
        or not isinstance(row["names"], dict)
        or set(row["names"]) != set(row["members"])
        or any(
            not isinstance(value, str) or not value for value in row["names"].values()
        )
    ):
        return False
    source = row["conception"]["source"]
    parents = {source["mother"], source["other"]}
    if (
        not isinstance(row["public"], list)
        or any(not isinstance(i, str) or i not in parents for i in row["public"])
        or len(row["public"]) != len(set(row["public"]))
        or not set(source["public"]) <= set(row["public"])
    ):
        return False
    disclosure = row["disclosure"]
    if disclosure is None:
        if row["public"] != source["public"]:
            return False
    elif (
        not isinstance(disclosure, dict)
        or set(disclosure) != {"kind", "tick", "participants"}
        or disclosure["kind"] != "public_birth"
        or disclosure["tick"] != row["tick"]
        or not isinstance(disclosure["participants"], list)
        or any(not isinstance(i, str) for i in disclosure["participants"])
        or set(disclosure["participants"]) != parents
        or set(row["public"]) != parents
    ):
        return False
    return row["seal"] == news.seal(
        {key: value for key, value in row.items() if key != "seal"}
    )


def setting(name):
    from scripts.clan_package.settings import get_clan_setting

    return get_clan_setting(name)


def setting_caption(name):
    return (
        "Allow a private second parent"
        if name == "single parentage"
        else "settings." + name
    )


def setting_tooltip(name):
    return (
        "Allow a cat to have kits without a publicly named second parent. A real eligible partner is still required and both biological parents are recorded. "
        "An undisclosed parent can remain unknown to the MC until they learn the truth. Other relationship and adoption settings still apply."
        if name == "single parentage"
        else "settings." + name + "_tooltip"
    )


def choose(first, owner, game):

    from .young_parenthood import apprentice_bond_required

    if (
        first is None
        or apprentice_bond_required(first)
        or first.dead
        or first.faded
        or first.no_kits
        or first.birth_cooldown > 0
        or not first.in_camp
        or first.not_working()
    ):
        return None
    group = current_group(first, game.clan)
    if group is None or not member(first, group):
        return None
    away = optional_callback(game, "native.camp.away_on_journey")
    if away is not None and away(first):
        return None
    result = []
    for other in owner.all_cats.values():
        if (
            other is first
            or not member(other, group)
            or apprentice_bond_required(other)
            or other.dead
            or other.faded
            or other.no_kits
            or other.birth_cooldown > 0
            or other.ID in game.clan.pregnancy_data
            or not other.in_camp
            or other.not_working()
            or other.status.is_lost(group)
            or other.status.is_exiled(group)
            or away is not None
            and away(other)
        ):
            continue
        if first.gender == other.gender and not setting("same sex birth"):
            continue
        direct = other.ID in first.mate and first.ID in other.mate
        pair = [
            cat.relationships.get(partner.ID)
            for cat, partner in ((first, other), (other, first))
        ]
        if not direct:
            if (
                any(
                    edge is None
                    or edge.cat_from is not cat
                    or edge.cat_to is not partner
                    or edge.romance < 30
                    or edge.like < 20
                    or edge.trust < 20
                    or len(edge.log) < 2
                    for edge, cat, partner in zip(pair, (first, other), (other, first))
                )
                or not first.is_potential_mate(other, for_love_interest=True)
                or not other.is_potential_mate(first, for_love_interest=True)
            ):
                continue
        score = sum(
            getattr(edge, "romance", 0) + getattr(edge, "trust", 0) for edge in pair
        )
        result.append((not direct, -score, str(other.ID), other))
    return min(result, key=lambda item: item[:3])[3] if result else None


def public_pair(first, second, owner, game):
    group = current_group(first, game.clan)
    if (
        group is not None
        and current_group(second, game.clan) == group
        and second.ID in first.mate
        and first.ID in second.mate
    ):
        return True
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "interwoven-fates.public-mating-pairs"
    if runtime is None or key not in runtime.capabilities:
        return False
    roster = [cat for cat in owner.all_cats.values() if member(cat, group)]
    return any(
        set(pair) == {first.ID, second.ID} and current
        for pair, current in runtime.get(key)(roster, owner.all_cats).items()
    )


def origin(mother, other, owner, game, evidence):
    group = current_group(mother, game.clan)
    public = (
        [mother.ID, other.ID]
        if public_pair(mother, other, owner, game)
        else [mother.ID]
        if group is not None
        else []
    )
    s = dict(
        schema=1,
        world=str(game.clan.name),
        group=group or str(mother.status.group_ID or "outside"),
        tick=news.tick(game),
        mother=mother.ID,
        other=other.ID,
        names={cat.ID: str(cat.name) for cat in (mother, other)},
        public=public,
        knowers=list(dict.fromkeys([mother.ID, *public])),
        evidence=evidence,
    )
    return dict(id=news.seal(s), source=s)


def capture(first, second, owner, game, clan, before):
    if first is None or second is None:
        return
    for identifier in set(clan.pregnancy_data) - before:
        mother = owner.all_cats.get(identifier)
        other = second if mother is first else first if mother is second else None
        pending = clan.pregnancy_data[identifier]
        if other is None or pending.get("second_parent") != other.ID:
            continue
        row = origin(
            mother,
            other,
            owner,
            game,
            "mutual_mates"
            if other.ID in mother.mate and mother.ID in other.mate
            else "actual_selected_conception_pair",
        )
        if not valid(row):
            continue
        books = [book(cat) for cat in (mother, other)]
        if any(
            value is None or any(not valid(old) for old in value["conceptions"])
            for value in books
        ):
            continue
        for cat, value in zip((mother, other), books):
            if not any(old["id"] == row["id"] for old in value["conceptions"]):
                value = deepcopy(value)
                value["conceptions"].append(deepcopy(row))
                history_beginning(cat)[KEY] = value
        pending["ww_conception_source"] = row["id"]


def pending_source(mother, other, game):
    value = book(mother)
    if value is None:
        return None
    born = {row["conception"]["id"] for row in value["births"] if valid_birth(row)}
    rows = [
        row
        for row in value["conceptions"]
        if valid(row)
        and row["id"] not in born
        and row["source"]["world"] == str(game.clan.name)
        and row["source"]["mother"] == mother.ID
        and (other is None or row["source"]["other"] == other.ID)
        and 0 <= news.tick(game) - row["source"]["tick"] <= 16
    ]
    return max(rows, key=lambda row: (row["source"]["tick"], row["id"]), default=None)


def newborns(kits, mother, other, owner, game, source):
    if not kits or mother is None or other is None:
        return
    from .initial_parentage import ACTIVE

    if ACTIVE.get():
        return

    if any(concealed_elsewhere(kit) for kit in kits):
        return

    if source is None:
        source = origin(mother, other, owner, game, "native_birth_parent_ids")
    if not valid(source):
        return
    parents = {source["source"]["mother"], source["source"]["other"]}
    if any({kit.parent1, kit.parent2} != parents for kit in kits):
        return
    birth = dict(
        conception=deepcopy(source),
        tick=news.tick(game),
        members=[kit.ID for kit in kits],
        names={kit.ID: str(kit.name) for kit in kits},
        public=list(source["source"]["public"]),
        disclosure=None,
    )
    birth["seal"] = news.seal(birth)
    if not valid_birth(birth):
        return
    for kit in kits:
        history_beginning(kit)[BIRTH] = deepcopy(birth)
    for cat in (mother, other):
        if cat is None:
            continue
        value = book(cat)
        if value is None or any(not valid_birth(old) for old in value["births"]):
            continue
        if not any(old["seal"] == birth["seal"] for old in value["births"]):
            value = deepcopy(value)
            value["births"].append(deepcopy(birth))
            history_beginning(cat)[KEY] = value


def concealed_elsewhere(cat):
    beginning = news.history(cat) or {}
    return any(
        key in beginning
        for key in (
            "brook_secret_birth",
            "ww_secret_litter",
            "brook_cross_parentage",
            "ww_parentage_cover",
        )
    )


def birth_intro(kits, mother, other, owner, game):

    if not kits or other is None:
        return None
    context = getattr(game, "_ww_cross_birth_context", None)
    if (context and context.get("mother") is mother and context.get("father") is other
            and mother.status.group_ID != other.status.group_ID and not mother.status.is_outsider):
        # The other parent cannot run into the nursery from a different camp.
        if mother is game.clan.your_cat:
            if all(not kit.dead for kit in kits):
                if len(kits) == 1:
                    return dict(text="You draw your newborn kit close. A tiny paw catches in your fur.", reference=False)
                count = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}.get(len(kits), str(len(kits)))
                return dict(text=f"You count {count} damp little heads, then count again as the kits wriggle against your belly.", reference=False)
            return dict(text="You give birth to a {insert}.", reference=False)
        return dict(text="m_c gives birth to a {insert}.", reference=False)
    if any(concealed_elsewhere(kit) for kit in kits):
        return None
    birth = (news.history(kits[0]) or {}).get(BIRTH)
    if not valid_birth(birth):
        return None
    from .recovery_moments import present

    known = other.ID in birth["public"]
    nearby = (
        present(other, owner, game) and other.status.group_ID == mother.status.group_ID
    )
    if known:
        if not other.dead and not nearby:
            return dict(
                text="m_c gives birth to a {insert}; r_c is not at the nest.",
                reference=True,
            )
        return None
    if not nearby or game.clan.your_cat in (mother, other):
        return dict(
            text="m_c gives birth to a {insert}. The other biological parent is not publicly named.",
            reference=False,
        )
    return None


def publish_birth(mother, owner, game, start):

    from .clan_relations import groups
    from .recovery_moments import present

    for event in game.cur_events_list[start:]:
        cast = getattr(event, "cat_dict", {})
        if (
            cast.get("m_c") is not mother
            or "birth_death" not in getattr(event, "types", ())
            or getattr(event, "_brook_private_news", False)
        ):
            continue
        other = cast.get("r_c")
        if (
            other is None
            or not present(other, owner, game)
            or other.ID not in event.cats_involved
        ):
            continue
        kits = [
            owner.all_cats[i]
            for i in event.cats_involved
            if i in owner.all_cats
            and i not in (mother.ID, other.ID)
            and BIRTH in (news.history(owner.all_cats[i]) or {})
        ]
        if not kits or any(concealed_elsewhere(kit) for kit in kits):
            continue
        old = (news.history(kits[0]) or {})[BIRTH]
        if (
            not valid_birth(old)
            or set(old["members"]) != {kit.ID for kit in kits}
            or {
                old["conception"]["source"]["mother"],
                old["conception"]["source"]["other"],
            }
            != {mother.ID, other.ID}
            or set(old["public"]) == {mother.ID, other.ID}
        ):
            continue
        if old["conception"]["source"]["group"] not in groups(game.clan):
            continue
        birth = deepcopy(old)
        birth["public"] = [mother.ID, other.ID]
        birth["disclosure"] = dict(
            kind="public_birth", tick=birth["tick"], participants=[mother.ID, other.ID]
        )
        birth["seal"] = news.seal(
            {key: value for key, value in birth.items() if key != "seal"}
        )
        if not valid_birth(birth):
            continue
        for kit in kits:
            history_beginning(kit)[BIRTH] = deepcopy(birth)
            info = history_beginning(kit).get("ww_litter_news")
            if isinstance(info, dict) and info.get("kind") == "birth":
                info["parents"] = list(birth["public"])
        for parent in (mother, other):
            value = book(parent)
            if value is None:
                continue
            value = deepcopy(value)
            value["births"] = [
                deepcopy(birth) if row.get("seal") == old["seal"] else row
                for row in value["births"]
            ]
            history_beginning(parent)[KEY] = value


def known_birth(viewer, birth):
    if not valid_birth(birth):
        return False
    source = birth["conception"]["source"]
    if viewer.ID in source["knowers"]:
        return True
    knowledge = news.book(viewer)
    if knowledge is None:
        return False
    for topic, row in knowledge["known"].items():
        if not isinstance(row, dict) or not isinstance(row.get("sources"), dict):
            continue
        for receipt in row["sources"].values():
            if (
                not isinstance(receipt, dict)
                or receipt.get("method") != news.METHOD
                or receipt.get("listener") != viewer.ID
            ):
                continue
            fact = receipt.get("fact", {})
            origin = fact.get("origin", {})
            if (
                fact.get("private") is True
                and fact.get("topic") == "birth_parentage"
                and fact.get("uid") == news.seal(origin)
                and topic == "news:" + fact["uid"]
                and origin.get("birth") == birth
                and origin.get("speaker") in source["knowers"]
            ):
                return True
    return False


def visible(cat, viewer):
    birth = (news.history(cat) or {}).get(BIRTH)
    if concealed_elsewhere(cat) or not valid_birth(birth) or viewer is None:
        return None
    source = birth["conception"]["source"]
    if {cat.parent1, cat.parent2} != {source["mother"], source["other"]}:
        return None
    return (
        (cat.parent1, cat.parent2)
        if known_birth(viewer, birth)
        else tuple(i for i in (cat.parent1, cat.parent2) if i in birth["public"])
    )


def confidences(speaker, player, owner, game):
    from .family_confidences import parent_words

    if not news.confides(speaker, player):
        return []
    from .litter_news import joined_names

    value = book(speaker)
    if value is None:
        return []
    result = []
    for birth in value["births"]:
        if not valid_birth(birth):
            continue
        source = birth["conception"]["source"]
        parents = [source["mother"], source["other"]]
        if (
            source["world"] != str(game.clan.name)
            or speaker.ID not in source["knowers"]
            or set(birth["public"]) == set(parents)
            or not 0 <= birth["tick"] <= news.tick(game)
            or any(
                i not in owner.all_cats or owner.all_cats[i].faded
                for i in parents + birth["members"]
            )
            or any(
                concealed_elsewhere(owner.all_cats[i])
                or (news.history(owner.all_cats[i]) or {}).get(BIRTH) != birth
                for i in birth["members"]
            )
        ):
            continue
        young = joined_names([str(owner.all_cats[i].name) for i in birth["members"]])
        other = owner.all_cats[
            source["other"] if speaker.ID == source["mother"] else source["mother"]
        ]
        disclosure = parent_words(speaker, player, other, birth["members"], owner)
        if not disclosure or known_birth(player, birth):
            continue
        origin = dict(
            kind="birth_parentage",
            world=source["world"],
            birth=deepcopy(birth),
            speaker=speaker.ID,
        )
        fact = dict(
            schema=1,
            uid=news.seal(origin),
            origin=origin,
            world=source["world"],
            kind="confidence",
            private=True,
            tick=news.tick(game),
            actors=list(dict.fromkeys([*parents, *birth["members"]])),
            title="Your other parent" if player.ID in birth["members"] else young + "’s parentage",
            statement=disclosure[0],
            source_text=disclosure[1],
            chain=[],
            firsthand=True,
            topic="birth_parentage",
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result


def install(pregnancy, owner, game):

    if getattr(pregnancy, "_ww_conception_sources", False):
        raise ValueError("Conception sources were already installed.")
    native_select = getattr(pregnancy, "get_second_parent", None)
    native_start = pregnancy.handle_zero_moon_pregnant
    native_birth = getattr(pregnancy, "get_kits", None)
    native_finish = getattr(pregnancy, "handle_two_moon_pregnant", None)
    if native_select is not None:

        @wraps(native_select)
        def select(cat, clan=None):
            selected, affair = native_select(cat, game.clan if clan is None else clan)
            if selected is not None:
                return selected, affair
            selected = choose(cat, owner, game)
            if selected is None:
                return None, affair
            return selected, bool(
                affair
                or any(
                    i != other.ID
                    for first, other in ((cat, selected), (selected, cat))
                    for i in first.mate
                )
            )

        pregnancy.get_second_parent = staticmethod(select)

    @wraps(native_start)
    def start(cat, other_cat=None, clan=None):
        clan = game.clan if clan is None else clan
        other_cat = other_cat or choose(cat, owner, game)
        from .young_parenthood import conception_allowed

        if not conception_allowed(cat, other_cat):
            return None
        allowed, adopted = pregnancy.check_second_parent(
            cat,
            other_cat,
            *[
                setting(name)
                for name in (
                    "single parentage",
                    "unmated parentage",
                    "affair",
                    "same sex birth",
                    "same sex adoption",
                )
            ],
        )
        if not allowed or adopted:
            return None
        before = set(clan.pregnancy_data)
        result = native_start(cat, other_cat, clan)
        capture(cat, other_cat, owner, game, clan, before)
        return result

    pregnancy.handle_zero_moon_pregnant = staticmethod(start)
    if native_birth is not None:

        @wraps(native_birth)
        def birth(
            kits_amount,
            cat=None,
            other_cat=None,
            clan=None,
            adoptive_parents=None,
            **kwargs,
        ):
            clan = game.clan if clan is None else clan
            source = pending_source(cat, other_cat, game) if cat is not None else None
            if other_cat is None and source is not None:
                other_cat = owner.all_cats.get(source["source"]["other"])
            kits = native_birth(
                kits_amount, cat, other_cat, clan, adoptive_parents, **kwargs
            )
            newborns(kits, cat, other_cat, owner, game, source)
            return kits

        pregnancy.get_kits = staticmethod(birth)
    if native_finish is not None:

        @wraps(native_finish)
        def finish(cat, clan=None):
            from . import birth_accounts

            start = len(game.cur_events_list)
            result = native_finish(cat, game.clan if clan is None else clan)
            publish_birth(cat, owner, game, start)
            birth_accounts.capture(cat, owner, game, start)
            return result

        pregnancy.handle_two_moon_pregnant = staticmethod(finish)
    pregnancy._ww_conception_sources = True
