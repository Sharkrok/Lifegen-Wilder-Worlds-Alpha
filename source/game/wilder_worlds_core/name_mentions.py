from collections import defaultdict
from html import escape
from html.parser import HTMLParser
from functools import lru_cache
import json, re
from urllib.parse import quote, unquote

PREFIX = "cat-preview://"


@lru_cache(maxsize=16)
def name_pattern(names):

    return (
        re.compile(
            r"(?<!\w)(?:"
            + "|".join(re.escape(n) for n in sorted(names, key=lambda n: (-len(n), n)))
            + r")(?!\w)"
        )
        if names
        else None
    )


def named_in(text, labels):
    pattern = name_pattern(frozenset(labels.values()))
    found = set(pattern.findall(text)) if pattern and isinstance(text, str) else set()
    return {key: label for key, label in labels.items() if label in found}


def available(cat):
    return (
        cat is not None
        and not getattr(cat, "faded", False)
        and getattr(cat, "moons", -1) >= 0
    )


def catalog(cats):
    names = defaultdict(list)
    for identifier, cat in cats.items():
        if available(cat):
            names[str(cat.name)].append(str(identifier))
    return {name: tuple(sorted(ids)) for name, ids in names.items() if name}


def recorded_catalog(participants, cats, *, involved):

    if (
        not isinstance(participants, (list, tuple))
        or not isinstance(involved, (list, tuple))
        or any(not isinstance(i, str) or not i for i in involved)
        or len(involved) != len(set(involved))
    ):
        return {}
    seen = set()
    names = defaultdict(list)
    for row in participants:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("id"), str)
            or row["id"] not in involved
            or row["id"] in seen
            or not isinstance(row.get("name"), str)
            or not row["name"]
        ):
            return {}
        identifier = row["id"]
        seen.add(identifier)
        cat = cats.get(identifier)
        if available(cat) and str(getattr(cat, "ID", "")) == identifier:
            names[row["name"]].append(identifier)
    return {name: tuple(sorted(ids)) for name, ids in names.items()}


def recorded_text(text, cats, involved, snapshots):
    """Bind this passage before a larger text box sees the rest of the roster."""
    if not isinstance(involved, (list, tuple)) or not isinstance(snapshots, dict):
        return bound(escape(text), {})
    participants = []
    for identifier in involved:
        if not isinstance(identifier, str):
            return bound(escape(text), {})
        cat = cats.get(identifier)
        if not available(cat):
            continue
        name = snapshots.get(identifier, str(cat.name))
        if isinstance(name, str) and name:
            participants.append(dict(id=identifier, name=name))
    names = recorded_catalog(participants, cats, involved=involved)
    return bound(escape(text), names)


def journal_text(row, text, cats):
    if row.get("category") != "Event" and not row.get("actors"):
        return escape(text)
    actors = row.get("actors", {})
    names = {
        key: data.get("name") for key, data in actors.items()
        if isinstance(data, dict)
    } if isinstance(actors, dict) else {}
    return recorded_text(text, cats, row.get("cats", []), names)


def target(ids):
    return PREFIX + quote(json.dumps(list(ids), separators=(",", ":")), safe="")


def identifiers(value):
    if not isinstance(value, str):
        return ()
    if value.startswith("cat://"):
        return (unquote(value[6:]),)
    if not value.startswith(PREFIX):
        return ()
    try:
        ids = json.loads(unquote(value[len(PREFIX) :]))
    except (ValueError, TypeError):
        return ()
    if (
        not isinstance(ids, list)
        or not ids
        or any(not isinstance(i, str) or not i for i in ids)
    ):
        return ()
    return tuple(dict.fromkeys(ids))


class Mentions(HTMLParser):
    def __init__(self, names, *, display=False):
        self.display = display
        super().__init__(convert_charrefs=True)
        self.names = names
        self.parts = []
        self.links = {}
        self.excluded = []
        self.spans = []
        self.pattern = name_pattern(frozenset(names))

    def handle_starttag(self, tag, attrs):
        if tag in ("a", "script", "style"):
            self.excluded.append(tag)
        if tag == "span":
            bound = dict(attrs).get("data-ww-name-scope") == "bound"
            self.spans.append(bound)
            if bound:
                self.excluded.append(tag)
                if self.display:
                    return
        self.parts.append(self.get_starttag_text())
        if tag == "a":
            href = dict(attrs).get("href")
            ids = identifiers(href)
            if ids:
                self.links[href] = ids

    def handle_startendtag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if tag == "span":
            if self.spans and self.spans.pop():
                self.excluded.remove(tag)
                if self.display:
                    return
        elif tag in self.excluded:
            self.excluded.remove(tag)
        self.parts.append("</" + tag + ">")

    def handle_data(self, text):
        if self.excluded or self.pattern is None:
            self.parts.append(escape(text, quote=False))
            return
        end = 0
        for match in self.pattern.finditer(text):
            self.parts.append(escape(text[end : match.start()], quote=False))
            href = target(self.names[match[0]])
            self.links[href] = self.names[match[0]]
            self.parts.append('<a href="' + href + '">' + escape(match[0]) + "</a>")
            end = match.end()
        self.parts.append(escape(text[end:], quote=False))

    def handle_comment(self, data):
        self.parts.append("<!--" + data + "-->")


def decorate(text, names, *, display=False):
    parser = Mentions(names, display=display)
    parser.feed(text)
    parser.close()
    value = "".join(parser.parts)
    if display:
        value = re.sub(
            r"""(<a href=["'](?:cat-preview|cat)://[^"']+["']>[^<]+)</a>((?:[’']s\b)?[,.;:!?]+|[’']s\b)""",
            r"\1\2</a>",
            value,
        )
    return value, parser.links


def bound(text, names):

    value, _ = decorate(text, names)
    return '<span data-ww-name-scope="bound">' + value + "</span>"
