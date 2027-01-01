"""Export the same SQLite checks and a verified static fallback to GitHub Pages."""
import json
import sqlite3
from pathlib import Path

root = Path(__file__).resolve().parent
fixtures = (root / "fixtures.sql").read_text()
sql = (root / "checks.sql").read_text()
db = sqlite3.connect(":memory:")
db.row_factory = sqlite3.Row
db.executescript(fixtures)
funds = {}
for fund, in db.execute("SELECT DISTINCT fund FROM positions ORDER BY rowid"):
    rows = db.execute("SELECT asset, weight_bp FROM positions WHERE fund=?", (fund,))
    funds[fund] = dict(rows=[list(row) for row in rows], metrics=dict(db.execute(sql, (fund,)).fetchone()))
db.close()
data = dict(fixtures=fixtures, sql=sql, funds=funds)
(root / "docs" / "data.js").write_text("const lab = " + json.dumps(data, indent=2) + ";\n")
