import csv
import io
import json

from .catalog.fields import clean_title, mapping, string
from .catalog.repository import Catalog
from .collections.service import Collections, clean_collection
from .holdings.service import Holdings, clean_copy
from .problems import CatalogProblem, ChangedRecord


class CatalogFiles:
    def __init__(self, database):
        self.database = database
        self.catalog = Catalog(database)
        self.holdings = Holdings(database)
        self.collections = Collections(database)

    def export(self):
        items = self.catalog.all()
        for item in items:
            item["key"] = str(item.pop("id"))
            for key in ("revision", "added_at", "changed_at", "collections"):
                item.pop(key, None)
            for copy in item["copies"]:
                copy.pop("id", None)
                copy.pop("title_id", None)
        collections = []
        for collection in self.collections.all():
            collections.append(
                {
                    "name": collection["name"],
                    "description": collection["description"],
                    "color": collection["color"],
                    "keys": [str(key) for key in collection["title_ids"]],
                }
            )
        return {
            "format": "personal-lib",
            "version": 1,
            "titles": items,
            "collections": collections,
        }

    def validate(self, document):
        mapping(document)
        if document.get("format") != "personal-lib" or document.get("version") != 1:
            raise CatalogProblem("Use a Personal Lib version 1 export.")
        titles = document.get("titles", [])
        collections = document.get("collections", [])
        if not isinstance(titles, list) or len(titles) > 3000:
            raise CatalogProblem("Use a list of at most 3000 titles.")
        if not isinstance(collections, list) or len(collections) > 500:
            raise CatalogProblem("Use a list of at most 500 collections.")
        seen = set()
        cleaned = []
        for index, raw in enumerate(titles, 1):
            try:
                fields = clean_title(raw)
                key = string(raw.get("key", str(index)), "Import key", 100)
                if key in seen:
                    raise CatalogProblem("Import keys must be unique.")
                seen.add(key)
                copies = raw.get("copies", [])
                if not isinstance(copies, list) or len(copies) > 100:
                    raise CatalogProblem("Each title can import at most 100 copies.")
                cleaned.append(
                    {
                        "key": key,
                        "fields": fields,
                        "copies": [clean_copy(c, fields["kind"]) for c in copies],
                    }
                )
            except CatalogProblem as error:
                raise CatalogProblem(f"Title {index}: {error}") from None
        collection_names = set()
        for index, collection in enumerate(collections, 1):
            mapping(collection)
            fields = clean_collection(collection)
            if fields["name"].casefold() in collection_names:
                raise CatalogProblem(
                    "Collection names must be unique within an import."
                )
            collection_names.add(fields["name"].casefold())
            keys = collection.get("keys", [])
            if not isinstance(keys, list) or any(
                not isinstance(key, str) or key not in seen for key in keys
            ):
                raise CatalogProblem(
                    f"Collection {index} references an unknown title key."
                )
            if len(keys) != len(set(keys)):
                raise CatalogProblem(f"Collection {index} repeats a title key.")
        return cleaned, collections

    def load_into(self, connection, cleaned, collections, replace=False):
        if replace:
            for table in ("events", "collections", "titles", "preferences"):
                connection.execute(f"DELETE FROM {table}")
        key_map = {}
        for row in cleaned:
            fields = row["fields"]
            if connection.execute(
                "SELECT 1 FROM titles WHERE lower(title)=lower(?) AND kind=? AND year IS ?",
                (fields["title"], fields["kind"], fields["year"]),
            ).fetchone():
                raise ChangedRecord(
                    f"{fields['title']!r} already exists with the same media type and year."
                )
            title_id = self.catalog._save(connection, fields)
            key_map[row["key"]] = title_id
            for copy in row["copies"]:
                self.holdings._save(connection, title_id, copy)
        for collection in collections:
            collection_id = self.collections._save(connection, collection)
            for position, key in enumerate(collection.get("keys", [])):
                connection.execute(
                    "INSERT INTO collection_titles(collection_id,title_id,position) VALUES (?,?,?)",
                    (collection_id, key_map[key], position),
                )
        return {
            "titles": len(cleaned),
            "copies": sum(len(r["copies"]) for r in cleaned),
            "collections": len(collections),
        }

    def load(self, document, replace=False, dry_run=False):
        cleaned, collections = self.validate(document)
        with self.database.open(writing=True) as connection:
            counts = self.load_into(connection, cleaned, collections, replace)
            if dry_run:
                connection.rollback()
        return {"counts": counts, "dry_run": dry_run, "replaced": replace}

    def csv(self):
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(
            [
                "title",
                "kind",
                "creators",
                "year",
                "state",
                "rating",
                "tags",
                "copies",
                "locations",
            ]
        )
        for item in self.catalog.all():
            values = [
                item["title"],
                item["kind"],
                "; ".join(item["creators"]),
                item["year"] or "",
                item["state"],
                item["rating"],
                "; ".join(item["tags"]),
                len(item["copies"]),
                "; ".join(c["location"] for c in item["copies"]),
            ]
            writer.writerow(
                [
                    (
                        "'" + value
                        if isinstance(value, str)
                        and value.startswith(("=", "+", "-", "@"))
                        else value
                    )
                    for value in values
                ]
            )
        return stream.getvalue()
