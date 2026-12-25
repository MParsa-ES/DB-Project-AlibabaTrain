\set ON_ERROR_STOP on
\ir ../../phase1/sql/schema.sql
\ir ../data/processed/staging_snapshot.sql
\ir ../data/processed/load_real.sql
\ir ../data/processed/observation_details.sql
\ir ../data/processed/matched_stops.sql
\ir provenance.sql
