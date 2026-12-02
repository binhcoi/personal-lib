from .transfer import CatalogFiles


def sample_catalog():
    specs = [
        (
            "The Copper Observatory",
            "A field guide to impossible skies",
            "book",
            ["Demo Author A"],
            2021,
            "amber",
            "active",
            ["fiction", "quiet evenings"],
            {"pages": 328, "publisher": "Demo Press", "language": "English"},
            "Paperback",
            "Reading room",
        ),
        (
            "An Atlas of Small Things",
            "Notes from an imaginary coast",
            "book",
            ["Demo Author B"],
            2019,
            "ocean",
            "completed",
            ["essays", "nature"],
            {"pages": 214, "publisher": "Demo Editions"},
            "Hardcover",
            "Shelf A",
        ),
        (
            "Letters from the Orchard",
            "A novel in twelve letters",
            "book",
            ["Demo Author C"],
            2023,
            "rose",
            "planned",
            ["fiction", "short reads"],
            {"pages": 192, "language": "English"},
            "Paperback",
            "Shelf A",
        ),
        (
            "The Last Botanist",
            "An imagined expedition",
            "book",
            ["Demo Author D"],
            2020,
            "forest",
            "completed",
            ["adventure", "nature"],
            {"pages": 412},
            "Ebook",
            "Digital shelf",
        ),
        (
            "A Workshop for Clouds",
            "Ideas made by hand",
            "book",
            ["Demo Author E"],
            2024,
            "slate",
            "planned",
            ["design", "nonfiction"],
            {"pages": 256},
            "Hardcover",
            "Studio",
        ),
        (
            "Night Maps",
            "Stories for the late train",
            "book",
            ["Demo Author F"],
            2018,
            "violet",
            "planned",
            ["stories", "fiction"],
            {"pages": 284},
            "Audiobook",
            "Digital shelf",
        ),
        (
            "After the Rain",
            "A quiet journey home",
            "film",
            ["Demo Director A"],
            2022,
            "ocean",
            "completed",
            ["drama", "quiet evenings"],
            {"runtime": 108, "studio": "Demo Pictures", "language": "English"},
            "Blu-ray",
            "Media cabinet",
        ),
        (
            "Paper Horizons",
            "The edge of an imaginary city",
            "film",
            ["Demo Director B"],
            2020,
            "amber",
            "planned",
            ["adventure", "weekend"],
            {"runtime": 121, "studio": "Demo Films"},
            "Digital",
            "Digital shelf",
        ),
        (
            "The Glass Harbour",
            "A story about the places we leave",
            "film",
            ["Demo Director C"],
            2017,
            "slate",
            "completed",
            ["drama", "mystery"],
            {"runtime": 97},
            "DVD",
            "Media cabinet",
        ),
        (
            "Blue Hour",
            "One evening, three stories",
            "film",
            ["Demo Director D"],
            2024,
            "violet",
            "planned",
            ["drama", "short reads"],
            {"runtime": 88},
            None,
            "",
        ),
        (
            "Signals from the North",
            "A fictional coastal mystery",
            "series",
            ["Demo Studio A"],
            2021,
            "forest",
            "active",
            ["mystery", "weekend"],
            {"seasons": 2, "episodes": 16, "studio": "Demo Television"},
            "Digital",
            "Digital shelf",
        ),
        (
            "Rooms Between",
            "Stories behind familiar doors",
            "series",
            ["Demo Studio B"],
            2023,
            "rose",
            "planned",
            ["drama"],
            {"seasons": 1, "episodes": 8},
            "Blu-ray",
            "Media cabinet",
        ),
        (
            "Night Trains",
            "Across a world that never existed",
            "series",
            ["Demo Studio C"],
            2019,
            "slate",
            "completed",
            ["documentary", "travel"],
            {"seasons": 3, "episodes": 18},
            "DVD",
            "Media cabinet",
        ),
        (
            "The Clockwork Grove",
            "Build a home among mechanical trees",
            "game",
            ["Demo Developer A"],
            2022,
            "forest",
            "active",
            ["puzzle", "relaxing"],
            {"platform": "Demo desktop", "edition": "Standard"},
            "Digital",
            "Game library",
        ),
        (
            "Lantern Keep",
            "Explore an imaginary castle",
            "game",
            ["Demo Developer B"],
            2021,
            "violet",
            "completed",
            ["adventure", "puzzle"],
            {"platform": "Demo console", "edition": "Collector"},
            "Physical",
            "Media cabinet",
        ),
        (
            "Atlas Railway",
            "Connect a world of little towns",
            "game",
            ["Demo Developer C"],
            2024,
            "amber",
            "planned",
            ["strategy", "relaxing"],
            {"platform": "Demo desktop"},
            None,
            "",
        ),
    ]
    titles = []
    for index, (
        title,
        subtitle,
        kind,
        creators,
        year,
        palette,
        state,
        tags,
        details,
        format_name,
        location,
    ) in enumerate(specs, 1):
        copies = (
            []
            if format_name is None
            else [
                {
                    "format": format_name,
                    "location": location,
                    "condition": "Very good",
                    "acquired_on": f"2025-{(index % 9)+1:02d}-12",
                    "reference": "",
                    "note": "Fictional demo copy.",
                }
            ]
        )
        if index == 1:
            copies.append(
                {
                    "format": "Ebook",
                    "location": "Digital shelf",
                    "condition": "Not applicable",
                    "note": "Fictional second format.",
                }
            )
        titles.append(
            {
                "key": str(index),
                "title": title,
                "subtitle": subtitle,
                "kind": kind,
                "creators": creators,
                "year": year,
                "palette": palette,
                "state": state,
                "tags": tags,
                "details": details,
                "copies": copies,
                "summary": f"{subtitle}. This is an invented {kind} in the fictional demo collection.",
                "notes": "Fictional demo record. No real person or published work is represented.",
                "wishlist": format_name is None,
                "favorite": index in (1, 2, 7, 14, 15),
                "rating": 4 if state == "completed" else 0,
            }
        )
    return {
        "format": "personal-lib",
        "version": 1,
        "titles": titles,
        "collections": [
            {
                "name": "Quiet evenings",
                "description": "Fictional stories for unhurried evenings.",
                "color": "ocean",
                "keys": ["1", "2", "7", "9", "13"],
            },
            {
                "name": "Next on the shelf",
                "description": "A hand-picked selection from the demo catalog.",
                "color": "amber",
                "keys": ["3", "8", "12", "14"],
            },
            {
                "name": "Worlds to explore",
                "description": "Imagined places across books, screens, and games.",
                "color": "forest",
                "keys": ["4", "6", "11", "15", "16"],
            },
        ],
    }


def seed(database, reset=False):
    files = CatalogFiles(database)
    cleaned, collections = files.validate(sample_catalog())
    with database.open(writing=True) as connection:
        occupied = any(
            connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            for table in ("titles", "copies", "collections", "events", "preferences")
        )
        if occupied and not reset:
            return False
        files.load_into(connection, cleaned, collections, replace=reset)
        connection.execute(
            "INSERT OR REPLACE INTO preferences(name,value) VALUES ('demo','true')"
        )
    return True
