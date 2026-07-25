"""KeeperHome Backup Manager
Утилита для управления резервными копиями.

Использование:
    python scripts/backup_manager.py status        # Статус системы бэкапов
    python scripts/backup_manager.py list          # Список всех бэкапов
    python scripts/backup_manager.py verify [NAME] # Проверить целостность
    python scripts/backup_manager.py clean [N]     # Очистить, оставив N
    python scripts/backup_manager.py diff NAME1 NAME2  # Сравнить два бэкапа
    python scripts/backup_manager.py info NAME     # Подробная информация
    python scripts/backup_manager.py auto-setup    # Авто-бэкап в launch.py
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")

import os
import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKUPS_DIR = ROOT / "backups"
MAX_BACKUPS = 10


def get_status():
    """Print backup system status."""
    print("\n" + "=" * 60)
    print("  KeeperHome Backup System — Status")
    print("=" * 60)

    # Check directory
    exists = BACKUPS_DIR.exists()
    print(f"\n  Папка backups/: {'EXISTS' if exists else 'NOT FOUND'}")
    if exists:
        count = sum(1 for d in BACKUPS_DIR.iterdir() if d.is_dir())
        print(f"  Бэкапов: {count}/{MAX_BACKUPS}")

        # Disk usage
        total_size = sum(
            f.stat().st_size
            for f in BACKUPS_DIR.rglob("*")
            if f.is_file()
        )
        print(f"  Дисковое пространство: {total_size / 1024 / 1024:.2f} MB")

        # Last backup
        if count > 0:
            newest = sorted([d for d in BACKUPS_DIR.iterdir() if d.is_dir()], key=lambda p: p.name, reverse=True)[0]
            manifest_path = newest / "manifest.json"
            if manifest_path.exists():
                with open(manifest_path, "r", encoding="utf-8") as f:
                    m = json.load(f)
                print(f"  Последний бэкап: {newest.name}")
                print(f"  Дата: {m.get('timestamp', '?')[:19]}")
                print(f"  Причина: {m.get('reason', 'нет')}")

    # Check what's protected
    print(f"\n  Защищённые файлы:")
    protected = [
        "main.py", "web/app.py", "core/*.py", "modules/*.py",
        "scripts/*.py", "config/*.json", "memory/keeper.db"
    ]
    for p in protected:
        matches = list(ROOT.glob(p))
        if matches:
            print(f"    {p:30s} -> {len(matches)} files")
        else:
            print(f"    {p:30s} -> NOT FOUND")

    print("\n" + "=" * 60)


def get_list():
    """Print list of all backups."""
    if not BACKUPS_DIR.exists():
        print("No backups found.")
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

    print(f"\n  {'#':>3}  {'Name':40s}  {'Files':>5}  {'Size':>10}  {'Reason'}")
    print(f"  {'─' * 80}")
    for i, (name, m) in enumerate(backups, 1):
        files = m.get("total_files", 0)
        size = m.get("total_size", 0)
        reason = m.get("reason", "")
        print(f"  {i:3d}  {name:40s}  {files:5d}  {size:10,}  {reason}")
    print()


def verify_backup(name: str | None = None):
    """Verify backup integrity."""
    if not BACKUPS_DIR.exists():
        print("No backups directory.")
        return

    if name:
        names = [name]
    else:
        names = sorted([d.name for d in BACKUPS_DIR.iterdir() if d.is_dir()], reverse=True)

    for n in names:
        backup_dir = BACKUPS_DIR / n
        zip_path = backup_dir / "backup.zip"
        manifest_path = backup_dir / "manifest.json"

        if not zip_path.exists() or not manifest_path.exists():
            print(f"  {n}: INCOMPLETE (missing files)")
            continue

        with open(manifest_path, "r", encoding="utf-8") as f:
            m = json.load(f)

        ok = 0
        broken = []
        with zipfile.ZipFile(zip_path, "r") as zf:
            for rel_path, info in m.get("files", {}).items():
                if "error" in info:
                    broken.append(rel_path)
                    continue
                try:
                    zf.getinfo(rel_path)
                    ok += 1
                except KeyError:
                    broken.append(rel_path)

        status = "OK" if not broken else f"BROKEN ({len(broken)} files)"
        print(f"  {n}: {status} ({ok} files verified)")

        if broken:
            for b in broken:
                print(f"    MISSING: {b}")


def clean_backups(keep: int = MAX_BACKUPS):
    """Remove old backups."""
    if not BACKUPS_DIR.exists():
        print("No backups to clean.")
        return

    dirs = sorted([d for d in BACKUPS_DIR.iterdir() if d.is_dir()], key=lambda p: p.name, reverse=True)
    if len(dirs) <= keep:
        print(f"Only {len(dirs)} backups (keeping {keep}). Nothing to clean.")
        return

    removed = 0
    for d in dirs[keep:]:
        shutil.rmtree(d)
        removed += 1
        print(f"  Removed: {d.name}")

    print(f"Cleaned {removed} old backups, keeping {keep} newest.")


def diff_backups(name1: str, name2: str):
    """Compare two backups."""
    d1 = BACKUPS_DIR / name1
    d2 = BACKUPS_DIR / name2

    if not d1.exists() or not d2.exists():
        print("One or both backups not found.")
        return

    def load_manifest(d):
        p = d / "manifest.json"
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f).get("files", {})
        return {}

    m1 = load_manifest(d1)
    m2 = load_manifest(d2)

    all_files = set(m1.keys()) | set(m2.keys())

    added = [f for f in all_files if f not in m1 and f in m2]
    removed = [f for f in all_files if f in m1 and f not in m2]
    changed = [f for f in all_files if f in m1 and f in m2 and m1[f].get("hash") != m2[f].get("hash")]
    unchanged = [f for f in all_files if f in m1 and f in m2 and m1[f].get("hash") == m2[f].get("hash")]

    print(f"\n  Diff: {name1} vs {name2}")
    print(f"  Added:    {len(added)}")
    print(f"  Removed:  {len(removed)}")
    print(f"  Changed:  {len(changed)}")
    print(f"  Unchanged:{len(unchanged)}")

    if added:
        print(f"\n  + Added:")
        for f in sorted(added):
            print(f"    + {f}")
    if removed:
        print(f"\n  - Removed:")
        for f in sorted(removed):
            print(f"    - {f}")
    if changed:
        print(f"\n  ~ Changed:")
        for f in sorted(changed):
            print(f"    ~ {f}")
    print()


def info_backup(name: str):
    """Show detailed info about a backup."""
    backup_dir = BACKUPS_DIR / name
    if not backup_dir.exists():
        print(f"Backup '{name}' not found.")
        return

    manifest_path = backup_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"Backup '{name}' has no manifest.")
        return

    with open(manifest_path, "r", encoding="utf-8") as f:
        m = json.load(f)

    print(f"\n  Backup: {name}")
    print(f"  Дата: {m.get('timestamp', '?')}")
    print(f"  Причина: {m.get('reason', 'нет')}")
    print(f"  Файлов: {m.get('total_files', 0)}")
    print(f"  Размер: {m.get('total_size', 0):,} bytes")
    print(f"\n  Files:")

    for rel, info in sorted(m.get("files", {}).items()):
        if "error" in info:
            print(f"    ERROR  {rel}: {info['error']}")
        else:
            print(f"    {info.get('hash', '?'):16s}  {rel:50s}  {info.get('size', 0):>8,} bytes")
    print()


def auto_setup():
    """Add auto-backup hook to launch.py."""
    launch_path = ROOT / "scripts" / "launch.py"
    if not launch_path.exists():
        print("launch.py not found!")
        return

    content = launch_path.read_text(encoding="utf-8")

    # Check if already has backup hook
    if "auto_backup" in content or "backup.py" in content:
        print("Auto-backup already configured in launch.py")
        return

    # Add import at top
    import_line = "from scripts.backup import auto_backup\n"
    if import_line not in content:
        # Find a good insertion point after other imports
        lines = content.split("\n")
        insert_idx = 0
        for i, line in enumerate(lines):
            if line.startswith("import ") or line.startswith("from "):
                insert_idx = i + 1
        lines.insert(insert_idx, import_line.rstrip())
        content = "\n".join(lines)

    # Add auto_backup call in main() before starting uvicorn
    backup_call = '''
# Auto-backup before any changes
backup_name = auto_backup(reason="launch")
if backup_name:
    print(f"[Backup] Created: {backup_name}")
'''
    if "auto_backup" not in content:
        # Find the uvicorn line
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if "uvicorn" in line.lower() or "subprocess" in line.lower() and "uvicorn" in content[i:i+200]:
                # Insert before this line
                lines.insert(i, backup_call.rstrip())
                break
        content = "\n".join(lines)

    launch_path.write_text(content, encoding="utf-8")
    print("Auto-backup hook added to launch.py")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="KeeperHome Backup Manager")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("status", help="Show backup system status")
    sub.add_parser("list", help="List all backups")

    verify_p = sub.add_parser("verify", help="Verify backup integrity")
    verify_p.add_argument("name", nargs="?", default=None)

    clean_p = sub.add_parser("clean", help="Clean old backups")
    clean_p.add_argument("keep", nargs="?", type=int, default=MAX_BACKUPS)

    diff_p = sub.add_parser("diff", help="Compare two backups")
    diff_p.add_argument("name1")
    diff_p.add_argument("name2")

    info_p = sub.add_parser("info", help="Show backup details")
    info_p.add_argument("name")

    sub.add_parser("auto-setup", help="Add auto-backup to launch.py")

    args = parser.parse_args()

    if args.command == "status":
        get_status()
    elif args.command == "list":
        get_list()
    elif args.command == "verify":
        verify_backup(args.name)
    elif args.command == "clean":
        clean_backups(args.keep)
    elif args.command == "diff":
        diff_backups(args.name1, args.name2)
    elif args.command == "info":
        info_backup(args.name)
    elif args.command == "auto-setup":
        auto_setup()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
