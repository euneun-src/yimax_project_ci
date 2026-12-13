-- Local demo only. The placeholder owns occupied seats and cannot sign in.
INSERT INTO users (id, username, password_hash)
SELECT -1, 'imax_demo_occupancy', '!'
WHERE NOT EXISTS (SELECT 1 FROM users WHERE id=-1 AND username='imax_demo_occupancy');

-- Leave 40 seats open, including three central seats across rows H-M.
INSERT INTO reservations (user_id, show_id, seat_id)
SELECT u.id, sh.id, s.id
FROM seats s
JOIN shows sh ON sh.id=1 AND sh.movie_id=1
JOIN users u ON u.id=-1 AND u.username='imax_demo_occupancy'
LEFT JOIN reservations r ON r.show_id=sh.id AND r.seat_id=s.id
WHERE r.id IS NULL AND s.label NOT IN (
  'A4','A9','A18','A22','A24','A35','A42',
  'B5','B13','B26','B37','B41',
  'C7','C19','C32','C39',
  'D3','D11','D28','D40',
  'E8','E33','E42',
  'F4','F17','F38',
  'G12','G41',
  'I22','K23','L24',
  'N2','N9','N35','N44',
  'O6','O27','O40',
  'P1','P42'
);
