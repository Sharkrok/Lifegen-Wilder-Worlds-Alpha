from hashlib import sha256
from random import Random


VENUE = "forest/camp3"
ART_CROP = (0, 37, 345, 230)

LEADER_PERCHES = ((131, 122), (148, 118), (165, 114), (182, 111), (199, 107))
GROUND_ROWS = (
    (112, (63, 83, 103)),
    (130, (42, 61, 99, 241, 318)),
    (148, (36, 54, 72, 89, 106, 195, 212, 230, 294, 312)),
    (166, (74, 127, 145, 163, 181, 199, 217, 235)),
    (185, (84, 136, 154, 172, 190, 207, 265, 283, 300)),
    (205, (38, 55, 73, 90, 107, 153, 170, 188, 206, 223, 246, 264, 282, 300, 321)),
    (224, (105, 157, 175, 197, 216, 235, 330)),
    (244, (72, 90, 108, 125, 208, 226, 244, 310)),
    (252, (262, 281, 298)),
)
GROUND = tuple((x, y) for y, row in GROUND_ROWS for x in row)
CLAN_ANCHORS = ((76, 188), (162, 212), (274, 222), (171, 157), (294, 188), (90, 232))
ROLE_ANCHORS = {"deputies": (126, 150), "medicine": (228, 158)}
INTERACTION_ANCHORS = ((155, 169), (225, 172), (182, 201), (259, 205))


def open_seat(positions, ident):
    """Check both sides of a cat against the paw positions drawn on the island."""
    cat = positions.get(ident)
    if not cat or cat["zone"] == "leaders":
        return None
    y = cat["y"] + 2
    choices = []
    for side in (-1, 1):
        # A 40-pixel sprite spans 19 artwork units, including transparent edges.
        # Only the intended neighbours should overlap.
        x = cat["x"] + 11 * side
        if not (25 <= x <= 324 and 116 <= y <= 255) or (107 < x < 230 and y < 144):
            continue
        gap = min((max(abs(p["x"] - x), abs(p["y"] - y))
                   for i, p in positions.items() if i != ident), default=100)
        if gap >= 19:
            choices.append((gap, x, y))
    return max(choices)[1:] if choices else None


def clustered(report, positions, player_id):
    """Arrange the crowd in loose knots without changing the saved island grid."""
    rng = Random(f"{report['id']}|clearing")
    placed = {}
    partners = {}
    for pair in report.get("seating_connections", ()):
        if len(pair) != 2:
            continue
        a, b = pair
        if player_id in pair or a in partners or b in partners or a == b:
            continue
        if all(i in positions and positions[i]["zone"] != "leaders" for i in pair):
            partners[a], partners[b] = b, a

    def clearance(x, y, ignore=None):
        return min(((x - px)**2 + (y - py)**2 for i, (px, py) in placed.items()
                    if i != ignore), default=9999)

    for i, p in positions.items():
        if p["zone"] == "leaders":
            placed[i] = p["x"], p["y"]

    def next_to(friend):
        a, b = placed[friend]
        choices = [(a + dx, b + dy) for dx in (-9, 9) for dy in (-4, 2, 4)]
        rng.shuffle(choices)
        return max(choices, key=lambda point: clearance(*point, ignore=friend))

    # Seat the player last. Choosing someone mustn't reshuffle the crowd.
    order = [i for i in positions if i != player_id]
    if player_id in positions:
        order.append(player_id)
    for i in [*partners, *order]:
        if i in placed:
            continue
        p = positions[i]
        bx, by = p["base"]
        x = max(32, min(319, round(.63 * p["x"] + .37 * bx) + rng.randint(-4, 4)))
        y = round(.63 * p["y"] + .37 * by) + rng.randint(-4, 4)
        # Keep paws on dry ground below the pool and off the leaders' rock.
        if 107 < x < 230:
            y = max(y, 146)
        y = max(119, min(250, y))
        best = None
        for radius in range(0, 46, 3):
            for _ in range(6 if radius else 1):
                a = x + rng.randint(-radius, radius)
                b = y + rng.randint(-radius, radius)
                if not (32 <= a <= 319 and 118 <= b <= 252) or (107 < a < 230 and b < 144):
                    continue
                score = clearance(a, b)
                if best is None or score > best[0]:
                    best = score, a, b
                if score >= 12**2:
                    break
            if best and best[0] >= 12**2:
                break
        _, a, b = best
        placed[i] = a, b
        other = partners.get(i)
        if other:
            placed[other] = next_to(i)
    for i, (x, y) in placed.items():
        positions[i].update(x=x, y=y)
    return positions


