# Mock metadata services

A standalone local HTTP server emulating a subset of Open Library, IGDB, and
TMDB. All records, people, companies, identifiers, and artwork are invented demo
examples. It makes no outbound requests and never opens the library database.
No real accounts, credentials, or API keys are used.

## Run

From the Personal Lib project directory, after installing its Python dependencies:

```sh
.venv/bin/python -m mock_metadata
```

The service binds to **http://127.0.0.1:5103**. Personal Lib runs independently
on port 5102. Start each in its own terminal. Stop the mock with Ctrl+C.
On Windows, use `.venv\Scripts\python.exe` instead of `.venv/bin/python`.

Choose another port with `--port 5203`. Two separate servers cannot bind the
same address and port. The root URL lists the service addresses and sample
queries; `/health` returns a JSON readiness response.

All mock code, fixtures, artwork, and tests live in this directory. The library
package does not import it; there are no mock-specific package dependencies,
database migrations, or changes to the catalog UI or CLI.

## Addresses and fictional credentials

| Service | Local address |
| --- | --- |
| Open Library | `http://127.0.0.1:5103/openlibrary` |
| Open Library covers | `http://127.0.0.1:5103/openlibrary/covers` |
| IGDB API | `http://127.0.0.1:5103/igdb/v4` |
| IGDB images | `http://127.0.0.1:5103/images/igdb` |
| Twitch token endpoint | `http://127.0.0.1:5103/twitch/oauth2/token` |
| TMDB API, movies and series | `http://127.0.0.1:5103/tmdb/3` |
| TMDB images | `http://127.0.0.1:5103/images/tmdb` |

Open Library needs no authentication. IGDB accepts only `Client-ID:
mock-igdb-client` and `Authorization: Bearer mock-igdb-token`. Its token endpoint
accepts `client_id=mock-igdb-client`, `client_secret=mock-igdb-secret`, and
`grant_type=client_credentials`, using form data or query parameters.
It returns a fixed dummy token; token expiry is not enforced.

TMDB accepts either `Authorization: Bearer mock-tmdb-token` or the query parameter
`api_key=mock-tmdb-key`. These literal strings are fictional examples and cannot
authenticate against the real providers. Images are public, as with the providers.

## Open Library

```sh
curl 'http://127.0.0.1:5103/openlibrary/search.json?q=copper'
curl 'http://127.0.0.1:5103/openlibrary/works/OL9001W.json'
curl 'http://127.0.0.1:5103/openlibrary/works/OL9001W/editions.json'
curl 'http://127.0.0.1:5103/openlibrary/books/OL9001M.json'
curl 'http://127.0.0.1:5103/openlibrary/authors/OL9001A.json'
curl 'http://127.0.0.1:5103/openlibrary/isbn/9780000000002.json'
```

Search accepts plain-text `q`, `title`, `author`, `isbn`, `fields`, `page`,
`offset`, and `limit` (1-100). `q=isbn:9780000000002` is also supported. ISBN
lookup accepts hyphens. Search returns work records with edition references;
work detail and edition detail remain distinct. The Copper Observatory has
paperback and illustrated hardcover editions with different page counts,
publishers, dates, and synthetic ISBNs. Night Maps has no page count or cover.

Cover routes support `/b/id/801-M.jpg`, `/b/isbn/9780000000002-L.jpg`, and
`/b/olid/OL9001M-S.jpg`, relative to the covers address. Unknown identifiers and
missing covers return 404. This mock does not return a blank-image fallback.

## IGDB

```sh
curl -X POST 'http://127.0.0.1:5103/twitch/oauth2/token' \
  -d 'client_id=mock-igdb-client' \
  -d 'client_secret=mock-igdb-secret' \
  -d 'grant_type=client_credentials'

curl 'http://127.0.0.1:5103/igdb/v4/games' \
  -H 'Client-ID: mock-igdb-client' \
  -H 'Authorization: Bearer mock-igdb-token' \
  -H 'Content-Type: text/plain' \
  --data 'search "Clockwork"; fields name,summary,first_release_date,version_title,cover.*,platforms.name,involved_companies.company.name; limit 10;'
```

