from copy import deepcopy
from functools import wraps
from html import escape, unescape
import re
import random

from .hearing_jurisdiction import case_group, current_group, disclosure_groups, member

KEY = "brook_murder_confessions"
EVENTS = {"gen_misc_murderreveal_any3": False, "gen_misc_murderreveal_any4": True}
KINDS = frozenset(("attack", "assault", "betrayal", "murder_attempt", "theft"))
DECEPTIVE = frozenset(("sneaky", "ambitious", "cold", "vengeful"))
INJURIES = "ww_caused_injuries"
THREAT = "{victim} threatened to drive them from the Clan during a private argument."


def _plain(text):
    return unescape(re.sub(r"<[^>]*>", "", text)).strip()


def _beginning(cat):
    value = cat.history.beginning
    if value is not None and not isinstance(value, dict):
        raise ValueError("The confession history needs review.")
    return value or {}


def record_injury(cat, responsible, injuries, text, source):

    if not source or not injuries:
        return
    clock = source.get("clock")
    if (
        source.get("kind") not in ("short_event", "patrol")
        or not isinstance(source.get("event"), str)
        or not isinstance(clock, list)
        or len(clock) != 2
        or clock[0] != "week"
        or type(clock[1]) is not int
        or clock[1] < 0
    ):
        return
    when = clock[1]
    key = f"caused-injury|{cat.ID}|{responsible.ID}|{when}|{source['event']}"
    beginning = _beginning(cat)
    rows = beginning.get(INJURIES, [])
    if not isinstance(rows, list):
        raise ValueError("The attributed injury history needs review.")
    if any(row.get("key") == key for row in rows):
        return
    narrative = _plain(str(text))
    if not narrative or re.search(
        r"(?<!\w)(?:m_c|r_c|p_l|s_c|app[1-6])(?!\w)", narrative
    ):
        narrative = f"{cat.name} suffered {', '.join(injuries)} after following {responsible.name}’s instructions."
    row = dict(
        schema=1,
        key=key,
        moon=when // 4,
        ww_tick=when,
        victim=str(cat.ID),
        responsible=str(responsible.ID),
        injuries=list(injuries),
        source=deepcopy(source),
        text=narrative,
    )
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning.setdefault(INJURIES, []).append(row)


def records(cat, current):
    rows = _beginning(cat).get(KEY, [])
    if not isinstance(rows, list):
        raise ValueError("The saved confession accounts need review.")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("The saved confession account needs review.")
        if row.get("schema") is None:
            continue
        group, key = row.get("clan_group"), row.get("crime_key")
        if (
            type(row.get("schema")) is not int
            or row["schema"] != 1
            or row.get("accused_id") != str(cat.ID)
            or not isinstance(group, str)
            or not group
            or not isinstance(key, str)
            or not key
            or (group, key) in seen
            or not isinstance(row.get("victim_id"), str)
            or row.get("verification")
            not in (
                "recorded_incident",
                "unverified_claim",
                "disproved",
                "no_grievance",
            )
            or type(row.get("fabricated")) is not bool
            or not isinstance(row.get("text"), str)
            or type(row.get("confession_moon")) is not int
            or not 0 <= row["confession_moon"] <= current
            or not isinstance(row.get("disclosures"), list)
        ):
            raise ValueError("The saved confession identity needs review.")
        seen.add((group, key))
        presentations = set()
        for entry in row["disclosures"]:
            if (
                not isinstance(entry, dict)
                or entry.get("event") not in EVENTS
                or type(entry.get("public")) is not bool
                or entry["public"] != EVENTS[entry["event"]]
                or not isinstance(entry.get("key"), str)
                or not entry["key"]
                or entry["key"] in presentations
                or not isinstance(entry.get("text"), str)
                or not entry["text"]
                or type(entry.get("moon")) is not int
                or not row["confession_moon"] <= entry["moon"] <= current
                or not isinstance(entry.get("witnesses"), list)
                or any(not isinstance(i, str) or not i for i in entry["witnesses"])
                or len(set(entry["witnesses"])) != len(entry["witnesses"])
                or str(cat.ID) not in entry["witnesses"]
            ):
                raise ValueError("The saved confession audience needs review.")
            presentations.add(entry["key"])
    return rows


