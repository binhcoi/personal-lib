import sqlite3

from ..catalog.fields import PALETTES, mapping, string, whole
from ..problems import CatalogProblem, ChangedRecord, MissingRecord


def clean_collection(data):
    mapping(data)
    name = string(data.get("name"), "Collection name", 100)
    description = string(data.get("description"), "Description", 1500, True)
    color = data.get("color", "amber")
    if color not in PALETTES:
        raise CatalogProblem("Choose a collection color.")
    return {"name": name, "description": description, "color": color}


class Collections:
    def __init__(self, database):
        self.database = database

    def all(self):
        with self.database.open() as connection:
            rows = connection.execute(
                "SELECT c.*,COUNT(ct.title_id) AS size FROM collections c LEFT JOIN collection_titles ct "
                "ON ct.collection_id=c.id GROUP BY c.id ORDER BY c.name COLLATE NOCASE"
            ).fetchall()
            result = []
            for row in rows:
                result.append(
                    {
                        **dict(row),
                        "title_ids": [
                            r[0]
                            for r in connection.execute(
                                "SELECT title_id FROM collection_titles WHERE collection_id=? ORDER BY position,title_id",
                                (row["id"],),
                            )
                        ],
                    }
                )
            return result

    def _save(self, connection, data, collection_id=None):
        values = clean_collection(data)
        name, description, color = (
            values["name"],
            values["description"],
            values["color"],
        )
        try:
            if collection_id is None:
                collection_id = connection.execute(
                    "INSERT INTO collections(name,description,color) VALUES (?,?,?)",
                    (name, description, color),
                ).lastrowid
            elif not connection.execute(
                "UPDATE collections SET name=?,description=?,color=? WHERE id=?",
                (name, description, color, collection_id),
            ).rowcount:
                raise MissingRecord("That collection no longer exists.")
        except sqlite3.IntegrityError:
            raise ChangedRecord("A collection with that name already exists.") from None
        return collection_id

    def save(self, data, collection_id=None):
        with self.database.open(writing=True) as connection:
            collection_id = self._save(connection, data, collection_id)
            if "title_ids" in data:
                ids = data["title_ids"]
                if not isinstance(ids, list) or len(ids) > 3000:
                    raise CatalogProblem("Provide a list of title IDs.")
                ids = [whole(value, "Title ID", 1, 2**31) for value in ids]
                if len(ids) != len(set(ids)):
                    raise CatalogProblem("Choose each title once.")
                for title_id in ids:
                    if not connection.execute(
                        "SELECT 1 FROM titles WHERE id=?", (title_id,)
                    ).fetchone():
                        raise MissingRecord("A selected title no longer exists.")
                connection.execute(
                    "DELETE FROM collection_titles WHERE collection_id=?",
                    (collection_id,),
                )
                connection.executemany(
                    "INSERT INTO collection_titles(collection_id,title_id,position) VALUES (?,?,?)",
                    [
                        (collection_id, title_id, position)
                        for position, title_id in enumerate(ids)
                    ],
                )
        return next(c for c in self.all() if c["id"] == collection_id)

    def delete(self, collection_id):
        with self.database.open(writing=True) as connection:
            if not connection.execute(
                "DELETE FROM collections WHERE id=?", (collection_id,)
            ).rowcount:
                raise MissingRecord("That collection no longer exists.")

    def membership(self, collection_id, title_id, included):
        if not isinstance(included, bool):
            raise CatalogProblem("Included must be true or false.")
        with self.database.open(writing=True) as connection:
            if not connection.execute(
                "SELECT 1 FROM collections WHERE id=?", (collection_id,)
            ).fetchone():
                raise MissingRecord("That collection no longer exists.")
            if not connection.execute(
                "SELECT 1 FROM titles WHERE id=?", (title_id,)
            ).fetchone():
                raise MissingRecord("That title no longer exists.")
            if included:
                connection.execute(
                    "INSERT OR IGNORE INTO collection_titles(collection_id,title_id,position) VALUES (?,?,"
                    "(SELECT COALESCE(MAX(position),0)+1 FROM collection_titles WHERE collection_id=?))",
                    (collection_id, title_id, collection_id),
                )
            else:
                connection.execute(
                    "DELETE FROM collection_titles WHERE collection_id=? AND title_id=?",
                    (collection_id, title_id),
                )

    def reorder(self, collection_id, title_ids):
        if not isinstance(title_ids, list) or len(title_ids) > 3000:
            raise CatalogProblem("Provide each collection title exactly once.")
        ids = [whole(value, "Title ID", 1, 2**31) for value in title_ids]
        if len(ids) != len(set(ids)):
            raise CatalogProblem("Provide each collection title exactly once.")
        with self.database.open(writing=True) as connection:
            if not connection.execute(
                "SELECT 1 FROM collections WHERE id=?", (collection_id,)
            ).fetchone():
                raise MissingRecord("That collection no longer exists.")
            existing = [
                r[0]
                for r in connection.execute(
                    "SELECT title_id FROM collection_titles WHERE collection_id=?",
                    (collection_id,),
                )
            ]
            if set(ids) != set(existing):
                raise ChangedRecord(
                    "Collection membership changed. Reload before reordering."
                )
            for position, title_id in enumerate(ids):
                connection.execute(
                    "UPDATE collection_titles SET position=? WHERE collection_id=? AND title_id=?",
                    (position, collection_id, title_id),
                )
