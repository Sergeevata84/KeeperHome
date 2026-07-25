"""KeeperHome Restore Script
Восстанавливает проект из резервной копии.

Использование:
    python scripts/restore.py                    # Показать список бэкапов
    python scripts/restore.py latest             # Восстановить последний
    python scripts/restore.py 2026-07-19_22-10   # Восстановить конкретный (по началу имени)
    python scripts/restore.py --dry-run          # Показать что будет восстановлено
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUPS_DIR = ROOT / "backups"


def find_backup(name: str) -> Path | None:
    """Find backup directory by name (supports partial match)."""
    if not BACKUPS_DIR.exists():
        return None

    name_lower = name.lower()

    # Exact match
    exact = BACKUPS_DIR / name
    if exact.is_dir():
        return exact

    # Partial match (newest first)
    candidates = []
    for d in BACKUPS_DIR.iterdir():
        if d.is_dir() and name_lower in d.name.lower():
            candidates.append(d)

    if candidates:
        candidates.sort(key=lambda p: p.name, reverse=True)
        return candidates[0]

    return None


def list_backups():
    """Print all available backups."""
    if not BACKUPS_DIR.exists():
        print("No backups directory found.")
        return

    backups = []
    for d in sorted(BACKUPS_DIR.iterdir(), reverse=True):
        if not d.is_dir():
            continue
        manifest_path = d / "manifest.json"
        if manifest_path.exists():
            with open(manifest_path, "r", encoding="utf-8") as f:
                m = json.load(f)
            backups.append((d.name, m))
        else:
            backups.append((d.name, {}))

    if not backups:
        print("No backups found.")
        return

    print(f"\n  KeeperHome Backups ({len(backups)}):")
    print(f"  {'─' * 55}")
    for name, m in backups:
        ts = m.get("timestamp", "?")[:19]
        reason = m.get("reason", "")
        files = m.get("total_files", 0)
        size = m.get("total_size", 0)
        print(f"  {name}")
        print(f"    Дата: {ts}  Файлов: {files}  Размер: {size:,} bytes")
        if reason:
            print(f"    Причина: {reason}")
    print()


def restore(name: str, dry_run: bool = False):
    """Restore from a backup."""
    backup_dir = find_backup(name)
    if not backup_dir:
        print(f"Backup '{name}' not found!")
        print("Available backups:")
        list_backups()
        return False

    zip_path = backup_dir / "backup.zip"
    if not zip_path.exists():
        print(f"Backup ZIP not found: {zip_path}")
        return False

    # Load manifest
    manifest_path = backup_dir / "manifest.json"
    manifest = {}
    if manifest_path.exists():
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

    print(f"\n  Восстановление из: {backup_dir.name}")
    print(f"  Дата: {manifest.get('timestamp', '?')[:19]}")
    print(f"  Причина: {manifest.get('reason', 'нет')}")
    print(f"  Файлов в архиве: {manifest.get('total_files', '?')}")
    print()

    with zipfile.ZipFile(zip_path, "r") as zf:
        members = zf.namelist()

        if dry_run:
            print("  [DRY RUN] Будут восстановлены:")
            for m in members:
                size = zf.getinfo(m).file_size
                print(f"    {m} ({size:,} bytes)")
            print(f"\n  Всего: {len(members)} файлов")
            return True

        # Safety backup first
        print("  Создание safety backup текущего состояния...")
        from scripts.backup import auto_backup
        safety = auto_backup(reason=f"before_restore_{backup_dir.name}")
        if safety:
            print(f"  Safety backup: {safety}")

        # Extract
        print("  Извлечение файлов...")
        restored = 0
        for member in members:
            target = (ROOT / member).resolve()
            # Security check
            if not str(target).startswith(str(ROOT.resolve())):
                print(f"    SKIP (security): {member}")
                continue

            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member) as src, open(target, "wb") as dst:
                dst.write(src.read())
            restored += 1

    # Restore DB separately if available
    db_backup = backup_dir / "keeper.db"
    if db_backup.exists():
        db_target = ROOT / "memory" / "keeper.db"
        db_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(db_backup, db_target)
        print("  База данных восстановлена")

    print(f"  Восстановлено файлов: {restored}")
    print(f"  Готово!")
    return True


def main():
    import argparse
    parser = argparse.ArgumentParser(description="KeeperHome Restore")
    parser.add_argument("backup", nargs="?", default=None, help="Backup name (or 'latest')")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be restored")
    args = parser.parse_args()

    if not args.backup:
        list_backups()
        return

    ok = restore(args.backup, dry_run=args.dry_run)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
