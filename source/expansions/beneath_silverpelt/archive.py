def date_label(moon, tick=None):
    if tick is None:
        return "Moon " + str(moon) + " (week not recorded)"
    if type(tick) is not int or tick < 0 or tick // 4 != moon:
        raise ValueError("The recorded prophecy date needs review")
    return "Moon " + str(moon) + " - Week " + str(tick % 4 + 1) + " of 4"


def render(arc, *, fetch, viewer=None):
    from html import escape as e

    q = arc["quest"]
    names = arc.get("names", {})

    def name(ident):
        cat = fetch(ident)
        return e(
            names.get(
                str(ident),
                str(cat.name) if cat else "A cat whose name was not preserved",
            )
        )

    lines = [
        "<b>" + e(q["title"]) + "</b>",
        e(q["omen"]),
        "<b>Received</b>: " + date_label(arc["started"], arc.get("ww_started_tick")),
        "<b>Receivers</b>: "
        + ", ".join(
            name(i)
            for i in arc.get(
                "original_receivers", arc.get("receivers", [arc.get("receiver")])
            )
        ),
    ]
    if arc.get("inheritors"):
        lines.append(
            "<b>Carried onward by</b>: "
            + ", ".join(name(i) for i in dict.fromkeys(arc["inheritors"]))
        )
    for ident, role in arc.get("receiver_roles", {}).items():
        lines.append(name(ident) + ": " + e(role))
    lines.append(
        "<b>What the prophecy concerned</b>: "
        + e(
            (arc.get("context") or {}).get(
                "evidence", "The Clan recorded no earlier source for this warning."
            )
        )
    )
    involved = (arc.get("context") or {}).get("ids", [])
    if involved:
        lines.append("Cats involved: " + ", ".join(name(i) for i in involved))
    gift = arc.get("gift")
    if gift:
        lines.append(
            "<b>StarClan gift</b>: "
            + name(gift["cat"])
            + " received "
            + e(
                {
                    "life_guard": "starbound life",
                    "dreamwalking": "dreamwalking",
                    "truthsense": "a sense for deceit",
                }.get(gift["kind"], gift["kind"])
            )
            + " in moon "
            + str(gift["granted"])
            + ". "
            + (
                "It ended in moon " + str(gift["ended"]) + "."
                if gift.get("ended") is not None
                else "The gift remains active."
            )
        )
    else:
        lines.append("<b>StarClan gift</b>: none.")
    if arc.get("party"):
        lines.append(
            "<b>Journey party</b>: " + ", ".join(name(i) for i in arc["party"])
        )
    if arc.get("concluded") is not None:
        lines.append(
            "<b>Conclusion</b>: "
            + e(arc.get("outcome", "unknown"))
            + " in moon "
            + str(arc["concluded"])
            + "."
        )
    lines.append("<b>The prophecy’s history</b>")

    def visible(row):
        audience = row.get("private_to")
        if audience is not None:
            return viewer is not None and str(viewer) == str(audience)

        return row.get("kind") != "gift_discovery"

    timeline = [
        (row.get("moon", arc["started"]), row.get("ww_tick"), row["text"])
        for row in arc.get("journal", [])
        if visible(row)
    ]
    timeline += [
        (row.get("moon", arc["started"]), row.get("ww_tick"), row["text"])
        for row in arc.get("related_events", [])
        if row.get("text") and visible(row)
    ]
    for moon, tick, text in sorted(
        dict.fromkeys(timeline),
        key=lambda row: (row[0], row[1] if row[1] is not None else row[0] * 4),
    ):
        lines.append(date_label(moon, tick) + ": " + e(text))
    interpretations = list(arc.get("interpretations", {}).values())
    if interpretations:
        lines.append("<b>What the healers thought at the time</b>")
        for row in interpretations:
            lines.append(
                date_label(row["moon"], row.get("ww_tick"))
                + " - "
                + e(row["name"])
                + ": "
                + e(row["text"])
            )
    return "<br><br>".join(lines)
