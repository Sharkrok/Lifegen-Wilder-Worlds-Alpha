from wilder_worlds_core.gathering_privacy import COUGHS
from .news import _groups
from .selection import _guard
from .transaction import changing
from wilder_worlds_core.services import rank
from .death_news import episode, EPOCH
from .state import player_group, living_player_group, NEWS_HEADING, NO_PUBLIC_NEWS


def review(report):
    rows = report.get("disclosures", [])
    if not isinstance(rows, list):
        raise ValueError("Saved Gathering disclosures need review")
    keys = set()
    shared = set()
    for row in rows:
        if (
            not isinstance(row, dict)
            or any(key in row for key in ("schema", "version"))
            or any(
                not isinstance(row.get(key), str) or not row[key]
                for key in ("key", "label", "text", "speaker_id")
            )
            or row["key"] in keys
            or row.get("kind") not in ("death_cause", "outbreak", "occupation")
            or type(row.get("player_choice")) is not bool
            or row.get("decision") not in (None, "shared", "private")
        ):
            raise ValueError("Unsupported saved Gathering disclosure")
        if row["kind"] == "occupation":
            data = row.get("occupation")
            if (
                not isinstance(data, dict)
                or any(
                    not isinstance(data.get(k), str) or not data[k]
                    for k in ("villain_id", "trial_key", "event_id", "source_group")
                )
                or type(data.get("prepared_tick")) is not int
                or data["prepared_tick"] < 0
            ):
                raise ValueError("Saved occupation disclosure needs review")
        keys.add(row["key"])
        if row["decision"] == "shared":
            shared.add(row["key"])
    published = report.get("shared_disclosures", [])
    if (
        not isinstance(published, list)
        or any(not isinstance(key, str) for key in published)
        or len(published) != len(set(published))
        or set(published) != shared
    ):
        raise ValueError("Saved Gathering disclosure receipts disagree")
    return rows


def factual_death_cause(cat):

    import re
    from wilder_worlds_core.death_episodes import saved

    history = getattr(getattr(cat, "history", None), "died_by", None)
    if not cat.dead or not history or not isinstance(history[-1], dict):
        return None
    record = history[-1]
    episode_record = saved(cat)
    if episode_record is not None and "tick" in episode_record:
        if record.get("moon") != episode_record["tick"] // 4:
            return None
    return history_cause(cat, record)


def history_cause(cat, record):

    import re

    text = record.get("text")
    if not isinstance(text, str):
        return None
    subject = r"(?<!\w)(?:m_c|this cat|" + re.escape(str(cat.name).lower()) + r")(?!\w)"
    causes = [
        ("greencough", r"greencough"),
        ("whitecough", r"whitecough"),
        ("kittencough", r"kitten ?cough"),
        ("yellowcough", r"yellowcough"),
        ("redcough", r"redcough"),
        ("tick fever", r"tick fever"),
        ("heat stroke", r"heat stroke"),
        ("heat exhaustion", r"heat exhaustion"),
        ("carrionplace disease", r"carrionplace disease"),
        ("a festering wound", r"(?:a )?festering wound"),
        ("an infection", r"(?:an? )?(?:infected wound|infection)"),
        ("starvation", r"starvation"),
        ("blood loss", r"blood loss"),
        ("old age", r"old age"),
        ("a dog attack", r"(?:an? |the )?(?:pack of )?dogs?(?: attack)?"),
        ("a fox attack", r"(?:an? |the )?fox(?: attack)?"),
        ("a badger attack", r"(?:an? |the )?badger(?: attack)?"),
        ("a snakebite", r"(?:an? )?(?:snake ?bite|venomous snake)"),
        (
            "a monster on the Thunderpath",
            r"(?:an? |the )?monster(?: on the thunderpath)?",
        ),
        ("a falling tree", r"(?:an? |the )?falling tree"),
        ("a rockfall", r"(?:an? |the )?(?:rockfall|landslide)"),
        ("a fire", r"(?:an? |the )?(?:forest )?fire"),
        ("drowning", r"drowning"),
    ]
    found = set()
    for sentence in re.split(r"[.!?;]|\bbut\b", text.lower()):
        if re.search(
            r"\b(?:if|whether|maybe|perhaps|possibly|might|may|could|would|or|not|never)\b",
            sentence,
        ):
            continue
        for label, pattern in causes:
            direct = (
                subject
                + r"\s+(?:(?:has |had )?(?:died|dies|perished|lost (?:their|his|her|a) life)"
                r"|(?:was |has been |had been )?killed)\s+"
                r"(?:of|from|by|to|in|due to|because of)\s+" + pattern + r"\b"
            )
            taken = (
                r"(?<!\w)"
                + pattern
                + r"\s+(?:has |had )?(?:killed|claimed|taken)\s+"
                + subject
                + r"(?:'s)?(?: life| lives)?\b"
            )
            if re.search(direct, sentence) or re.search(taken, sentence):
                found.add(label)
        if re.search(subject + r"\s+(?:has |had )?drowned\b", sentence):
            found.add("drowning")
    return next(iter(found)) if len(found) == 1 else None


