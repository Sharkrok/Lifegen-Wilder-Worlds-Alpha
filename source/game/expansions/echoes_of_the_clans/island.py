from hashlib import sha256
from random import Random


VENUE = "fourtrees"
ART_CROP = (0, 68, 300, 200)

# Paw positions on the 300-pixel artwork, from the crest to the foot of the rock.
LEADER_PERCHES = (
    (151, 146), (157, 161), (183, 130), (138, 162), (174, 150), (165, 135),
    (188, 143), (144, 155), (164, 151),
)
DEPUTIES = ((123, 177), (135, 193), (106, 179), (141, 177), (115, 191), (104, 195))
MEDICINE = ((155, 211), (169, 206), (181, 212), (194, 206))
CLAN_ANCHORS = ((63, 215), (115, 232), (218, 233), (167, 239), (245, 207), (79, 243))
ROLE_ANCHORS = {"deputies": (123, 186), "medicine": (174, 207)}
INTERACTION_ANCHORS = ((133, 230), (212, 226), (168, 242), (91, 218))


def medicine_places(count):
    """Stagger a second row when the healers and their apprentices fill the first."""
    if count <= len(MEDICINE):
        return MEDICINE
    columns = (count + 1) // 2
    return tuple(
        (round(151 + col * 42 / (columns - 1)) + 3 * row, 201 + 12 * row)
        for row in range(2) for col in range(columns)
    )


def on_grass(x, y):
    """Keep the audience off the rock, tree roots and foreground branches."""
    # These are safe paw positions. The edges include room for a raised tail
    # and the full width of a 40-pixel sprite, even when facing the other way.
    if not (44 <= x <= 259 and 193 <= y <= 263):
        return False
    if y >= 257:
        return 148 <= x <= 184
    if y >= 248:
        return 89 <= x <= 186
    if y >= 239:
        return 66 <= x <= 188 or 216 <= x <= 240
    if y >= 211 and x > 250:
        return False
    if x < 94:
        return y >= 202
    if x > 205:
        return y >= 195
    return y >= (210 if x < 143 else 225)


AUDIENCE = tuple(
    (x, y) for y in (197, 207, 218, 230, 242, 254)
    for x in range(44 + y % 8, 260, 12)
    if on_grass(x, y)
)

# Leave gaps at the edges of the groups so a late arrival can still sit down.
OPENINGS = ((212, 197), (44, 203), (45, 235), (171, 262), (104, 255), (240, 247))


def open_seat(positions, ident):
    """Check both sides of a cat against the paw positions drawn at Fourtrees."""
    cat = positions.get(ident)
    if not cat or cat["zone"] == "leaders":
        return None
    # Try level ground first, then a step ahead or behind in a staggered group.
    # Leave a full sprite's width between the new seat and every other neighbour.
    for dy in (2, -4, 5):
        y = cat["y"] + dy
        choices = []
        for side in (-1, 1):
            x = cat["x"] + 11 * side
            if not on_grass(x, y):
                continue
            gap = min(
                ((p["x"] - x)**2 + (p["y"] - y)**2
                 for i, p in positions.items() if i != ident), default=10000
            )
            if gap >= 16**2:
                choices.append((gap, x, y))
        if choices:
            return max(choices)[1:]
    return None


def clustered(report, positions, player_id):
    """Arrange the crowd in loose knots without changing the saved island grid."""
    rng = Random(f"{report['id']}|clearing")
    placed = {}
    partners = {}
    for i, p in positions.items():
        if p["zone"] == "leaders" or p.get("role") in ("deputy", "medicine cat", "medicine cat apprentice"):
            placed[i] = p["x"], p["y"]

    for pair in report.get("seating_connections", ()):
        if len(pair) != 2:
            continue
        a, b = pair
        if player_id in pair or a in partners or b in partners or a == b:
            continue
        if all(i in positions and i not in placed for i in pair):
            partners[a], partners[b] = b, a

    def clearance(x, y, ignore=None):
        return min(((x - px)**2 + (y - py)**2 for i, (px, py) in placed.items()
                    if i != ignore), default=9999)

    def next_to(friend):
        a, b = placed[friend]
        choices = [(a + dx, b + dy) for dx in (-9, 9) for dy in (-4, 2, 4)]
        choices = [point for point in choices if on_grass(*point)]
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
        x = round(.63 * p["x"] + .37 * bx) + rng.randint(-4, 4)
        y = round(.63 * p["y"] + .37 * by) + rng.randint(-4, 4)
        if not on_grass(x, y):
            x, y = min(AUDIENCE, key=lambda slot: (slot[0] - x)**2 + (slot[1] - y)**2)
        best = (-1, x, y)
        for radius in range(0, 46, 3):
            for _ in range(6 if radius else 1):
                a = x + rng.randint(-radius, radius)
                b = y + rng.randint(-radius, radius)
                if not on_grass(a, b):
                    continue
                if any(max(abs(a - u), abs(b - v)) < 16 for u, v in OPENINGS):
                    continue
                score = clearance(a, b)
                if score > best[0]:
                    best = score, a, b
                if score >= 10**2:
                    break
            if best[0] >= 10**2:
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
    ground = list(AUDIENCE)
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

    healers = medicine_places(sum(zone == "medicine" for zone in roles.values()))
    for zone, points in (("deputies", DEPUTIES), ("medicine", healers)):
        members = (i for i in roles if roles[i] == zone)
        for point, ident in zip(points, members):
            put(ident, zone, point, ROLE_ANCHORS[zone])
        for ident in members:
            put_on_ground(ident, zone, ROLE_ANCHORS[zone])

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
            if ident not in placements:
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
