WITH summary AS (
 SELECT fund, SUM(weight_bp) AS total_bp, MAX(weight_bp) AS largest_bp,
        COUNT(*) - COUNT(DISTINCT asset) AS duplicates
 FROM positions WHERE fund = ? GROUP BY fund
)
SELECT *, total_bp != 10000 AS off_total, largest_bp > 6000 AS concentrated
FROM summary;