Supported POST endpoints: `games`, `covers`, `platforms`, `genres`, `companies`,
and `involved_companies`.

Supported query clauses:

- `search "text";` searches names, including quoted strings with escaped characters.
- `fields name,cover.image_id;` selects fields. `fields *;` returns raw records.
  Nested field expansion and nested `*` are supported. IDs are included by default.
- `where id=101;`, `where id=(101,102);`, or `where platforms=(6,48);` filters
  records. Combine these conditions with `&`.
- `sort name asc;`, `sort id desc;`, or sorting by `first_release_date`.
- `limit 10;` (1-500) and `offset 0;` paginate results.

Every clause ends in a semicolon. Unsupported clauses, operators, and malformed
queries return 400 rather than being silently ignored. This is not a complete
APICalypse implementation. Empty query bodies return IDs for the first ten records.

The Clockwork Grove has original and remastered matches. Atlas Railway has no
cover. Game release dates use Unix timestamps. Image URLs point at this server;
the image ID can also be combined with the local images address and an IGDB
size, such as `/t_cover_big/demo-game-101.jpg`.

## TMDB: movies and series

```sh
curl 'http://127.0.0.1:5103/tmdb/3/search/movie?query=rain' \
  -H 'Authorization: Bearer mock-tmdb-token'
curl 'http://127.0.0.1:5103/tmdb/3/movie/201?append_to_response=credits' \
  -H 'Authorization: Bearer mock-tmdb-token'
curl 'http://127.0.0.1:5103/tmdb/3/search/tv?query=signals' \
  -H 'Authorization: Bearer mock-tmdb-token'
curl 'http://127.0.0.1:5103/tmdb/3/tv/301' \
  -H 'Authorization: Bearer mock-tmdb-token'
```

Search accepts `query`, `page`, and `year`; movie search also accepts
`primary_release_year`, and TV search accepts `first_air_date_year`.
Pages contain up to 20 results. Movie results use `title` and `release_date`;
series results use `name` and `first_air_date`. Detail responses include runtime
or season/episode counts, production companies, languages, and descriptions.
Movie directors appear in credits; series creators appear in `created_by`.

Credits are available at `/movie/201/credits` or `/tv/301/credits`, or with
`append_to_response=credits` on a detail request. `/configuration` supplies the
local image base address and supported poster sizes. Combine that base with a
size and the returned `poster_path`. No request to an external image host is needed.

The Glass Harbour has two movie matches with different release years. Signals
from the North has two series matches. Blue Hour has a null runtime and poster.
Missing IDs return 404; a search with no matches returns an empty results array.
The TVDB API is not emulated.

## Failure cases and boundaries

Any request can include `X-Mock-Status: 429` or `X-Mock-Status: 503` to receive a
simulated failure. A 429 response includes `Retry-After: 2`. Add
`X-Mock-Delay-Ms: 1000` for a one-second delay; the maximum is 5,000 ms. Controls
apply only to that request and do not change later requests.

```sh
curl -i 'http://127.0.0.1:5103/openlibrary/search.json?q=copper' \
  -H 'X-Mock-Status: 429'
```

This is a deterministic, read-only development fixture, not a full provider
replica. Locale, regional release, and adult-content options do not change the
English, all-ages fictional records. Artwork is shared by media category; size
variants return the same 160-by-240 JPEG. The original SVG artwork is alongside
the JPEG files in `assets/`. Unknown image IDs return 404. Requests larger than
64 KiB return 413. CORS is not enabled; these are server-to-server endpoints.

## Tests and references

From the project directory:

```sh
.venv/bin/python -m unittest discover -s mock_metadata/tests -v
```

Tests exercise provider response structures, edition and company references,
authentication, query parsing, pagination, absent metadata, image responses,
error simulation, and validation. No running server or network is required.

Provider references: [Open Library](https://openlibrary.org/dev/docs/api/books),
[IGDB](https://api-docs.igdb.com/), and
[TMDB](https://developer.themoviedb.org/reference/intro/getting-started).
