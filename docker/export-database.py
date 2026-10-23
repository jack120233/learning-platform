"""Export an existing database and bootstrap manifest, without integrity/resource scans."""
import argparse
from pathlib import Path
import shutil
import sqlite3


def main():
    parser = argparse.ArgumentParser(description='Stop the source application before exporting. No reset, seed or integrity check is performed.')
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path, help='A new, nonexistent data directory')
    args = parser.parse_args()
    manifest = args.source.parent / '.sqlite-bootstrap.json'
    if not args.source.is_file() or not manifest.is_file():
        parser.error('Source database and adjacent .sqlite-bootstrap.json are required')
    args.destination.mkdir(parents=True, exist_ok=False)
    with sqlite3.connect(args.source.resolve().as_uri() + '?mode=ro', uri=True) as source:
        with sqlite3.connect(args.destination / 'windows-classroom.db') as target:
            source.backup(target)
    shutil.copyfile(manifest, args.destination / '.sqlite-bootstrap.json')
    print(f'Export complete: {args.destination}. Copy uploads separately; no integrity or resource checks performed.')


if __name__ == '__main__':
    main()
