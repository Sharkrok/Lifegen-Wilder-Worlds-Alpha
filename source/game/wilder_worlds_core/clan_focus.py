from copy import deepcopy
from hashlib import sha256
import json

from integration.quarter_moon.clock import Calendar
from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member, official
from .patrol_authority import command


KEY = "ww_clan_focus"
FIELD = "_ww_clan_focus"
CODES = (
    "business_as_usual",
    "hunting",
    "herb_gathering",
    "threaten_outsiders",
    "seek_outsiders",
    "rest_and_recover",
    "mentor_practice",
    "sabotage_other_clans",
    "aid_other_clans",
    "raid_other_clans",
    "hoarding",
)
TARGETED = frozenset(("sabotage_other_clans", "aid_other_clans", "raid_other_clans"))


class FocusError(ValueError):
    pass


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def _validated(raw):
    if (
        not isinstance(raw, dict)
        or raw.get("schema") != 1
        or type(raw["schema"]) is not int
        or not isinstance(raw.get("clans"), dict)
    ):
        raise FocusError(
            "The saved Clan priorities need review; their original record is preserved."
        )
    for group, row in raw["clans"].items():
        if (
            not isinstance(group, str)
            or not group
            or not isinstance(row, dict)
            or row.get("code") not in CODES
            or not isinstance(row.get("targets"), list)
            or any(
                not isinstance(value, str) or not value or value == group
                for value in row["targets"]
            )
            or len(set(row["targets"])) != len(row["targets"])
            or type(row.get("revision")) is not int
            or row["revision"] < 0
            or row.get("changed") is not None
            and (type(row["changed"]) is not int or row["changed"] < 0)
            or row.get("effect_tick") is not None
            and (type(row["effect_tick"]) is not int or row["effect_tick"] < 0)
            or row.get("effect_revision") is not None
            and (
                type(row["effect_revision"]) is not int
                or not 0 <= row["effect_revision"] <= row["revision"]
            )
            or row.get("issuer") is not None
            and not isinstance(row["issuer"], str)
            or row.get("office") not in (None, "leader", "deputy")
        ):
            raise FocusError(
                "A saved Clan priority needs review; its original record is preserved."
            )
    return deepcopy(raw)


def store(world):
    raw = getattr(world, FIELD, None)
    return dict(schema=1, clans={}) if raw is None else _validated(raw)


def restore(world, data):
    if KEY in data:
        setattr(world, FIELD, _validated(data[KEY]))


def save(world, data):
    if getattr(world, FIELD, None) is not None:
        data[KEY] = store(world)


def native_settings():
    from scripts.clan_package.settings.clan_settings import clan_settings

    return clan_settings


def read(game, group=None):
    group = current_group(game.clan.your_cat, game.clan) if group is None else group
    if group not in groups(game.clan):
        raise FocusError("Your current residence has no Clan priority.")
    value = store(game.clan)
    if group in value["clans"]:
        row = value["clans"][group]
        if row["changed"] is not None and row["changed"] > tick(game):
            raise FocusError(
                "The Clan priority has a future date; review the saved clock."
            )
        return row
    code = "business_as_usual"
    changed = None
    targets = []
    if group == FOUNDING_GROUP:
        settings = native_settings()
        code = next(
            (name for name in CODES if settings.get(name) is True), "business_as_usual"
        )
        moon = getattr(game.clan, "last_focus_change", None)
        if moon is not None:
            changed = min(tick(game), int(moon) * 4)
        names = getattr(game.clan, "clans_in_focus", ())
        targets = [
            key
            for key, clan in groups(game.clan).items()
            if key != group and clan.name in names
        ]
    return dict(
        code=code,
        targets=targets,
        changed=changed,
        issuer=None,
        office=None,
        revision=0,
        effect_tick=None,
        effect_revision=None,
    )


def setting(game, name, *, group=None):
    if name not in CODES:
        return native_settings().get(name)
    if group is None:
        group = current_group(game.clan.your_cat, game.clan)
    if group is None:
        return name == "business_as_usual"
    return read(game, group)["code"] == name


def for_cat(game, cat, name="rest_and_recover"):
    group = current_group(cat, game.clan)
    if (
        group is None
        or not cat.in_camp
        or cat.status.is_lost(group)
        or cat.status.is_exiled(group)
    ):
        return False
    from .services import optional_callback

    away = optional_callback(game, "native.camp.away_on_journey")
    return (away is None or not away(cat)) and setting(game, name, group=group)


