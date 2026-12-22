"""A former Clanmate can ask the leader to meet at the border."""

from copy import deepcopy
from dataclasses import dataclass

from . import border_exiles, hearings, kit_care
from .affectionate_gifts import public_parents
from .border_kits import ARRIVAL
from .hearing_decisions import review_heard
from .hearing_evidence import POLICY
from .hearing_jurisdiction import FOUNDING_GROUP, case_group, current_group, member, shunned
from .patrol_authority import command
from .services import history_beginning, optional_callback, rank
from .sneaking import present


KEY = "ww_home_petitions"


@dataclass(frozen=True)
class Petition:
    cat: object
    sponsor: object
    leader: object
    group: str
    episode: str
    tick: int
    kits: tuple
    trial: tuple
    stage: str
    due: int

    def choices(self):
        if self.stage == "asked":
            return ("meet",)
        if self.stage == "heard" and not self.trial:
            return ("welcome", "wait", "decline")
        if self.stage == "heard":
            return ("wait", "decline")
        if self.tick >= self.due:
            return ("welcome", "decline")
        return ("decline",)


def note_exile(status, game):
    if getattr(game, "clan", None) is not None:
        status.group_history[-1]["ww_exiled_at"] = hearings._tick(game)


def _ready(cat, now):
    # Older saves have no reliable departure date for a loner.
    departure = cat.status.group_history[-1].get("ww_exiled_at")
    return departure is None or type(departure) is int and 0 <= departure <= now - 4


def _episode(cat, group):
    log = cat.status.group_history
    if (len(log) >= 2 and log[-2]["group"] == group and log[-1]["group"] is None
            and rank(cat) == "loner" and cat.status.is_exiled(group)):
        return str(len(log))
    return None


def _trial(cat, group, now):
    case = hearings.read(cat, now)
    crimes = hearings.public_crimes(cat, require_shunned=False, group=group)
    if not case and not crimes:
        return ()
    if not case or not crimes or case_group(case) != group:
        return None
    if (case.get("decision") != "exile" or case["stage"] != "resolved"
            or case.get("post_exile_choice") != "remain_outside"
            or case.get("evidence_policy") != POLICY
            or type(case.get("decision_moon")) is not int
            or not case["opened_moon"] <= case["decision_moon"] < now
            or case["crime_key"] != hearings._crime_key(
                cat, now, require_shunned=False, group=group)):
        return None
    review_heard(case)
    if ("probation" not in case["allowed"]
            or case["rehabilitation_moons"] != (12 if len(crimes) == 1 else 24)):
        return None
    return case["crime_key"], case["decision_moon"], case["rehabilitation_moons"]


def _family(cat, owner, group, away):
    kits = []
    for kit in owner.all_cats.values():
        if kit.dead or kit.faded or not 0 <= kit.moons < 6 or not kit.status.is_outsider:
            continue
        public = public_parents(kit)
        weeks = kit_care.read(kit)
        carer = weeks[-1]["carer"] if weeks and kit.moons < 3 else None
        if cat.ID not in public and cat.ID not in (kit.parent1, kit.parent2, carer):
            continue
        if (cat.ID not in public or carer not in (None, cat.ID)
                or kit.status.group_ID is not None or kit.status.is_exiled()
                or kit.status.is_lost(group) or not kit_care.capable(cat)
                or not border_exiles.present(kit, group, owner, away)
                or ARRIVAL in (kit.history.beginning or {})):
            return None
        kits.append(kit)
    return tuple(sorted(kits, key=lambda c: c.ID))


def automatic(cat, owner, game):
    """A random vote must never replace a player's answer or a council sentence."""
    home = FOUNDING_GROUP
    if command(owner, game) == "leader" and current_group(game.clan.your_cat, game.clan) == home:
        return False
    try:
        if not isinstance(cat.history.beginning or {}, dict):
            return False
        episode = _episode(cat, home)
        return bool(
            episode and _ready(cat, hearings._tick(game)) and cat.moons >= 12 and cat.status.is_near(home)
            and episode not in (cat.history.beginning or {}).get(KEY, {})
            and _trial(cat, home, game.clan.age) == ()
            and _family(cat, owner, home, optional_callback(game, "native.camp.away_on_journey")) == ()
        )
    except ValueError:
        return False


def _sponsor(cat, leader, group, owner, game, previous):
    friends = []
    for friend in owner.all_cats.values():
        if friend is leader or friend is cat or (previous and friend.ID != previous):
            continue
        link = friend.relationships.get(cat.ID)
        if (link and link.trust >= 20 and link.like >= 10 and friend.moons >= 12
                and rank(friend) in ("warrior", "deputy", "medicine cat", "elder")
                and member(friend, group) and not shunned(friend, group)
                and present(friend, owner, game) and not friend.not_working()):
            friends.append((link.trust, link.like, friend.ID, friend))
    return max(friends)[-1] if friends else None


