#!/usr/bin/env python3
"""Elderly Care Center — web interface (Python standard library only).

    python3 interface/server.py            # http://127.0.0.1:8000
    python3 interface/server.py --reset    # rebuild the database from sql/

The database is created from sql/schema.sql + sql/seed.sql on first run.
The UI is generated from the live schema, so every table in the mapping
gets list / add / edit / delete screens with FK dropdowns.
"""
import argparse
import json
import re
import sqlite3
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
SQL_DIR = ROOT.parent / "sql"
DB_PATH = ROOT / "elderly_care.db"
STATIC = ROOT / "static"

# Human-readable label used when a row is referenced by a foreign key
LABELS = {
    "room": "room_no || ' — ' || room_type",
    "staff": "first_name || ' ' || last_name || ' (' || role || ')'",
    "resident": "first_name || ' ' || last_name",
    "medication": "med_name || ' ' || strength",
    "activity": "title || ' (' || activity_date || ')'",
}
# Sidebar order and titles
TITLES = {
    "resident": "Residents",
    "room": "Rooms",
    "staff": "Staff",
    "emergency_contact": "Emergency Contacts",
    "resident_allergy": "Resident Allergies",
    "medication": "Medications",
    "resident_medication": "Prescriptions",
    "care_assignment": "Care Assignments",
    "checkup": "Checkups",
    "activity": "Activities",
    "activity_participation": "Activity Participation",
    "visit": "Visits",
    "staff_phone": "Staff Phones",
}


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def build_db(reset=False):
    if reset and DB_PATH.exists():
        DB_PATH.unlink()
    if DB_PATH.exists():
        return
    con = sqlite3.connect(DB_PATH)
    con.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    con.executescript((SQL_DIR / "seed.sql").read_text(encoding="utf-8"))
    con.commit()
    con.close()
    print(f"Created {DB_PATH.name} from sql/schema.sql + sql/seed.sql")


def schema_meta():
    """Describe every table: columns, PK, FKs, CHECK ... IN (...) choices."""
    con = connect()
    meta = {}
    for name in TITLES:
        create_sql = con.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()[0]
        enums = {col: [v.strip().strip("'") for v in vals.split(",")]
                 for col, vals in re.findall(r"CHECK \((\w+) IN \(([^)]*)\)\)", create_sql)}
        fks = {r["from"]: r["table"] for r in con.execute(f"PRAGMA foreign_key_list({name})")}
        cols = []
        for c in con.execute(f"PRAGMA table_info({name})"):
            cols.append({
                "name": c["name"],
                "type": c["type"].upper(),
                "required": bool(c["notnull"]),
                "pk": c["pk"] > 0,
                "fk": fks.get(c["name"]),
                "choices": enums.get(c["name"]),
            })
        meta[name] = {"title": TITLES[name], "columns": cols,
                      "pk": [c["name"] for c in cols if c["pk"]]}
    con.close()
    return meta


META = {}


def lookup(con, table):
    pk = META[table]["pk"][0]
    label = LABELS.get(table, pk)
    return [{"value": r[0], "label": r[1]} for r in
            con.execute(f"SELECT {pk}, {label} FROM {table} ORDER BY 2")]