def incident(cat, victim, crime):

    rows = _beginning(cat).get("brook_life_events", [])
    if not isinstance(rows, list):
        raise ValueError("The source incident history needs review.")
    facts = []
    for row in rows:
        if not isinstance(row, dict) or row.get("kind") not in KINDS:
            continue
        details, involved = row.get("details"), row.get("involved")
        if (
            not isinstance(details, dict)
            or not isinstance(involved, list)
            or not {str(cat.ID), str(victim.ID)} <= set(involved)
            or not isinstance(row.get("key"), str)
            or not row["key"]
            or type(row.get("moon")) is not int
            or not 0 <= row["moon"] <= crime["moon"]
            or not isinstance(row.get("text"), str)
            or not _plain(row["text"])
        ):
            continue
        aggressors = [
            details[k] for k in ("aggressor_id", "perpetrator_id") if k in details
        ]
        targets = [
            details[k]
            for k in ("victim_id", "target_id", "injured_id", "owner_id")
            if k in details
        ]
        if not aggressors or any(i != str(victim.ID) for i in aggressors):
            continue
        if targets and any(i != str(cat.ID) for i in targets):
            continue
        if not targets and set(involved) != {str(cat.ID), str(victim.ID)}:
            continue
        facts.append(
            dict(
                key=row["key"],
                moon=row["moon"],
                kind=row["kind"],
                text=_plain(row["text"]),
                involved=list(involved),
            )
        )
    injuries = _beginning(cat).get(INJURIES, [])
    if not isinstance(injuries, list):
        raise ValueError("The attributed injury history needs review.")
    for row in injuries:
        if (
            not isinstance(row, dict)
            or row.get("schema") != 1
            or row.get("victim") != str(cat.ID)
            or row.get("responsible") != str(victim.ID)
            or type(row.get("moon")) is not int
            or not 0 <= row["moon"] <= crime["moon"]
            or not isinstance(row.get("key"), str)
            or not row["key"]
            or not isinstance(row.get("injuries"), list)
            or not row["injuries"]
            or not isinstance(row.get("text"), str)
            or not _plain(row["text"])
        ):
            continue
        facts.append(
            dict(
                key=row["key"],
                moon=row["moon"],
                kind="attributed injury",
                text=_plain(row["text"]),
                involved=[str(cat.ID), str(victim.ID)],
            )
        )
    return max(facts, key=lambda row: (row["moon"], row["key"]), default=None)


