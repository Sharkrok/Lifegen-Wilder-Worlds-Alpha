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
    chosen = (
        getattr(event, "chosen_lifegen_cats", ())
        if path == "decline"
        else getattr(patrol, "chosen_lifegen_cats", ())
    )
    chosen = chosen or ()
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

    group = current_group(observer, game.clan)
    for index, sections in sorted(mentions.items()):
        role = "r_c:" + str(index)
        cat = chosen[index] if index < len(chosen) else None
        if cat is None or owner.all_cats.get(getattr(cat, "ID", None)) is not cat:
            unresolved.append(role)
            continue
        rows.append(dict(role=role, cat=cat.ID, mentioned_in=sorted(sections)))

        if (
            group is not None
            and (member(cat, group) or knows_name(observer, cat, group, game))
            and str(cat.name) in record.get("text", "")
        ):
            record.setdefault("actors", {}).setdefault(
                cat.ID, dict(name=str(cat.name), pronouns={})
            )
            record.setdefault("roles", {})[role] = cat.ID
            record["cats"] = sorted(set(record.get("cats", ())) | {cat.ID})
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
