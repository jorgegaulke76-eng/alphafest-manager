-- The existing export table accepts STL and ZIP only. Keep those counters intact.
CREATE TABLE IF NOT EXISTS studio_3mf_deliveries (
  day TEXT PRIMARY KEY,
  total INTEGER NOT NULL DEFAULT 0 CHECK(total>=0)
);
