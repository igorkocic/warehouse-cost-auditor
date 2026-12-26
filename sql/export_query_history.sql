-- Run in Snowflake, download the result as query_history.csv
SELECT query_id, query_parameterized_hash, query_text, warehouse_name, start_time, end_time,
       execution_time, bytes_spilled_to_remote_storage, partitions_scanned, partitions_total
FROM snowflake.account_usage.query_history
WHERE start_time >= DATEADD(day, -30, CURRENT_TIMESTAMP()) AND warehouse_name IS NOT NULL;
