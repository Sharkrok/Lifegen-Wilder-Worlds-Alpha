import re


def require(condition, field):
    if not condition:
        raise ValueError(field)


def text(value):
    return isinstance(value, str) and bool(value)


def token_subject(token):
    require(isinstance(token, str), "death.token")
    subject, mark, serial = token.rpartition("@")
    require(
        bool(subject)
        and bool(mark)
        and re.fullmatch(r"(?:legacy:)?[0-9]+", serial) is not None,
        "death.token",
    )
    return subject


def death_fact(report, token):
    subject = token_subject(token)
    for fact in report.get("facts", []):
        if not isinstance(fact, dict):
            continue
        key = fact.get("key", "")
        if key != "death|" + subject and not str(key).startswith(
            "death|" + subject + "|"
        ):
            continue
        if (
            fact.get("ww_death_episode") == token
            or "@legacy:" in token
            and fact.get("ww_death_episode") is None
        ):
            return True
    return False


def review(beginning, owner_id, current_tick, reports):
    if "ww_death_episode" in beginning:
        row = beginning["ww_death_episode"]
        require(
            isinstance(row, dict)
            and type(row.get("schema")) is int
            and row["schema"] == 1
            and type(row.get("serial")) is int
            and row["serial"] >= 0,
            "ww_death_episode",
        )
        if "tick" in row:
            require(
                type(row["tick"]) is int and 0 <= row["tick"] <= current_tick,
                "ww_death_episode.tick",
            )
    if "ww_known_deaths" in beginning:
        known = beginning["ww_known_deaths"]
        require(isinstance(known, dict), "ww_known_deaths")
        for token, row in known.items():
            subject = token_subject(token)
            require(
                isinstance(row, dict)
                and not any(k in row for k in ("schema", "version")),
                "ww_known_deaths.record",
            )
            if row.get("source") == "Gathering":
                matches = [
                    r
                    for r in reports
                    if r.get("id") == row.get("report")
                    and r.get("delivered") is True
                    and not r.get("superseded")
                    and death_fact(r, token)
                ]
                require(len(matches) == 1, "ww_known_deaths.Gathering.report")
            elif row.get("source") == "private_message":
                require(
                    text(row.get("messenger"))
                    and row.get("recipient") == owner_id
                    and type(row.get("tick")) is int
                    and type(row.get("death_tick")) is int
                    and 0 <= row["death_tick"] <= row["tick"] <= current_tick,
                    "ww_known_deaths.private_message",
                )
                proof = row.get("bond_evidence")
                require(
                    isinstance(proof, dict)
                    and type(proof.get("tick")) is int
                    and 0 <= proof["tick"] <= row["death_tick"],
                    "ww_known_deaths.private_message.evidence",
                )
                if proof.get("source") in (
                    "witnessed_interaction",
                    "direct_disclosure",
                ):
                    require(
                        proof.get("observer") == row["messenger"]
                        and isinstance(proof.get("cats"), list)
                        and sorted(proof["cats"]) == sorted((owner_id, subject)),
                        "ww_known_deaths.private_message.evidence_participants",
                    )
                else:
                    require(
                        proof.get("source") == "relationship_revealed"
                        and text(proof.get("event")),
                        "ww_known_deaths.private_message.evidence_source",
                    )
            elif row.get("source") == "conversation":
                from .conversation_deaths import valid_receipt

                require(
                    valid_receipt(
                        beginning, owner_id, token, current_tick=current_tick
                    ),
                    "ww_known_deaths.conversation",
                )
            else:
                raise ValueError("ww_known_deaths.unsupported_source")
    if "ww_death_news" in beginning:
        value = beginning["ww_death_news"]
        require(
            isinstance(value, dict)
            and type(value.get("schema")) is int
            and value["schema"] == 1,
            "ww_death_news",
        )
        pending = value.get("pending")
        processed = value.get("processed_reports")
        require(
            isinstance(pending, dict)
            and isinstance(processed, list)
            and all(text(i) for i in processed)
            and len(set(processed)) == len(processed),
            "ww_death_news.containers",
        )
        for token, row in pending.items():
            subject = token_subject(token)
            require(
                isinstance(row, dict)
                and row.get("cause") == subject
                and isinstance(row.get("recipients"), list)
                and all(text(i) for i in row["recipients"])
                and len(set(row["recipients"])) == len(row["recipients"]),
                "ww_death_news.pending",
            )
        for identifier in processed:
            require(
                len(
                    [
                        r
                        for r in reports
                        if r.get("id") == identifier and r.get("delivered") is True
                    ]
                )
                == 1,
                "ww_death_news.processed_reports",
            )
