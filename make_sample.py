"""Writes made-up, seeded sample exports."""
import csv, random
from datetime import datetime, timedelta

random.seed(7)
PATTERNS = [("h1", "SELECT * FROM sales.events", "ETL_WH", 900, 2_000_000_000, 0.98),
            ("h2", "SELECT region, SUM(amount) FROM sales.orders WHERE day = ? GROUP BY 1", "BI_WH", 40, 0, 0.05),
            ("h3", "MERGE INTO dim.customer USING staging.customer ON id", "ETL_WH", 300, 0, 0.6)]
queries, metering = [], []
for h in range(24 * 14):
    hour = datetime(2026, 11, 1) + timedelta(hours=h)
    for name, rate in (("ETL_WH", 4), ("BI_WH", 1)):
        ran = [p for p in PATTERNS if p[2] == name and 8 <= hour.hour < 19 and random.random() < 0.6]
        for hsh, text, wh, secs, spill, scan in ran:
            start = hour + timedelta(minutes=random.randint(0, 40))
            queries.append([f"q{len(queries)}", hsh, text, wh, start, start + timedelta(seconds=secs),
                            secs * 1000, spill, int(400 * scan), 400])
        if ran or (name == "ETL_WH" and random.random() < 0.3):  # running while nothing executes
            metering.append([hour, name, rate if ran else rate / 2])
for path, header, rows in (
        ("sample/query_history.csv", "query_id query_parameterized_hash query_text warehouse_name start_time "
         "end_time execution_time bytes_spilled_to_remote_storage partitions_scanned partitions_total", queries),
        ("sample/metering.csv", "start_time warehouse_name credits_used_compute", metering)):
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([header.split(), *rows])
