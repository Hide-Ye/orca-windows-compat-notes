"""Report physical locations of a Windows SQLite file and its sidecars."""

import argparse
import os
import stat
from pathlib import Path


def location(path, roaming, local):
    packages = local / "Packages"
    if path.is_relative_to(packages):
        parts = path.relative_to(packages).parts
        if len(parts) >= 3 and parts[1].casefold() == "localcache":
            return "package-cache"
    if path.is_relative_to(roaming):
        return "native-roaming"
    return "other"


def _probe(path, roaming, local):
    try:
        physical = path.resolve(strict=True)
        if not stat.S_ISREG(physical.stat().st_mode):
            return "unavailable", None
    except FileNotFoundError:
        return "missing", None
    except (OSError, RuntimeError):
        return "unavailable", None
    return location(physical, roaming, local), physical.parent


def inspect_files(files, roaming, local):
    lines = []
    parents = set()
    incomplete = False
    for role, path in files.items():
        label, parent = _probe(path, roaming, local)
        lines.append(f"{role}: {label}")
        if parent is not None:
            parents.add(parent)
        elif role == "main" or label == "unavailable":
            incomplete = True
    if len(parents) > 1:
        return lines + ["physical directories: split"], 1
    if incomplete:
        return lines + ["physical directories: inconclusive"], 2
    return lines + ["physical directories: one observed"], 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="logical path to a SQLite main file")
    args = parser.parse_args()
    if os.name != "nt" or not all(os.getenv(key) for key in ("APPDATA", "LOCALAPPDATA")):
        parser.exit(2, "A Windows session with APPDATA and LOCALAPPDATA is required.\n")
    files = {"main": args.database, "wal": Path(str(args.database) + "-wal"),
             "shm": Path(str(args.database) + "-shm")}
    lines, code = inspect_files(files, Path(os.environ["APPDATA"]), Path(os.environ["LOCALAPPDATA"]))
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
