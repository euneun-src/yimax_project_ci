-- Add missing Yongsan IMAX seats without renumbering the original demo tickets.
INSERT INTO seats (id, label)
WITH RECURSIVE
  letters AS (SELECT 0 AS idx UNION ALL SELECT idx+1 FROM letters WHERE idx<15),
  numbers AS (SELECT 1 AS n UNION ALL SELECT n+1 FROM numbers WHERE n<45),
  layout AS (
    SELECT IF(idx<10 AND n<=10, idx*10+n, 100+idx*45+n) AS seat_id,
           CONCAT(CHAR(65+idx), n) AS seat_label
    FROM letters CROSS JOIN numbers
    WHERE CASE
      WHEN idx=0 THEN n BETWEEN 3 AND 43 AND n NOT IN (16,20,21,25)
      WHEN idx<=3 THEN n BETWEEN 3 AND 43
      WHEN idx=4 THEN n BETWEEN 3 AND 43 AND n<>30
      WHEN idx<=7 THEN n BETWEEN 3 AND 42 AND n NOT IN (15,30)
      WHEN idx<=14 THEN n NOT IN (15,30,43)
      ELSE n<=8 OR n BETWEEN 37 AND 42 OR n>=44
    END
  )
SELECT seat_id,seat_label FROM layout
LEFT JOIN seats s ON s.label=seat_label WHERE s.id IS NULL;