def prepare(owner, game, identifier, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    review(report)
    if report.get("delivered"):
        return report
    with changing(owner, game):
        _prepare(report, owner, game)
    return report


def choose(owner, game, identifier, key, share, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    rows = review(report)
    if type(share) is not bool:
        raise ValueError("Sharing a Gathering disclosure requires a boolean choice")
    row = next((row for row in rows if row["key"] == key), None)
    player = game.clan.your_cat
    if (
        row is None
        or not row["player_choice"]
        or row["speaker_id"] != str(player.ID)
        or player_group(report) is None
        or player_group(report) != living_player_group(game)
        or rank(player) not in ("leader", "deputy")
    ):
        raise ValueError("This disclosure belongs to another Gathering speaker")
    if (
        report.get("resolved")
        or report.get("delivered")
        or report.get("phase") not in ("invitation", "active")
    ):
        raise ValueError("Gathering disclosures are closed")
    with changing(owner, game):
        return _decide(report, key, share)


def _groups(game):
    return [("1", game.clan)] + [
        (str(c.group_ID), c) for c in game.clan.all_other_clans
    ]


def _prepare(report, owner, game):
    import math

    if "disclosures" in report:
        review(report)
        prepare_extensions(report, owner, game)
        return
    report["disclosures"] = []
    for group, clan in _groups(game):
        officials = report.get("attendance", {}).get(group, [])
        speaker = next(
            (c for c in officials if c["role"] == "leader"),
            next((c for c in officials if c["role"] == "deputy"), None),
        )
        if not speaker:
            continue
        player = group == player_group(report) and speaker["id"] == str(
            game.clan.your_cat.ID
        )
        for fact in report.get("facts", []):
            if fact["group"] != group or not fact["key"].startswith("death|"):
                continue
            cat = owner.fetch_cat(fact["ids"][0])
            if cat is None or not cat.dead:
                continue
            token = fact.get("ww_death_episode")
            if token is not None and token != episode(cat):
                continue
            if token is None and EPOCH in (cat.history.beginning or {}):
                continue
            cause = factual_death_cause(cat)
            if cause:
                report["disclosures"].append(
                    {
                        "key": fact["key"] + "|cause",
                        "label": str(cat.name) + "'s death cause",
                        "text": str(cat.name) + " died from " + cause + ".",
                        "decision": None,
                        "speaker_id": speaker["id"],
                        "player_choice": player,
                        "kind": "death_cause",
                    }
                )
        roster = [
            c
            for c in owner.all_cats_list
            if not c.dead and str(c.status.group_ID) == group
        ]
        sick = [
            c
            for c in roster
            if set(getattr(c, "illnesses", {}) or {})
            & COUGHS
        ]
        threshold = max(3, math.ceil(len(roster) * 0.2))
        if len(sick) >= threshold:
            report["disclosures"].append(
                {
                    "key": "outbreak|" + group + "|" + str(report["moon"]),
                    "label": "spreading sickness in " + report["labels"][group],
                    "text": (
                        f"{len(sick)} cats in {report['labels'][group]} have come down "
                        "with a cough. Keep an ear out for it in your own camp."
                    ),
                    "decision": None,
                    "speaker_id": speaker["id"],
                    "player_choice": player,
                    "kind": "outbreak",
                    "affected_ids": [str(c.ID) for c in sick],
                    "population": len(roster),
                    "threshold": threshold,
                }
            )
    prepare_extensions(report, owner, game)
    for row in report["disclosures"]:
        if not row["player_choice"] and row["decision"] is None:
            _npc(report, row, owner)


def _npc(report, row, owner):
    speaker = owner.all_cats.get(row["speaker_id"])
    if (
        speaker is None
        or speaker.dead
        or getattr(speaker, "faded", False)
        or speaker.status.is_outsider
        or rank(speaker) not in ("leader", "deputy")
    ):
        raise ValueError("The Gathering disclosure speaker is unavailable")
    trait = str(getattr(getattr(speaker, "personality", None), "trait", "")).lower()
    secretive = trait in (
        "sneaky",
        "cold",
        "bloodthirsty",
        "vengeful",
        "ambitious",
        "arrogant",
        "manipulative",
    )
    willing = (
        not secretive
        if row["kind"] in ("outbreak", "occupation")
        else trait in ("honest", "compassionate", "righteous", "trusting", "loyal")
    )
    return _decide(report, row["key"], willing)


def _include_cause(report, row):
    from html import escape

    original = next(
        (fact for fact in report.get("facts", ())
         if fact.get("key") == row["key"].removesuffix("|cause")),
        None,
    )
    if not original or not original.get("text", "").endswith(" has died."):
        return False
    # Different Clans can have cats with the same name. If two lines match,
    # leave both alone rather than change the wrong leader's announcement.
    lines = report["summary"].split("<br>")
    notice = escape(original["text"])
    if lines.count(notice) != 1:
        return False
    lines[lines.index(notice)] = escape(row["text"])
    report["summary"] = "<br>".join(lines)
    return True


def _decide(report, key, share):
    import html

    row = next((r for r in report.get("disclosures", []) if r["key"] == key), None)
    if row is None or row["decision"] is not None:
        return False
    row["decision"] = "shared" if share else "private"
    duplicate = row["kind"] == "occupation" and any(
        r is not row
        and r.get("kind") == "occupation"
        and r.get("decision") == "shared"
        and r["occupation"]["event_id"] == row["occupation"]["event_id"]
        for r in report.get("disclosures", [])
    )
    if share and row["kind"] == "death_cause":
        duplicate = _include_cause(report, row)
    if share and not duplicate:
        if report["summary"] == NEWS_HEADING + NO_PUBLIC_NEWS:
            report["summary"] = NEWS_HEADING + html.escape(row["text"])
        else:
            report["summary"] += "<br><br>" + html.escape(row["text"])
    if share:
        report.setdefault("shared_disclosures", []).append(key)
    return True


def auto(report, owner, game):
    for row in report.get("disclosures", []):
        if row["decision"] is None:
            _npc(report, row, owner)


def occupation_callback(game, action, report):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    name = "echoes-and-embers.occupation-disclosures"
    return (
        runtime.get(name)(action, report)
        if runtime is not None and name in getattr(runtime, "capabilities", ())
        else None
    )


def prepare_extensions(report, owner, game):
    if not report.get("selection_committed") or report.get(
        "occupation_disclosures_prepared"
    ):
        return
    rows = occupation_callback(game, "prepare", report)
    if rows is None:
        return
    if not isinstance(rows, list):
        raise ValueError("Occupation disclosure provider needs a list")
    report["occupation_disclosures_prepared"] = True
    report.setdefault("disclosures", []).extend(rows)
    review(report)
    for row in rows:
        if not row["player_choice"]:
            _npc(report, row, owner)
