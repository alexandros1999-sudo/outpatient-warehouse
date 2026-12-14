PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS clinic (
    clinic_key INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS calendar (
    day TEXT PRIMARY KEY, month TEXT NOT NULL, weekday INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS appointment (
    visit TEXT PRIMARY KEY, person TEXT NOT NULL,
    clinic_key INTEGER NOT NULL REFERENCES clinic, day TEXT NOT NULL REFERENCES calendar,
    status TEXT NOT NULL CHECK(status IN ('attended','missed','cancelled')),
    version INTEGER NOT NULL CHECK(version>0)
);
CREATE INDEX IF NOT EXISTS by_day ON appointment(day,clinic_key);
CREATE TABLE IF NOT EXISTS rejected (
    payload TEXT PRIMARY KEY, reason TEXT NOT NULL
);
CREATE VIEW IF NOT EXISTS monthly AS
SELECT month,name AS clinic,count(*) AS bookings,
       count(DISTINCT person) AS people,
       sum(status='cancelled') AS cancelled,
       sum(status='missed') AS missed,
       sum(status!='cancelled') AS eligible,
       round(100.0*sum(status='missed')/nullif(sum(status!='cancelled'),0),2) AS missed_pct
FROM appointment JOIN calendar USING(day) JOIN clinic USING(clinic_key)
GROUP BY month,name;
