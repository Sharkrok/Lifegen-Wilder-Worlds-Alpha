from hashlib import sha256
from random import Random


VENUE = "fourtrees"
ART_CROP = (0, 68, 300, 200)

# Paw positions on the 300-pixel artwork, from the crest to the foot of the rock.
LEADER_PERCHES = (
    (151, 143), (161, 158), (185, 130), (145, 157), (178, 145), (168, 132),
    (187, 142), (152, 151), (164, 148),
)
DEPUTIES = ((123, 180), (135, 193), (106, 180), (141, 180), (115, 191), (104, 195))
MEDICINE = ((155, 211), (169, 206), (181, 212), (194, 206))
CLAN_ANCHORS = ((59, 214), (113, 240), (212, 230), (181, 245), (248, 205), (79, 240))
ROLE_ANCHORS = {"deputies": (123, 186), "medicine": (174, 207)}
INTERACTION_ANCHORS = ((135, 237), (218, 226), (168, 246), (91, 222))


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
    # Follow the curve of the hollow under the rock. Each step leaves room
    # above the paws for the seated cat's ears, clear of the groups above.
    for right, top in ((63, 203), (95, 210), (114, 220), (145, 226),
                       (163, 231), (205, 235), (215, 222), (229, 206),
                       (239, 201), (259, 193)):
        if x <= right:
            if y < top:
                return False
            break
    if y >= 257:
        return 148 <= x <= 184
    if y >= 248:
        return 89 <= x <= 186
    if y >= 239:
        return 66 <= x <= 188 or 216 <= x <= 240
    return y < 211 or x <= 250


AUDIENCE = tuple(
    (x, y) for y in (196, 207, 218, 229, 240, 251, 262)
    for x in range(44 + y % 8, 260, 10)
    if on_grass(x, y)
)

def audience_seats(step, rng):
    """Stagger neighbouring groups and leave headroom for the next row's tails."""
    seats = []
    for column, x in enumerate(range(45, 260, step)):
        ground = [y for y in range(193, 264) if on_grass(x, y)]
        if not ground:
            continue
        # A seated cat is taller than the space between two companions.
        height = step + 2
        rows, spare = divmod(ground[-1] - ground[0], height)
        low = 0 if column % 2 else spare // 2
        offsets = sorted(rng.randint(low, low + (spare + 1) // 2) for _ in range(rows + 1))
        seats.extend((x, ground[0] + n * height + offset) for n, offset in enumerate(offsets))
    return seats


def open_seat(positions, ident):
    """Check the entire sitting pose, including a raised tail, on either side."""
    cat = positions.get(ident)
    if not cat or cat["zone"] == "leaders":
        return None
    step = cat.get("spacing", 11)
    for dy in (2, -2, 0, 1, -1, 3, -3, 4, -4, 5, -5):
        y = cat["y"] + dy
        for side in (-1, 1):
            x = cat["x"] + min(step, 11) * side
            if not on_grass(x, y):
                continue
            if all(abs(p["x"] - x) >= step or abs(p["y"] - y) >= step + 2
                   for i, p in positions.items() if i != ident):
                return x, y
    return None


def affinity(a, b):
    """A grudge on either side outweighs familiarity or an old partnership."""
    warmth = []
    for cat, other in ((a, b), (b, a)):
        bond = getattr(cat, "relationships", {}).get(other.ID)
        values = [getattr(bond, key, 0) or 0 for key in ("like", "trust", "comfort", "romance")]
        if min(values) < 0 or getattr(bond, "dislike", 0) > 20:
            return -1
        warmth.append(max(values))
    if b.ID in (getattr(a, "mate", None) or ()) or a.ID in (getattr(b, "mate", None) or ()):
        return 120
    return (2 * min(warmth) + max(warmth)) / 3


def company_pairs(report, audience, player_id, cats):
    """Prefer familiar Clanmates, but let stronger friendships cross Clan lines."""
    from itertools import combinations

    promised = {frozenset(pair) for pair in report.get("seating_connections", ()) if len(pair) == 2}
    pairs = []
    for a, b in combinations((i for i in audience if i != player_id), 2):
        bond = affinity(cats[a], cats[b]) if cats else 0
        if bond < 0:
            continue
        if frozenset((a, b)) in promised:
            pairs.append((200, a, b))
        elif bond >= 18:
            bonus = 12 if audience[a]["group"] == audience[b]["group"] else 0
            pairs.append((bond + bonus, a, b))
    return sorted(pairs, reverse=True)


def clustered(report, positions, player_id, cats=None):
    """Keep the Clan groups together without letting a tail obscure another face."""
    rng = Random(f"{report['id']}|clearing")
    officials = ("leader", "deputy", "medicine cat", "medicine cat apprentice")
    audience = {
        i: p for i, p in positions.items()
        if p["zone"] != "leaders" and p.get("role") not in officials
    }
    if not audience:
        return positions

    # Hold places near each group so joining a friend never moves their neighbours.
    openings = ((45, 205), (56, 220), (109, 255), (178, 263), (210, 229), (254, 196))
    for step in range(12, 0, -1):
        free = audience_seats(step, rng)
        if len(free) >= len(audience) + len(openings):
            break

    for x, y in openings:
        free.remove(min(free, key=lambda point: (point[0] - x)**2 + (point[1] - y)**2))

    def near(i, point):
        p = audience[i]
        return (p["x"] - point[0])**2 + (p["y"] - point[1])**2

    def sit(i, point):
        free.remove(point)
        audience[i].update(x=point[0], y=point[1], spacing=step)

    seated = set()
    for warmth, a, b in company_pairs(report, audience, player_id, cats):
        if a in seated or b in seated:
            continue
        neighbours = [(u, v) for u in free for v in free
                      if abs(u[0] - v[0]) == step and abs(u[1] - v[1]) <= 5]
        if neighbours:
            first, second = min(neighbours, key=lambda uv: near(a, uv[0]) + near(b, uv[1]))
            sit(a, first)
            sit(b, second)
            seated.update((a, b))
            # Bring close friends shoulder to shoulder. Keep the outer cat
            # in front so the raised tail points away from the other face.
            outer, inner = sorted((a, b), key=lambda i: abs(audience[i]["x"] - 150), reverse=True)
            outside, inside = audience[outer], audience[inner]
            if (outside["x"] < 150) == (inside["x"] < 150) and outside["y"] >= inside["y"]:
                shift = 1 if warmth >= 42 else 0
                x = outside["x"] + (shift if outside["x"] < 150 else -shift)
                if on_grass(x, outside["y"]):
                    outside["x"] = x

    # Place the MC last so the rest of the crowd stays put after a choice.
    for i in sorted(audience, key=lambda ident: ident == player_id):
        if i not in seated:
            rivals = [audience[j] for j in seated if cats and affinity(cats[i], cats[j]) < 0]
            def cost(point):
                return near(i, point) + sum(
                    1500 for p in rivals if (point[0] - p["x"])**2 + (point[1] - p["y"])**2 < 23**2
                )
            sit(i, min(free, key=cost))
            seated.add(i)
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
