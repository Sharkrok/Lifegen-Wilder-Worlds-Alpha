from copy import deepcopy
from hashlib import sha256
from html import escape
import random

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .object_graph import Graph
from .sneaking import present
from .twoleg_food import tick

KEY = "brook_hideaways"
SCENE = "local_hideaway_discovery"
ORIGINAL = (
    "A stroll today has let you discover a hidden gem of an area on the territory. "
    "Maybe you can use this as a nice hideaway on occasion!"
)
SOURCE = sha256(ORIGINAL.encode()).hexdigest()
PLACES = {
    "forest": (
        (
            "Fern Hollow",
            "a mossy hollow beneath a fallen beech, screened by tall ferns",
        ),
        (
            "Willow Pool",
            "a still, shallow pool beneath trailing willow branches, with a sheltered seat above the bank",
        ),
    ),
    "plains": (
        (
            "Heather Dip",
            "a dip in the grassland hidden by heather and sheltered from the wind by an old stone",
        ),
        (
            "Gorse Nook",
            "a small patch of soft grass enclosed by flowering gorse, with a narrow opening facing the heath",
        ),
    ),
    "mountainous": (
        (
            "Echo Shelf",
            "a broad stone shelf beneath a low overhang, reached by a firm path from the valley",
        ),
        (
            "Boulder Nook",
            "a sheltered gap between two weathered boulders, where the wind passes overhead",
        ),
    ),
    "beach": (
        (
            "Shell Cove",
            "a small cove above the high-tide line, screened by weathered rocks and scattered with pale shells",
        ),
        (
            "Dune Hollow",
            "a hollow behind the dunes, where beach grass holds the sand around a sheltered resting place",
        ),
    ),
    "wetlands": (
        (
            "Reed Rise",
            "a firm mossy rise among the reeds, reached by a winding strip of dry ground",
        ),
        (
            "Willow Bank",
            "a raised bank beneath a spreading willow, with dry roots offering a seat above the marsh",
        ),
    ),
    "desert": (
        (
            "Juniper Shade",
            "a cool patch beneath an old juniper, hidden from the open ground by tangled branches",
        ),
        (
            "Sandstone Nook",
            "a shallow sandstone alcove with a smooth floor and shade from the afternoon sun",
        ),
    ),
}


def biome(value):
    name = str(value).casefold()
    return "mountainous" if name == "mountain" else name


def site_id(site):
    return sha256(
        "|".join(str(site[key]) for key in ("group", "biome", "name")).encode()
    ).hexdigest()[:24]


def validate(site):
    if (
        not isinstance(site, dict)
        or any(
            not isinstance(site.get(key), str) or not site[key]
            for key in ("name", "description", "biome", "group", "discoverer")
        )
        or type(site.get("discovered_moon")) is not int
        or site["discovered_moon"] < 0
    ):
        raise ValueError("The saved hideaway needs review.")
    if "id" in site and site["id"] != site_id(site):
        raise ValueError("The saved hideaway identity changed.")
    for name in ("discovered_tick", "learned_tick"):
        if name in site and (
            type(site[name]) is not int or site[name] < site["discovered_moon"] * 4
        ):
            raise ValueError("The saved hideaway date needs review.")
    if (
        "discovered_tick" in site
        and site["discovered_tick"] // 4 != site["discovered_moon"]
    ):
        raise ValueError("The saved hideaway discovery date disagrees.")
    if "learned_from" in site and (
        not isinstance(site["learned_from"], str) or not site["learned_from"]
    ):
        raise ValueError("The saved hideaway teacher needs review.")
    return site


def known(cat):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        raise ValueError("The saved hideaway history needs review.")
    rows = (beginning or {}).get(KEY, [])
    if not isinstance(rows, list):
        raise ValueError("The saved hideaway list needs review.")
    seen = set()
    for row in rows:
        validate(row)
        identifier = site_id(row)
        if identifier in seen:
            raise ValueError("The saved hideaway is repeated.")
        seen.add(identifier)
    return deepcopy(rows)


def _remember(cat, site):
    rows = known(cat)
    if any(site_id(row) == site_id(site) for row in rows):
        return
    beginning = deepcopy(cat.history.beginning or {})
    beginning[KEY] = [*rows, deepcopy(site)]
    cat.history.beginning = beginning


def payload(key, row, cast):
    actor = cast.get("y_c")
    if key == "general23" and row.get("event") == ORIGINAL and actor is not None:
        return dict(scene=SCENE, source=SOURCE, actor=str(actor.ID))
    return None


def owned(value):
    return isinstance(value, dict) and value.get("scene") == SCENE


