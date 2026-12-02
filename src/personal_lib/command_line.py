import argparse
import json
import sys
from pathlib import Path

from .catalog.fields import KINDS, STATES
from .catalog.repository import Catalog
from .collections.service import Collections
from .database import Database
from .fixtures import seed
from .holdings.service import Holdings
from .problems import CatalogProblem
from .transfer import CatalogFiles


def read_json(filename):
    try:
        raw = (
            sys.stdin.read()
            if filename == "-"
            else Path(filename).read_text(encoding="utf-8")
        )
        return json.loads(raw)
    except (OSError, ValueError) as error:
        raise CatalogProblem(f"Could not read JSON: {error}") from None


def output(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def table(rows, fields):
    if not rows:
        print("No matching records.")
        return
    values = []
    for row in rows:
        value_row = []
        for key, label in fields:
            value = row.get(key)
            if isinstance(value, list):
                value = ", ".join(str(v) for v in value)
            value_row.append("" if value is None else str(value))
        values.append(value_row)
    widths = [
        min(52, max(len(label), *(len(row[index]) for row in values)))
        for index, (_, label) in enumerate(fields)
    ]
    print(
        "  ".join(label.ljust(widths[index]) for index, (_, label) in enumerate(fields))
    )
    print("  ".join("-" * width for width in widths))
    for row in values:
        print(
            "  ".join(
                (
                    value[: widths[index] - 1] + "…"
                    if len(value) > widths[index]
                    else value
                ).ljust(widths[index])
                for index, value in enumerate(row)
            )
        )


def arguments():
    root = argparse.ArgumentParser(
        prog="personal-lib",
        description="Catalog books, films, series, music, and games locally.",
    )
    root.add_argument("--db", help="Path to a separate library database")
    commands = root.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="Open the library's web server")
    serve.add_argument("--port", type=int, default=5102)
    commands.add_parser("seed-demo", help="Add invented media to an empty library")
    reset = commands.add_parser(
        "reset-demo", help="Replace the entire library with fictional examples"
    )
    reset.add_argument("--yes", action="store_true")
    commands.add_parser(
        "info", help="Show the database location and catalog statistics"
    )

    titles = commands.add_parser("titles", help="Manage media titles").add_subparsers(
        dest="action", required=True
    )
    listing = titles.add_parser("list")
    listing.add_argument("--query", default="")
    listing.add_argument("--kind", choices=list(KINDS), default="")
    listing.add_argument("--state", choices=STATES, default="")
    listing.add_argument("--favorites", action="store_true")
    listing.add_argument("--wishlist", action="store_true")
    listing.add_argument(
        "--sort", choices=("title", "year", "newest", "rating"), default="title"
    )
    listing.add_argument("--json", action="store_true")
    show = titles.add_parser("show")
    show.add_argument("id", type=int)
    show.add_argument("--json", action="store_true")
    create = titles.add_parser(
        "add", help="Read one title from a JSON file, or - for stdin"
    )
    create.add_argument("file")
    edit = titles.add_parser("edit")
    edit.add_argument("id", type=int)
    edit.add_argument("file")
    remove = titles.add_parser("delete")
    remove.add_argument("id", type=int)
    remove.add_argument("--yes", action="store_true")
    state = titles.add_parser("state")
    state.add_argument("id", type=int)
    state.add_argument("value", choices=STATES)
    for flag in ("favorite", "wishlist"):
        item = titles.add_parser(flag)
        item.add_argument("id", type=int)
        item.add_argument("--off", action="store_true")
    titles.add_parser(
        "duplicates", help="Find titles sharing a normalized name, media type, and year"
    )

    copies = commands.add_parser("copies", help="Manage owned copies").add_subparsers(
        dest="action", required=True
    )
    listing = copies.add_parser("list")
    listing.add_argument("--location", default="")
    listing.add_argument("--json", action="store_true")
    create = copies.add_parser("add")
    create.add_argument("title_id", type=int)
    create.add_argument("format")
    create.add_argument("--location", default="")
    create.add_argument("--condition", default="Good")
    create.add_argument("--acquired-on")
    create.add_argument("--reference", default="")
    create.add_argument("--note", default="")
    edit = copies.add_parser("edit")
    edit.add_argument("title_id", type=int)
    edit.add_argument("id", type=int)
    edit.add_argument("file")
    remove = copies.add_parser("delete")
    remove.add_argument("id", type=int)
    remove.add_argument("--yes", action="store_true")

    collections = commands.add_parser(
        "collections", help="Curate groups of titles"
    ).add_subparsers(dest="action", required=True)
    listing = collections.add_parser("list")
    listing.add_argument("--json", action="store_true")
    create = collections.add_parser("add")
    create.add_argument("name")
    create.add_argument("--description", default="")
    create.add_argument("--color", default="amber")
    edit = collections.add_parser("edit")
    edit.add_argument("id", type=int)
    edit.add_argument("file")
    show = collections.add_parser("show")
    show.add_argument("id", type=int)
    show.add_argument("--json", action="store_true")
    for operation in ("include", "exclude"):
        child = collections.add_parser(operation)
        child.add_argument("id", type=int)
        child.add_argument("title_id", type=int)
    reorder = collections.add_parser("reorder")
    reorder.add_argument("id", type=int)
    reorder.add_argument("title_ids", nargs="+", type=int)
    remove = collections.add_parser("delete")
    remove.add_argument("id", type=int)
    remove.add_argument("--yes", action="store_true")

    transfer = commands.add_parser(
        "files", help="Import and export the catalog"
    ).add_subparsers(dest="action", required=True)
    export = transfer.add_parser("export")
    export.add_argument("--format", choices=("json", "csv"), default="json")
    export.add_argument("--output")
    load = transfer.add_parser("import")
    load.add_argument("file")
    load.add_argument("--dry-run", action="store_true")
    load.add_argument("--replace", action="store_true")
    load.add_argument("--yes", action="store_true")
    check = transfer.add_parser(
        "validate", help="Validate an export without importing it"
    )
    check.add_argument("file")
    activity = commands.add_parser("activity", help="List recent catalog changes")
    activity.add_argument("--limit", type=int, default=30)
    return root