def fingerprint(game, group=None):
    group = current_group(game.clan.your_cat, game.clan) if group is None else group
    raw = json.dumps(
        dict(group=group, tick=tick(game), row=read(game, group)),
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return sha256(raw).hexdigest()


def authority(owner, game, issuer=None):
    if issuer is None or issuer is game.clan.your_cat:
        return command(owner, game)
    group = current_group(game.clan.your_cat, game.clan)
    if (
        group is None
        or owner.all_cats.get(issuer.ID) is not issuer
        or current_group(issuer, game.clan) != group
    ):
        return None
    from .services import rank

    return next(
        (
            role
            for role in ("leader", "deputy")
            if rank(issuer) == role
            and official(owner, game.clan, group, role) is issuer
        ),
        None,
    )


def reason(owner, game, *, code=None, targets=None, issuer=None):
    role = authority(owner, game, issuer)
    if role is None:
        return "Only this Clan’s current leader or deputy can set its priority. You can review the choices and their effects."
    group = current_group(game.clan.your_cat, game.clan)
    row = read(game, group)
    spent = (
        row["effect_tick"] == tick(game)
        and row.get("effect_revision") == row["revision"]
    )
    if row["changed"] == tick(game) and not (
        role == "leader" and row["office"] == "deputy" and not spent
    ):
        return "The Clan’s priority has already been set this week. It can be changed after the next week skip."
    if code is not None and code not in CODES:
        return "Choose an available Clan priority."
    if (
        code in ("hunting", "hoarding", "raid_other_clans")
        and getattr(game.clan, "freshkill_pile", None) is None
    ):
        return "This priority needs the Clan food supply mechanic to be enabled."
    if code in ("herb_gathering", "hoarding"):
        if not any(
            member(cat, group)
            and not cat.not_working()
            and cat.status.rank.is_any_medicine_rank()
            for cat in owner.all_cats.values()
        ):
            return "This priority needs a working medicine cat in this Clan."
    if code in ("sabotage_other_clans", "aid_other_clans"):
        if not any(
            member(cat, group)
            and not cat.not_working()
            and cat.status.rank.is_any_mediator_rank()
            for cat in owner.all_cats.values()
        ):
            return "This priority needs a working mediator in this Clan."
    if code in TARGETED and targets is not None:
        if (
            not targets
            or len(set(targets)) != len(targets)
            or any(key == group or key not in groups(game.clan) for key in targets)
        ):
            return "Choose at least one other current Clan."
    return ""


def commit(owner, game, code, targets, expected, *, issuer=None, reaffirm=False):
    if type(reaffirm) is not bool:
        raise FocusError("The priority confirmation needs review.")
    issuer = game.clan.your_cat if issuer is None else issuer
    group = current_group(game.clan.your_cat, game.clan)
    if group is None or expected != fingerprint(game, group):
        raise FocusError(
            "The Clan priority changed. Review it before issuing an order."
        )
    targets = list(targets) if code in TARGETED else []
    previous = read(game, group)
    same = previous["code"] == code and previous["targets"] == targets
    error = (
        reason(owner, game, issuer=issuer)
        if same and reaffirm
        else reason(owner, game, code=code, targets=targets, issuer=issuer)
    )
    if error:
        raise FocusError(error)
    if same and not reaffirm:
        return False
    row = dict(
        previous,
        code=code,
        targets=targets,
        changed=tick(game),
        issuer=issuer.ID,
        office=authority(owner, game, issuer),
        revision=previous["revision"] + 1,
    )
    if (
        same
        and previous["effect_tick"] == tick(game)
        and previous["effect_revision"] == previous["revision"]
    ):
        row["effect_revision"] = row["revision"]
    data = store(game.clan)
    data["clans"][group] = row

    settings = native_settings() if group == FOUNDING_GROUP else None
    setattr(game.clan, FIELD, data)
    if settings is not None:
        settings.update({name: name == code for name in CODES})
        game.clan.last_focus_change = game.clan.age
        game.clan.clans_in_focus = [groups(game.clan)[key].name for key in targets]
    return True


def reputation(game, group):
    from .resident_den_outsiders import reputation as current

    return current(game.clan, group)


def change_reputation(game, group, amount):
    from .resident_den_outsiders import adjust_reputation

    if group == FOUNDING_GROUP:
        game.clan.reputation = max(0, min(100, int(game.clan.reputation + amount)))
    else:
        adjust_reputation(game.clan, group, amount)
