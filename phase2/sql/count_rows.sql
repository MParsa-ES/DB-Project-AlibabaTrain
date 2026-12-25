-- Exact counts for the final schemas; staging is reported separately.
CREATE TEMP TABLE row_counts (schema_name text, table_name text, row_count bigint);
DO $$
DECLARE entry record;
BEGIN
    FOR entry IN
        SELECT schemaname, tablename FROM pg_catalog.pg_tables
        WHERE schemaname IN ('public','rail_real','train_stage')
        ORDER BY schemaname, tablename
    LOOP
        EXECUTE format('INSERT INTO row_counts SELECT %L,%L,count(*) FROM %I.%I',
                       entry.schemaname,entry.tablename,entry.schemaname,entry.tablename);
    END LOOP;
END $$;
CREATE TEMP VIEW final_counts AS
SELECT schema_name, row_counts.table_name,
       CASE WHEN schema_name = 'rail_real' OR row_counts.table_name = 'railway_company'
            THEN row_counts.row_count ELSE 0 END AS real_rows,
       CASE WHEN schema_name = 'public' AND row_counts.table_name <> 'railway_company'
            THEN row_counts.row_count ELSE 0 END AS synthetic_rows,
       row_counts.row_count AS total_rows
FROM row_counts
WHERE schema_name <> 'train_stage';
SELECT * FROM final_counts ORDER BY schema_name, table_name;
SELECT sum(real_rows) AS real_rows,
       sum(synthetic_rows) AS synthetic_rows, sum(total_rows) AS final_rows
FROM final_counts;
SELECT sum(row_count) AS staging_rows FROM row_counts WHERE schema_name = 'train_stage';
DROP VIEW final_counts;
DROP TABLE row_counts;
