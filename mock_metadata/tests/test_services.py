"""Provider contract checks using only the isolated mock application."""

import unittest
from unittest.mock import patch

from mock_metadata.server import (
    IGDB_CLIENT,
    IGDB_SECRET,
    IGDB_TOKEN,
    TMDB_TOKEN,
    application,
)


class ServicesTest(unittest.TestCase):
    def setUp(self):
        self.app = application()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()
        self.igdb_headers = {
            "Client-ID": IGDB_CLIENT,
            "Authorization": f"Bearer {IGDB_TOKEN}",
        }
        self.tmdb_headers = {"Authorization": f"Bearer {TMDB_TOKEN}"}

    def game_query(self, query, table="games"):
        return self.client.post(
            f"/igdb/v4/{table}",
            data=query,
            content_type="text/plain",
            headers=self.igdb_headers,
        )

    def tmdb_get(self, path, **params):
        return self.client.get(
            "/tmdb/3/" + path,
            query_string=params,
            headers=self.tmdb_headers,
        )

    def test_service_manifest_and_fictional_marker(self):
        manifest = self.client.get("/").get_json()
        self.assertTrue(manifest["fictional"])
        self.assertEqual(manifest["providers"]["igdb"], "http://localhost/igdb/v4")
        response = self.client.get("/health")
        self.assertTrue(response.get_json()["ok"])
        self.assertEqual(response.headers["X-Metadata-Mock"], "fictional-local-data")

    def test_book_search_and_editions_have_consistent_references(self):
        response = self.client.get("/openlibrary/search.json?q=copper")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["numFound"], 1)
        doc = data["docs"][0]
        self.assertEqual(doc["edition_count"], 2)
        work = self.client.get("/openlibrary" + doc["key"] + ".json").get_json()
        self.assertIn("Fictional", work["description"]["value"])
        editions = self.client.get(
            "/openlibrary" + doc["key"] + "/editions.json"
        ).get_json()
        self.assertEqual(editions["size"], 2)
        self.assertNotEqual(
            editions["entries"][0]["number_of_pages"],
            editions["entries"][1]["number_of_pages"],
        )
        for edition in editions["entries"]:
            detail = self.client.get(
                "/openlibrary" + edition["key"] + ".json"
            ).get_json()
            self.assertEqual(edition, detail)
            author = self.client.get(
                "/openlibrary" + edition["authors"][0]["key"] + ".json"
            ).get_json()
            self.assertTrue(author["name"].startswith("Demo Author"))

    def test_book_isbn_lookup_accepts_hyphens_and_search(self):
        edition = self.client.get("/openlibrary/isbn/978-0-000000-00-2.json").get_json()
        self.assertEqual(edition["title"], "The Copper Observatory")
        by_parameter = self.client.get(
            "/openlibrary/search.json?isbn=9780000000101"
        ).get_json()
        by_query = self.client.get(
            "/openlibrary/search.json?q=isbn:978-0-000000-10-1"
        ).get_json()
        self.assertEqual(by_parameter["docs"][0]["key"], by_query["docs"][0]["key"])
        self.assertEqual(by_parameter["docs"][0]["edition_key"], ["OL9101M"])

    def test_book_pagination_projection_and_no_results(self):
        first = self.client.get(
            "/openlibrary/search.json?limit=2&fields=key,title"
        ).get_json()
        second = self.client.get("/openlibrary/search.json?limit=2&page=2").get_json()
        self.assertEqual(first["numFound"], 6)
        self.assertEqual(second["start"], 2)
        self.assertEqual(set(first["docs"][0]), {"key", "title"})
        self.assertNotEqual(first["docs"][0]["key"], second["docs"][0]["key"])
        self.assertEqual(
            self.client.get("/openlibrary/search.json?q=zz-unmatched").get_json()[
                "docs"
            ],
            [],
        )

    def test_book_missing_metadata_and_missing_cover(self):
        doc = self.client.get("/openlibrary/search.json?title=Night%20Maps").get_json()[
            "docs"
        ][0]
        self.assertNotIn("cover_i", doc)
        self.assertNotIn("number_of_pages_median", doc)
        self.assertEqual(
            self.client.get("/openlibrary/covers/b/olid/OL9006M-M.jpg").status_code, 404
        )

    def test_author_filter_matches_names_and_combines_with_title(self):
        result = self.client.get(
            "/openlibrary/search.json", query_string={"author": "Demo Author A"}
        ).get_json()
        self.assertEqual(result["numFound"], 1)
        self.assertEqual(result["docs"][0]["author_name"], ["Demo Author A"])
        result = self.client.get(
            "/openlibrary/search.json",
            query_string={"author": "Demo Author A", "title": "Night Maps"},
        ).get_json()
        self.assertEqual(result["docs"], [])

    def test_book_unknown_ids_and_invalid_pagination(self):
        for path in (
            "/openlibrary/works/absent.json",
            "/openlibrary/isbn/absent.json",
            "/openlibrary/search.json?page=0",
            "/openlibrary/search.json?limit=abc",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertIn(response.status_code, (400, 404))
                self.assertIsNotNone(response.get_json())

    def test_igdb_mock_token_and_authentication(self):
        token = self.client.post(
            "/twitch/oauth2/token",
            data={
                "client_id": IGDB_CLIENT,
                "client_secret": IGDB_SECRET,
                "grant_type": "client_credentials",
            },
        )
        self.assertEqual(token.get_json()["access_token"], IGDB_TOKEN)
        self.assertEqual(
            self.client.post("/igdb/v4/games", data='search "grove";').status_code, 401
        )
        self.assertEqual(
            self.client.post(
                "/twitch/oauth2/token", data={"grant_type": "client_credentials"}
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.post("/twitch/oauth2/token", data={}).status_code, 400
        )

    def test_igdb_expands_relations_and_preserves_default_id(self):
        response = self.game_query(
            'search "Clockwork"; fields name,cover.image_id,cover.url,platforms.name,involved_companies.company.name; limit 5;'
        )
        self.assertEqual(response.status_code, 200)
        records = response.get_json()
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["id"], 101)
        self.assertEqual(records[0]["cover"]["image_id"], "demo-game-101")
        self.assertTrue(records[0]["cover"]["url"].startswith("http://localhost/"))
        self.assertEqual(
            records[0]["involved_companies"][0]["company"]["name"], "Demo Games Studio"
        )
        self.assertEqual(records[0]["platforms"][0]["name"], "Demo desktop")

    def test_igdb_reference_queries_pagination_and_numeric_types(self):
        records = self.game_query(
            "fields name,first_release_date,cover; where id=(101,102,103) & platforms=(6); sort id desc; offset 1; limit 1;"
        ).get_json()
        self.assertEqual(records[0]["id"], 102)
        self.assertIsInstance(records[0]["cover"], int)
        self.assertIsInstance(records[0]["first_release_date"], int)
        cover = self.game_query("fields *; where id=901;", table="covers").get_json()[0]
        self.assertEqual(cover["game"], 101)

    def test_igdb_missing_cover_and_empty_results(self):
        record = self.game_query("fields *; where id=103;").get_json()[0]
        self.assertNotIn("cover", record)
        self.assertEqual(
            self.game_query('search "zz-unmatched"; fields *;').get_json(), []
        )
        self.assertEqual(self.game_query("where id=9999;").get_json(), [])

    def test_igdb_rejects_unsupported_or_malformed_queries(self):
        for query in (
            'search "Grove"',
            "search unquoted;",
            "fields name; limit -1;",
            "where rating > 50;",
            "limit 1; limit 2;",
            "exclude name;",
            "fields cover..url;",
            "fields cover.*.url;",
            'search "a"; DROP TABLE games;',
        ):
            with self.subTest(query=query):
                self.assertEqual(self.game_query(query).status_code, 400)
        self.assertEqual(
            self.game_query('search "semi;colon"; fields name;').status_code, 200
        )

    def test_igdb_query_does_not_mutate_fixtures(self):
        self.game_query("fields cover.url; where id=101;")
        record = self.game_query("fields *; where id=101;").get_json()[0]
        self.assertEqual(record["cover"], 901)

    def test_tmdb_authentication_supports_dummy_bearer_or_key(self):
        self.assertEqual(
            self.client.get("/tmdb/3/search/movie?query=rain").status_code, 401
        )
        self.assertEqual(
            self.client.get(
                "/tmdb/3/search/movie?query=rain&api_key=mock-tmdb-key"
            ).status_code,
            200,
        )
        self.assertEqual(self.tmdb_get("search/movie", query="rain").status_code, 200)

    def test_tmdb_movie_search_details_and_credits(self):
        results = self.tmdb_get("search/movie", query="glass").get_json()
        self.assertEqual(results["total_results"], 2)
        item = results["results"][0]
        self.assertEqual(item["genre_ids"], [18])
        self.assertNotIn("runtime", item)
        detail = self.tmdb_get(f"movie/{item['id']}").get_json()
        self.assertEqual(detail["runtime"], 97)
        self.assertNotIn("credits", detail)
        appended = self.tmdb_get(
            f"movie/{item['id']}", append_to_response="credits"
        ).get_json()
        credits = self.tmdb_get(f"movie/{item['id']}/credits").get_json()
        self.assertEqual(appended["credits"], credits)
        self.assertEqual(credits["crew"][0]["job"], "Director")

    def test_tmdb_series_search_and_details_use_tv_field_names(self):
        results = self.tmdb_get(
            "search/tv", query="signals", first_air_date_year=2021
        ).get_json()["results"]
        self.assertEqual(len(results), 1)
        self.assertNotIn("title", results[0])
        self.assertEqual(results[0]["name"], "Signals from the North")
        detail = self.tmdb_get(f"tv/{results[0]['id']}").get_json()
        self.assertEqual(detail["number_of_seasons"], 2)
        self.assertEqual(detail["number_of_episodes"], 16)
        self.assertEqual(detail["created_by"][0]["name"], "Demo Series Creator")

    def test_tmdb_year_pagination_missing_fields_and_validation(self):
        result = self.tmdb_get(
            "search/movie", query="glass", primary_release_year=2025
        ).get_json()
        self.assertEqual(result["results"][0]["id"], 205)
        self.assertEqual(
            self.tmdb_get("search/tv", query="signals", page=2).get_json()["results"],
            [],
        )
        self.assertEqual(
            self.tmdb_get("search/tv", query="zz-unmatched").get_json()[
                "total_results"
            ],
            0,
        )
        sparse = self.tmdb_get("movie/204").get_json()
        self.assertIsNone(sparse["runtime"])
        self.assertIsNone(sparse["poster_path"])
        for path, params in (
            ("search/movie", {}),
            ("search/movie", {"query": "rain", "page": 0}),
            ("search/tv", {"query": "signals", "first_air_date_year": "bad"}),
            ("movie/201", {"append_to_response": "unsupported"}),
        ):
            with self.subTest(path=path, params=params):
                self.assertEqual(self.tmdb_get(path, **params).status_code, 400)
        self.assertEqual(self.tmdb_get("tv/99999").status_code, 404)

    def test_images_are_local_jpegs_for_all_four_media(self):
        config = self.tmdb_get("configuration").get_json()["images"]
        self.assertEqual(config["base_url"], "http://localhost/images/tmdb/")
        for path in (
            "/openlibrary/covers/b/id/801-M.jpg",
            "/openlibrary/covers/b/isbn/9780000000002-L.jpg",
            "/images/igdb/t_cover_big/demo-game-101.jpg",
            "/images/tmdb/w500/demo-film-201.jpg",
            "/images/tmdb/w185/demo-series-301.jpg",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.mimetype, "image/jpeg")
                self.assertTrue(response.data.startswith(b"\xff\xd8\xff"))
                response.close()
        self.assertEqual(
            self.client.get("/images/tmdb/w500/absent.jpg").status_code, 404
        )

    def test_error_simulation_is_per_request_and_delay_is_bounded(self):
        limited = self.client.get(
            "/openlibrary/search.json", headers={"X-Mock-Status": "429"}
        )
        self.assertEqual(limited.status_code, 429)
        self.assertEqual(limited.headers["Retry-After"], "2")
        self.assertEqual(
            self.client.get("/health", headers={"X-Mock-Status": "503"}).status_code,
            503,
        )
        self.assertEqual(self.client.get("/health").status_code, 200)
        with patch("mock_metadata.server.time.sleep") as sleep:
            self.client.get("/health", headers={"X-Mock-Delay-Ms": "1000"})
            sleep.assert_called_once_with(1.0)
        self.assertEqual(
            self.client.get("/health", headers={"X-Mock-Delay-Ms": "5001"}).status_code,
            400,
        )

    def test_unknown_routes_methods_and_large_requests_are_json_errors(self):
        self.assertEqual(self.client.get("/absent").status_code, 404)
        self.assertEqual(
            self.client.get("/igdb/v4/games", headers=self.igdb_headers).status_code,
            405,
        )
        response = self.game_query("x" * (65 * 1024))
        self.assertEqual(response.status_code, 413)
        self.assertIsNotNone(response.get_json())


if __name__ == "__main__":
    unittest.main()
