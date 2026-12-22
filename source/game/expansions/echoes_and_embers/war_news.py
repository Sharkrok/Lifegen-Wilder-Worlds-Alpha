from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups

CAPABILITY = "echoes-and-embers.public-war-facts"
PUBLIC = (
    "dark_forest_mobilization",
    "dark_forest_war_warning",
    "dark_forest_campaign_aborted",
    "dark_forest_battle",
)


def _rows(owner, game):
    registered = groups(game.clan)
    rows = {}
    consequences = {}
    for cat in owner.all_cats_list:
        for row in (cat.history.beginning or {}).get("brook_life_events", ()):
            kind = row.get("kind")
            if kind in ("dark_forest_mobilization", "dark_forest_campaign_aborted"):
                continue
            if kind not in (
                *PUBLIC,
                "dark_forest_overthrow",
                "dark_forest_battle_death",
            ):
                continue
            moon, data = row.get("moon"), row.get("details", {})
            if type(moon) is not int or not 0 <= moon <= game.clan.age:
                continue
            group = data.get("target_group", FOUNDING_GROUP)
            if group not in registered:
                continue
            if kind in PUBLIC:
                rows.setdefault(group, {})[(moon, kind)] = row
            else:
                consequences.setdefault((group, moon), {})[row["key"]] = row
    return rows, consequences


def _key(group, row):
    return "dark-war|" + group + "|" + str(row["moon"]) + "|" + row["kind"]


def _battle(owner, label, row, consequences):
    data = row["details"]
    names = {p["id"]: p["name"] for p in row.get("participants", ())}

    def name(ident):
        cat = owner.all_cats.get(ident)
        return names.get(ident) or (str(cat.name) if cat is not None else None)

    ids = []
    text = f"In Moon {row['moon']}, "
    if data["outcome"] == "dark_forest":
        text += f"a Dark Forest attack overthrew the leadership of {label}."
        leader, deputy = data.get("new_leader_id"), data.get("new_deputy_id")
        if name(leader) and name(deputy):
            text += f" {name(leader)} seized the leadership and appointed {name(deputy)} as deputy."
        ids.extend(
            i
            for i in (
                leader,
                deputy,
                data.get("former_leader_id"),
                data.get("former_deputy_id"),
            )
            if i
        )
        former = {data.get("former_leader_id"), data.get("former_deputy_id")}
        for event in consequences:
            victim = next(iter(event.get("involved", ())), None)
            if victim not in former or not name(victim):
                continue
            if event["kind"] == "dark_forest_battle_death":
                text += f" {name(victim)} was killed during the attack."
            else:
                outcome = event["details"]["outcome"]
                ending = {
                    "exiled": "was severely injured and exiled",
                    "blinded": "was blinded and forced to retire as an elder",
                    "demoted": "was stripped of office and demoted to the rank of warrior",
                }.get(outcome)
                if ending:
                    text += f" {name(victim)} {ending}."
    else:
        text += f"{label} repelled a Dark Forest attack."
        punishments = data.get("punishments", ())
        outcomes = (
            ("killed", "killed"),
            ("severely_injured_exiled", "exiled"),
            ("severely_injured_shunned", "shunned"),
        )
        parts = []
        for outcome, verb in outcomes:
            count = sum(p["outcome"] == outcome for p in punishments)
            if count:
                parts.append(f"{count} {'was' if count == 1 else 'were'} {verb}")
        if parts:
            text += (
                " Among the Clanmates who fought for the attackers, "
                + ", ".join(parts)
                + "."
            )
        ids.extend(p["id"] for p in punishments)
    if data.get("injured_living_ids"):
        wounded = set(data["injured_living_ids"])
        both = wounded.intersection(data["attacker_ids"]) and wounded.intersection(
            data["defender_ids"]
        )
        text += (
            " Cats were wounded on both sides."
            if both
            else " Cats were wounded in the fighting."
        )
    if data.get("starclan_participant_ids"):
        text += " StarClan spirits came to the defenders' aid."
    return text, list(dict.fromkeys(ids))


def collect(owner, game, facts, announced):

    events, consequences = _rows(owner, game)
    registered = groups(game.clan)
    for group, notices in events.items():
        row = max(notices.values(), key=lambda r: (r["moon"], PUBLIC.index(r["kind"])))
        key = _key(group, row)
        if key not in announced:
            clan = registered[group]
            label = str(getattr(clan, "displayname", None) or clan.name)
            if not label.endswith("Clan"):
                label += "Clan"
            kind = row["kind"]
            if kind == "dark_forest_battle":
                text, ids = _battle(
                    owner,
                    label,
                    row,
                    consequences.get((group, row["moon"]), {}).values(),
                )
                if row["details"]["outcome"] == "dark_forest":
                    office_ids = set(ids)
                    facts[:] = [
                        f
                        for f in facts
                        if not (
                            f["group"] == group
                            and f["key"].startswith("rank|")
                            and office_ids.intersection(f.get("ids", ()))
                        )
                    ]
            elif kind == "dark_forest_campaign_aborted":
                text, ids = (
                    f"The Dark Forest force threatening {label} dispersed before battle.",
                    [],
                )
            else:
                text, ids = (
                    f"{label} warns that a Dark Forest force is preparing an attack against the Clan.",
                    [],
                )
            facts.append(
                dict(group=group, text=text, key=key, ids=ids, moon=row["moon"])
            )

        announced.extend(
            k for r in notices.values() if (k := _key(group, r)) not in announced
        )
    from .intrigue_news import collect as intrigue_facts
    from .vengeance_secrecy import filter_facts

    return filter_facts(owner, game, intrigue_facts(owner, game, facts, announced))
