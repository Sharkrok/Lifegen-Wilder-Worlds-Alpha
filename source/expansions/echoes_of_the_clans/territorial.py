from html import unescape


LEADER_ATTACKS = frozenset(
    (identifier, "f4f8b863d84b6942f21cdfe9c8fa2b50f0444a0b73bc17a7bb38a8f0e8ac591e")
    for identifier in (
        "gen_bord_solo_allies1",
        "fst_bord_solohostile1",
        "pln_bord_solohostile1",
        "mtn_bord_solohostile1",
        "bch_bord_solohostile1",
    )
)


def public_outcome(row):

    if (row.get("patrol_id"), row.get("source_contract")) in LEADER_ATTACKS:
        return (
            "A border greeting ended in an attack by the neighboring Clan's leader. "
            "The returning patrol warned the Clan."
        )
    if "public_outcome" in row and (
        row.get("patrol_id"),
        row.get("source_contract"),
    ) == (
        "fst_bord_redvixen1",
        "1c0aa04e10f3b7402e58ec6c4d1f1a9205208bc532efff4b7832835629889fd8",
    ):
        return (
            "A red vixen attacked the patrol while defending her young. "
            "Returning cats brought back a warning."
        )
    return row.get("public_outcome", row["outcome"])


def significant(row):
    import re

    if not row.get("public", True):
        return False
    if row.get("reportable") is True:
        return True
    effects = row.get("effects", {})
    if any(effects.get(key) for key in ("dead_cats", "lost_cats", "new_cat", "injury")):
        return True

    if row.get("threats"):
        return True
    return bool(
        re.search(
            r"\b(flood(?:ed|ing)?|wildfire|forest fire|avalanche|landslide|rockfall|drought|shortage|scarcity|starvation|trespass(?:er|ers|ed|ing)?|stolen|encroach\w*|border dispute|poison(?:ed|ing)?|rescued|missing)\b",
            row.get("outcome", ""),
            re.I,
        )
    )


def ambient(game, state, moon, rng):
    return []


def facts(owner, game, state, moon, native, text_adjust=None):
    import math

    previous_groups = {
        str(ident): str(row.get("group", ""))
        for ident, row in state.get("fact_snapshot", {}).items()
    }
    previous_snapshot = state.get("fact_snapshot", {})
    facts = native(owner, game, state, moon)
    cases = {}
    for identifier, current in state.get("fact_snapshot", {}).items():
        prior = previous_snapshot.get(identifier)
        if (
            not prior
            or current.get("dead")
            or prior.get("dead")
            or prior.get("group") != current.get("group")
        ):
            continue
        for illness in set(current.get("illnesses", [])) - set(
            prior.get("illnesses", [])
        ):
            cases.setdefault((str(current["group"]), illness), set()).add(
                str(identifier)
            )
    for fact in facts:
        key = fact.get("key", "")
        if key.startswith("ill|"):
            bits = key.split("|")
            if len(bits) >= 4:
                cases.setdefault((str(fact["group"]), bits[2]), set()).update(
                    map(str, fact.get("ids", []))
                )
    facts = [
        f
        for f in facts
        if not f.get("key", "").startswith(("ill|", "recovered|", "outbreak|"))
    ]
    for (group, illness), ids in cases.items():
        population = sum(
            (
                not c.dead and str(c.status.group_ID) == group
                for c in owner.all_cats_list
            )
        )
        if len(ids) >= max(3, math.ceil(population * 0.2)):
            facts.append(
                {
                    "group": group,
                    "text": str(len(ids))
                    + " cats developed "
                    + illness
                    + " this moon; the Clan warns that illness is spreading.",
                    "key": "outbreak|" + group + "|" + illness + "|" + str(moon),
                    "ids": sorted(ids),
                    "moon": moon,
                }
            )
    import re

    seen = set()
    for event in game.cur_events_list:
        from .private_lives import is_notice

        if (
            is_notice(event)
            or getattr(event, "_brook_private_news", False)
            or getattr(event, "_ww_private_death_delivery", None)
        ):
            continue
        text = re.sub("<[^>]*>", "", str(event.text))
        text = unescape(text)
        if "m_c" in text or "{PRONOUN/" in text:
            if text_adjust is None:
                continue
            involved = [
                owner.fetch_cat(str(i))
                for i in getattr(event, "cats_involved", []) or []
            ]
            main = next((cat for cat in involved if cat), None)
            if main is None:
                continue
            text = text_adjust(owner, text, main_cat=main, clan=game.clan)
            if "m_c" in text or "{PRONOUN/" in text:
                continue
        if re.search(r"\b(secret|private|hidden|affair)\b", text, re.I):
            continue
        if not re.search(
            "\\b(dogs?|fox(?:es)?|badgers?|wolves|wolf|coyotes?|cougars?|bears?|snakes?|adders?)\\b",
            text,
            re.I,
        ):
            continue
        if not re.search(
            "\\b(killed|died|mauled|bitten|injured|wounded|torn|bleeding)\\b",
            text,
            re.I,
        ):
            continue
        if re.search(
            "\\b(dream|imagined|story|would|could|might|dark forest)\\b", text, re.I
        ):
            continue
        for ident in getattr(event, "cats_involved", []) or []:
            cat = owner.fetch_cat(str(ident))
            if not cat or not (cat.dead or cat.injuries):
                continue
            group = str(cat.status.group_ID)
            if cat.dead:
                group = previous_groups.get(str(cat.ID), "")
            if group not in {
                str(c.status.group_ID) for c in owner.all_cats_list if not c.dead
            }:
                continue
            key = (group, text)
            if key in seen:
                continue
            seen.add(key)
            facts.append(
                {
                    "group": group,
                    "text": text
                    + " The Clan warns neighboring patrols about this predator attack.",
                    "key": "predator_attack|" + str(ident) + "|" + str(moon),
                    "ids": [str(ident)],
                    "moon": moon,
                }
            )
    announced = state.setdefault("announced_facts", [])
    prior_keys = set(announced)
    result = []
    for row in facts:
        if row.get("key", "").startswith(("predator_attack|", "outbreak|")):
            if row["key"] in prior_keys:
                continue
            if row["key"] not in announced:
                announced.append(row["key"])
        result.append(row)
    return result


