# Personal Lib

A local catalog for books, films, series, and games.

Personal Lib separates a work's metadata from the copies you own. Keep a title
on a wishlist without owning it, track reading/viewing/playing status, rate it,
and group different media in named collections. The browser presents a cover
wall and a list view, individual title pages, copy locations, and recent activity.

The included catalog is entirely invented. Titles, creator names, studios,
locations, notes, and copy references are obvious demo examples. Covers are
drawn locally with CSS. There are no remote metadata lookups, accounts, API keys,
streaming services, or external images.

## Get it running

Install Python 3.10+ and Node.js 22.12+ with npm available on `PATH`. The first
install requires Python and npm package registries or suitable local package
caches. No separate database server is needed.

From the project directory:

```sh
python3 scripts/dev_setup.py
```

Windows users can run `py -3 scripts/dev_setup.py`. This prepares `.venv`, installs
the Python package and locked client dependencies, builds React, adds the
fictional collection to an empty database, runs the checks, and serves the app at
**http://127.0.0.1:5102**. Ctrl+C stops it. A populated database is left intact.

To prepare without starting the server:

```sh
python3 scripts/dev_setup.py --no-run
```

For subsequent starts with the existing installation and build:

```sh
.venv/bin/python -m personal_lib serve
```

Use `.venv\Scripts\python.exe` instead of `.venv/bin/python` on Windows.
Activating the virtual environment also makes the equivalent `personal-lib`
command available.

The setup script accepts `--no-install`, `--no-build`, `--no-seed`, `--no-test`
(`-nt`), `--no-run` (`-nr`), `--port`, `--db`, and `--venv`. `--no-build` needs an
existing `client/dist`. `--reset-seed` explicitly discards the current catalog
and recreates the fictional collection. It cannot be combined with `--no-seed`.
Run `python3 scripts/dev_setup.py --help` for descriptions.

## Around the library

**All titles** combines books, films, series, and games. Filter by
media type or status, search across titles, creators, and tags, sort by title,
year, rating, or date added, and switch between cover and list views. Favourites
and wishlist flags are independent of status and copy ownership.

**A title page** shows shared metadata, medium-specific details, notes, and its
owned copies. Status values are `planned`, `active`, and `completed`, displayed
as On the list, In progress, and Completed. Ratings are whole numbers from zero
to five; zero means unrated. The editor supports collections and custom cover
colour palettes.

| Medium | Details | Copy formats |
| --- | --- | --- |
| Book | Pages, ISBN, publisher, language | Paperback, Hardcover, Ebook, Audiobook |
| Film | Runtime, studio, language | Blu-ray, DVD, Digital, VHS |
| Series | Seasons, episodes, studio, language | Blu-ray, DVD, Digital |
| Game | Platform, edition, studio, language | Physical, Digital, Cartridge |

**Owned copies** records format, location, condition, acquisition date, a free-text
reference, and a note. References are labels only; they do not open or import
files. A title may have multiple copies or none. A media-type change is rejected
if an existing copy's format would become invalid.

**Collections** group titles across media. Edit the name, description, colour,
and membership together. Removing a collection keeps its titles. Removing a title
also removes that title's copies and memberships. **Recent activity** records
catalog changes and retains the title name after a title is removed.

## Work from the terminal

The CLI and browser share one database. Use `--help` on any command group. Listing
commands provide the IDs used by editing commands.

```sh
.venv/bin/python -m personal_lib info
.venv/bin/python -m personal_lib titles list --kind book --state active
.venv/bin/python -m personal_lib titles list --wishlist --json
.venv/bin/python -m personal_lib titles show 1
.venv/bin/python -m personal_lib titles state 1 completed
.venv/bin/python -m personal_lib titles favorite 1
.venv/bin/python -m personal_lib titles duplicates
.venv/bin/python -m personal_lib copies list --location "Demo shelf A"
.venv/bin/python -m personal_lib copies add 1 Hardcover --location "Demo shelf B"
.venv/bin/python -m personal_lib collections list
.venv/bin/python -m personal_lib collections add "Demo evening picks" --color ocean
.venv/bin/python -m personal_lib collections include 1 2
.venv/bin/python -m personal_lib activity --limit 10
```

