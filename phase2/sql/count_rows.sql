-- Exact counts for the final schemas; staging is reported separately.
CREATE TEMP TABLE row_counts (schema_name text, table_name text, row_count bigint);
DO $$
DECLARE entry record;
BEGIN
    FOR entry IN
        SELECT schemaname, tablename FROM pg_catalog.pg_tables
        WHERE schemaname IN ('public','rail_real','rail_synthetic','train_stage')
        ORDER BY schemaname, tablename
    LOOP
        EXECUTE format('INSERT INTO row_counts SELECT %L,%L,count(*) FROM %I.%I',
                       entry.schemaname,entry.tablename,entry.schemaname,entry.tablename);
    END LOOP;
END $$;
SELECT * FROM row_counts ORDER BY schema_name,table_name;
SELECT CASE WHEN schema_name = 'train_stage' THEN 'staging' ELSE 'final' END AS scope,
       sum(row_count) AS total_rows
FROM row_counts GROUP BY 1 ORDER BY 1;
