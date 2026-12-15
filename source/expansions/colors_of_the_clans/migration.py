from copy import deepcopy
from hashlib import sha256
from itertools import product
import json

from . import coat
from .births import KEY
from .genetics import GeneticsError


def snapshot(cat):
    return deepcopy(
        {
            "pelt": vars(cat.pelt),
            "sex": getattr(cat, "gender", None),
            "parents": [getattr(cat, "parent1", None), getattr(cat, "parent2", None)],
            "beginning": getattr(cat.history, "beginning", None),
        }
    )


def components(cats):
    adjacent = {key: set() for key in cats}
    for key, cat in cats.items():
        for parent in (getattr(cat, "parent1", None), getattr(cat, "parent2", None)):
            if parent is not None and str(parent) in cats:
                adjacent[key].add(str(parent))
                adjacent[str(parent)].add(key)
    remaining = set(cats)
    while remaining:
        pending = [min(remaining)]
        group = set()
        while pending:
            key = pending.pop()
            if key in group:
                continue
            group.add(key)
            pending.extend(adjacent[key] - group)
        remaining -= group
        yield sorted(group)


def relationships(cats, group, *, allow_unmodeled_sex=False):

    links, parents = [], {}
    for key in group:
        cat = cats[key]
        ids = [
            str(p) if p is not None else None
            for p in (getattr(cat, "parent1", None), getattr(cat, "parent2", None))
        ]
        if key in ids or ids[0] is not None and ids[0] == ids[1]:
            raise GeneticsError("Invalid biological parent links for cat " + key)
        parents[key] = [p for p in ids if p in cats]
        known = [p for p in ids if p in cats]
        if len(known) == 2:
            female = [p for p in known if getattr(cats[p], "gender", None) == "female"]
            male = [p for p in known if getattr(cats[p], "gender", None) == "male"]
            if (len(female) != 1 or len(male) != 1) and not allow_unmodeled_sex:
                raise GeneticsError(
                    "Sex-linked migration cannot resolve biological parent sexes for cat "
                    + key
                )
            links.append(
                (
                    key,
                    ids[0],
                    ids[1],
                    female[0] if len(female) == 1 else None,
                    male[0] if len(male) == 1 else None,
                )
            )
        elif known:
            links.append(
                (
                    key,
                    known[0],
                    None,
                    known[0]
                    if getattr(cats[known[0]], "gender", None) == "female"
                    else None,
                    known[0]
                    if getattr(cats[known[0]], "gender", None) == "male"
                    else None,
                )
            )

    done = set()
    while len(done) < len(group):
        ready = {
            k for k in group if k not in done and all(p in done for p in parents[k])
        }
        if not ready:
            raise GeneticsError("Biological ancestry contains a cycle")
        done.update(ready)
    return links


def solve(domains, constraints, budget, seed):

    def propagate(state):
        changed = True
        while changed:
            changed = False
            for variables, allowed in constraints:
                supported = [
                    row
                    for row in allowed
                    if all(value in state[key] for key, value in zip(variables, row))
                ]
                if not supported:
                    return False
                for index, key in enumerate(variables):
                    choices = {row[index] for row in supported}
                    reduced = [p for p in state[key] if p in choices]
                    if len(reduced) != len(state[key]):
                        state[key] = reduced
                        changed = True
        return all(state.values())

    stack = [deepcopy(domains)]
    visited = 0
    while stack:
        visited += 1
        if visited > budget:
            raise GeneticsError("Pedigree search limit reached; no changes applied")
        state = stack.pop()
        if not propagate(state):
            continue
        unresolved = [k for k in state if len(state[k]) > 1]
        if not unresolved:
            return {k: v[0] for k, v in state.items()}, visited
        key = min(unresolved, key=lambda k: (len(state[k]), k))
        choices = sorted(
            state[key],
            key=lambda p: sha256(
                (str(seed) + "|" + str(key) + "|" + repr(p)).encode()
            ).digest(),
        )
        for choice in reversed(choices):
            branch = dict(state)
            branch[key] = [choice]
            stack.append(branch)
    raise GeneticsError("No inheritance-compatible assignment for this family")