Collection order can be changed with `collections reorder ID TITLE_ID ...`.
Supply every member once. `collections exclude ID TITLE_ID` removes membership;
`titles wishlist ID --off` removes a wishlist flag. Deleting titles, copies,
or collections requires `--yes`.

Create or edit records from JSON using `titles add FILE`, `titles edit ID FILE`,
`copies edit TITLE_ID COPY_ID FILE`, or `collections edit ID FILE`. A filename of
`-` reads standard input. A minimal title document is:

```json
{
  "title": "Demo Orchard Almanac",
  "kind": "book",
  "creators": ["Demo Author"],
  "year": 2024,
  "state": "planned",
  "details": {"pages": 180, "language": "English"},
  "tags": ["demo", "fictional"]
}
```

`titles show ID --json` returns a complete record suitable for editing. Keeping
its `revision` detects an intervening title edit. The `details` fields must match
the media type. `collection_ids` optionally updates membership with a title save;
`title_ids` optionally replaces a collection's members with a collection save.

## Storage and transfers

The database defaults to `data/library.sqlite3` inside this project, even when
the CLI is launched from another directory. Select a different file with
`PERSONAL_LIB_DB` or with `--db PATH` before the command group.

```sh
.venv/bin/python -m personal_lib files export --output library.json
.venv/bin/python -m personal_lib files export --format csv --output titles.csv
.venv/bin/python -m personal_lib files validate library.json
.venv/bin/python -m personal_lib --db data/restored.sqlite3 files import library.json --dry-run
.venv/bin/python -m personal_lib --db data/restored.sqlite3 files import library.json
```

The browser's export menu provides the same JSON and CSV downloads. JSON includes
title metadata, copies, collections, and ordered membership. CSV is a title
summary for spreadsheets, not an import format. Spreadsheet formula prefixes
are escaped in CSV text cells.

Imports remap IDs, run in one transaction, and reject duplicate titles with the
same normalized name, media type, and year. A bad reference or invalid record
rolls back the entire import. `--dry-run` checks without changing records.
`--replace --yes` explicitly replaces the current catalog. JSON transfers omit
activity history and revision numbers. For an exact backup, stop the server and
copy the SQLite file.

`seed-demo` only adds records to an empty library. `reset-demo --yes` replaces
the catalog with the included fictional records.

## Develop and test

Separate fictional Open Library, IGDB, and TMDB HTTP services cover books,
games, films, and series. Run `.venv/bin/python -m mock_metadata` in a separate
terminal to serve them on port 5103. Their code, fixtures, artwork, tests, endpoint
examples, and dummy credentials are contained in [mock_metadata/](mock_metadata/README.md).
They do not access the library database or change the catalog interface.

For browser hot reload, start `.venv/bin/python -m personal_lib serve` in one
terminal and the client in another:

```sh
cd client
npm run dev
```

Open the Vite URL printed by the command. The `/api` proxy expects the backend
on port 5102. The Python server uses the built `client/dist` files.

Run the checks independently:

```sh
.venv/bin/python -m unittest discover -s tests -v
cd client
npm test
npm run format:check
npm run build
```

Python tests cover catalog validation, copy compatibility, collections, revision
conflicts, import/export and rollback, API requests, and terminal usage. Client
tests cover combined filters, sorting, metadata summaries, and isolated drafts.
Tests create temporary databases and leave the catalog in `data/` alone.

For the optional browser check:

```sh
.venv/bin/python -m pip install -r requirements-browser.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python scripts/browser_check.py --screenshots
```

A compatible existing Playwright Chromium installation also works. The script
starts a temporary local server and database, tests catalog editing, copy
management, collection membership, title creation/removal, and responsive
layouts, then cleans up. Screenshots are written to ignored `test-results/`.

## Inside the project

The Python package lives in `src/personal_lib/`. `catalog/` owns title metadata,
`holdings/` owns copies, and `collections/` owns curated groups. `database.py`
manages SQLite transactions; `http.py` exposes the Flask API and built client;
`command_line.py` exposes terminal commands. React catalog views live in
`client/src/catalog/`, with reusable controls and transport in `client/src/shared/`.
Setup and browser utilities live in `scripts/`.

Personal Lib is a single-user local app. The server listens on loopback, has no
login system, and requires a per-process mutation token for browser writes.

Released under the [MIT License](LICENSE).
