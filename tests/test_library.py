import copy
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from personal_lib.catalog.repository import Catalog
from personal_lib.collections.service import Collections
from personal_lib.database import Database
from personal_lib.fixtures import sample_catalog, seed
from personal_lib.holdings.service import Holdings
from personal_lib.http import application
from personal_lib.problems import CatalogProblem, ChangedRecord, MissingRecord
from personal_lib.transfer import CatalogFiles


class LibraryCase(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.filename = Path(self.directory.name) / "library.sqlite3"
        self.database = Database(self.filename)
        self.catalog = Catalog(self.database)
        self.holdings = Holdings(self.database)
        self.collections = Collections(self.database)
        self.files = CatalogFiles(self.database)

    def title(self, **changes):
        fields = {
            "title": "Demo story",
            "kind": "book",
            "year": 2020,
            "creators": ["Demo Author"],
            "details": {"pages": 240},
        }
        fields.update(changes)
        return self.catalog.save(fields)

    def collection(self, **changes):
        fields = {"name": "Demo favourites", "description": "An invented shelf."}
        fields.update(changes)
        return self.collections.save(fields)


class CatalogTest(LibraryCase):
    def test_media_types_and_metadata(self):
        cases = [
            ("book", {"pages": 100}),
            ("film", {"runtime": 90}),
            ("series", {"seasons": 2, "episodes": 12}),
            ("game", {"platform": "Demo desktop"}),
        ]
        for kind, details in cases:
            with self.subTest(kind=kind):
                item = self.title(kind=kind, details=details)
                self.assertEqual(item["details"], details)
        self.assertEqual(len(self.catalog.all()), 4)

    def test_unknown_metadata_is_rejected(self):
        with self.assertRaises(CatalogProblem):
            self.title(kind="film", details={"pages": 100})

    def test_music_cannot_be_added_or_used_as_a_filter(self):
        with self.assertRaises(CatalogProblem):
            self.title(kind="music", details={})
        with self.assertRaises(CatalogProblem):
            self.catalog.all(kind="music")
        self.assertEqual(self.catalog.all(), [])

    def test_search_combines_words_across_fields(self):
        self.title(title="Demo orchard", tags=["quiet", "fiction"])
        self.title(title="Demo railway", tags=["adventure"])
        self.assertEqual(len(self.catalog.all(query="orchard fiction")), 1)
        self.assertEqual(len(self.catalog.all(query="orchard adventure")), 0)

    def test_stale_edit_does_not_overwrite(self):
        item = self.title()
        saved = self.catalog.save({**item, "title": "Demo new name"}, item["id"])
        with self.assertRaises(ChangedRecord):
            self.catalog.save({**item, "title": "Wrong name"}, item["id"])
        self.assertEqual(self.catalog.get(item["id"])["title"], saved["title"])

    def test_rating_and_year_bounds(self):
        for fields in (
            {"rating": 6},
            {"rating": True},
            {"year": "abc"},
            {"year": 0},
            {"year": 9999},
        ):
            with self.subTest(fields=fields), self.assertRaises(CatalogProblem):
                self.title(**fields)

    def test_flags_are_boolean_and_independent(self):
        item = self.title()
        self.catalog.flag(item["id"], "favorite", True)
        self.catalog.flag(item["id"], "wishlist", True)
        saved = self.catalog.get(item["id"])
        self.assertTrue(saved["favorite"])
        self.assertTrue(saved["wishlist"])
        with self.assertRaises(CatalogProblem):
            self.catalog.flag(item["id"], "favorite", "true")

    def test_status_changes_record_activity(self):
        item = self.title()
        self.catalog.set_state(item["id"], "active")
        self.assertEqual(self.catalog.activity()[0]["action"], "status")
        with self.assertRaises(CatalogProblem):
            self.catalog.set_state(item["id"], "unknown")

    def test_duplicate_candidates_require_kind_and_year(self):
        self.title(title="Demo Story")
        self.title(title="  demo   story  ")
        self.title(title="Demo Story", year=2021)
        self.title(title="Demo Story", kind="film", details={})
        self.assertEqual(len(self.catalog.duplicates()), 1)
        self.assertEqual(len(self.catalog.duplicates()[0]), 2)

    def test_delete_cascades_copies_and_membership_but_keeps_event_text(self):
        item = self.title()
        copy_row = self.holdings.save(item["id"], {"format": "Paperback"})
        collection = self.collection(title_ids=[item["id"]])
        self.catalog.delete(item["id"])
        self.assertEqual(self.holdings.list(), [])
        self.assertEqual(self.collections.all()[0]["title_ids"], [])
        self.assertEqual(self.catalog.activity()[0]["title"], "Demo story")
        self.assertIsNone(self.catalog.activity()[0]["title_id"])

    def test_creator_and_tag_deduplication(self):
        item = self.title(
            creators=["Demo Author", "demo author"], tags=["Fiction", "fiction"]
        )
        self.assertEqual(item["creators"], ["Demo Author"])
        self.assertEqual(item["tags"], ["Fiction"])


class HoldingsAndCollectionsTest(LibraryCase):
    def test_multiple_copies_are_separate(self):
        item = self.title()
        self.holdings.save(item["id"], {"format": "Paperback", "location": "Demo A"})
        self.holdings.save(item["id"], {"format": "Ebook", "location": "Demo B"})
        saved = self.catalog.get(item["id"])
        self.assertEqual(len(saved["copies"]), 2)
        self.assertEqual(len(self.holdings.list("Demo A")), 1)

    def test_format_matches_media_type(self):
        item = self.title()
        with self.assertRaises(CatalogProblem):
            self.holdings.save(item["id"], {"format": "Blu-ray"})

    def test_invalid_copy_dates_rejected(self):
        item = self.title()
        with self.assertRaises(CatalogProblem):
            self.holdings.save(
                item["id"], {"format": "Paperback", "acquired_on": "2026-02-30"}
            )

    def test_type_change_cannot_invalidate_copies(self):
        item = self.title()
        self.holdings.save(item["id"], {"format": "Paperback"})
        with self.assertRaises(CatalogProblem):
            self.catalog.save({**item, "kind": "film", "details": {}}, item["id"])
        self.assertEqual(self.catalog.get(item["id"])["kind"], "book")

    def test_copy_cannot_be_updated_under_another_title(self):
        first = self.title()
        second = self.title(title="Demo second")
        copy_row = self.holdings.save(first["id"], {"format": "Paperback"})
        with self.assertRaises(MissingRecord):
            self.holdings.save(second["id"], {"format": "Paperback"}, copy_row["id"])

    def test_collection_delete_keeps_titles(self):
        item = self.title()
        collection = self.collection(title_ids=[item["id"]])
        self.collections.delete(collection["id"])
        self.assertEqual(self.catalog.get(item["id"])["collections"], [])

    def test_membership_and_reordering(self):
        first = self.title()
        second = self.title(title="Demo second")
        collection = self.collection(title_ids=[first["id"], second["id"]])
        self.collections.reorder(collection["id"], [second["id"], first["id"]])
        self.assertEqual(
            self.collections.all()[0]["title_ids"], [second["id"], first["id"]]
        )
        self.collections.membership(collection["id"], first["id"], False)
        self.assertEqual(self.collections.all()[0]["size"], 1)

    def test_collection_save_is_atomic(self):
        item = self.title()
        collection = self.collection(title_ids=[item["id"]])
        with self.assertRaises(MissingRecord):
            self.collections.save(
                {**collection, "name": "Wrong name", "title_ids": [9999]},
                collection["id"],
            )
        self.assertEqual(self.collections.all()[0]["name"], "Demo favourites")

    def test_title_and_collection_updates_are_atomic(self):
        item = self.title()
        with self.assertRaises(MissingRecord):
            self.catalog.save(
                {**item, "title": "Wrong name", "collection_ids": [9999]}, item["id"]
            )
        self.assertEqual(self.catalog.get(item["id"])["title"], "Demo story")

    def test_duplicate_collection_names_conflict(self):
        self.collection()
        with self.assertRaises(ChangedRecord):
            self.collection(name="demo FAVOURITES")


class FileTransferTest(LibraryCase):
    def test_import_preserves_relationships(self):
        seed(self.database)
        document = self.files.export()
        other = Database(Path(self.directory.name) / "other.sqlite3")
        CatalogFiles(other).load(document)
        self.assertEqual(Catalog(other).statistics(), self.catalog.statistics())
        before = {
            c["name"]: [self.catalog.get(key)["title"] for key in c["title_ids"]]
            for c in self.collections.all()
        }
        after = {
            c["name"]: [Catalog(other).get(key)["title"] for key in c["title_ids"]]
            for c in Collections(other).all()
        }
        self.assertEqual(before, after)

    def test_dry_run_does_not_persist_anything(self):
        report = self.files.load(sample_catalog(), dry_run=True)
        self.assertEqual(report["counts"]["titles"], 16)
        self.assertTrue(self.database.empty())

    def test_music_import_is_rejected_without_changing_existing_records(self):
        self.title()
        before = self.files.export()
        document = sample_catalog()
        document["titles"][-1].update(kind="music", details={})
        with self.assertRaises(CatalogProblem):
            self.files.load(document, replace=True)
        self.assertEqual(self.files.export(), before)

    def test_late_import_conflict_rolls_back(self):
        document = sample_catalog()
        document["titles"][-1]["title"] = document["titles"][-2]["title"]
        document["titles"][-1]["year"] = document["titles"][-2]["year"]
        with self.assertRaises(ChangedRecord):
            self.files.load(document)
        self.assertTrue(self.database.empty())

    def test_invalid_collection_reference_rejected(self):
        document = sample_catalog()
        document["collections"][0]["keys"] = ["does-not-exist"]
        with self.assertRaises(CatalogProblem):
            self.files.load(document)

    def test_invalid_replace_preserves_library(self):
        self.title()
        before = self.files.export()
        document = sample_catalog()
        document["titles"][-1]["details"] = {"pages": 123}
        with self.assertRaises(CatalogProblem):
            self.files.load(document, replace=True)
        self.assertEqual(self.files.export(), before)

    def test_csv_export_quotes_formula_like_titles(self):
        self.title(title="=1+1")
        rows = list(csv.reader(io.StringIO(self.files.csv())))
        self.assertEqual(rows[1][0], "'=1+1")

    def test_seed_requires_empty_database(self):
        self.title()
        self.assertFalse(seed(self.database))
        self.assertTrue(seed(self.database, reset=True))
        self.assertEqual(len(self.catalog.all()), 16)

    def test_validate_checks_collection_fields(self):
        document = sample_catalog()
        document["collections"][0]["name"] = ""
        with self.assertRaises(CatalogProblem):
            self.files.validate(document)


class HttpAndCommandTest(LibraryCase):
    def setUp(self):
        super().setUp()
        self.client = application(self.filename, testing=True).test_client()
        self.headers = {
            "X-Library-Token": self.client.get("/api/session").get_json()["token"]
        }

    def test_write_needs_token(self):
        self.assertEqual(
            self.client.post(
                "/api/titles", json={"title": "Demo", "kind": "book"}
            ).status_code,
            403,
        )

    def test_session_and_api_only_offer_supported_media(self):
        session = self.client.get("/api/session").get_json()
        for key in ("kinds", "fields", "formats"):
            self.assertEqual(set(session[key]), {"book", "film", "series", "game"})
        response = self.client.post(
            "/api/titles",
            json={"title": "Demo unsupported album", "kind": "music"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.catalog.all(), [])

    def test_http_title_copy_collection_flow(self):
        response = self.client.post(
            "/api/titles",
            json={"title": "Demo API", "kind": "book"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 201)
        item = response.get_json()
        response = self.client.post(
            f"/api/titles/{item['id']}/copies",
            json={"format": "Paperback"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 201)
        response = self.client.post(
            "/api/collections",
            json={"name": "Demo API shelf", "title_ids": [item["id"]]},
            headers=self.headers,
        )
        self.assertEqual(response.get_json()["title_ids"], [item["id"]])

    def test_bad_shapes_and_unknown_routes(self):
        self.assertEqual(
            self.client.post("/api/titles", json=[], headers=self.headers).status_code,
            400,
        )
        self.assertEqual(self.client.get("/api/titles/999").status_code, 404)
        self.assertEqual(self.client.get("/api/missing").status_code, 404)

    def test_invalid_reorder_is_user_error(self):
        item = self.title()
        collection = self.collection(title_ids=[item["id"]])
        response = self.client.put(
            f"/api/collections/{collection['id']}/order",
            json={"title_ids": [{}]},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_reorder_rejects_ids_duplicated_after_normalization(self):
        item = self.title()
        collection = self.collection(title_ids=[item["id"]])
        response = self.client.put(
            f"/api/collections/{collection['id']}/order",
            json={"title_ids": [item["id"], str(item["id"])]},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 400)

    def test_cli_runs_outside_project(self):
        base = [sys.executable, "-m", "personal_lib", "--db", str(self.filename)]
        seeded = subprocess.run(
            base + ["seed-demo"],
            cwd=self.directory.name,
            capture_output=True,
            text=True,
        )
        self.assertEqual(seeded.returncode, 0, seeded.stderr)
        listing = subprocess.run(
            base + ["titles", "list", "--kind", "game", "--json"],
            cwd=self.directory.name,
            capture_output=True,
            text=True,
        )
        self.assertEqual(len(json.loads(listing.stdout)), 3)

    def test_cli_reset_requires_confirmation(self):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "personal_lib",
                "--db",
                str(self.filename),
                "reset-demo",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--yes", result.stderr)


if __name__ == "__main__":
    unittest.main()
