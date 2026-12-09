-- Optional: give the agent something to find. Run with psql against the demo DB.
CREATE TABLE IF NOT EXISTS orders AS
  SELECT g AS id, md5(g::text) AS payload, now() - (g || ' minutes')::interval AS created_at
  FROM generate_series(1, 500000) g;
-- Then, in a second psql session, hold a slow query open (>5s) during the demo:
--   SELECT pg_sleep(60), count(*) FROM orders;