def _saved(value=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    if value is None:
        return switch_get_value(Switch.saved_clan)
    switch_set_value(Switch.saved_clan, value)


def publish(value, game, owner, factory, shown=None, signature=None, *, rng=random):
    if (
        not owned(value)
        or set(value) != {"scene", "source", "actor"}
        or value["source"] != SOURCE
    ):
        return False
    actor = owner.all_cats.get(value["actor"])
    if (
        actor is not game.clan.your_cat
        or not present(actor, owner, game)
        or actor.not_working()
        or actor.moons < 6
        or str(actor.status.rank) in ("newborn", "kitten")
    ):
        return False
    group = current_group(actor, game.clan)
    clan = groups(game.clan)[group]
    habitat = biome(getattr(clan, "biome", None) or game.clan.biome)
    if group == "1" and getattr(game.clan, "override_biome", None):
        habitat = biome(game.clan.override_biome)
    if habitat not in PLACES:
        return False
    rows = known(actor)
    uid = f"hideaway|{tick(game)}|{actor.ID}"
    if any(
        row.get("key") == uid
        for row in (actor.history.beginning or {}).get("brook_life_events", ())
    ):
        return False
    graph = Graph()
    graph.object(actor.history)
    graph.visit(game.cur_events_list)
    graph.visit(shown)
    stream, saved = rng.getstate(), _saved()
    try:
        local = [
            row
            for row in rows
            if row["group"] == group and biome(row["biome"]) == habitat
        ]
        unseen = [
            place
            for place in PLACES[habitat]
            if place[0] not in {row["name"] for row in local}
        ]
        if unseen:
            name, description = rng.choice(unseen)
            site = dict(
                name=name,
                description=description,
                biome=habitat,
                group=group,
                discoverer=str(actor.ID),
                discovered_moon=game.clan.age,
                discovered_tick=tick(game),
            )
            site["id"] = site_id(site)
            text = f"On a quiet walk, you discover {escape(name)}: {escape(description)}. You memorize the way back; this could be a secluded place to rest or meet someone you trust."
            kind = "Hideaway discovered"
            _remember(actor, site)
        else:
            site = rng.choice(local)
            text = f"You find your way back to {escape(site['name'])}: {escape(site['description'])}. The familiar hideaway gives you a quiet place to rest."
            kind = "Hideaway revisited"
        brook_record_life(
            [actor],
            game.clan.age,
            clan.name,
            kind,
            text,
            dict(site=deepcopy(site), ww_tick=tick(game), major_life_event=False),
            key=uid,
            recipients=[actor.ID],
            observers=[actor.ID],
        )
        event = factory(text, "alert", [actor.ID])
        event._ww_event_unknown_fields = {"ww_hideaway_receipt": uid}
        game.cur_events_list.insert(0, event)
        if shown is not None and signature is not None and signature not in shown:
            shown.append(signature)
        _saved(False)
        return True
    except BaseException:
        graph.restore()
        rng.setstate(stream)
        _saved(saved)
        raise


def validate_meeting(place, participants):
    validate(place)
    if (
        place.get("invited_by") not in participants
        or place.get("guest") not in participants
        or place["invited_by"] == place["guest"]
        or type(place.get("moon")) is not int
        or place["moon"] < place["discovered_moon"]
    ):
        raise ValueError("The saved hideaway invitation needs review.")
    if "meeting_tick" in place and (
        type(place["meeting_tick"]) is not int
        or place["meeting_tick"] // 4 != place["moon"]
    ):
        raise ValueError("The saved hideaway meeting date needs review.")
    return place


def meeting(first, second, game, owner, rng):

    people = (first, second)
    memories = [known(cat) for cat in people]
    if not any(memories):
        return None
    if any(not present(cat, owner, game) or cat.not_working() for cat in people):
        return None
    choices = []
    for (host, guest), remembered in zip(((first, second), (second, first)), memories):
        group = current_group(host, game.clan)
        for site in remembered:
            if site["group"] == group and site["discovered_moon"] <= game.clan.age:
                choices.append((host, guest, site))
    if not choices:
        return None
    host, guest, site = rng.choice(choices)
    place = dict(
        site,
        invited_by=str(host.ID),
        guest=str(guest.ID),
        moon=game.clan.age,
        meeting_tick=tick(game),
    )
    validate_meeting(place, [cat.ID for cat in people])
    return place


def share(place, first, second, game, owner):

    validate_meeting(place, [first.ID, second.ID])
    host, guest = (
        {cat.ID: cat for cat in (first, second)}[place["invited_by"]],
        {cat.ID: cat for cat in (first, second)}[place["guest"]],
    )
    if (
        any(
            owner.all_cats.get(cat.ID) is not cat
            or not present(cat, owner, game)
            or cat.not_working()
            for cat in (host, guest)
        )
        or current_group(host, game.clan) != place["group"]
        or place["moon"] != game.clan.age
        or place.get("meeting_tick", tick(game)) != tick(game)
        or not any(
            all(place.get(key) == value for key, value in site.items())
            for site in known(host)
        )
    ):
        raise ValueError("The hideaway invitation is no longer available.")
    learned = {
        key: deepcopy(value)
        for key, value in place.items()
        if key not in ("invited_by", "guest", "moon", "meeting_tick")
    }
    learned.update(learned_from=str(host.ID), learned_tick=tick(game))
    context = (
        f"meet at {escape(place['name'])}, {escape(place['description'])}. "
        f"{escape(str(host.name))} has invited {escape(str(guest.name))} along a quiet route away from camp"
    )
    graph = Graph()
    graph.object(guest.history)
    try:
        _remember(guest, learned)
        brook_record_life(
            [host, guest],
            game.clan.age,
            groups(game.clan)[place["group"]].name,
            "Hideaway shown",
            f"{host.name} shows {guest.name} the way to {place['name']}: {place['description']}.",
            dict(
                site=deepcopy(place),
                host=host.ID,
                guest=guest.ID,
                ww_tick=tick(game),
                private=True,
                major_life_event=False,
            ),
            key=f"hideaway_shown|{tick(game)}|{host.ID}|{guest.ID}|{site_id(place)}",
            recipients=[guest.ID],
            observers=[guest.ID],
        )
        return context
    except BaseException:
        graph.restore()
        raise


def remember_witness(place, witness, first, second, game, owner):

    validate_meeting(place, [first.ID, second.ID])
    if (
        owner.all_cats.get(witness.ID) is not witness
        or witness in (first, second)
        or current_group(witness, game.clan) != place["group"]
        or not present(witness, owner, game)
        or place.get("meeting_tick") != tick(game)
    ):
        raise ValueError("The hideaway witness is no longer present.")
    learned = {
        key: deepcopy(value)
        for key, value in place.items()
        if key not in ("invited_by", "guest", "moon", "meeting_tick", "learned_from")
    }
    learned.update(learned_method="witnessed meeting", learned_tick=tick(game))
    _remember(witness, learned)
