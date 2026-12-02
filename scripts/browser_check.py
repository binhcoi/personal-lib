"""Check the real library UI against fictional records in a temporary database."""

import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

PROJECT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as connection:
        connection.bind(("127.0.0.1", 0))
        return connection.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--screenshots",
        action="store_true",
        help="Save example screens in test-results",
    )
    options = parser.parse_args()
    try:
        from playwright.sync_api import expect, sync_playwright
    except ImportError:
        parser.error(
            "Install requirements-browser.txt and provide Chromium for Playwright."
        )
    python = (
        PROJECT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    if (
        not python.exists()
        or not (PROJECT / "client" / "dist" / "index.html").is_file()
    ):
        parser.error("Run scripts/dev_setup.py --no-run first.")
    captures = PROJECT / "test-results"
    if options.screenshots:
        captures.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix="library-browser-"
    ) as folder, tempfile.TemporaryFile(mode="w+") as log:
        command = [
            str(python),
            "-m",
            "personal_lib",
            "--db",
            str(Path(folder) / "library.sqlite3"),
        ]
        subprocess.run(
            command + ["seed-demo"], cwd=PROJECT, check=True, capture_output=True
        )
        port = free_port()
        server = subprocess.Popen(
            command + ["serve", "--port", str(port)],
            cwd=PROJECT,
            stdout=log,
            stderr=log,
        )
        address = f"http://127.0.0.1:{port}"
        try:
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError("The library server stopped during startup.")
                try:
                    with urlopen(address + "/api/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("The library server did not become ready.")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={"width": 1440, "height": 1050})
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(address)
                    expect(
                        page.get_by_role("heading", name="Your own little universe.")
                    ).to_be_visible()
                    expect(page.locator(".media-tile")).to_have_count(16)
                    expect(
                        page.get_by_role("button", name="Music", exact=False)
                    ).to_have_count(0)
                    for kind, label in (
                        ("book", "Book"),
                        ("film", "Film"),
                        ("series", "Series"),
                        ("game", "Game"),
                    ):
                        cover = page.locator(f".media-cover.{kind}").first
                        expect(cover.locator(".cover-type")).to_have_text(label)
                        expect(cover.locator(".cover-symbol")).to_be_visible()
                        if options.screenshots:
                            cover.screenshot(path=str(captures / f"cover-{kind}.png"))
                    if options.screenshots:
                        page.mouse.move(0, 0)
                        page.evaluate("window.scrollTo(0, 0)")
                        page.screenshot(
                            path=str(captures / "library-desktop.png"),
                            full_page=True,
                            animations="disabled",
                        )
                    page.get_by_role("button", name="Books 6", exact=True).click()
                    expect(page.locator(".media-tile")).to_have_count(6)
                    page.get_by_role(
                        "link", name="The Copper Observatory", exact=True
                    ).click()
                    expect(
                        page.get_by_role(
                            "heading", name="The Copper Observatory", exact=True
                        )
                    ).to_be_visible()
                    page.get_by_role("button", name="Edit details", exact=True).click()
                    page.get_by_label("Title", exact=True).fill(
                        "Demo browser observatory"
                    )
                    page.get_by_role("button", name="Save title", exact=True).click()
                    expect(
                        page.get_by_role(
                            "heading", name="Demo browser observatory", exact=True
                        )
                    ).to_be_visible()
                    page.get_by_label("In your library", exact=True).select_option(
                        "completed"
                    )
                    page.get_by_role("tab", name="Owned copies (2)", exact=True).click()
                    page.get_by_role("button", name="Add copy", exact=True).click()
                    page.get_by_label("Format", exact=True).select_option("Hardcover")
                    page.get_by_label("Location", exact=True).fill("Demo browser shelf")
                    page.get_by_role("button", name="Save copy", exact=True).click()
                    expect(
                        page.get_by_role("heading", name="Hardcover", exact=True)
                    ).to_be_visible()
                    page.get_by_role(
                        "button", name="New collection", exact=True
                    ).click()
                    page.get_by_label("Collection name", exact=True).fill(
                        "Demo browser collection"
                    )
                    page.get_by_role(
                        "searchbox", name="Find titles for collection", exact=True
                    ).fill("Demo browser observatory")
                    page.locator(".collection-pick-row input").check()
                    page.get_by_role(
                        "button", name="Save collection", exact=True
                    ).click()
                    expect(
                        page.get_by_role(
                            "heading", name="Demo browser collection", exact=True
                        )
                    ).to_be_visible()
                    expect(page.locator(".media-tile")).to_have_count(1)
                    page.get_by_role("button", name="Add title", exact=True).click()
                    page.get_by_label("Media type", exact=True).select_option("film")
                    page.get_by_label("Title", exact=True).fill("Demo browser film")
                    page.get_by_label("Runtime (minutes)", exact=True).fill("90")
                    page.get_by_role("button", name="Save title", exact=True).click()
                    expect(
                        page.get_by_role(
                            "heading", name="Demo browser film", exact=True
                        )
                    ).to_be_visible()
                    page.get_by_role("button", name="Remove title", exact=True).click()
                    page.get_by_role("button", name="Remove", exact=True).click()
                    expect(
                        page.get_by_role("heading", name="Your own little universe.")
                    ).to_be_visible()
                    page.get_by_role("button", name="Dismiss notification", exact=True).click()
                    for width in (1280, 768, 390, 320):
                        page.set_viewport_size({"width": width, "height": 1000})
                        for route in (
                            "/library",
                            "/collections",
                            "/copies",
                            "/activity",
                            "/title/1",
                        ):
                            page.goto(address + "/#" + route)
                            page.locator(".library-main").wait_for()
                            page.wait_for_timeout(100)
                            if route == "/library":
                                for kind in ("book", "film", "series", "game"):
                                    cover = page.locator(f".media-cover.{kind}").first
                                    expect(cover.locator(".cover-type")).to_be_visible()
                                    symbol = cover.locator(".cover-symbol").bounding_box()
                                    assert symbol and symbol["height"] >= 16, (
                                        f"Category symbol too small at {width}: {kind}"
                                    )
                                if options.screenshots and width in (390, 320):
                                    page.screenshot(
                                        path=str(captures / f"library-{width}.png"),
                                        full_page=True,
                                    )
                            overflow = page.evaluate(
                                "Array.from(document.querySelectorAll('main *')).filter(e => e.getBoundingClientRect().right > innerWidth + 1).map(e => ({tag: e.tagName, class: e.className, right: e.getBoundingClientRect().right})).slice(0, 5)"
                            )
                            assert page.evaluate(
                                "document.documentElement.scrollWidth <= innerWidth"
                            ), f"Overflow at {width}: {route}: {overflow}"
                            assert not page.evaluate(
                                "Array.from(document.querySelectorAll('[id]')).map(e=>e.id).some((id,i,a)=>a.indexOf(id)!==i)"
                            ), "Duplicate IDs"
                    if options.screenshots:
                        page.screenshot(
                            path=str(captures / "title-mobile.png"), full_page=True
                        )
                    page.get_by_role("button", name="Edit details", exact=True).click()
                    expect(page.get_by_role("dialog")).to_be_visible()
                    expect(
                        page.get_by_label("Media type", exact=True).locator("option")
                    ).to_have_count(4)
                    assert page.get_by_role("dialog").evaluate(
                        "e => e.scrollWidth <= e.clientWidth"
                    ), "Title editor overflows on mobile"
                    if options.screenshots:
                        page.screenshot(
                            path=str(captures / "editor-mobile.png"), full_page=True
                        )
                    page.get_by_role("button", name="Close dialog", exact=True).click()
                    assert not errors, errors
                    print(
                        "Browser checks passed: media filtering, title editing, copy management, collection membership, creation/deletion, and responsive layouts."
                    )
                finally:
                    browser.close()
        except BaseException:
            log.seek(0)
            print(log.read()[-2500:], file=sys.stderr)
            raise
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
