# dupe-scan

A dependency-free Python command-line tool that identifies duplicate files in a directory tree. It groups files by size first, then calculates SHA-256 only for files whose sizes match. It reports matches without deleting or changing files.

## Usage

Requires Python 3.10 or later.

```bash
python3 dupe_scan.py ~/Downloads
python3 dupe_scan.py ~/Downloads --min-size 1048576
python3 dupe_scan.py ~/Downloads --json
```

The optional minimum size is measured in bytes. JSON output includes duplicate groups with file paths, sizes, and hashes, plus any scan errors.

The scanner skips symbolic links, catches filesystem errors, and reports files that change while hashing. It exits with status 1 if errors occur, and 2 for invalid command-line arguments. Hard-linked paths may appear in the same group, so the file sizes do not imply reclaimable disk space. Avoid changing files during a scan.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT
