"""Small, explicit APICalypse subset used by the fictional IGDB endpoints."""

import copy
import json
import re

RELATIONS = {
    "games": {
        "cover": "covers",
        "platforms": "platforms",
        "genres": "genres",
        "involved_companies": "involved_companies",
    },
    "covers": {"game": "games"},
    "involved_companies": {"company": "companies", "game": "games"},
}
STATEMENT = re.compile(r'\s*(\w+)\s+((?:"(?:\\.|[^"\\])*"|[^;"])+);')
FIELD = re.compile(r"[a-z_][a-z_0-9]*(?:\.(?:[a-z_][a-z_0-9]*|\*))*|\*")


def clauses(body):
    result = {}
    position = 0
    while body[position:].strip():
        match = STATEMENT.match(body, position)
        if not match:
            raise ValueError("Use semicolon-terminated IGDB query clauses.")
        key, value = match[1], match[2].strip()
        if key not in {"fields", "search", "where", "limit", "offset", "sort"}:
            raise ValueError(f"Unsupported mock IGDB clause: {key}.")
        if key in result:
            raise ValueError(f"Duplicate IGDB clause: {key}.")
        result[key] = value
        position = match.end()
    return result


def integer(value, label, low, high):
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError(f"{label} must be a whole number.")
    number = int(value)
    if not low <= number <= high:
        raise ValueError(f"{label} must be between {low} and {high}.")
    return number


def field_tree(fields):
    tree = {"id": {}}
    for field in fields.split(","):
        field = field.strip()
        parts = field.split(".")
        if not FIELD.fullmatch(field) or len(parts) > 8 or "*" in parts[:-1]:
            raise ValueError("Invalid or excessively nested IGDB fields.")
        node = tree
        for key in parts:
            node = node.setdefault(key, {})
    return tree


def project(record, table, tree, tables):
    result = copy.deepcopy(record) if "*" in tree else {}
    for key, children in tree.items():
        if key == "*" or key not in record:
            continue
        value = record[key]
        if not children:
            result[key] = copy.deepcopy(value)
            continue
        target = RELATIONS.get(table, {}).get(key)
        if target:
            references = value if isinstance(value, list) else [value]
            expanded = []
            for ref in references:
                related = next((r for r in tables[target] if r["id"] == ref), None)
                if related:
                    expanded.append(
                        project(related, target, {"id": {}, **children}, tables)
                    )
            result[key] = (
                expanded
                if isinstance(value, list)
                else (expanded[0] if expanded else None)
            )
        elif isinstance(value, dict):
            result[key] = project(value, table, children, tables)
        else:
            raise ValueError(f"Cannot expand IGDB field: {key}.")
    return result


def execute(body, table, tables):
    query = clauses(body)
    records = list(tables[table])
    if "search" in query:
        try:
            search = json.loads(query["search"])
        except ValueError:
            raise ValueError("IGDB search must be a quoted JSON string.") from None
        if not isinstance(search, str):
            raise ValueError("IGDB search must be text.")
        words = search.casefold().split()
        records = [
            r for r in records if all(w in r.get("name", "").casefold() for w in words)
        ]
    if "where" in query:
        for condition in query["where"].split("&"):
            match = re.fullmatch(
                r"\s*(id|platforms)\s*=\s*(\d+|\(\s*\d+(?:\s*,\s*\d+)*\s*\))\s*",
                condition,
            )
            if not match:
                raise ValueError(
                    "Mock IGDB where supports id/platforms = number or (numbers), joined by &."
                )
            key, value = match.groups()
            choices = {int(s.strip()) for s in value.strip("() ").split(",")}
            records = [
                r
                for r in records
                if choices.intersection(
                    r.get(key, []) if isinstance(r.get(key), list) else [r.get(key)]
                )
            ]
    if "sort" in query:
        match = re.fullmatch(
            r"(id|name|first_release_date)\s+(asc|desc)", query["sort"]
        )
        if not match:
            raise ValueError(
                "Mock IGDB sorts id, name, or first_release_date asc/desc."
            )
        key, direction = match.groups()
        records.sort(
            key=lambda r: (r.get(key) is None, r.get(key, "")),
            reverse=direction == "desc",
        )
    limit = integer(query.get("limit", "10"), "limit", 1, 500)
    offset = integer(query.get("offset", "0"), "offset", 0, 100000)
    tree = field_tree(query.get("fields", "id"))
    return [project(r, table, tree, tables) for r in records[offset : offset + limit]]
