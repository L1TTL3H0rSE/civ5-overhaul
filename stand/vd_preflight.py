"""Read-only file and Vox option readiness check for the proposed VD smoke."""

import argparse
from contextlib import closing
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import quote

GAME_RUNTIME_FILES = (
    Path("CvGameDatabaseWin32Final Release.dll"),
    Path("CvLocalizationWin32Final Release.dll"),
    Path("lua51_Win32.dll"),
    Path("Locale") / "icudt44l.dat",
)
OPTION_UPDATE = re.compile(
    r"^\s*UPDATE\s+CustomModOptions\s+SET\s+Value\s*=\s*(?P<value>\d+)\s+"
    r"WHERE\s+Name\s*(?P<operator>=|LIKE)\s*'(?P<name>[^']+)'\s*$",
    re.IGNORECASE,
)


def sha256(path):
    """Hash a regular file without modifying it."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def describe_path(path, hash_file=False):
    """Describe a requested path and optionally hash a present regular file."""
    path = Path(path).expanduser()
    result = {"path": str(path), "exists": path.exists(), "is_file": path.is_file(), "is_dir": path.is_dir()}
    if path.is_file():
        result["size_bytes"] = path.stat().st_size
        if hash_file:
            result["sha256"] = sha256(path)
    return result


def read_option_updates(sql_path):
    """Read the narrow CustomModOptions UPDATE forms used by Vox Deorum SQL."""
    text = Path(sql_path).read_text(encoding="utf-8-sig")
    text = re.sub(r"--[^\r\n]*", "", text)
    updates = []
    for statement in text.split(";"):
        if not re.search(r"\bUPDATE\s+CustomModOptions\b", statement, re.IGNORECASE):
            continue
        match = OPTION_UPDATE.fullmatch(statement)
        if not match:
            raise ValueError("unsupported CustomModOptions UPDATE in Vox Deorum SQL")
        updates.append({
            "operator": match.group("operator").upper(),
            "name": match.group("name"),
            "value": int(match.group("value")),
        })
    ipc_updates = [update for update in updates if update["operator"] == "=" and update["name"].upper() == "IPC_CHANNEL"]
    if not ipc_updates or ipc_updates[-1]["value"] != 1:
        raise ValueError("Vox Deorum SQL does not enable IPC_CHANNEL")
    event_updates = [
        update for update in updates
        if (update["operator"] == "LIKE" and update["name"].upper() == "EVENTS_%")
        or (update["operator"] == "=" and update["name"].upper().startswith("EVENTS_"))
    ]
    if not event_updates:
        raise ValueError("Vox Deorum SQL does not enable any EVENTS_* options")
    if any(update["value"] != 1 for update in event_updates):
        raise ValueError("Vox Deorum SQL disables one or more EVENTS_* options")
    return updates


def sqlite_readonly_uri(path):
    """Build a SQLite URI that opens the given database in read-only mode."""
    normalized = Path(path).resolve().as_posix()
    return "file:" + quote(normalized, safe="/:") + "?mode=ro"


def check_mod_options(db_path, sql_path):
    """Compare required Vox option updates with a database opened in SQLite read-only mode."""
    result = {"status": "BLOCKED", "sqlite_opened_read_only": False, "required_options": [], "error": None}
    try:
        updates = read_option_updates(sql_path)
        with closing(sqlite3.connect(sqlite_readonly_uri(db_path), uri=True)) as database:
            result["sqlite_opened_read_only"] = True
            table = database.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'CustomModOptions'"
            ).fetchone()
            if not table:
                raise ValueError("database has no CustomModOptions table; this is not a modded Civ V database")

            requirements = {}
            for update in updates:
                key = (update["operator"], update["name"].upper())
                requirements[key] = update["value"]
            for (operator, name), expected in requirements.items():
                query = "SELECT Name, Value FROM CustomModOptions WHERE Name " + operator + " ?"
                rows = database.execute(query, (name,)).fetchall()
                matches = [{"name": row[0], "value": row[1]} for row in rows]
                enabled = bool(matches) and all(str(row["value"]) == str(expected) for row in matches)
                result["required_options"].append({
                    "operator": operator,
                    "name": name,
                    "expected_value": expected,
                    "rows": matches,
                    "enabled": enabled,
                })
            if all(option["enabled"] for option in result["required_options"]):
                result["status"] = "READY"
            else:
                result["error"] = "one or more Vox Deorum options are absent or disabled"
    except (OSError, sqlite3.Error, ValueError) as error:
        result["error"] = str(error)
    return result


def build_report(args):
    """Collect file, runtime-library, and database readiness without running the engine."""
    file_specs = {
        "host_exe": (args.host_exe, True),
        "vd_dll": (args.vd_dll, True),
        "modded_db": (args.modded_db, True),
        "localization_db": (args.localization_db, True),
        "vd_options_sql": (args.vd_options_sql, False),
    }
    files = {key: describe_path(path, hash_file) for key, (path, hash_file) in file_specs.items()}
    game_dir = describe_path(args.game_dir)
    game_dependencies = [
        describe_path(Path(args.game_dir) / relative, hash_file=relative.suffix.lower() == ".dll")
        for relative in GAME_RUNTIME_FILES
    ]
    fixture = describe_path(args.fixture) if args.fixture else None
    missing_paths = [item["path"] for item in files.values() if not item["is_file"]]
    if not game_dir["is_dir"]:
        missing_paths.append(game_dir["path"])
    missing_paths.extend(item["path"] for item in game_dependencies if not item["is_file"])
    if fixture and not fixture["is_file"]:
        missing_paths.append(fixture["path"])
    database = None
    if files["modded_db"]["is_file"] and files["vd_options_sql"]["is_file"]:
        database = check_mod_options(args.modded_db, args.vd_options_sql)
    else:
        database = {
            "status": "BLOCKED",
            "sqlite_opened_read_only": False,
            "required_options": [],
            "error": "modded DB or Vox Deorum SQL file is missing",
        }
    paths_ready = not missing_paths
    prerequisites_ready = paths_ready and database["status"] == "READY"
    return {
        "preflight_status": "PREREQUISITES_PRESENT_UNVERIFIED" if prerequisites_ready else "BLOCKED",
        "paths_ready": paths_ready,
        "prerequisites_ready": prerequisites_ready,
        "files": files,
        "game_dir": game_dir,
        "game_runtime_files": game_dependencies,
        "fixture": fixture,
        "missing_paths": missing_paths,
        "database_readiness": database,
        "unverified": {
            "dll_abi_compatibility": "UNVERIFIED",
            "vox_lua_callbacks": "UNVERIFIED",
            "safe_game_core_pump": "UNVERIFIED",
            "official_bridge_mcp_protocol": "NOT_RUN",
        },
        "full_smoke_execution": "NOT_RUN",
    }


def parse_args(argv=None):
    """Parse the explicit file paths needed for a read-only preflight."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host-exe", required=True)
    parser.add_argument("--vd-dll", required=True)
    parser.add_argument("--modded-db", required=True)
    parser.add_argument("--localization-db", required=True)
    parser.add_argument("--game-dir", required=True)
    parser.add_argument("--vd-options-sql", required=True)
    parser.add_argument("--fixture")
    return parser.parse_args(argv)


def main(argv=None):
    """Print JSON readiness evidence; exit 0 means prerequisites only, never a smoke pass."""
    args = parse_args(argv)
    report = build_report(args)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["prerequisites_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
