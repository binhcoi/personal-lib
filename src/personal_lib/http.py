import hmac
import secrets

from flask import Flask, jsonify, request, send_from_directory

from .catalog.fields import DETAILS, KINDS, PALETTES, STATES, mapping
from .catalog.repository import Catalog
from .collections.service import Collections
from .database import Database, PROJECT
from .holdings.service import CONDITIONS, FORMATS, Holdings
from .problems import CatalogProblem
from .transfer import CatalogFiles


def application(filename=None, testing=False):
    app = Flask(__name__, static_folder=None)
    app.config.update(TESTING=testing, MAX_CONTENT_LENGTH=4 * 1024 * 1024)
    database = Database(filename)
    catalog, holdings, collections = (
        Catalog(database),
        Holdings(database),
        Collections(database),
    )
    app.extensions["library"] = {
        "database": database,
        "catalog": catalog,
        "holdings": holdings,
        "collections": collections,
    }
    token = secrets.token_urlsafe(32)
    web_root = PROJECT / "client" / "dist"

    @app.before_request
    def verify():
        if request.path.startswith("/api/") and request.method not in (
            "GET",
            "HEAD",
            "OPTIONS",
        ):
            if not hmac.compare_digest(
                token, request.headers.get("X-Library-Token", "")
            ):
                return jsonify(error="Reload the library before making changes."), 403
            if not request.is_json:
                return jsonify(error="Send a JSON request body."), 415

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'self'"
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(CatalogProblem)
    def problem(error):
        return jsonify(error=str(error), field=error.field), error.status

    @app.errorhandler(400)
    def malformed(error):
        return jsonify(error="The request body is not valid JSON."), 400

    @app.errorhandler(413)
    def too_large(error):
        return jsonify(error="Choose a file smaller than 4 MB."), 413

    @app.get("/api/session")
    def session():
        return jsonify(
            token=token,
            demo=database.demo(),
            titles=catalog.all(),
            collections=collections.all(),
            statistics=catalog.statistics(),
            kinds=KINDS,
            states=STATES,
            palettes=PALETTES,
            fields=DETAILS,
            formats=FORMATS,
            conditions=CONDITIONS,
        )

    @app.get("/api/titles")
    def title_list():
        return jsonify(
            catalog.all(
                query=request.args.get("q", ""),
                kind=request.args.get("kind", ""),
                state=request.args.get("state", ""),
                favorites=request.args.get("favorites") == "true",
                sort=request.args.get("sort", "title"),
            )
        )

    @app.post("/api/titles")
    def title_create():
        return jsonify(catalog.save(mapping(request.get_json()))), 201

    @app.get("/api/titles/<int:title_id>")
    def title_get(title_id):
        return jsonify(catalog.get(title_id))

    @app.put("/api/titles/<int:title_id>")
    def title_update(title_id):
        return jsonify(catalog.save(mapping(request.get_json()), title_id))

    @app.delete("/api/titles/<int:title_id>")
    def title_delete(title_id):
        catalog.delete(title_id)
        return jsonify(ok=True)

    @app.post("/api/titles/<int:title_id>/state")
    def title_state(title_id):
        return jsonify(
            catalog.set_state(title_id, mapping(request.get_json()).get("state"))
        )

    @app.post("/api/titles/<int:title_id>/flags")
    def title_flag(title_id):
        data = mapping(request.get_json())
        return jsonify(catalog.flag(title_id, data.get("name"), data.get("value")))

    @app.post("/api/titles/<int:title_id>/copies")
    def copy_create(title_id):
        return jsonify(holdings.save(title_id, mapping(request.get_json()))), 201

    @app.put("/api/titles/<int:title_id>/copies/<int:copy_id>")
    def copy_update(title_id, copy_id):
        return jsonify(holdings.save(title_id, mapping(request.get_json()), copy_id))

    @app.delete("/api/copies/<int:copy_id>")
    def copy_delete(copy_id):
        holdings.delete(copy_id)
        return jsonify(ok=True)

    @app.get("/api/collections")
    def collection_list():
        return jsonify(collections.all())

    @app.post("/api/collections")
    def collection_create():
        return jsonify(collections.save(mapping(request.get_json()))), 201

    @app.put("/api/collections/<int:collection_id>")
    def collection_update(collection_id):
        return jsonify(collections.save(mapping(request.get_json()), collection_id))

    @app.delete("/api/collections/<int:collection_id>")
    def collection_delete(collection_id):
        collections.delete(collection_id)
        return jsonify(ok=True)

    @app.put("/api/collections/<int:collection_id>/titles/<int:title_id>")
    def membership(collection_id, title_id):
        collections.membership(
            collection_id, title_id, mapping(request.get_json()).get("included")
        )
        return jsonify(ok=True)

    @app.put("/api/collections/<int:collection_id>/order")
    def reorder(collection_id):
        collections.reorder(collection_id, mapping(request.get_json()).get("title_ids"))
        return jsonify(ok=True)

    @app.get("/api/activity")
    def activity():
        return jsonify(catalog.activity())

    @app.get("/api/export")
    def export():
        if request.args.get("format") == "csv":
            return app.response_class(
                CatalogFiles(database).csv(),
                mimetype="text/csv",
                headers={
                    "Content-Disposition": 'attachment; filename="personal-lib.csv"'
                },
            )
        response = jsonify(CatalogFiles(database).export())
        response.headers["Content-Disposition"] = (
            'attachment; filename="personal-lib.json"'
        )
        return response

    @app.get("/api/health")
    def health():
        return jsonify(ok=True, application="Personal Lib")

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def frontend(path):
        if path.startswith("api/"):
            return jsonify(error="Unknown API endpoint."), 404
        if not (web_root / "index.html").is_file():
            return "Build the client with npm run build in the client directory.", 503
        if path and (web_root / path).is_file():
            return send_from_directory(web_root, path)
        if path.startswith("assets/"):
            return "Asset not found", 404
        return send_from_directory(web_root, "index.html")

    return app
