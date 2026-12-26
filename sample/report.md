# Warehouse cost report

Compute: **743.0 credits** (about $2,229 at $3.0/credit). Hours with no queries: **142.0 credits** ($426).

## By warehouse

| Warehouse | Credits | Idle-hour credits |
|---|---|---|
| ETL_WH | 642.0 | 142.0 |
| BI_WH | 101.0 | 0.0 |

## Most expensive query patterns

| Est. credits | Runs | Flags | Query |
|---|---|---|---|
| 290.0 | 86 | spills to remote storage: try a larger size or less data; scans most partitions: check filters and clustering | `SELECT * FROM sales.events` |
| 210.0 | 93 | - | `MERGE INTO dim.customer USING staging.customer ON id` |
| 101.0 | 101 | - | `SELECT region, SUM(amount) FROM sales.orders WHERE day = ? GROUP BY 1` |

_Per-query credits are estimates (hourly credits split by execution time). Idle counts only hours with no queries, so real idle time is likely higher._
