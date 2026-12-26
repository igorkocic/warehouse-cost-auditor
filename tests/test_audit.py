import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit


def query(qid, start, end, ms, wh="W"):
    return {"query_id": qid, "query_parameterized_hash": qid, "query_text": "select 1", "warehouse_name": wh,
            "start_time": start, "end_time": end, "execution_time": ms,
            "bytes_spilled_to_remote_storage": "0", "partitions_scanned": "0", "partitions_total": "0"}


def meter(start, credits):
    return {"start_time": start, "warehouse_name": "W", "credits_used_compute": credits}


class AuditTest(unittest.TestCase):
    def test_split_and_idle(self):
        r = audit.audit(
            [query("a", "2026-01-01 10:00:00", "2026-01-01 10:10:00", "3000"),
             query("b", "2026-01-01 10:20:00", "2026-01-01 10:21:00", "1000")],
            [meter("2026-01-01 10:00:00", "8"), meter("2026-01-01 11:00:00", "2")])
        self.assertEqual(r["idle"], {"W": 2.0})
        self.assertEqual(r["patterns"]["a"]["credits"], 6.0)
        self.assertEqual(r["patterns"]["b"]["credits"], 2.0)

    def test_query_crossing_hours_is_not_idle(self):
        r = audit.audit([query("a", "2026-01-01 10:50:00", "2026-01-01 11:10:00", "2000")],
                        [meter("2026-01-01 10:00:00", "1"), meter("2026-01-01 11:00:00", "1")])
        self.assertEqual(r["idle"], {})
        self.assertEqual(r["patterns"]["a"]["credits"], 2.0)
        self.assertEqual(len(r["patterns"]["a"]["runs"]), 1)

    def test_snowflake_timestamp_format(self):
        self.assertEqual(audit.when("2026-01-01 10:00:00.000 -0800").hour, 10)


if __name__ == "__main__":
    unittest.main()
