# Snowflake cost auditor

**Problem:** the Snowflake bill grows and nobody can say which warehouses or queries cause it.

Two read-only CSV exports go in; a short report comes out: credits per warehouse, credits burned in hours with no queries, and the most expensive query patterns with remote-spill and full-scan flags.

```mermaid
flowchart LR
  A[ACCOUNT_USAGE exports] --> B[audit.py] --> C[report.md]
```

## Run it
1. Run the two queries in `sql/` and download each result as CSV.
2. `python audit.py query_history.csv metering.csv --price 3.0`

Try it on the made-up data: `python audit.py sample/query_history.csv sample/metering.csv`
See [the sample report](sample/report.md). No dependencies, and no database credentials needed.

## Limits
- Per-query credits are estimates.
- Idle means a whole metered hour with no queries, which understates idle time.
- Snowflake only. Query text can contain sensitive values, so keep exports private.

---
**Want this run on your account?** Contact me through my GitHub profile.
