from wilder_worlds_core.clan_foundation import calendar_moon
from html import unescape
from wilder_worlds_core import border_accounts
from wilder_worlds_core.patrol_evidence import PRIVATE_VISITS
from .patrol_report_content import ROUTINE_ENDINGS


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

    if (
        not row.get("public", True)
        or row.get("patrol_id") in PRIVATE_VISITS
        or border_accounts.private(row)
    ):
        return False
    if row.get("reportable") is True:
        return True
    effects = row.get("effects", {})
    if any(effects.get(key) for key in ("dead_cats", "lost_cats", "new_cat", "injury")):
        return True

    if row.get("threats"):
        return True
    if (row.get("patrol_id"), row.get("source_contract")) in ROUTINE_ENDINGS:
        return False
    return bool(
        re.search(
            r"\b(flood(?:ed|ing)?|wildfire|forest fire|avalanche|landslide|rockfall|drought|shortage|scarcity|starvation|trespass(?:er|ers|ed|ing)?|stolen|encroach\w*|border dispute|poison(?:ed|ing)?|rescued|missing)\b",
            row.get("outcome", ""),
            re.I,
        )
    )


def _latest_threats(state, moon, group=None):
    # A territory can have more than one fox. Use the latest public report
    # to decide what to ask about, without rewriting an earlier encounter.
    latest = {}
    for patrol in state.get("patrol_reports", ()):
        stamp = patrol.get("reported_at")
        if (
            stamp is None or stamp > moon or not patrol.get("threats")
            or (group is not None and patrol.get("group") != group)
            or not patrol.get("public") or patrol.get("patrol_id") in PRIVATE_VISITS
            or border_accounts.private(patrol)
        ):
            continue
        week = patrol.get("week")
        date = (patrol["moon"], week if type(week) is int else -1)
        for threat in patrol["threats"]:
            species = threat["species"]
            site = (patrol.get("group") or patrol["clan"], patrol["territory"], species)
            key = patrol["id"] + "|" + species
            # Two reports from the same week have no known order. Keep
            # a warning if either patrol left a predator at large.
            unresolved = threat["status"] != "confirmed eliminated"
            latest[site] = max(latest.get(site, ()), (date, unresolved, stamp, key))
    return latest


def share_warnings(state, report):
    if sum(bool(rows) for rows in report["attendance"].values()) < 2:
        return ""
    moon = report["moon"]
    agreements = state.setdefault("agreements", [])
    known = {row["key"] for row in agreements}
    sites = []
    for (_, site, species), (_, unresolved, stamp, key) in _latest_threats(state, moon).items():
        if not unresolved or stamp != moon or key in known:
            continue
        agreements.append(
            dict(
                key=key, species=species, territory=site,
                since=moon, until=moon + 3, groups=list(report["labels"]),
            )
        )
        sites.append((site, species))
    if not sites:
        return ""
    if len(sites) == 1:
        from html import escape

        site, animal = sites[0]
        return (
            "The Clans agree to share any new signs of "
            f"{escape(animal)} activity around {escape(site)}."
        )
    return "The Clans agree to share any new signs of these predators."


def border_warnings(state, group, moon):
    active = {
        a["key"]: a for a in state.get("agreements", ())
        if a["since"] <= moon <= a["until"]
    }
    if not active:
        return
    latest = _latest_threats(state, moon, group)
    for _, unresolved, _, key in sorted(latest.values(), reverse=True):
        if unresolved and key in active:
            yield active[key]


def ambient(game, state, moon, rng):
    return []


def public_event(event):
    from .private_lives import is_notice

    # The patrol journal checks who returned and what they could tell the Clan.
    # Reading the same story from the feed would skip those checks.
    fields = getattr(event, "_ww_event_unknown_fields", {}) or {}
    return not (
        is_notice(event)
        or getattr(event, "_brook_private_news", False)
        or getattr(event, "_ww_private_death_delivery", None)
        or getattr(event, "_ww_hub_report_uid", None)
        or "ww_hideaway_receipt" in fields
        or "ww_weekly_activity" in fields
        or "patrol" in (getattr(event, "types", None) or ())
    )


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
                    "text": f"{len(ids)} cats have come down with {illness} since the last Gathering.",
                    "key": "outbreak|" + group + "|" + illness + "|" + str(moon),
                    "ids": sorted(ids),
                    "moon": moon,
                }
            )
    import re

    seen = set()
    for event in game.cur_events_list:
        if not public_event(event):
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