def execute(args):
    if args.command == "serve":
        if not 1 <= args.port <= 65535:
            raise CatalogProblem("Port must be between 1 and 65535.")
        from .http import application

        application(args.db).run(host="127.0.0.1", port=args.port, debug=False)
        return 0
    database = Database(args.db)
    catalog, holdings, collections = (
        Catalog(database),
        Holdings(database),
        Collections(database),
    )
    if args.command in ("seed-demo", "reset-demo"):
        if args.command == "reset-demo" and not args.yes:
            raise CatalogProblem("Replacing the library requires --yes.")
        print(
            "Fictional demo collection created."
            if seed(database, reset=args.command == "reset-demo")
            else "The library contains records; nothing changed."
        )
    elif args.command == "info":
        output({"database": str(database.filename), **catalog.statistics()})
    elif args.command == "titles":
        if args.action == "list":
            items = catalog.all(
                query=args.query,
                kind=args.kind,
                state=args.state,
                favorites=args.favorites,
                wishlist=True if args.wishlist else None,
                sort=args.sort,
            )
            (
                output(items)
                if args.json
                else table(
                    items,
                    [
                        ("id", "ID"),
                        ("title", "Title"),
                        ("kind", "Media"),
                        ("year", "Year"),
                        ("state", "Status"),
                    ],
                )
            )
        elif args.action == "show":
            item = catalog.get(args.id)
            if args.json:
                output(item)
            else:
                print(
                    f"{item['title']}\n{item['subtitle']}\n\n{item['kind'].title()} · {item['year'] or 'Year unknown'}"
                )
                print("Creators: " + (", ".join(item["creators"]) or "Not recorded"))
                print("Status: " + item["state"])
                print("\n" + item["summary"])
                print("\nMetadata")
                for key, value in item["details"].items():
                    print(f"  {key}: {value}")
                print("\nCopies")
                table(
                    item["copies"],
                    [
                        ("id", "ID"),
                        ("format", "Format"),
                        ("location", "Location"),
                        ("condition", "Condition"),
                    ],
                )
                if item["notes"]:
                    print("\nNotes\n" + item["notes"])
        elif args.action in ("add", "edit"):
            output(catalog.save(read_json(args.file), getattr(args, "id", None)))
        elif args.action == "delete":
            if not args.yes:
                raise CatalogProblem("Deleting a title and its copies requires --yes.")
            catalog.delete(args.id)
            print("Title and copies removed.")
        elif args.action == "state":
            output(catalog.set_state(args.id, args.value))
        elif args.action in ("favorite", "wishlist"):
            output(catalog.flag(args.id, args.action, not args.off))
        elif args.action == "duplicates":
            output(catalog.duplicates())
    elif args.command == "copies":
        if args.action == "list":
            rows = holdings.list(args.location)
            (
                output(rows)
                if args.json
                else table(
                    rows,
                    [
                        ("id", "ID"),
                        ("title", "Title"),
                        ("format", "Format"),
                        ("location", "Location"),
                    ],
                )
            )
        elif args.action == "add":
            output(holdings.save(args.title_id, vars(args)))
        elif args.action == "edit":
            output(holdings.save(args.title_id, read_json(args.file), args.id))
        elif args.action == "delete":
            if not args.yes:
                raise CatalogProblem("Removing a copy requires --yes.")
            holdings.delete(args.id)
            print("Copy removed.")
    elif args.command == "collections":
        if args.action == "list":
            rows = collections.all()
            (
                output(rows)
                if args.json
                else table(
                    rows, [("id", "ID"), ("name", "Collection"), ("size", "Titles")]
                )
            )
        elif args.action == "add":
            output(collections.save(vars(args)))
        elif args.action == "edit":
            output(collections.save(read_json(args.file), args.id))
        elif args.action == "show":
            current = next(
                (row for row in collections.all() if row["id"] == args.id), None
            )
            if current is None:
                raise CatalogProblem("That collection does not exist.")
            rows = [catalog.get(key) for key in current["title_ids"]]
            (
                output(rows)
                if args.json
                else table(rows, [("id", "ID"), ("title", "Title"), ("kind", "Media")])
            )
        elif args.action in ("include", "exclude"):
            collections.membership(args.id, args.title_id, args.action == "include")
            print("Collection updated.")
        elif args.action == "reorder":
            collections.reorder(args.id, args.title_ids)
            print("Collection order updated.")
        elif args.action == "delete":
            if not args.yes:
                raise CatalogProblem(
                    "Deleting a collection requires --yes. Its titles are kept."
                )
            collections.delete(args.id)
            print("Collection removed; titles kept.")
    elif args.command == "files":
        files = CatalogFiles(database)
        if args.action == "export":
            value = (
                files.csv()
                if args.format == "csv"
                else json.dumps(files.export(), ensure_ascii=False, indent=2) + "\n"
            )
            if args.output:
                Path(args.output).write_text(value, encoding="utf-8")
                print(f"Exported to {args.output}")
            else:
                sys.stdout.write(value)
        elif args.action == "validate":
            titles, groups = files.validate(read_json(args.file))
            output({"valid": True, "titles": len(titles), "collections": len(groups)})
        else:
            if args.replace and not args.yes and not args.dry_run:
                raise CatalogProblem(
                    "Replacing the library requires --yes or --dry-run."
                )
            output(files.load(read_json(args.file), args.replace, args.dry_run))
    elif args.command == "activity":
        output(catalog.activity(args.limit))
    return 0


def main(argv=None):
    args = arguments().parse_args(argv)
    try:
        return execute(args)
    except (CatalogProblem, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
