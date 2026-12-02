import json
from collections import Counter

from ..database import event
from ..problems import CatalogProblem, ChangedRecord, MissingRecord
from .fields import KINDS, STATES, boolean, clean_title, whole


def unpack(row):
    result = dict(row)
    for field in ("creators", "tags", "details"):
        result[field] = json.loads(result[field])
    for field in ("favorite", "wishlist"):
        result[field] = bool(result[field])
    return result


class Catalog:
    def __init__(self, database):
        self.database = database

    def _get(self, connection, title_id):
        row = connection.execute(
            "SELECT * FROM titles WHERE id=?", (title_id,)
        ).fetchone()
        if row is None:
            raise MissingRecord("That title is no longer in the library.")
        item = unpack(row)
        item["copies"] = [
            dict(r)
            for r in connection.execute(
                "SELECT * FROM copies WHERE title_id=? ORDER BY id", (title_id,)
            )
        ]
        item["collections"] = [
            dict(r)
            for r in connection.execute(
                "SELECT c.id,c.name,c.color FROM collections c JOIN collection_titles ct ON ct.collection_id=c.id "
                "WHERE ct.title_id=? ORDER BY c.name COLLATE NOCASE",
                (title_id,),
            )
        ]
        return item

    def get(self, title_id):
        with self.database.open() as connection:
            return self._get(connection, title_id)

    def all(
        self,
        query="",
        kind="",
        state="",
        collection=None,
        favorites=False,
        wishlist=None,
        sort="title",
    ):
        if kind and kind not in KINDS:
            raise CatalogProblem("Unknown media type.")
        if state and state not in STATES:
            raise CatalogProblem("Unknown catalog status.")
        orders = {
            "title": "title COLLATE NOCASE,id",
            "newest": "id DESC",
            "year": "year DESC,title COLLATE NOCASE",
            "rating": "rating DESC,title COLLATE NOCASE",
        }
        if sort not in orders:
            raise CatalogProblem("Choose title, newest, year, or rating sorting.")
        with self.database.open() as connection:
            ids = connection.execute(
                f"SELECT id FROM titles ORDER BY {orders[sort]}"
            ).fetchall()
            items = [self._get(connection, r[0]) for r in ids]
        if kind:
            items = [i for i in items if i["kind"] == kind]
        if state:
            items = [i for i in items if i["state"] == state]
        if collection is not None:
            items = [
                i
                for i in items
                if any(c["id"] == int(collection) for c in i["collections"])
            ]
        if favorites:
            items = [i for i in items if i["favorite"]]
        if wishlist is not None:
            items = [i for i in items if i["wishlist"] == wishlist]
        words = query.casefold().split()
        if words:

            def matches(item):
                haystack = " ".join(
                    [
                        item["title"],
                        item["subtitle"],
                        " ".join(item["creators"]),
                        " ".join(item["tags"]),
                        item["summary"],
                    ]
                ).casefold()
                return all(word in haystack for word in words)

            items = [i for i in items if matches(i)]
        return items

    def _save(self, connection, fields, title_id=None, revision=None):
        values = dict(fields)
        for key in ("creators", "tags", "details"):
            values[key] = json.dumps(values[key], ensure_ascii=False)
        if title_id is None:
            columns = ",".join(values)
            marks = ",".join("?" for _ in values)
            title_id = connection.execute(
                f"INSERT INTO titles({columns}) VALUES ({marks})",
                tuple(values.values()),
            ).lastrowid
            event(
                connection, title_id, fields["title"], "added", "Added to the catalog"
            )
        else:
            current = connection.execute(
                "SELECT * FROM titles WHERE id=?", (title_id,)
            ).fetchone()
            if current is None:
                raise MissingRecord("That title is no longer in the library.")
            if (
                revision is not None
                and whole(revision, "Revision", 1, 2**31) != current["revision"]
            ):
                raise ChangedRecord(
                    "This title was changed elsewhere. Reload it before saving."
                )
            if current["kind"] != fields["kind"]:
                from ..holdings.service import FORMATS

                copies = connection.execute(
                    "SELECT format FROM copies WHERE title_id=?", (title_id,)
                ).fetchall()
                if any(row[0] not in FORMATS[fields["kind"]] for row in copies):
                    raise CatalogProblem(
                        "Update or remove incompatible copies before changing the media type.",
                        "kind",
                    )
            updates = ",".join(f"{key}=?" for key in values)
            connection.execute(
                f"UPDATE titles SET {updates},revision=revision+1,changed_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
                (*values.values(), title_id),
            )
            event(
                connection,
                title_id,
                fields["title"],
                "edited",
                "Updated catalog details",
            )
        return title_id

    def save(self, data, title_id=None):
        fields = clean_title(data)
        with self.database.open(writing=True) as connection:
            title_id = self._save(connection, fields, title_id, data.get("revision"))
            if "collection_ids" in data:
                raw_ids = data["collection_ids"]
                if not isinstance(raw_ids, list) or len(raw_ids) > 500:
                    raise CatalogProblem("Choose a list of collections.")
                ids = list(
                    dict.fromkeys(
                        whole(value, "Collection ID", 1, 2**31) for value in raw_ids
                    )
                )
                for collection_id in ids:
                    if not connection.execute(
                        "SELECT 1 FROM collections WHERE id=?", (collection_id,)
                    ).fetchone():
                        raise MissingRecord("A selected collection no longer exists.")
                current = [
                    row[0]
                    for row in connection.execute(
                        "SELECT collection_id FROM collection_titles WHERE title_id=?",
                        (title_id,),
                    )
                ]
                for collection_id in current:
                    if collection_id not in ids:
                        connection.execute(
                            "DELETE FROM collection_titles WHERE title_id=? AND collection_id=?",
                            (title_id, collection_id),
                        )
                for collection_id in ids:
                    connection.execute(
                        "INSERT OR IGNORE INTO collection_titles(collection_id,title_id,position) VALUES (?,?,"
                        "(SELECT COALESCE(MAX(position),0)+1 FROM collection_titles WHERE collection_id=?))",
                        (collection_id, title_id, collection_id),
                    )
        return self.get(title_id)

    def delete(self, title_id):
        with self.database.open(writing=True) as connection:
            item = self._get(connection, title_id)
            event(
                connection,
                title_id,
                item["title"],
                "removed",
                "Removed title and its copies",
            )
            connection.execute("DELETE FROM titles WHERE id=?", (title_id,))

    def set_state(self, title_id, state):
        if state not in STATES:
            raise CatalogProblem("Choose a valid catalog status.")
        with self.database.open(writing=True) as connection:
            current = self._get(connection, title_id)
            connection.execute(
                "UPDATE titles SET state=?,revision=revision+1 WHERE id=?",
                (state, title_id),
            )
            if current["state"] != state:
                event(
                    connection,
                    title_id,
                    current["title"],
                    "status",
                    f"Changed status from {current['state']} to {state}",
                )
        return self.get(title_id)

    def flag(self, title_id, name, value):
        if name not in ("favorite", "wishlist"):
            raise CatalogProblem("Unknown catalog flag.")
        value = boolean(value, name.title())
        with self.database.open(writing=True) as connection:
            self._get(connection, title_id)
            connection.execute(
                f"UPDATE titles SET {name}=?,revision=revision+1 WHERE id=?",
                (value, title_id),
            )
        return self.get(title_id)

    def activity(self, limit=40):
        limit = whole(limit, "Limit", 1, 500)
        with self.database.open() as connection:
            return [
                dict(r)
                for r in connection.execute(
                    "SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)
                )
            ]

    def duplicates(self):
        groups = {}
        for item in self.all():
            key = (
                item["kind"],
                " ".join(item["title"].casefold().split()),
                item["year"],
            )
            groups.setdefault(key, []).append(item)
        return [items for items in groups.values() if len(items) > 1]

    def statistics(self):
        items = self.all()
        return {
            "titles": len(items),
            "copies": sum(len(i["copies"]) for i in items),
            "favorites": sum(i["favorite"] for i in items),
            "wishlist": sum(i["wishlist"] for i in items),
            "by_kind": {key: sum(i["kind"] == key for i in items) for key in KINDS},
            "by_state": {key: sum(i["state"] == key for i in items) for key in STATES},
            "locations": dict(
                Counter(
                    c["location"] or "Unassigned"
                    for item in items
                    for c in item["copies"]
                )
            ),
        }
