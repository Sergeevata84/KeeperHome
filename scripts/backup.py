"""KeeperHome Backup Engine
Создаёт полные резервные копии проекта перед изменениями.

Использование:
    python scripts/backup.py                    # Создать бэкап
    python scripts/backup.py --reason "обновление UI"  # С причиной
    python scripts/backup.py --list             # Список бэкапов
    python scripts/backup.py --clean            # Очистить старые (оставить 10)
    python scripts/backup.py --verify           # Проверить целостность
    python scripts/backup.py --restore LATEST   # Восстановить последний
    python scripts/backup.py --restore 2026-07-19_22-10-00  # Конкретный
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import json
import shutil
import hashlib
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUPS_DIR = ROOT / "backups"
MAX_BACKUPS = 10

# Files and directories to backup (relative to ROOT)
CRITICAL_FILES = [
    "main.py",
    "launcher.cmd",
    "run.bat",
    "requirements.txt",
    "config/app.json",
    "config/ai.json",
]

CRITICAL_DIRS = [
    "core",
    "modules",
    "agents",
    "skills",
    "web",
    "scripts",
]

# Database file (special handling — copy separately)
DB_FILE = "memory/keeper.db"

# Files to NEVER backup (too large, generated, or personal)
EXCLUDE_PATTERNS = {
    "__pycache__",
    "*.pyc",
    ".git",
    "backups",
    "docs/generated",
    "*.egg-info",
    ".pytest_cache",
    "launch_log.txt",
    "temp_*",
}


def should_exclude(path: str) -> bool:
    """Check if a path matches any exclude pattern."""
    import fnmatch
    parts = Path(path).parts
    for part in parts:
        for pattern in EXCLUDE_PATTERNS:
            if fnmatch.fnmatch(part, pattern):
                return True
            if fnmatch.fnmatch(os.path.basename(path), pattern):
                return True
    return False


def file_hash(filepath: Path) -> str:
    """Calculate SHA256 hash of a file."""
    h = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()[:16]
    except Exception:
        return "error"


def collect_files() -> list[tuple[Path, str]]:
    """Collect all files to backup, return (abs_path, relative_path) pairs."""
    files = []

    # Critical individual files
    for rel in CRITICAL_FILES:
        abs_path = ROOT / rel
        if abs_path.is_file() and not should_exclude(rel):
            files.append((abs_path, rel))

    # Critical directories (recursive)
    for dir_name in CRITICAL_DIRS:
        dir_path = ROOT / dir_name
        if not dir_path.is_dir():
            continue
        for f in dir_path.rglob("*"):
            if not f.is_file():
                continue
            rel = str(f.relative_to(ROOT)).replace("\\", "/")
            if should_exclude(rel):
                continue
            files.append((f, rel))

    # Database file
    db_path = ROOT / DB_FILE
    if db_path.is_file():
        files.append((db_path, DB_FILE))

    # Deduplicate (scripts/*.py found via both explicit + CRITICAL_DIRS scan)
    seen = set()
    unique = []
    for abs_path, rel_path in files:
        if rel_path not in seen:
            seen.add(rel_path)
            unique.append((abs_path, rel_path))

    return unique


def create_backup(reason: str = "") -> str:
    """Create a full backup. Returns backup directory name."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_name = f"{timestamp}"
    if reason:
        safe_reason = "".join(c if c.isalnum() or c in "-_" else "_" for c in reason[:30])
        backup_name += f"_{safe_reason}"

    backup_dir = BACKUPS_DIR / backup_name
    backup_dir.mkdir(parents=True, exist_ok=True)

    files = collect_files()
    manifest = {
        "timestamp": datetime.now().isoformat(),
        "reason": reason,
        "root": str(ROOT),
        "files": {},
        "total_files": 0,
        "total_size": 0,
        "zip_path": str(backup_dir / "backup.zip"),
    }

    # Create ZIP archive
    zip_path = backup_dir / "backup.zip"
    total_size = 0

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for abs_path, rel_path in files:
            try:
                file_size = abs_path.stat().st_size
                zf.write(abs_path, rel_path)
                fhash = file_hash(abs_path)
                manifest["files"][rel_path] = {
                    "size": file_size,
                    "hash": fhash,
                }
                manifest["total_files"] += 1
                total_size += file_size
            except Exception as e:
                manifest["files"][rel_path] = {"error": str(e)}

    manifest["total_size"] = total_size

    # Also copy DB separately for easy restore
    db_src = ROOT / DB_FILE
    if db_src.is_file():
        db_dst = backup_dir / "keeper.db"
        shutil.copy2(db_src, db_dst)
        manifest["db_backup"] = str(db_dst)

    # Save manifest
    manifest_path = backup_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    # Save a human-readable summary
    summary_path = backup_dir / "README.md"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(f"# Backup: {backup_name}\n\n")
        f.write(f"- **Дата**: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n")
        f.write(f"- **Причина**: {reason or 'нет'}\n")
        f.write(f"- **Файлов**: {manifest['total_files']}\n")
        f.write(f"- **Размер**: {total_size:,} bytes\n")
        f.write(f"- **Архив**: backup.zip\n\n")
        f.write("## Восстановление\n\n")
        f.write(f"```\npython scripts/backup.py --restore {backup_name}\n```\n")

    return backup_name


