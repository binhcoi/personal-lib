"""Install, build, check, and run Personal Lib from this checkout.

Requires Python 3.10+ and Node 22.12+. Existing library records are preserved
unless --reset-seed is explicitly selected.
"""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

PROJECT = Path(__file__).resolve().parents[1]
CLIENT = PROJECT / "client"


def run(arguments, directory=PROJECT):
    print("  " + " ".join(str(value) for value in arguments), flush=True)
    subprocess.run([str(value) for value in arguments], cwd=directory, check=True)


def prepare_environment(location, install, npm):
    python = location / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        print("Creating library environment", flush=True)
        venv.EnvBuilder(with_pip=True).create(location)
    if install:
        run([python, "-m", "pip", "install", "-e", "."])
        run(
            [
                npm,
                "ci" if (CLIENT / "package-lock.json").exists() else "install",
                "--no-audit",
                "--no-fund",
            ],
            CLIENT,
        )
    else:
        run([python, "-c", "import flask, personal_lib"])
    return python


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--no-install", action="store_true", help="Use the installed dependencies"
    )
    parser.add_argument(
        "--no-build", action="store_true", help="Use the existing client build"
    )
    data = parser.add_mutually_exclusive_group()
    data.add_argument(
        "--no-seed", action="store_true", help="Do not add demo catalog entries"
    )
    data.add_argument(
        "--reset-seed",
        action="store_true",
        help="Replace the library with fictional demo data",
    )
    parser.add_argument(
        "--no-test", "-nt", action="store_true", help="Skip Python and client checks"
    )
    parser.add_argument(
        "--no-run", "-nr", action="store_true", help="Finish after setup and checks"
    )
    parser.add_argument("--port", type=int, default=5102)
    parser.add_argument("--db", help="Use a separate SQLite library file")
    parser.add_argument("--venv", type=Path, default=PROJECT / ".venv")
    options = parser.parse_args(argv)
    if sys.version_info < (3, 10):
        parser.error("Python 3.10 or newer is required")
    if not 1 <= options.port <= 65535:
        parser.error("Use a port between 1 and 65535")
    try:
        node = shutil.which("node")
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not node or not npm:
            raise RuntimeError("Node.js 22.12+ and npm must be on PATH.")
        version = (
            subprocess.check_output([node, "--version"], text=True).strip().lstrip("v")
        )
        if tuple(int(part) for part in version.split(".")[:2]) < (22, 12):
            raise RuntimeError(f"Node.js 22.12+ is required; found {version}.")
        python = prepare_environment(
            options.venv.expanduser().resolve(), not options.no_install, npm
        )
        if not options.no_build:
            print("Building Personal Lib", flush=True)
            run([npm, "run", "build"], CLIENT)
        elif not (CLIENT / "dist" / "index.html").is_file():
            raise RuntimeError("The client has not been built. Omit --no-build.")
        library = [python, "-m", "personal_lib"]
        if options.db:
            library += ["--db", str(Path(options.db).expanduser().resolve())]
        if not options.no_seed:
            run(
                library
                + (["reset-demo", "--yes"] if options.reset_seed else ["seed-demo"])
            )
        if not options.no_test:
            print("Checking catalog and client", flush=True)
            run([python, "-m", "unittest", "discover", "-s", "tests", "-v"])
            run([npm, "test"], CLIENT)
        if options.no_run:
            print(
                "Library prepared. Use python -m personal_lib serve in the virtual environment to start it."
            )
            return 0
        print(
            f"Personal Lib: http://127.0.0.1:{options.port} (Ctrl+C to stop)",
            flush=True,
        )
        run(library + ["serve", "--port", str(options.port)])
        return 0
    except KeyboardInterrupt:
        print("\nLibrary closed.")
        return 130
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(f"Setup failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
