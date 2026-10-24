"""Check database tables."""

import sqlite3

conn = sqlite3.connect('shrot47.db')
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f'Tables created: {len(tables)}')
for t in sorted(tables):
    print(f'  - {t}')
conn.close()