def list_backups() -> list[dict]:
    """List all available backups."""
    backups = []
    if not BACKUPS_DIR.exists():
        return backups

    for d in sorted(BACKUPS_DIR.iterdir(), reverse=True):
        if not d.is_dir():
            continue
        manifest_path = d / "manifest.json"
        if manifest_path.exists():
            with open(manifest_path, "r", encoding="utf-8") as f:
                m = json.load(f)
            backups.append({
                "name": d.name,
                "timestamp": m.get("timestamp", "?"),
                "reason": m.get("reason", ""),
                "files": m.get("total_files", 0),
                "size": m.get("total_size", 0),
            })
        else:
            backups.append({"name": d.name, "timestamp": "?", "reason": "", "files": 0, "size": 0})

    return backups


def clean_backups(keep: int = MAX_BACKUPS) -> int:
    """Remove old backups, keeping the newest `keep`."""
    backups = list_backups()
    removed = 0
    if len(backups) <= keep:
        return 0

    for b in backups[keep:]:
        backup_dir = BACKUPS_DIR / b["name"]
        if backup_dir.exists():
            shutil.rmtree(backup_dir)
            removed += 1

    return removed


def resolve_backup_name(name: str) -> str:
    """Resolve 'LATEST' or partial name to actual backup directory name."""
    if name.upper() == "LATEST":
        backups = list_backups()
        if not backups:
            return name
        return backups[0]["name"]
    # Partial match
    for d in sorted(BACKUPS_DIR.iterdir(), reverse=True):
        if d.is_dir() and name in d.name:
            return d.name
    return name


def verify_backup(backup_name: str) -> dict:
    """Verify backup integrity by checking ZIP contents."""
    backup_name = resolve_backup_name(backup_name)
    backup_dir = BACKUPS_DIR / backup_name
    if not backup_dir.exists():
        return {"status": "error", "message": f"Backup '{backup_name}' not found"}

    manifest_path = backup_dir / "manifest.json"
    zip_path = backup_dir / "backup.zip"

    if not manifest_path.exists() or not zip_path.exists():
        return {"status": "error", "message": "Missing manifest or ZIP"}

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    result = {"status": "ok", "files_ok": 0, "files_broken": 0, "broken": []}

    with zipfile.ZipFile(zip_path, "r") as zf:
        for rel_path, info in manifest.get("files", {}).items():
            if "error" in info:
                result["files_broken"] += 1
                result["broken"].append(rel_path)
                continue

            try:
                zip_info = zf.getinfo(rel_path)
                if zip_info.file_size == 0 and info.get("size", 0) > 0:
                    result["files_broken"] += 1
                    result["broken"].append(rel_path)
                else:
                    result["files_ok"] += 1
            except KeyError:
                result["files_broken"] += 1
                result["broken"].append(rel_path)

    return result