def solve_white_causes(domains, mapping, group, links, budget, seed):

    loci = ("colorpoint", "white")
    available = {(key, locus): domains[key][locus] for key in group for locus in loci}
    constraints = []
    for locus in loci:
        for child, p1, p2, _, _ in links:
            variables = tuple(
                (key, locus) for key in ((child, p1, p2) if p2 else (child, p1))
            )
            rows = product(*(available[key] for key in variables))
            allowed = [
                row
                for row in rows
                if (
                    row[0] in coat.transmissions(row[1], row[2], locus)
                    if p2
                    else bool(set(row[0]) & set(row[1]))
                )
            ]
            constraints.append((variables, allowed))
    for key in group:
        pelt = mapping[key].pelt
        masked = (
            str(pelt.colour).removesuffix("_MODERN") == "WHITE"
            or getattr(pelt, "white_patches", None) == "FULLWHITE"
        )
        variables = ((key, "colorpoint"), (key, "white"))
        allowed = []
        for c, w in product(*(available[item] for item in variables)):
            causes_white = coat.expressed(
                "colorpoint", c
            ) == "albino" or coat.expressed("white", w) in ("white", "spotting")
            nonwhite = (
                coat.expressed("colorpoint", c) != "albino"
                and coat.expressed("white", w) != "white"
            )
            if (masked and causes_white) or (not masked and nonwhite):
                allowed.append((c, w))
        constraints.append((variables, allowed))
    return solve(available, constraints, budget, str(seed) + "|joint-white-causes")


