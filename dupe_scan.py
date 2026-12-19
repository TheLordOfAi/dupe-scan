"""Find duplicate regular files without deleting or modifying them."""

import argparse
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def scan(root: Path, min_size: int = 0):
    """Return duplicate groups and paths that could not be inspected."""
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    sizes = defaultdict(list)
    errors = []

    def on_error(error):
        errors.append(str(error))

    for directory, folders, files in os.walk(root, onerror=on_error, followlinks=False):
        folders[:] = sorted(f for f in folders if not (Path(directory) / f).is_symlink())
        for name in sorted(files):
            path = Path(directory) / name
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                stat = path.stat()
                if stat.st_size >= min_size:
                    sizes[stat.st_size].append((path, stat))
            except OSError as error:
                errors.append(f"{path}: {error}")

    groups = []
    for size, entries in sizes.items():
        if len(entries) < 2:
            continue
        hashes = defaultdict(list)
        for path, before in entries:
            try:
                value = digest(path)
                after = path.stat()
                if (before.st_size, before.st_mtime_ns, before.st_ino) != (
                    after.st_size, after.st_mtime_ns, after.st_ino
                ):
                    errors.append(f"{path}: changed during scan")
                    continue
                hashes[value].append(path)
            except OSError as error:
                errors.append(f"{path}: {error}")
        for value, paths in hashes.items():
            if len(paths) > 1:
                groups.append({
                    "size_bytes": size,
                    "sha256": value,
                    "files": sorted(str(path) for path in paths),
                })
    groups.sort(key=lambda group: (-group["size_bytes"], group["files"]))
    return groups, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--min-size", type=int, default=0, metavar="BYTES")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()
    if args.min_size < 0:
        parser.error("--min-size must be non-negative")
    try:
        groups, errors = scan(args.directory, args.min_size)
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps({"groups": groups, "errors": errors}, indent=2))
    else:
        for group in groups:
            print(f'\n{len(group["files"])} matching files ({group["size_bytes"]:,} bytes each)')
            for path in group["files"]:
                print(f"  {path}")
        print(f"\n{len(groups)} duplicate groups")
        for error in errors:
            print(f"Warning: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
