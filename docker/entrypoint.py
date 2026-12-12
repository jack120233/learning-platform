"""Validate Linux container settings before starting the application."""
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
    if not environ.get("DATABASE_URL", "").startswith("postgresql+psycopg://"):
        raise RuntimeError("Set DATABASE_URL to a postgresql+psycopg:// URL.")
    for name, default in (("UPLOAD_DIR", "/runtime/uploads"), ("LOG_DIR", "/runtime/logs")):
        require_writable_directory(Path(environ.get(name, default)))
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
