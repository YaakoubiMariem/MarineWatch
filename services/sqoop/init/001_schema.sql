CREATE TABLE IF NOT EXISTS public.obis_dataset_metadata (
  dataset_id TEXT PRIMARY KEY,
  title TEXT,
  rights TEXT,
  citation TEXT,
  has_rights BOOLEAN NOT NULL,
  has_citation BOOLEAN NOT NULL
);
