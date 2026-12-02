"""Serve fictional Open Library, IGDB, and TMDB responses on loopback."""

import argparse
import copy
from pathlib import Path
import re
import time

from flask import Flask, abort, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from werkzeug.serving import make_server

from .fixtures import igdb, open_library, tmdb
from .igdb_query import execute, integer

ASSETS = Path(__file__).resolve().parent / "assets"
IGDB_CLIENT = "mock-igdb-client"
IGDB_SECRET = "mock-igdb-secret"
IGDB_TOKEN = "mock-igdb-token"
TMDB_TOKEN = "mock-tmdb-token"
TMDB_KEY = "mock-tmdb-key"


def application():
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    books, games, screen = open_library(), igdb(), tmdb()

    def find(records, key, value):
        record = next((r for r in records if r.get(key) == value), None)
        if record is None:
            abort(404)
        return copy.deepcopy(record)

    def number(name, default, low=1, high=10000):
        return integer(request.args.get(name, str(default)), name, low, high)

    @app.after_request
    def headers(response):
        response.headers["X-Metadata-Mock"] = "fictional-local-data"
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(ValueError)
    def bad_input(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    @app.before_request
    def controls_and_authentication():
        status = request.headers.get("X-Mock-Status")
        if status:
            if status not in {"429", "503"}:
                raise ValueError("X-Mock-Status accepts 429 or 503.")
            response = jsonify(error="Simulated metadata provider failure.")
            response.status_code = int(status)
            if status == "429":
                response.headers["Retry-After"] = "2"
            return response
        delay = request.headers.get("X-Mock-Delay-Ms", "0")
        time.sleep(integer(delay, "X-Mock-Delay-Ms", 0, 5000) / 1000)
        if request.path.startswith("/igdb/v4/"):
            if (
                request.headers.get("Client-ID") != IGDB_CLIENT
                or request.headers.get("Authorization") != f"Bearer {IGDB_TOKEN}"
            ):
                return (
                    jsonify(message="Use the documented fictional IGDB credentials."),
                    401,
                )
        if request.path.startswith("/tmdb/3/"):
            if (
                request.headers.get("Authorization") != f"Bearer {TMDB_TOKEN}"
                and request.args.get("api_key") != TMDB_KEY
            ):
                return (
                    jsonify(
                        status_code=7,
                        status_message="Invalid mock API key.",
                        success=False,
                    ),
                    401,
                )

    @app.get("/")
    def index():
        root = request.host_url.rstrip("/")
        return jsonify(
            service="Personal Lib fictional metadata mocks",
            fictional=True,
            providers={
                "openlibrary": root + "/openlibrary",
                "openlibrary_covers": root + "/openlibrary/covers",
                "igdb": root + "/igdb/v4",
                "igdb_images": root + "/images/igdb",
                "igdb_token": root + "/twitch/oauth2/token",
                "tmdb": root + "/tmdb/3",
                "tmdb_images": root + "/images/tmdb",
            },
            examples={
                "book": "The Copper Observatory",
                "game": "The Clockwork Grove",
                "movie": "After the Rain",
                "series": "Signals from the North",
            },
        )

    @app.get("/health")
    def health():
        return jsonify(ok=True, fictional=True)

    def matching_editions(work, params):
        result = [e for e in books["editions"] if {"key": work["key"]} in e["works"]]
        isbn = re.sub(r"[-\s]", "", params.get("isbn", ""))
        if isbn:
            result = [e for e in result if isbn in e.get("isbn_13", [])]
        return result

    @app.get("/openlibrary/search.json")
    def book_search():
        docs = []
        for work in books["works"]:
            editions = matching_editions(work, request.args)
            if not editions:
                continue
            author_keys = [a["author"]["key"] for a in work["authors"]]
            author_names = [
                a["name"] for a in books["authors"] if a["key"] in author_keys
            ]
            haystack = " ".join(
                [
                    work["title"],
                    *author_names,
                    *(isbn for e in editions for isbn in e.get("isbn_13", [])),
                ]
            ).casefold()
            q = request.args.get("q", "").strip()
            if q.lower().startswith("isbn:"):
                q = re.sub(r"[-\s]", "", q[5:])
            if not all(w in haystack for w in q.casefold().split()):
                continue
            if not all(
                w in work["title"].casefold()
                for w in request.args.get("title", "").casefold().split()
            ):
                continue
            author_words = set(re.findall(r"\w+", " ".join(author_names).casefold()))
            if not all(
                w in author_words
                for w in re.findall(r"\w+", request.args.get("author", "").casefold())
            ):
                continue
            doc = {
                "key": work["key"],
                "title": work["title"],
                "author_key": [key.rsplit("/", 1)[-1] for key in author_keys],
                "author_name": author_names,
                "first_publish_year": int(work["first_publish_date"]),
                "edition_count": len(
                    [e for e in books["editions"] if {"key": work["key"]} in e["works"]]
                ),
                "edition_key": [e["key"].rsplit("/", 1)[-1] for e in editions],
                "isbn": [i for e in editions for i in e.get("isbn_13", [])],
                "publisher": sorted(
                    {p for e in editions for p in e.get("publishers", [])}
                ),
                "language": ["eng"],
                "editions": {
                    "numFound": len(editions),
                    "start": 0,
                    "docs": copy.deepcopy(editions),
                },
            }
            if work["covers"]:
                doc["cover_i"] = work["covers"][0]
            pages = [e["number_of_pages"] for e in editions if "number_of_pages" in e]
            if pages:
                doc["number_of_pages_median"] = sorted(pages)[len(pages) // 2]
            fields = request.args.get("fields")
            if fields and fields != "*":
                doc = {
                    k: v
                    for k, v in doc.items()
                    if k in {f.strip() for f in fields.split(",")}
                }
            docs.append(doc)
        limit = number("limit", 20, high=100)
        page = number("page", 1, high=100000)
        offset = number("offset", (page - 1) * limit, low=0, high=10000000)
        return jsonify(
            numFound=len(docs),
            numFoundExact=True,
            start=offset,
            docs=docs[offset : offset + limit],
        )

    @app.get("/openlibrary/works/<work_id>.json")
    def work_detail(work_id):
        return jsonify(find(books["works"], "key", f"/works/{work_id}"))

    @app.get("/openlibrary/works/<work_id>/editions.json")
    def work_editions(work_id):
        work = find(books["works"], "key", f"/works/{work_id}")
        editions = matching_editions(work, {})
        offset = number("offset", 0, low=0)
        limit = number("limit", 20, high=100)
        return jsonify(
            size=len(editions),
            entries=editions[offset : offset + limit],
            links={"self": request.full_path.rstrip("?")},
        )

    @app.get("/openlibrary/books/<edition_id>.json")
    def edition_detail(edition_id):
        return jsonify(find(books["editions"], "key", f"/books/{edition_id}"))

    @app.get("/openlibrary/authors/<author_id>.json")
    def author_detail(author_id):
        return jsonify(find(books["authors"], "key", f"/authors/{author_id}"))

    @app.get("/openlibrary/isbn/<isbn>.json")
    def isbn_detail(isbn):
        isbn = re.sub(r"[-\s]", "", isbn)
        edition = next(
            (e for e in books["editions"] if isbn in e.get("isbn_13", [])), None
        )
        if edition is None:
            abort(404)
        return jsonify(copy.deepcopy(edition))

    @app.post("/twitch/oauth2/token")
    def token():
        values = request.args.to_dict() | request.form.to_dict()
        if values.get("grant_type") != "client_credentials":
            return jsonify(error="unsupported_grant_type"), 400
        if (
            values.get("client_id") != IGDB_CLIENT
            or values.get("client_secret") != IGDB_SECRET
        ):
            return jsonify(error="invalid_client"), 401
        return jsonify(access_token=IGDB_TOKEN, expires_in=3600, token_type="bearer")

    @app.post("/igdb/v4/<table>")
    def igdb_query(table):
        if table not in games:
            abort(404)
        try:
            body = request.get_data().decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("IGDB queries must be UTF-8 text.") from None
        records = execute(body, table, games)

        def local_urls(value):
            if isinstance(value, dict):
                return {k: local_urls(v) for k, v in value.items()}
            if isinstance(value, list):
                return [local_urls(v) for v in value]
            if isinstance(value, str) and value.startswith("/images/"):
                return request.host_url.rstrip("/") + value
            return value

        return jsonify(local_urls(records))

    @app.get("/tmdb/3/search/<kind>")
    def screen_search(kind):
        if kind not in screen:
            abort(404)
        if not request.args.get("query", "").strip():
            raise ValueError("query is required.")
        words = request.args["query"].casefold().split()
        title_key, date_key = (
            ("title", "release_date") if kind == "movie" else ("name", "first_air_date")
        )
        year = request.args.get(
            "primary_release_year" if kind == "movie" else "first_air_date_year",
            request.args.get("year", ""),
        )
        if year:
            integer(year, "year", 1000, 9999)
        results = []
        for item in screen[kind]:
            if not all(w in item[title_key].casefold() for w in words) or (
                year and not item[date_key].startswith(year)
            ):
                continue
            fields = {
                "id",
                title_key,
                f"original_{title_key}",
                date_key,
                "overview",
                "poster_path",
                "backdrop_path",
                "original_language",
                "adult",
                "popularity",
                "vote_average",
                "vote_count",
            }
            result = {k: v for k, v in item.items() if k in fields}
            result["genre_ids"] = [g["id"] for g in item["genres"]]
            if kind == "tv":
                result["origin_country"] = item["origin_country"]
            results.append(result)
        page = number("page", 1)
        offset = (page - 1) * 20
        return jsonify(
            page=page,
            total_results=len(results),
            total_pages=(len(results) + 19) // 20,
            results=results[offset : offset + 20],
        )

    @app.get("/tmdb/3/<kind>/<int:item_id>")
    def screen_detail(kind, item_id):
        item = find(screen.get(kind, []), "id", item_id)
        appended = request.args.get("append_to_response", "")
        if appended not in ("", "credits"):
            raise ValueError("Mock TMDB supports append_to_response=credits.")
        if not appended:
            item.pop("credits", None)
        return jsonify(item)

    @app.get("/tmdb/3/<kind>/<int:item_id>/credits")
    def screen_credits(kind, item_id):
        return jsonify(find(screen.get(kind, []), "id", item_id)["credits"])

    @app.get("/tmdb/3/configuration")
    def screen_configuration():
        return jsonify(
            images={
                "base_url": request.host_url + "images/tmdb/",
                "secure_base_url": request.host_url + "images/tmdb/",
                "poster_sizes": ["w92", "w185", "w342", "w500", "original"],
                "backdrop_sizes": [],
                "logo_sizes": [],
                "profile_sizes": [],
                "still_sizes": [],
            },
            change_keys=[],
        )

    def artwork(kind):
        return send_from_directory(ASSETS, kind + ".jpg", mimetype="image/jpeg")

    @app.get("/openlibrary/covers/b/<key_type>/<value>-<size>.jpg")
    def book_cover(key_type, value, size):
        valid = size in {"S", "M", "L"} and (
            (
                key_type == "id"
                and any(
                    value == str(c)
                    for e in books["editions"]
                    for c in e.get("covers", [])
                )
            )
            or (
                key_type == "isbn"
                and any(
                    value in e.get("isbn_13", []) and e.get("covers")
                    for e in books["editions"]
                )
            )
            or (
                key_type == "olid"
                and any(
                    e["key"] == f"/books/{value}" and e.get("covers")
                    for e in books["editions"]
                )
            )
        )
        if not valid:
            abort(404)
        return artwork("book")

    @app.get("/images/igdb/<size>/<image_id>.jpg")
    def game_cover(size, image_id):
        if size not in {
            "t_thumb",
            "t_cover_small",
            "t_cover_big",
            "t_720p",
            "t_1080p",
            "t_original",
        } or not any(c["image_id"] == image_id for c in games["covers"]):
            abort(404)
        return artwork("game")

    @app.get("/images/tmdb/<size>/<filename>.jpg")
    def screen_cover(size, filename):
        if size in {"w92", "w185", "w342", "w500", "original"}:
            for kind in ("movie", "tv"):
                if any(i["poster_path"] == f"/{filename}.jpg" for i in screen[kind]):
                    return artwork("film" if kind == "movie" else "series")
        abort(404)

    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5103)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    try:
        server = make_server("127.0.0.1", args.port, application(), threaded=True)
        print(
            f"Fictional metadata mocks: http://127.0.0.1:{args.port} (Ctrl+C to stop)",
            flush=True,
        )
        try:
            server.serve_forever()
        finally:
            server.server_close()
    except KeyboardInterrupt:
        return 0
    except OSError as error:
        print(f"Mock server failed: {error}")
        return 1
    return 0