def layout(report):
    attendance = report.get("attendance", {})
    roster = {
        str(row["id"]): dict(row, group=str(group))
        for group, rows in attendance.items()
        for row in rows
    }
    social = [
        [str(i) for i in row.get("ids", []) if str(i) in roster]
        for row in report.get("social", [])
        if any(value for change in row.get("changes", []) for value in change.values())
    ]
    if any(
        value
        for change in (report.get("response_changes") or [])
        for value in change.values()
    ):
        social.append(
            [str(i) for i in report.get("response_ids", []) if str(i) in roster]
        )
    social = [ids for ids in social if len(ids) >= 2]
    social += [
        [i for i in ids if i in roster] for ids in report.get("seating_connections", ())
    ]
    social = [ids for ids in social if len(ids) >= 2]
    fingerprint = repr(
        ([(i, row["group"], row["role"]) for i, row in roster.items()], social)
    )
    saved = report.get("island_layout")
    if saved is not None:
        if (
            not isinstance(saved, dict)
            or type(saved.get("version")) is not int
            or saved["version"] != 1
        ):
            raise ValueError("Unsupported Gathering island layout")

        if saved.get("venue") == VENUE and saved.get("fingerprint") == fingerprint:
            return saved

    seed = sha256(
        (str(report.get("id")) + "|" + str(report.get("moon"))).encode()
    ).digest()
    rng = Random(int.from_bytes(seed[:8], "big"))
    ground = list(GROUND)
    rng.shuffle(ground)
    available = ground.copy()
    zones = {
        str(group): CLAN_ANCHORS[n % len(CLAN_ANCHORS)]
        for n, group in enumerate(attendance)
    }
    placements = {}

    def put(ident, zone, point, anchor):
        x, y = point
        placements[ident] = {
            "x": x,
            "y": y,
            "base": list(anchor),
            "zone": zone,
            "group": roster[ident]["group"],
            "role": roster[ident]["role"],
        }

    def put_on_ground(ident, zone, anchor):

        if not available:
            available.extend(ground)
        x, y = anchor
        point = min(available, key=lambda slot: (slot[0] - x) ** 2 + (slot[1] - y) ** 2)
        available.remove(point)
        put(ident, zone, point, anchor)

    leaders = {}
    roles = {}
    for ident, row in roster.items():
        if row["role"] == "leader":
            leaders.setdefault(row["group"], ident)
        elif row["role"] == "deputy":
            roles[ident] = "deputies"
        elif row["role"] in ("medicine cat", "medicine cat apprentice"):
            roles[ident] = "medicine"
    for ident, perch in zip(leaders.values(), LEADER_PERCHES):
        put(ident, "leaders", perch, perch)

    graph = {}
    for ids in social:
        for ident in ids:
            for other in ids:
                if roster[ident]["group"] != roster[other]["group"]:
                    graph.setdefault(ident, set()).add(other)
    visited = set()
    pair_index = 0
    for start in sorted(graph):
        if start in visited:
            continue
        pending = [start]
        component = []
        while pending:
            ident = pending.pop()
            if ident not in visited:
                visited.add(ident)
                component.append(ident)
                pending.extend(sorted(graph[ident]))
        if any(roster[ident]["role"] == "leader" for ident in component):
            continue
        role_zones = {roles[ident] for ident in component if ident in roles}
        if len(role_zones) > 1:
            continue
        zone = next(iter(role_zones), "interaction")
        anchor = ROLE_ANCHORS.get(
            zone, INTERACTION_ANCHORS[pair_index % len(INTERACTION_ANCHORS)]
        )
        pair_index += 1
        for ident in sorted(component):
            put_on_ground(ident, zone, anchor)

    for ident, row in roster.items():
        if ident not in placements:
            group = row["group"]
            zone = roles.get(ident, "clan:" + group)
            put_on_ground(ident, zone, ROLE_ANCHORS.get(zone, zones[group]))
    saved = {
        "version": 1,
        "venue": VENUE,
        "fingerprint": fingerprint,
        "placements": placements,
        "zones": {group: list(anchor) for group, anchor in zones.items()},
        "pairs": social,
    }
    report["island_layout"] = saved
    return saved
