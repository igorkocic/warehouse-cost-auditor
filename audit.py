"""Turns two Snowflake CSV exports into a cost report. Standard library only."""
import argparse, csv
from collections import defaultdict
from datetime import datetime, timedelta


def read(path, required):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [{k.lower(): v for k, v in row.items()} for row in csv.DictReader(f)]
    if not rows:
        raise SystemExit(f"{path}: no rows")
    missing = required - rows[0].keys()
    if missing:
        raise SystemExit(f"{path}: missing columns {sorted(missing)}")
    return rows


def when(value):
    return datetime.fromisoformat(value.strip().replace(" Z", "+00:00").replace(" -", "-").replace(" +", "+"))


def num(value):
    return float(value or 0)


def hours(start, end):
    """Each clock hour the interval touches."""
    hour = start.replace(minute=0, second=0, microsecond=0)
    while hour <= end:
        yield hour
        hour += timedelta(hours=1)


def audit(queries, metering):
    credits = defaultdict(float)  # (warehouse, hour) -> credits
    for m in metering:
        credits[m["warehouse_name"], next(hours(when(m["start_time"]), when(m["start_time"])))] += num(m["credits_used_compute"])

    busy = defaultdict(float)  # (warehouse, hour) -> execution ms
    shares = []
    for q in queries:
        span = list(hours(when(q["start_time"]), when(q["end_time"])))
        ms = num(q["execution_time"]) / len(span)  # shortcut: even split across hours
        for hour in span:
            busy[q["warehouse_name"], hour] += ms
            shares.append((q, (q["warehouse_name"], hour), ms))

    idle = defaultdict(float)
    total = defaultdict(float)
    for key, value in credits.items():
        total[key[0]] += value
        if not busy.get(key):
            idle[key[0]] += value

    patterns = defaultdict(lambda: {"runs": set(), "credits": 0.0, "text": "", "spill": 0.0, "scan": []})
    for q, key, ms in shares:
        p = patterns[q["query_parameterized_hash"] or q["query_id"]]
        if q["query_id"] not in p["runs"]:
            p["runs"].add(q["query_id"])
            p["spill"] += num(q["bytes_spilled_to_remote_storage"])
            if num(q["partitions_total"]) >= 100:
                p["scan"].append(num(q["partitions_scanned"]) / num(q["partitions_total"]))
        p["text"] = q["query_text"]
        if busy[key]:
            p["credits"] += credits.get(key, 0) * ms / busy[key]
    return {"total": dict(total), "idle": dict(idle), "patterns": patterns}


def report(result, price, top=5):
    total, idle = sum(result["total"].values()), sum(result["idle"].values())
    lines = ["# Warehouse cost report", "",
             f"Compute: **{total:,.1f} credits** (about ${total * price:,.0f} at ${price}/credit). "
             f"Hours with no queries: **{idle:,.1f} credits** (${idle * price:,.0f}).", "",
             "## By warehouse", "", "| Warehouse | Credits | Idle-hour credits |", "|---|---|---|"]
    for name, value in sorted(result["total"].items(), key=lambda x: -x[1]):
        lines.append(f"| {name} | {value:,.1f} | {result['idle'].get(name, 0):,.1f} |")
    lines += ["", "## Most expensive query patterns", "",
              "| Est. credits | Runs | Flags | Query |", "|---|---|---|---|"]
    for p in sorted(result["patterns"].values(), key=lambda p: -p["credits"])[:top]:
        flags = []
        if p["spill"]:
            flags.append("spills to remote storage: try a larger size or less data")
        if p["scan"] and sum(p["scan"]) / len(p["scan"]) > 0.8:
            flags.append("scans most partitions: check filters and clustering")
        text = " ".join(p["text"].split())[:80].replace("|", "\\|")
        lines.append(f"| {p['credits']:,.1f} | {len(p['runs'])} | {'; '.join(flags) or '-'} | `{text}` |")
    lines += ["", "_Per-query credits are estimates (hourly credits split by execution time). "
              "Idle counts only hours with no queries, so real idle time is likely higher._"]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query_history")
    ap.add_argument("metering")
    ap.add_argument("--price", type=float, default=3.0, help="USD per credit (check your contract)")
    ap.add_argument("--out", default="report.md")
    args = ap.parse_args()
    queries = read(args.query_history, {"query_id", "query_parameterized_hash", "query_text", "warehouse_name",
                   "start_time", "end_time", "execution_time", "bytes_spilled_to_remote_storage",
                   "partitions_scanned", "partitions_total"})
    metering = read(args.metering, {"start_time", "warehouse_name", "credits_used_compute"})
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(report(audit(queries, metering), args.price))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
