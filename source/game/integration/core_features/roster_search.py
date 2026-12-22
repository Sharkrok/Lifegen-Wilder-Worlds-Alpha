"""Name and exact-ID searches over native cat objects, without loading cats."""


def id_query(query):
    query = query.strip()
    if query.startswith('#'):
        return query[1:].strip()
    if query.lower().startswith('id:'):
        return query[3:].strip()
    return None


def matches(cat, query, exact=False):
    query = query.strip()
    identifier = id_query(query)
    if identifier is not None:
        return bool(identifier) and str(cat.ID) == identifier
    if not query or query == 'name search':
        return not exact
    name = str(cat.name).lower()
    return str(cat.ID) == query or (name == query.lower() if exact else query.lower() in name)


def recorded(cats):
    return [cat for cat in cats if cat.moons >= 0 and not getattr(cat, 'faded', False)]
