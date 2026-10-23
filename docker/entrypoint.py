"""Fail closed on missing mounted data; never seed, repair or download anything."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile


def require_writable_directory(path: Path) -> None:
    if not path.is_dir():
        raise RuntimeError(f"Required mounted directory is missing: {path}")
    try:
        with tempfile.TemporaryFile(dir=path):
            pass
    except OSError as exc:
        raise RuntimeError(f"Directory must be readable/writable by UID/GID 10001:10001: {path}") from exc


def validate_runtime(environ: dict[str, str]) -> None:
    data = Path(environ.get("LOCAL_DATA_DIR", "/runtime/data"))
    database = Path(environ.get("LOCAL_DATABASE_PATH", str(data / "windows-classroom.db")))
    for path in (data, Path(environ.get("UPLOAD_DIR", "/runtime/uploads")), Path(environ.get("LOG_DIR", "/runtime/logs"))):
        require_writable_directory(path)
    for path in (database, database.parent / ".sqlite-bootstrap.json"):
        if not path.is_file():
            raise RuntimeError(f"Required imported file is missing: {path}. Mount existing data; automatic seeding is disabled.")
        if not os.access(path, os.R_OK):
            raise RuntimeError(f"Required imported file is not readable: {path}")
    if not os.access(database, os.W_OK):
        raise RuntimeError(f"Database must be writable by UID/GID 10001:10001: {database}")
    frontend = Path(environ.get("FRONTEND_INDEX_PATH", "/app/frontend/index.html"))
    if not frontend.is_file():
        raise RuntimeError(f"Image frontend is missing: {frontend}")
    secret = environ.get("JWT_SECRET_KEY", "")
    if not secret or secret in {"change-this-secret-key-in-production", "REPLACE_WITH_A_PERSISTENT_RANDOM_VALUE"}:
        raise RuntimeError("Set a persistent JWT_SECRET_KEY in the server .env before starting.")


def main() -> int:
    try:
        validate_runtime(dict(os.environ))
        if len(sys.argv) < 2:
            raise RuntimeError("Application command is missing")
    except (OSError, RuntimeError) as exc:
        print(f"Docker startup blocked: {exc}", file=sys.stderr, flush=True)
        return 1
    os.execvp(sys.argv[1], sys.argv[1:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
