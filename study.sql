-- The table contains the public, projected records only. The import order
-- supplies a reproducible split key. It must never be treated as a feature.
CREATE TABLE course (
    school TEXT NOT NULL CHECK (school IN ('GP', 'MS')),
    studytime INTEGER NOT NULL CHECK (studytime BETWEEN 1 AND 4),
    failures INTEGER NOT NULL CHECK (failures BETWEEN 0 AND 3),
    traveltime INTEGER NOT NULL CHECK (traveltime BETWEEN 1 AND 4),
    higher TEXT NOT NULL CHECK (higher IN ('yes', 'no')),
    internet TEXT NOT NULL CHECK (internet IN ('yes', 'no')),
    activities TEXT NOT NULL CHECK (activities IN ('yes', 'no')),
    absences INTEGER NOT NULL CHECK (absences BETWEEN 0 AND 93),
    G3 INTEGER NOT NULL CHECK (G3 BETWEEN 0 AND 20)
) STRICT;

CREATE VIEW outcomes AS
SELECT rowid AS position, *,
       CAST(G3 < 10 AS INTEGER) AS below_cutoff,
       CASE WHEN absences = 0 THEN 0 WHEN absences <= 5 THEN 1
            WHEN absences <= 10 THEN 2 ELSE 3 END AS absence_bin
FROM course;

CREATE VIEW grade_distribution AS
SELECT G3 AS grade, COUNT(*) AS n FROM outcomes GROUP BY G3;

CREATE VIEW group_profiles AS
WITH dimensions AS (
    SELECT 'studytime' AS dimension, studytime AS category, G3, below_cutoff FROM outcomes
    UNION ALL SELECT 'absences', absence_bin, G3, below_cutoff FROM outcomes
    UNION ALL SELECT 'schools', school, G3, below_cutoff FROM outcomes
)
SELECT dimension, category, COUNT(*) AS n, AVG(G3) AS mean_grade,
       SUM(below_cutoff) AS positive, AVG(below_cutoff) AS rate
FROM dimensions GROUP BY dimension, category;