def plan(event, owner, game, rng):
    if event.event_id not in EVENTS:
        return None
    cat, victim = event.main_cat, event.victim_cat
    if (
        cat is None
        or victim is None
        or cat is victim
        or owner.all_cats.get(str(cat.ID)) is not cat
        or owner.all_cats.get(str(victim.ID)) is not victim
    ):
        return None
    group = current_group(cat, game.clan)
    if group is None:
        return None
    witness = event.random_cat
    public = EVENTS[event.event_id]
    if not public and (
        witness is None
        or witness is cat
        or not member(witness, group)
        or owner.all_cats.get(str(witness.ID)) is not witness
    ):
        return None
    crimes = (cat.history.murder or {}).get("is_murderer", [])
    choices = [
        row
        for row in crimes
        if isinstance(row, dict)
        and row.get("victim") == str(victim.ID)
        and type(row.get("moon")) is int
        and 0 <= row["moon"] <= game.clan.age
    ]
    if not choices:
        return None
    crime = max(choices, key=lambda row: row["moon"])
    key = str(victim.ID) + ":" + str(crime["moon"])
    rows = records(cat, game.clan.age)
    prior = next(
        (
            r
            for r in rows
            if r.get("schema") == 1
            and r.get("crime_key") == key
            and r["clan_group"] == group
        ),
        None,
    )
    presentation = f"murder-confession|{cat.ID}|{key}|{group}|{event.event_id}"
    if not public:
        presentation += "|" + str(witness.ID)
    if prior and any(d["key"] == presentation for d in prior["disclosures"]):
        return None
    claim = deepcopy(prior) if prior else None
    if claim is None:
        older = next(
            (r for r in rows if r.get("schema") == 1 and r.get("crime_key") == key),
            None,
        )
        fact = incident(cat, victim, crime) if older is None else None
        fabricated = (
            older["fabricated"]
            if older
            else fact is None
            and str(cat.personality.trait).casefold() in DECEPTIVE
            and rng.random() < 0.35
        )
        claim = dict(
            schema=1,
            accused_id=str(cat.ID),
            victim_id=str(victim.ID),
            crime_key=key,
            clan_group=group,
            confession_moon=game.clan.age,
            fabricated=bool(fabricated),
            disclosures=[],
            verification=(
                "unverified_claim"
                if fabricated
                else "recorded_incident"
                if fact
                else "no_grievance"
            ),
            text=(
                fact["text"]
                if fact
                else THREAT.format(victim=victim.name)
                if fabricated
                else ""
            ),
        )
        if older:
            for field in ("text", "evidence_key", "evidence_moon", "source"):
                if field in older:
                    claim[field] = deepcopy(older[field])
            if not fabricated:
                claim["verification"] = older["verification"]
        elif fact:
            claim.update(
                evidence_key=fact["key"], evidence_moon=fact["moon"], source=fact
            )
    wording = (
        'm_c steps out in front of the Clan. “I killed mur_c.”'
        if public
        else '“What happened to mur_c?” r_c asks. m_c stares at the ground. '
        'Then, very quietly, “I killed mur_c.”'
    )
    if claim["verification"] == "recorded_incident":
        wording += (
            ' After a long breath, m_c explains why. '
            + escape(claim["text"])
            + f' “After that, what else could I do?” (Earlier incident, moon {claim["evidence_moon"]})'
        )
    elif claim["verification"] == "unverified_claim":
        if claim["text"] == THREAT.format(victim=victim.name):
            wording += ' After a pause, m_c adds, “We were alone. mur_c threatened to drive me out of the Clan.”'
        else:
            wording += " m_c recalls an argument. " + escape(claim["text"])
        wording += " So far, no one else has backed up that story."
    elif claim["verification"] == "disproved":
        wording += " m_c repeats the same accusation against mur_c, even though it’s already been proved false."
    else:
        wording += (
            " m_c gives no reason." if public else ' r_c leans closer. “Why?” m_c won’t answer.'
        )
    return claim, prior, presentation, wording, public, group


def public_accounts(cat, current, group):

    output = []
    for row in records(cat, current):
        if case_group(row) != group:
            continue
        if row.get("schema") is None:
            output.append(row)
            continue
        disclosed = [d for d in row["disclosures"] if d["public"]]
        if not disclosed:
            from .hearing_evidence import _entries

            keys = {d["key"] for d in row["disclosures"]}
            disclosed = [
                e
                for e in _entries(cat, current)
                if case_group(e) == group and e["source"]["key"] in keys
            ]
        if disclosed:
            output.append(row)
    return output


def council_account(claim):
    public = [d for d in claim.get("disclosures", []) if d["public"]]
    if not public:
        return {}
    last = public[-1]
    return dict(public_claim_key=last["key"], public_text=last["text"])


class _NoPublication(Exception):
    pass