def _harvest(row):
    if "public_outcome" in row:
        return ""
    result = row.get("effects", {}).get("gathered", {})
    lines = []
    if "prey" in result:
        count = result["prey"]
        unit = "piece" if count == 1 else "pieces"
        lines.append(f"The patrol added {count:g} {unit} of prey to the fresh-kill pile.")
    if "herbs" in result:
        plants = [
            name.replace("_", " ") for name in sorted(result["herbs"])
        ]
        names = plants[0] if len(plants) == 1 else ", ".join(plants[:-1]) + " and " + plants[-1]
        lines.append(f"The patrol brought back {names}.")
    return "".join(" " + line for line in lines)


def patrol_account(row, clan=None):
    cats = ", ".join(cat["name"] for cat in row["participants"])
    warning = " ".join(
        t["species"].capitalize() + ": " + t["status"] + "." for t in row["threats"]
    )
    date = f"{row['season']}, moon {calendar_moon(clan, row['moon'])}"
    if type(row.get("week")) is int:
        date += f", week {row['week'] + 1}"
    return f"from {row['territory']} ({date}): Patrol — {cats}. {public_outcome(row)}{_harvest(row)} {warning}"


def _line(row, speaker, clan=None):
    from html import escape

    return escape(f"{speaker} reports {patrol_account(row, clan)}")


def patrol_news(game, moon, *, attendance=None, labels=None):
    return [
        _line(row, speaker, game.clan)
        for row, speaker, _ in _patrol_rows(game, moon, attendance, labels)
    ]


def mark_reported(game, moon, *, attendance=None, labels=None):
    for row, _, _ in _patrol_rows(game, moon, attendance, labels):
        row["reported_at"] = moon


INLINE_PATROLS = 2
INLINE_CHARACTERS = 260


def patrol_digest(game, report):
    """Return the short Events text and any accounts behind the reports button."""
    lines = published_patrols(game, report)
    answered = {
        note["id"] for note in report.get("agenda_updates", ())
        if note.get("status") == "received" and "id" in note
    }
    if answered:
        # A routine patrol can answer a question without making Clan news.
        # Include only the account shared at this meeting, once per patrol.
        from .patrol_agendas import KEY, _matches
        from .state import KEY as gatherings

        book = game.clan.your_cat.history.beginning[gatherings]
        patrols = {row["id"]: row for row in book.get("patrol_reports", ())}
        for plan in book.get(KEY, ()):
            if plan["id"] not in answered or plan["status"] != "received":
                continue
            receipt = plan["receipt"]
            patrol = patrols.get(receipt["patrol"])
            if (
                receipt["gathering"] != report["id"]
                or not patrol
                or patrol["id"] in lines
                or border_accounts.private(patrol)
                or not _matches(plan, patrol)
                or not any(
                    patrol_account(patrol, clan).rstrip() in receipt["text"]
                    for clan in (game.clan, None)
                )
            ):
                continue
            speaker = next(
                (cat["name"] for cat in report["attendance"][plan["group"]]
                 if cat["id"] == receipt["speaker"]), None
            )
            if speaker:
                lines[patrol["id"]] = _line(patrol, speaker, game.clan)

    accounts = list(lines.values())
    if len(accounts) <= INLINE_PATROLS:
        text = "<br><br>".join(accounts)
        if len(unescape(text)) <= INLINE_CHARACTERS:
            return text, []
    count = len(accounts)
    noun = "report" if count == 1 else "reports"
    return f"The Clans shared {count} patrol {noun}.", accounts


def published_patrols(game, report, selected=None):
    # A requested patrol can also be marked reported that moon. Only repeat
    # accounts that were actually read out in the public announcements.
    saved = {
        line.rstrip() for line in report.get("patrol_news") or () if isinstance(line, str)
    }
    if not saved:
        return {}
    result = {}
    for row, speaker, group in _patrol_rows(
        game, report["moon"], report["attendance"], report["labels"], published=True
    ):
        if selected is not None and selected != group:
            continue
        # Earlier saves dated patrols from the first playable moon.
        for clan in (game.clan, None):
            line = _line(row, speaker, clan)
            if line.rstrip() in saved:
                result[row["id"]] = line
                break
    return result


def _patrol_rows(game, moon, attendance, labels, *, published=False):
    state = (game.clan.your_cat.history.beginning or {}).get("brook_gatherings", {})
    for row in state.get("patrol_reports", []):
        if (
            row.get("reported_at") != (moon if published else None)
            or row["moon"] > moon
            or not significant(row)
        ):
            continue
        group = row.get("group")
        if attendance is not None:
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
        yield row, speaker, group
