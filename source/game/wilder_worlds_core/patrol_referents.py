from hashlib import sha256
import json
import re

ROLE = re.compile(r"(?<![A-Za-z0-9_])r_c:(0|[1-9][0-9]*)(?![A-Za-z0-9_])")


def attach(game, patrol, record, *, owner=None):
    event = getattr(patrol, "patrol_event", None)
    if event is None or record.get("patrol", {}).get("id") != event.patrol_id:
        return
    path = record["patrol"]["path"]
    outcome = getattr(patrol, "_ww_public_patrol_outcome", None)
    raw = event.decline_text if path == "decline" else getattr(outcome, "text", None)
    if not isinstance(raw, str):
        return
    texts = dict(introduction=getattr(event, "intro_text", ""), outcome=raw)
    event_cast = getattr(event, "chosen_lifegen_cats", ()) or ()
    captured = getattr(patrol, "_ww_patrol_intro_cast", None)
    introduction = captured[1] if captured and captured[0] is event else event_cast
    casts = {
        "introduction": introduction,
        "outcome": event_cast if path == "decline"
        else (getattr(patrol, "chosen_lifegen_cats", ()) or ()),
    }
    mentions = {}
    for section, text in texts.items():
        if not isinstance(text, str):
            continue
        for match in ROLE.finditer(text):
            mentions.setdefault(int(match.group(1)), set()).add(section)
    if not mentions:
        return
    if owner is None:
        from scripts.cat.cats import Cat as owner

    rows = []
    unresolved = []
    observer = game.clan.your_cat
    from .cat_recognition import knows_name
    from .hearing_jurisdiction import current_group, member
    from .name_mentions import named_in

    group = current_group(observer, game.clan)
    for index, sections in sorted(mentions.items()):
        role = "r_c:" + str(index)
        resolved = {}
        for section in sorted(sections):
            chosen = casts[section]
            cat = chosen[index] if index < len(chosen) else None
            if cat is None or owner.all_cats.get(getattr(cat, "ID", None)) is not cat:
                if role not in unresolved:
                    unresolved.append(role)
                continue
            resolved.setdefault(cat.ID, []).append(section)
            if (
                section == "outcome"
                and group is not None
                and (member(cat, group) or knows_name(observer, cat, group, game))
                and named_in(record.get("text", ""), {cat.ID: str(cat.name)})
            ):
                record.setdefault("actors", {}).setdefault(
                    cat.ID, dict(name=str(cat.name), pronouns={})
                )
                record.setdefault("roles", {})[role] = cat.ID
                record["cats"] = sorted(set(record.get("cats", ())) | {cat.ID})
        for identifier, seen in resolved.items():
            rows.append(dict(role=role, cat=identifier, mentioned_in=seen))
    source = dict(
        schema=1,
        patrol=event.patrol_id,
        path=path,
        referents=rows,
        unresolved_roles=unresolved,
        contracts={
            section: sha256(text.encode("utf-8")).hexdigest()
            for section, text in texts.items()
            if isinstance(text, str)
        },
    )
    source["seal"] = sha256(
        json.dumps(source, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    record["patrol"]["supporting_references"] = source
