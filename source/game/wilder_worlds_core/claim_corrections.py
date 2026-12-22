"""Personal accounts stay separate from the council's public evidence."""
from .hearing_jurisdiction import case_group, current_group, disclosure_groups
from .sneaking import present
from .twoleg_food import tick


def public_here(known, row):
    return row["home"] in disclosure_groups(known)


def make(victim, row, target, kind, known, speaker, audience, losses, game):
    from .clan_customs import active

    aware = known.get("aware_individuals", ())
    return dict(
        accused=target.ID, name=str(target.name), kind=kind, victim=victim.ID,
        speaker=speaker.ID, week=tick(game), status="unverified",
        truth_required="testimony" in active(game),
        listeners=list(losses), losses=losses, heard=audience,
        informed=[cid for cid in audience if cid in aware and cid in row["roster"]],
        corrections=[],
    )


def _local(cat, row, owner, game):
    return (cat is not None and not cat.dead and not cat.faded
            and current_group(cat, game.clan) == row["home"] and present(cat, owner, game))


def _remaining(row, owner, game):
    claim = row["claim"]
    reached = {cid for item in claim.get("corrections", ()) for cid in item["reached"]}
    for cid in dict.fromkeys(claim["listeners"]):
        if cid in reached:
            continue
        cat = owner.all_cats.get(cid)
        if _local(cat, row, owner, game) and cat is not game.clan.your_cat:
            yield cat


def description(row, owner):
    claim = row.get("claim")
    if not claim:
        return ""
    cat = owner.all_cats.get(claim["accused"])
    name = claim.get("name") or (str(cat.name) if cat else "a Clanmate")
    start = "You took the blame." if claim["kind"] == "cover" else f"You blamed {name}."
    if claim.get("corrections"):
        last = claim["corrections"][-1]
        return start + " " + last["text"]
    if not claim["listeners"]:
        return start
    return start + " Your word alone doesn’t prove what happened."


def choices(victim, row, owner, game, known):
    claim = row.get("claim")
    actor = game.clan.your_cat
    if (not claim or claim.get("speaker", actor.ID) != actor.ID
            or claim.get("victim", victim.ID) != victim.ID
            or row["last"] >= tick(game) or getattr(game, "_ww_weekly_turn_processing", False)
            or not _local(actor, row, owner, game)):
        return
    # Earlier saves recorded only listeners who believed the story.
    if not claim["listeners"] or next(_remaining(row, owner, game), None) is None:
        return
    public = public_here(known, row)
    again = bool(claim.get("corrections"))
    label = "Tell the others" if again else "Take it back"
    if public and not again and claim["kind"] == "frame":
        label = "Clear their name"
    yield ("correct", victim.ID), label, (
        "Talk to the Clanmates back in camp who missed your correction." if again else
        "Set things right with the cats who believed you. They may lose trust in you.")
    if not public and not again and not claim.get("asked") and claim.get("heard"):
        yield ("challenge", victim.ID), "Ask for support", (
            "Ask if anyone who heard you can set the story straight. They might stay quiet.")


def correct(victim, row, owner, game, kind, known):
    from .clan_cases import trusted
    from .clan_customs import witness

    actor = game.clan.your_cat
    claim = row["claim"]
    source = actor
    if kind == "challenge":
        # Knowing the truth does not mean this cat saw the death.
        source = next((cat for cid in claim.get("informed", ())
                       if cid in row["roster"] and cid in claim["heard"]
                       and cid in known.get("aware_individuals", ())
                       and _local(cat := owner.all_cats.get(cid), row, owner, game)
                       and trusted(cat, actor)), None)
        claim["asked"] = True
        if source is None:
            return "No one steps forward. You can still take back your words yourself."
    reached = []
    target = owner.all_cats.get(claim["accused"])
    for listener in _remaining(row, owner, game):
        cid = listener.ID
        if target is not None and target.ID in listener.relationships:
            loss = claim.get("losses", {}).get(cid, 8)
            listener.relationships[target.ID].trust += max(0, min(loss, 8))
        if actor.ID in listener.relationships:
            listener.relationships[actor.ID].trust -= 5
            witness(game, listener, "testimony", claim=claim)
        reached.append(cid)
    if not reached:
        return ""
    audience = [str(owner.all_cats[cid].name) for cid in reached]
    who = " and ".join(audience) if len(audience) <= 2 else f"{len(audience)} Clanmates"
    if kind == "challenge":
        text = f'{source.name} tells {who}, “You’ve got the wrong cat. I’m sure of it.”'
    elif kind == "reveal":
        text = f"The truth reaches {who}."
    elif claim["kind"] == "cover":
        text = f'You tell {who}, “I lied. I was trying to protect someone.”'
    else:
        text = f'You tell {who}, “I was wrong. I never should’ve said that.”'
    claim["status"] = ("disproved" if public_here(known, row) or kind == "reveal" else
                       "challenged" if kind == "challenge" else "withdrawn")
    claim.setdefault("corrections", []).append(
        dict(speaker=source.ID, week=tick(game), reached=reached, text=text,
             status=claim["status"]))
    return text


def hearing_rows(accused, owner, game):
    """Match private follow-ups to this public case without adding testimony."""
    from . import clan_cases, hearings

    group = current_group(game.clan.your_cat, game.clan)
    if not group or accused is None:
        return
    case = hearings.read(accused, game.clan.age)
    public = hearings.public_crimes(accused, group=group, require_shunned=False)
    if case and case_group(case) == group:
        linked = set(case["crime_key"].split("|"))
    else:
        linked = None
    for victim, row in clan_cases.cases(owner, game):
        if not row.get("claim"):
            continue
        killer, known = clan_cases.facts(victim, owner, row)
        if killer is not accused or not public_here(known, row):
            continue
        for death in victim.history.murder["is_victim"]:
            if death["revealed"] is not known:
                continue
            key = f'{victim.ID}:{death["moon"]}'
            if linked is not None and key not in linked:
                continue
            if any(c["victim"] == victim.ID and c["moon"] == death["moon"] for c in public):
                yield victim, row, known
                break