def patrol_news(game, moon, *, attendance=None, labels=None):
    import html

    news = []
    for row, speaker in _patrol_rows(game, moon, attendance, labels):
        cats = ", ".join(cat["name"] for cat in row["participants"])
        warning = " ".join(
            t["species"].capitalize() + ": " + t["status"] + "." for t in row["threats"]
        )
        date = f"{row['season']}, moon {row['moon']}"
        if type(row.get("week")) is int:
            date += f", week {row['week'] + 1}"
        news.append(
            html.escape(
                f"{speaker} reports from {row['territory']} ({date}): Patrol — {cats}. {public_outcome(row)} {warning}"
            )
        )
    return news


def mark_reported(game, moon, *, attendance=None, labels=None):
    for row, _speaker in _patrol_rows(game, moon, attendance, labels):
        row["reported_at"] = moon


def _patrol_rows(game, moon, attendance, labels):
    state = (game.clan.your_cat.history.beginning or {}).get("brook_gatherings", {})
    for row in state.get("patrol_reports", []):
        if (
            row.get("reported_at") is not None
            or row["moon"] > moon
            or not significant(row)
        ):
            continue
        if attendance is not None:
            group = row.get("group")
            if group is None:
                clan = row.get("clan", "").removesuffix("Clan")
                matches = [
                    key
                    for key, name in (labels or {}).items()
                    if str(name).removesuffix("Clan") == clan
                ]
                group = matches[0] if len(matches) == 1 else None
            delegates = attendance.get(group, ())
            if not delegates:
                continue
            speaker = next(
                (
                    cat["name"]
                    for rank in ("leader", "deputy")
                    for cat in delegates
                    if cat["role"] == rank
                ),
                str((labels or {}).get(group, row["clan"])) + " delegates",
            )
        else:
            from wilder_worlds_core.hearing_jurisdiction import shunned

            leader = getattr(game.clan, "leader", None)
            if leader is not None and (
                leader.dead or shunned(leader, str(leader.status.group_ID))
            ):
                leader = getattr(game.clan, "deputy", None)
            speaker = (
                str(leader.name)
                if leader is not None and not leader.dead
                else str(game.clan.name) + "Clan delegates"
            )
        yield row, speaker
