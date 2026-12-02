"""Invented provider records. No data is loaded from the library or the internet."""

from datetime import datetime, timezone


def timestamp(year):
    return int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp())


def open_library():
    works, editions, authors = [], [], []
    specs = [
        ("The Copper Observatory", "A", 2021, 328, "English", 801),
        ("An Atlas of Small Things", "B", 2019, 214, "English", 802),
        ("Letters from the Orchard", "C", 2023, 192, "English", 803),
        ("The Last Botanist", "D", 2020, 412, "English", 804),
        ("A Workshop for Clouds", "E", 2024, 256, "English", 805),
        ("Night Maps", "F", 2018, None, "English", None),
    ]
    for index, (title, author, year, pages, language, cover) in enumerate(specs, 1):
        author_key = f"/authors/OL{9000 + index}A"
        work_key = f"/works/OL{9000 + index}W"
        authors.append({"key": author_key, "name": f"Demo Author {author}"})
        works.append(
            {
                "key": work_key,
                "title": title,
                "description": {
                    "type": "/type/text",
                    "value": f"Fictional demo book: {title}. An invented story for metadata examples.",
                },
                "authors": [{"author": {"key": author_key}}],
                "subjects": ["Fictional demo", "Imaginary places"],
                "first_publish_date": str(year),
                "covers": [cover] if cover else [],
            }
        )
        edition = {
            "key": f"/books/OL{9000 + index}M",
            "title": title,
            "works": [{"key": work_key}],
            "authors": [{"key": author_key}],
            "publish_date": str(year),
            "publishers": ["Demo Press"],
            "languages": [{"key": "/languages/eng"}],
            "physical_format": "Paperback",
            "notes": f"Fictional demo edition in {language}; synthetic ISBN.",
            "isbn_13": [f"97800000000{index - 1}{(2 - 3 * (index - 1)) % 10}"],
            "covers": [cover] if cover else [],
        }
        if pages:
            edition["number_of_pages"] = pages
        editions.append(edition)
    editions.append(
        {
            "key": "/books/OL9101M",
            "title": "The Copper Observatory",
            "works": [{"key": "/works/OL9001W"}],
            "authors": [{"key": "/authors/OL9001A"}],
            "publish_date": "2024",
            "publishers": ["Demo Illustrated Editions"],
            "languages": [{"key": "/languages/eng"}],
            "physical_format": "Hardcover",
            "number_of_pages": 352,
            "isbn_13": ["9780000000101"],
            "covers": [807],
            "notes": "Fictional illustrated demo edition; synthetic ISBN.",
        }
    )
    return {"works": works, "editions": editions, "authors": authors}


def igdb():
    platforms = [
        {"id": 6, "name": "Demo desktop", "abbreviation": "DEMO-PC"},
        {"id": 48, "name": "Demo console", "abbreviation": "DEMO-TV"},
    ]
    genres = [{"id": 9, "name": "Puzzle"}, {"id": 15, "name": "Strategy"}]
    companies = [{"id": 501, "name": "Demo Games Studio"}]
    games, covers, involved = [], [], []
    specs = [
        (101, "The Clockwork Grove", 2022, [6], [9], "Standard", True),
        (102, "Lantern Keep", 2021, [48, 6], [9], "Collector", True),
        (103, "Atlas Railway", 2024, [6], [15], "Standard", False),
        (104, "The Clockwork Grove", 2025, [6, 48], [9], "Remastered", True),
    ]
    for key, name, year, platform_ids, genre_ids, version, has_cover in specs:
        game = {
            "id": key,
            "name": name,
            "slug": f"demo-{key}",
            "summary": f"Fictional demo game: {name}. Explore an entirely invented world.",
            "storyline": "A fictional journey through a world of handmade machines.",
            "first_release_date": timestamp(year),
            "platforms": platform_ids,
            "genres": genre_ids,
            "involved_companies": [key + 500],
            "version_title": version,
            "game_type": 0,
        }
        if has_cover:
            game["cover"] = key + 800
            covers.append(
                {
                    "id": key + 800,
                    "game": key,
                    "image_id": f"demo-game-{key}",
                    "url": f"/images/igdb/t_thumb/demo-game-{key}.jpg",
                    "width": 160,
                    "height": 240,
                }
            )
        games.append(game)
        involved.append(
            {
                "id": key + 500,
                "company": 501,
                "game": key,
                "developer": True,
                "publisher": True,
            }
        )
    return {
        "games": games,
        "covers": covers,
        "platforms": platforms,
        "genres": genres,
        "companies": companies,
        "involved_companies": involved,
    }


def tmdb():
    movies, shows = [], []
    specs = [
        (201, "After the Rain", 2022, 108, True),
        (202, "Paper Horizons", 2020, 121, True),
        (203, "The Glass Harbour", 2017, 97, True),
        (204, "Blue Hour", 2024, None, False),
        (205, "The Glass Harbour", 2025, 112, True),
    ]
    for key, title, year, runtime, has_poster in specs:
        movies.append(
            {
                "id": key,
                "title": title,
                "original_title": title,
                "original_language": "en",
                "release_date": f"{year}-05-12",
                "overview": f"Fictional demo film: {title}. No published film is represented.",
                "runtime": runtime,
                "poster_path": f"/demo-film-{key}.jpg" if has_poster else None,
                "backdrop_path": None,
                "adult": False,
                "genres": [{"id": 18, "name": "Drama"}],
                "production_companies": [
                    {"id": 601, "name": "Demo Pictures", "origin_country": ""}
                ],
                "spoken_languages": [
                    {"english_name": "English", "iso_639_1": "en", "name": "English"}
                ],
                "status": "Released",
                "vote_average": 0.0,
                "vote_count": 0,
                "popularity": 1.0,
                "credits": {
                    "id": key,
                    "cast": [],
                    "crew": [
                        {
                            "id": key + 1000,
                            "name": "Demo Director",
                            "job": "Director",
                            "department": "Directing",
                            "credit_id": f"demo-credit-{key}",
                        }
                    ],
                },
            }
        )
    specs = [
        (301, "Signals from the North", 2021, 2, 16),
        (302, "Rooms Between", 2023, 1, 8),
        (303, "Night Trains", 2019, 3, 18),
        (304, "Signals from the North", 2025, 1, 6),
    ]
    for key, name, year, seasons, episodes in specs:
        shows.append(
            {
                "id": key,
                "name": name,
                "original_name": name,
                "original_language": "en",
                "first_air_date": f"{year}-09-01",
                "overview": f"Fictional demo series: {name}. No published series is represented.",
                "number_of_seasons": seasons,
                "number_of_episodes": episodes,
                "episode_run_time": [45],
                "poster_path": f"/demo-series-{key}.jpg",
                "backdrop_path": None,
                "adult": False,
                "genres": [{"id": 18, "name": "Drama"}],
                "created_by": [
                    {
                        "id": key + 1000,
                        "name": "Demo Series Creator",
                        "credit_id": f"demo-credit-{key}",
                    }
                ],
                "production_companies": [
                    {"id": 602, "name": "Demo Television", "origin_country": ""}
                ],
                "spoken_languages": [
                    {"english_name": "English", "iso_639_1": "en", "name": "English"}
                ],
                "origin_country": [],
                "status": "Ended",
                "in_production": False,
                "vote_average": 0.0,
                "vote_count": 0,
                "popularity": 1.0,
                "credits": {"id": key, "cast": [], "crew": []},
            }
        )
    return {"movie": movies, "tv": shows}