def install(cls, game, owner):
    if cls.__dict__.get("_ww_murder_confessions", False):
        return
    native = cls.execute_event

    @wraps(native)
    def execute(self, other_clan=None, *, injury_residence=None):
        if self.event_id not in EVENTS:
            return native(self, other_clan, injury_residence=injury_residence)
        if (
            "murder_reveal" not in self.sub_type
            or ("clan_wide" in self.tags) != EVENTS[self.event_id]
        ):
            raise ValueError("The native confession audience contract changed.")
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )
        from .hearings import _changing
        from .object_graph import Graph
        from .life_events import brook_record_life
        from .clan_relations import groups

        saved = switch_get_value(Switch.saved_clan)
        graph = Graph()
        graph.object(self)
        template = self.text_template
        result = None
        try:
            with _changing(owner, game, rng=random):
                prepared = plan(self, owner, game, random)
                if prepared is None:
                    return None
                claim, prior, key, self.text_template, public, group = prepared
                if injury_residence is None and group != "1":
                    from .resident_injuries import Residence

                    injury_residence = Residence(game, owner, group, groups(game.clan))
                if injury_residence is not None and (
                    injury_residence.game is not game or injury_residence.group != group
                ):
                    raise _NoPublication()
                before = {id(event) for event in game.cur_events_list}
                result = native(self, other_clan, injury_residence=injury_residence)
                produced = [
                    event for event in game.cur_events_list if id(event) not in before
                ]
                if not produced:
                    raise _NoPublication()
                if len(produced) != 1:
                    raise ValueError("The confession publication needs review.")
                displayed = produced[0]
                if public and not any(
                    c.get("victim") == claim["victim_id"]
                    and c.get("moon") == int(claim["crime_key"].rpartition(":")[2])
                    and group in disclosure_groups(c.get("revealed") or {})
                    for c in self.main_cat.history.murder.get("is_murderer", [])
                ):
                    raise ValueError(
                        "The confession was not disclosed to its actual Clan."
                    )
                audience = (
                    [c for c in owner.all_cats.values() if member(c, group)]
                    if public
                    else [self.main_cat, self.random_cat]
                )
                ids = list(dict.fromkeys(str(c.ID) for c in audience))
                claim["disclosures"].append(
                    dict(
                        key=key,
                        event=self.event_id,
                        public=public,
                        moon=game.clan.age,
                        witnesses=ids,
                        text=_plain(displayed.text),
                    )
                )
                if self.main_cat.history.beginning is None:
                    self.main_cat.history.beginning = {}
                rows = self.main_cat.history.beginning.setdefault(KEY, [])
                if prior is None:
                    rows.append(claim)
                else:
                    prior.clear()
                    prior.update(claim)
                people = {
                    str(c.ID): c
                    for c in [self.main_cat, self.victim_cat, *audience]
                    if c is not None
                }
                for identifier in claim.get("source", {}).get("involved", []):
                    if identifier in owner.all_cats:
                        people[identifier] = owner.all_cats[identifier]
                        if identifier not in displayed.cats_involved:
                            displayed.cats_involved.append(identifier)

                details = dict(
                    accused=str(self.main_cat.ID),
                    victim=str(self.victim_cat.ID),
                    source_event=self.event_id,
                    clan_group=group,
                    account=key,
                    public=public,
                )
                brook_record_life(
                    list(people.values()),
                    game.clan.age,
                    groups(game.clan)[group].name,
                    "Murder confession",
                    _plain(displayed.text),
                    details,
                    key=key,
                    recipients=ids,
                    observers=ids,
                )
                displayed._ww_event_unknown_fields = {
                    **getattr(displayed, "_ww_event_unknown_fields", {}),
                    "murder_confession": key,
                }
                if current_group(game.clan.your_cat, game.clan) != group:
                    game.cur_events_list.remove(displayed)
                switch_set_value(Switch.saved_clan, False)
                return result
        except _NoPublication:
            graph.restore()
            switch_set_value(Switch.saved_clan, saved)
            return result
        except BaseException:
            graph.restore()
            switch_set_value(Switch.saved_clan, saved)
            raise
        finally:
            self.text_template = template

    cls.execute_event = execute
    cls._ww_murder_confessions = True
