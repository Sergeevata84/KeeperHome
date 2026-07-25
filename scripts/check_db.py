import sys
sys.stdout.reconfigure(encoding='utf-8')
import sqlite3
db = sqlite3.connect('C:/KeeperHome/memory/keeper.db')
tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
for t in tables:
    name = t[0]
    count = db.execute(f"SELECT COUNT(*) FROM [{name}]").fetchone()[0]
    print(f'{name}: {count} rows')
db.close()
