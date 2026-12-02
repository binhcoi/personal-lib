import re
from datetime import date

from ..problems import CatalogProblem

KINDS = {
    "book": "Books",
    "film": "Films",
    "series": "Series",
    "music": "Music",
    "game": "Games",
}
STATES = ("planned", "active", "completed")
PALETTES = ("amber", "ocean", "rose", "forest", "violet", "slate")
DETAILS = {
    "book": {
        "pages": "number",
        "isbn": "text",
        "publisher": "text",
        "language": "text",
    },
    "film": {"runtime": "number", "studio": "text", "language": "text"},
    "series": {
        "seasons": "number",
        "episodes": "number",
        "studio": "text",
        "language": "text",
    },
    "music": {
        "tracks": "number",
        "runtime": "number",
        "label": "text",
        "language": "text",
    },
    "game": {
        "platform": "text",
        "edition": "text",
        "studio": "text",
        "language": "text",
    },
}


def mapping(value):
    if not isinstance(value, dict):
        raise CatalogProblem("Expected a JSON object.")
    return value


def string(value, label, maximum=200, optional=False):
    if value is None and optional:
        return ""
    if not isinstance(value, str):
        raise CatalogProblem(f"{label} must be text.", label)
    value = value.strip()
    if not value and not optional:
        raise CatalogProblem(f"Enter {label.lower()}.", label)
    if len(value) > maximum:
        raise CatalogProblem(f"{label} must be at most {maximum} characters.", label)
    return value


def whole(value, label, low=0, high=10000):
    if isinstance(value, bool):
        raise CatalogProblem(f"{label} must be a whole number.", label)
    try:
        result = int(str(value))
    except (ValueError, TypeError):
        raise CatalogProblem(f"{label} must be a whole number.", label) from None
    if not low <= result <= high:
        raise CatalogProblem(f"{label} must be between {low} and {high}.", label)
    return result


def names(value, label, limit=20):
    if not isinstance(value, list) or len(value) > limit:
        raise CatalogProblem(
            f"{label} must be a list with at most {limit} entries.", label
        )
    result = []
    for raw in value:
        name = string(raw, label, 100)
        if name.casefold() not in [s.casefold() for s in result]:
            result.append(name)
    return result


def boolean(value, label):
    if not isinstance(value, bool):
        raise CatalogProblem(f"{label} must be true or false.", label)
    return value


def iso_date(value, label):
    if value in (None, ""):
        return None
    try:
        result = date.fromisoformat(value)
    except (ValueError, TypeError):
        raise CatalogProblem(
            f"{label} must be a valid YYYY-MM-DD date.", label
        ) from None
    if result.isoformat() != value:
        raise CatalogProblem(f"{label} must use YYYY-MM-DD.", label)
    return value


def clean_title(data):
    mapping(data)
    kind = data.get("kind", "book")
    if kind not in KINDS:
        raise CatalogProblem("Choose a media type.", "kind")
    state = data.get("state", "planned")
    if state not in STATES:
        raise CatalogProblem(
            "Choose a valid reading, watching, listening, or playing status.", "state"
        )
    palette = data.get("palette", "amber")
    if palette not in PALETTES:
        raise CatalogProblem("Choose a cover palette.", "palette")
    year = data.get("year")
    if year in (None, ""):
        year = None
    else:
        year = whole(year, "Year", 1, 2200)
    details = mapping(data.get("details", {}))
    extra = set(details) - set(DETAILS[kind])
    if extra:
        raise CatalogProblem(
            "These fields do not belong to this media type: "
            + ", ".join(sorted(extra)),
            "details",
        )
    cleaned = {}
    for key, category in DETAILS[kind].items():
        value = details.get(key)
        if value in (None, ""):
            continue
        cleaned[key] = (
            whole(value, key.replace("_", " ").title(), 1, 100000)
            if category == "number"
            else string(value, key.title(), 150)
        )
    return {
        "title": string(data.get("title"), "Title", 200),
        "subtitle": string(data.get("subtitle"), "Subtitle", 250, True),
        "kind": kind,
        "year": year,
        "creators": names(data.get("creators", []), "Creator", 12),
        "tags": names(data.get("tags", []), "Tag", 20),
        "summary": string(data.get("summary"), "Summary", 5000, True),
        "notes": string(data.get("notes"), "Notes", 10000, True),
        "state": state,
        "wishlist": boolean(data.get("wishlist", False), "Wishlist"),
        "favorite": boolean(data.get("favorite", False), "Favorite"),
        "rating": whole(data.get("rating", 0), "Rating", 0, 5),
        "palette": palette,
        "details": cleaned,
    }