def petitions(owner, game):
    leader = game.clan.your_cat
    group = current_group(leader, game.clan)
    if (command(owner, game) != "leader" or not present(leader, owner, game)
            or shunned(leader, group) or leader.not_working()):
        return []
    now = hearings._tick(game)
    away = optional_callback(game, "native.camp.away_on_journey")
    rows = []
    for cat in owner.all_cats.values():
        if (cat is leader or cat.dead or cat.faded or cat.moons < 12
                or not cat.status.is_outsider or not border_exiles.present(cat, group, owner, away)):
            continue
        episode = _episode(cat, group)
        if not episode or not _ready(cat, now) or str(cat.status.group_history[-2]["rank"]) not in (
                "warrior", "elder", "deputy", "leader"):
            continue
        if not isinstance(cat.history.beginning or {}, dict):
            continue
        saved = (cat.history.beginning or {}).get(KEY, {})
        if not isinstance(saved, dict):
            continue
        row = saved.get(episode, {})
        if not isinstance(row, dict):
            continue
        stage = row.get("stage", "asked")
        if episode in saved and (
            stage not in ("heard", "waiting") or row.get("group") != group
            or not isinstance(row.get("sponsor"), str) or not row["sponsor"]
            or not isinstance(row.get("heard_by"), str) or not row["heard_by"]
            or type(row.get("tick")) is not int or type(row.get("heard_at")) is not int
            or not 0 <= row["heard_at"] <= row["tick"] <= now
        ):
            continue
        try:
            trial = _trial(cat, group, game.clan.age)
            if trial is None or (row and row.get("trial") != list(trial)):
                continue
            sponsor = _sponsor(cat, leader, group, owner, game, row.get("sponsor"))
            if not sponsor:
                continue
            kits = _family(cat, owner, group, away)
        except ValueError:
            continue
        if kits is not None:
            due = row["tick"] + 4 if stage == "waiting" else 0
            rows.append(Petition(cat, sponsor, leader, group, episode, now, kits, trial, stage, due))
    return rows


def _admit(request, owner, world):
    parent, home = request.cat, request.group
    for cat in (parent, *request.kits):
        cat.status.add_to_group(home, age=cat.age)
        allowed = ("warrior", "elder") if cat is parent else ("newborn", "kitten")
        if current_group(cat, world) != home or rank(cat) not in allowed:
            raise ValueError("The family couldn't settle in camp together.")
        cat.in_camp = True
        world.add_cat(cat)
        if home == FOUNDING_GROUP:
            owner.outside_cats.pop(cat.ID, None)
        else:
            owner.outside_cats[cat.ID] = cat
        if cat is not parent:
            history_beginning(cat)[ARRIVAL] = dict(
                origin=home, group=home, moon=world.age, members=[k.ID for k in request.kits],
                carer=parent.ID, raising=True,
            )
    if hasattr(owner, "_living_clan_cache"):
        owner._living_clan_cache = None
        owner._living_clan_cache_len = -1


def answer(request, choice, owner, game, event_factory):
    if request not in petitions(owner, game) or choice not in request.choices():
        raise ValueError("Something changed at the border. Check the request again.")
    cat, sponsor, world = request.cat, request.sponsor, game.clan
    with hearings._changing(owner, game):
        saved = history_beginning(cat).setdefault(KEY, {})
        row = saved.setdefault(request.episode, dict(
            group=request.group, sponsor=sponsor.ID, trial=list(request.trial),
            heard_by=request.leader.ID, heard_at=request.tick,
        ))
        row["tick"] = request.tick
        if choice == "meet":
            row["stage"] = "heard"
            return "The three of you meet at the border."
        if choice == "wait":
            row["stage"] = "waiting"
            return f"{sponsor.name} agrees to check on {cat.name} for a moon."
        row.update(stage=choice, decided_by=request.leader.ID, kits=[k.ID for k in request.kits])
        if choice == "decline":
            return f"{cat.name} turns away. {sponsor.name} walks alongside for a little while."
        if request.trial:
            case = hearings.read(cat, world.age)
            row["sentence"] = deepcopy(case)
            case.update(
                decision="probation", decision_moon=world.age, probation_status="active",
                probation_served=0, probation_last_moon=world.age,
                probation_until=world.age + request.trial[2],
            )
        _admit(request, owner, world)
        family = " and the kits" if request.kits else ""
        text = f"{sponsor.name} leads {cat.name}{family} back into camp. You've welcomed them home."
        if request.trial:
            text += f" The council's terms still stand. {cat.name} will spend {request.trial[2]} moons on probation."
        hearings._emit(text, [cat, sponsor, request.leader, *request.kits], game, event_factory)
        return text
