-- Run in Snowflake, download the result as metering.csv
SELECT start_time, warehouse_name, credits_used_compute
FROM snowflake.account_usage.warehouse_metering_history
WHERE start_time >= DATEADD(day, -30, CURRENT_TIMESTAMP());