def plan(cats, *, seed="wilder-worlds-family-v2", max_nodes=20000):

    values = list(cats)
    mapping = {str(c.ID): c for c in values}
    if len(mapping) != len(values):
        raise GeneticsError("Duplicate cat identities")
    if type(max_nodes) is not int or max_nodes < 1:
        raise GeneticsError("Invalid search budget")
    result = {
        "schema": 1,
        "model": coat.MODEL,
        "seed": str(seed),
        "families": [],
        "records": {},
        "before": {},
    }
    for group in components(mapping):
        row = {"cats": group, "status": "conflict", "nodes": 0}
        try:
            links = relationships(mapping, group)
            old_records = {
                key: (getattr(mapping[key].history, "beginning", None) or {}).get(KEY)
                for key in group
            }
            for old in old_records.values():
                if old is not None:
                    from .genetics import validate as validate_any

                    validate_any(old)
            known_ca = any(
                old
                and old.get("schema") in (3, 4)
                and "ca" in (old["loci"].get("colorpoint") or ())
                for old in old_records.values()
            )
            domains = {
                k: coat.domains(
                    mapping[k], True, allow_albino=known_ca, constrain_artwork=True
                )
                for k in group
            }
            records = {}
            for key in group:
                old = (getattr(mapping[key].history, "beginning", None) or {}).get(KEY)
                record = deepcopy(old) if old else {}
                schema = 4
                record.update(
                    schema=schema,
                    model=coat.MODELS[schema],
                    sex=getattr(mapping[key], "gender", None),
                    origin="pedigree-compatible-initialization"
                    if not old or old.get("schema") not in (2, 3, 4)
                    else old.get("origin", "preserved"),
                    loci=deepcopy(old.get("loci", {})) if old else {},
                    unresolved=[],
                    migration={
                        "version": 1,
                        "seed": str(seed),
                        "previous_model": old.get("model") if old else None,
                        "assigned_carriers_are_inferred": True,
                    },
                )
                records[key] = record
            for locus in coat.LOCI:
                if known_ca and locus in ("white", "colorpoint"):
                    continue

                available = {k: domains[k][locus] for k in group if domains[k][locus]}
                for key in group:
                    if not domains[key][locus] and not (
                        locus == "orange"
                        and getattr(mapping[key], "gender", None)
                        not in ("female", "male")
                    ):
                        raise GeneticsError(
                            "Visible appearance cannot be represented: "
                            + key
                            + " / "
                            + locus
                        )
                constraints = []
                for child, p1, p2, mother, father in links:
                    if child not in available:
                        continue
                    if locus == "orange":
                        sex = getattr(mapping[child], "gender", None)
                        if p2 is not None and (mother is None or father is None):
                            continue
                        if mother and father:
                            variables = (child, mother, father)
                            if not all(k in available for k in variables):
                                continue
                            allowed = [
                                r
                                for r in product(*(available[k] for k in variables))
                                if r[0] in coat.transmissions(r[1], r[2], locus, sex)
                            ]
                        else:
                            parent = mother or father
                            if (
                                not parent
                                or parent not in available
                                or father
                                and sex == "male"
                            ):
                                continue
                            variables = (child, parent)
                            allowed = [
                                r
                                for r in product(*(available[k] for k in variables))
                                if any(a in r[0] for a in r[1] if a != "Y")
                            ]
                    elif p2:
                        variables = (child, p1, p2)
                        allowed = [
                            r
                            for r in product(*(available[k] for k in variables))
                            if r[0] in coat.transmissions(r[1], r[2], locus)
                        ]
                    else:
                        variables = (child, p1)
                        allowed = [
                            r
                            for r in product(*(available[k] for k in variables))
                            if set(r[0]) & set(r[1])
                        ]
                    constraints.append((variables, allowed))
                try:
                    assignment, visited = solve(
                        available, constraints, max_nodes, str(seed) + "|" + locus
                    )
                except GeneticsError as error:
                    raise GeneticsError(locus + ": " + str(error)) from error
                row["nodes"] += visited
                for key in group:
                    if key in assignment:
                        records[key]["loci"][locus] = list(assignment[key])
                    else:
                        records[key]["unresolved"].append(locus)
            if known_ca:
                assignment, visited = solve_white_causes(
                    domains, mapping, group, links, max_nodes, seed
                )
                row["nodes"] += visited
                for (key, locus), pair in assignment.items():
                    records[key]["loci"][locus] = list(pair)
            for key, record in records.items():
                if all(
                    record["loci"].get(locus) is not None for locus in coat.PATTERN_LOCI
                ):
                    if "unmapped_traits" in record:
                        record["unmapped_traits"] = [
                            value
                            for value in record["unmapped_traits"]
                            if value != "tabby_pattern_uncertain"
                        ]
                old = old_records[key]
                if old and "migration" in old:
                    if (
                        old.get("schema") == record["schema"]
                        and old.get("loci") == record["loci"]
                    ):
                        record["migration"] = deepcopy(old["migration"])
                    else:
                        record["migration"]["previous_initialization"] = deepcopy(
                            old["migration"]
                        )
                coat.validate(record)
            row["status"] = "ready"
            result["records"].update(records)
            result["before"].update({k: snapshot(mapping[k]) for k in group})
        except GeneticsError as error:
            row["reason"] = str(error)
        result["families"].append(row)
    if result["records"]:
        result["model"] = coat.PATTERN_MODEL
    return result


def apply(plan, cats):

    mapping = {str(c.ID): c for c in cats}
    for key, record in plan["records"].items():
        coat.validate(record)
        if key not in mapping or snapshot(mapping[key]) != plan["before"][key]:
            raise GeneticsError("Migration preview is stale for cat " + key)
    backup = {key: deepcopy(mapping[key].history.beginning) for key in plan["records"]}
    try:
        for key, record in plan["records"].items():
            previous = deepcopy(mapping[key].history.beginning) or {}
            previous[KEY] = deepcopy(record)
            mapping[key].history.beginning = previous
    except Exception:
        for key, beginning in backup.items():
            mapping[key].history.beginning = beginning
        raise
    return backup


def summary(plan):
    return {
        "model": plan["model"],
        "seed": plan["seed"],
        "ready_cats": len(plan["records"]),
        "families": deepcopy(plan["families"]),
        "appearances_changed": False,
    }