def restore_backup(backup_name: str) -> bool:
    """Restore project from a backup."""
    backup_name = resolve_backup_name(backup_name)

    backup_dir = BACKUPS_DIR / backup_name
    if not backup_dir.exists():
        print(f"Backup '{backup_name}' not found!")
        return False

    zip_path = backup_dir / "backup.zip"
    if not zip_path.exists():
        print(f"Backup ZIP not found: {zip_path}")
        return False

    print(f"Restoring from: {backup_name}")

    # First, create a safety backup of current state
    print("  Creating safety backup of current state...")
    safety_name = create_backup(reason=f"safety_before_restore_{backup_name}")
    print(f"  Safety backup: {safety_name}")

    # Extract ZIP to ROOT
    print("  Extracting files...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.namelist():
            # Security: prevent path traversal
            target = (ROOT / member).resolve()
            if not str(target).startswith(str(ROOT.resolve())):
                print(f"  SKIP (path traversal): {member}")
                continue

            # Create parent directory
            target.parent.mkdir(parents=True, exist_ok=True)

            # Extract
            with zf.open(member) as src, open(target, "wb") as dst:
                dst.write(src.read())

    # Also restore DB if backed up separately
    db_backup = backup_dir / "keeper.db"
    if db_backup.exists():
        db_target = ROOT / DB_FILE
        db_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(db_backup, db_target)
        print("  Database restored")

    print(f"  Restored {len(zip_path and zipfile.ZipFile(zip_path, 'r').namelist() or [])} files")
    print("  DONE!")
    return True


def auto_backup(reason: str = "") -> str | None:
    """Create automatic backup. Called before any project modification.
    Returns backup name, or None if backup dir doesn't exist yet (first run).
    """
    try:
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        name = create_backup(reason=reason or "auto-backup")
        return name
    except Exception as e:
        print(f"Auto-backup warning: {e}")
        return None


# ─── CLI ───

def main():
    import argparse
    parser = argparse.ArgumentParser(description="KeeperHome Backup System")
    parser.add_argument("--reason", "-r", default="", help="Reason for backup")
    parser.add_argument("--list", "-l", action="store_true", help="List all backups")
    parser.add_argument("--clean", "-c", action="store_true", help="Clean old backups")
    parser.add_argument("--verify", "-v", nargs="?", const="LATEST", help="Verify backup integrity")
    parser.add_argument("--restore", nargs="?", const="LATEST", help="Restore from backup")
    parser.add_argument("--keep", type=int, default=MAX_BACKUPS, help="Number of backups to keep")
    args = parser.parse_args()

    if args.list:
        backups = list_backups()
        if not backups:
            print("No backups found.")
            return
        print(f"\n{'='*60}")
        print(f"  KeeperHome Backups ({len(backups)} total)")
        print(f"{'='*60}")
        for b in backups:
            ts = b["timestamp"][:19] if len(b["timestamp"]) > 19 else b["timestamp"]
            size_kb = b["size"] / 1024
            print(f"  {b['name']:40s} | {b['files']:3d} files | {size_kb:7.1f} KB | {b['reason']}")
        print(f"{'='*60}\n")
        return

    if args.clean:
        removed = clean_backups(args.keep)
        print(f"Removed {removed} old backups (keeping {args.keep})")
        return

    if args.verify:
        result = verify_backup(args.verify)
        if result["status"] == "ok":
            print(f"Backup '{args.verify}': OK ({result['files_ok']} files OK, {result['files_broken']} broken)")
            if result["broken"]:
                for b in result["broken"]:
                    print(f"  BROKEN: {b}")
        else:
            print(f"Backup '{args.verify}': ERROR - {result['message']}")
        return

    if args.restore:
        ok = restore_backup(args.restore)
        sys.exit(0 if ok else 1)
        return

    # Default: create backup
    name = create_backup(reason=args.reason)
    backups = list_backups()
    print(f"Backup created: {name}")
    print(f"Total backups: {len(backups)}")


if __name__ == "__main__":
    main()