def parse_reports():
    """Read the numbered queries out of sql/queries.sql."""
    text = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
    reports = []
    for block in re.split(r"\n(?=-- Q\d+\.)", text):
        m = re.match(r"-- (Q\d+)\. (.+?)\n(.*)", block, re.S)
        if m:
            sql = "\n".join(l for l in m.group(3).splitlines() if not l.strip().startswith("--")).strip()
            reports.append({"id": m.group(1), "title": m.group(2).strip(), "sql": sql})
    return reports


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(STATIC), **kw)

    def log_message(self, fmt, *args):
        pass

    # ---------- helpers
    def send_json(self, data, status=200):
        body = json.dumps(data, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def table_from_path(self, path):
        parts = path.strip("/").split("/")
        if len(parts) == 3 and parts[:2] == ["api", "tables"] and parts[2] in META:
            return parts[2]
        return None

    def clean(self, table, values):
        allowed = {c["name"] for c in META[table]["columns"]}
        return {k: (None if v == "" else v) for k, v in values.items() if k in allowed}

    # ---------- routes
    def do_GET(self):
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            return super().do_GET()
        con = connect()
        try:
            if path == "/api/meta":
                return self.send_json(META)
            if path == "/api/stats":
                q = lambda sql: con.execute(sql).fetchone()[0]
                return self.send_json({
                    "residents": q("SELECT COUNT(*) FROM resident WHERE status <> 'Discharged'"),
                    "hospitalized": q("SELECT COUNT(*) FROM resident WHERE status = 'Hospitalized'"),
                    "staff": q("SELECT COUNT(*) FROM staff"),
                    "beds_free": q("SELECT SUM(capacity) FROM room")
                                 - q("SELECT COUNT(*) FROM resident WHERE status <> 'Discharged'"),
                    "beds_total": q("SELECT SUM(capacity) FROM room"),
                    "prescriptions": q("SELECT COUNT(*) FROM resident_medication"),
                    "upcoming": [dict(r) for r in con.execute(
                        "SELECT a.title, a.activity_date, a.start_time, a.location, "
                        "s.first_name || ' ' || s.last_name AS leader, "
                        "(SELECT COUNT(*) FROM activity_participation p WHERE p.activity_id = a.activity_id) AS participants "
                        "FROM activity a JOIN staff s ON s.staff_id = a.leader_id "
                        "ORDER BY a.activity_date DESC LIMIT 5")],
                    "recent_visits": [dict(r) for r in con.execute(
                        "SELECT v.visit_date, v.time_in, v.visitor_name, r.first_name || ' ' || r.last_name AS resident "
                        "FROM visit v JOIN resident r ON r.resident_id = v.resident_id "
                        "ORDER BY v.visit_date DESC, v.time_in DESC LIMIT 5")],
                })
            if path == "/api/reports":
                out = []
                for rep in parse_reports():
                    cur = con.execute(rep["sql"])
                    out.append({**rep, "columns": [d[0] for d in cur.description],
                                "rows": [list(r) for r in cur.fetchall()]})
                return self.send_json(out)
            if path.startswith("/api/lookup/"):
                t = path.rsplit("/", 1)[1]
                if t in META:
                    return self.send_json(lookup(con, t))
            t = self.table_from_path(path)
            if t:
                rows = [dict(r) for r in con.execute(f"SELECT * FROM {t} ORDER BY 1, 2")]
                return self.send_json(rows)
            self.send_json({"error": "Not found"}, 404)
        finally:
            con.close()

    def write(self, action):
        t = self.table_from_path(urlparse(self.path).path)
        if not t:
            return self.send_json({"error": "Not found"}, 404)
        data = self.body()
        con = connect()
        try:
            if action == "insert":
                vals = self.clean(t, data.get("values", {}))
                vals = {k: v for k, v in vals.items() if v is not None}
                cols = ", ".join(vals)
                marks = ", ".join("?" for _ in vals)
                cur = con.execute(f"INSERT INTO {t} ({cols}) VALUES ({marks})", list(vals.values()))
                result = {"ok": True, "id": cur.lastrowid}
            else:
                pk = self.clean(t, data.get("pk", {}))
                if set(pk) != set(META[t]["pk"]):
                    return self.send_json({"error": "Primary key required"}, 400)
                where = " AND ".join(f"{k} = ?" for k in pk)
                if action == "update":
                    vals = self.clean(t, data.get("values", {}))
                    sets = ", ".join(f"{k} = ?" for k in vals)
                    con.execute(f"UPDATE {t} SET {sets} WHERE {where}", [*vals.values(), *pk.values()])
                else:
                    con.execute(f"DELETE FROM {t} WHERE {where}", list(pk.values()))
                result = {"ok": True}
            con.commit()
            self.send_json(result)
        except sqlite3.Error as e:
            msg = str(e)
            if "FOREIGN KEY" in msg:
                msg = "This record is referenced by other records (or refers to one that does not exist)."
            elif "UNIQUE" in msg:
                msg = "A record with this key already exists."
            elif "CHECK" in msg:
                msg = "A value is outside the allowed range: " + msg.split(":", 1)[-1].strip()
            self.send_json({"error": msg}, 400)
        finally:
            con.close()

    def do_POST(self):
        self.write("insert")

    def do_PUT(self):
        self.write("update")

    def do_DELETE(self):
        self.write("delete")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--reset", action="store_true", help="rebuild the database from sql/")
    args = ap.parse_args()
    build_db(args.reset)
    META.update(schema_meta())
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Elderly Care Center running at http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
