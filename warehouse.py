"""Load versioned appointment messages into a small SQLite warehouse."""
import csv
from datetime import date, timedelta
import json
from pathlib import Path
from random import Random
import sqlite3


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript(Path(__file__).with_name("schema.sql").read_text())
    return db


def load(db, messages):
    with db:
        for row in messages:
            visit, person, clinic, day, status, version = row
            try:
                dt = date.fromisoformat(day)
                if dt.isoformat() != day or not all([visit, person, clinic]):
                    raise ValueError("invalid identifier or date")
                if status not in ("attended", "missed", "cancelled"):
                    raise ValueError("unknown status")
                if type(version) is not int or version < 1:
                    raise ValueError("invalid version")
            except (ValueError, TypeError) as err:
                db.execute("INSERT OR IGNORE INTO rejected VALUES(?,?)", (json.dumps(row), str(err)))
                continue
            prior = db.execute("""SELECT person,name,day,status,version FROM appointment
                               JOIN clinic USING(clinic_key) WHERE visit=?""", (visit,)).fetchone()
            if prior and prior[-1] >= version:
                if prior[-1] == version and prior != tuple(row[1:]):
                    db.execute("INSERT OR IGNORE INTO rejected VALUES(?,?)",
                               (json.dumps(row), "conflicting revision"))
                continue
            db.execute("INSERT OR IGNORE INTO calendar VALUES(?,?,?)", (day, day[:7], dt.weekday()))
            db.execute("INSERT OR IGNORE INTO clinic(name) VALUES(?)", (clinic,))
            db.execute("""INSERT INTO appointment VALUES(?,?,(SELECT clinic_key FROM clinic WHERE name=?),?,?,?)
                       ON CONFLICT(visit) DO UPDATE SET person=excluded.person,clinic_key=excluded.clinic_key,
                       day=excluded.day,status=excluded.status,version=excluded.version""", row)


def example():
    rng = Random(92)
    first, updates = [], []
    for i in range(6000):
        day = date(2025, 1, 1) + timedelta(days=rng.randrange(181))
        clinic = rng.choice(["Cardiology", "Dermatology", "Endocrinology"])
        status = rng.choices(["attended", "cancelled", "missed"], [78, 12, 10])[0]
        row = (f"V{i}", f"P{rng.randrange(1800)}", clinic, day.isoformat(), status, 1)
        first.append(row)
        if i % 40 == 0:
            updates.append((*row[:4], "cancelled" if status == "missed" else "missed", 2))
    updates.extend(first[:300])
    updates.extend([(*first[0][:4], "unknown", 3), (*first[1][:3], "2025-02-31", "missed", 2)])
    return first, updates


def main():
    db = connect("outpatient.db")
    for batch in example():
        load(db, batch)
    Path("results").mkdir(exist_ok=True)
    for name, query in [
        ("monthly", "SELECT * FROM monthly ORDER BY month,clinic"),
        ("quality", "SELECT reason,count(*) AS messages FROM rejected GROUP BY reason"),
        ("summary", """SELECT count(*) AS appointments,count(DISTINCT person) AS patients,
                       sum(version>1) AS corrected,sum(status='missed') AS missed,
                       sum(status!='cancelled') AS eligible FROM appointment""")]:
        cursor = db.execute(query)
        with open(f"results/{name}.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([c[0] for c in cursor.description])
            writer.writerows(cursor)
    db.close()


if __name__ == "__main__":
    main()
