from ..catalog.fields import iso_date, mapping, string
from ..database import event
from ..problems import CatalogProblem, MissingRecord

FORMATS = {
    "book": ("Paperback", "Hardcover", "Ebook", "Audiobook"),
    "film": ("Blu-ray", "DVD", "Digital", "VHS"),
    "series": ("Blu-ray", "DVD", "Digital"),
    "music": ("Vinyl", "CD", "Digital", "Cassette"),
    "game": ("Physical", "Digital", "Cartridge"),
}
CONDITIONS = ("New", "Very good", "Good", "Fair", "Worn", "Not applicable")


def clean_copy(data, kind):
    mapping(data)
    format_name = data.get("format")
    if format_name not in FORMATS[kind]:
        raise CatalogProblem(
            "Choose a copy format that matches the media type.", "format"
        )
    condition = data.get("condition", "Good")
    if condition not in CONDITIONS:
        raise CatalogProblem("Choose a valid copy condition.", "condition")
    return {
        "format": format_name,
        "location": string(data.get("location"), "Location", 150, True),
        "condition": condition,
        "acquired_on": iso_date(data.get("acquired_on"), "Acquired date"),
        "reference": string(data.get("reference"), "Local reference", 1000, True),
        "note": string(data.get("note"), "Copy note", 2000, True),
    }


class Holdings:
    def __init__(self, database):
        self.database = database

    def list(self, location=""):
        with self.database.open() as connection:
            rows = connection.execute(
                "SELECT c.*,t.title,t.kind FROM copies c JOIN titles t ON t.id=c.title_id ORDER BY t.title COLLATE NOCASE,c.id"
            ).fetchall()
        return [
            dict(row)
            for row in rows
            if not location or row["location"].casefold() == location.casefold()
        ]

    def _save(self, connection, title_id, data, copy_id=None):
        title = connection.execute(
            "SELECT * FROM titles WHERE id=?", (title_id,)
        ).fetchone()
        if title is None:
            raise MissingRecord("That title is no longer in the library.")
        fields = clean_copy(data, title["kind"])
        params = tuple(fields.values())
        if copy_id is None:
            copy_id = connection.execute(
                "INSERT INTO copies(format,location,condition,acquired_on,reference,note,title_id) VALUES (?,?,?,?,?,?,?)",
                (*params, title_id),
            ).lastrowid
            event(
                connection,
                title_id,
                title["title"],
                "copy",
                f"Added a {fields['format']} copy",
            )
        else:
            changed = connection.execute(
                "UPDATE copies SET format=?,location=?,condition=?,acquired_on=?,reference=?,note=? WHERE id=? AND title_id=?",
                (*params, copy_id, title_id),
            ).rowcount
            if not changed:
                raise MissingRecord("That copy is no longer in the library.")
            event(
                connection,
                title_id,
                title["title"],
                "copy",
                f"Updated the {fields['format']} copy",
            )
        return copy_id

    def save(self, title_id, data, copy_id=None):
        with self.database.open(writing=True) as connection:
            copy_id = self._save(connection, title_id, data, copy_id)
            result = dict(
                connection.execute(
                    "SELECT * FROM copies WHERE id=?", (copy_id,)
                ).fetchone()
            )
        return result

    def delete(self, copy_id):
        with self.database.open(writing=True) as connection:
            row = connection.execute(
                "SELECT c.*,t.title FROM copies c JOIN titles t ON t.id=c.title_id WHERE c.id=?",
                (copy_id,),
            ).fetchone()
            if row is None:
                raise MissingRecord("That copy is no longer in the library.")
            event(
                connection,
                row["title_id"],
                row["title"],
                "copy",
                f"Removed a {row['format']} copy",
            )
            connection.execute("DELETE FROM copies WHERE id=?", (copy_id,))
