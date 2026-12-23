import tempfile
import unittest
from pathlib import Path
from capacity import Case, Scenario, SCENARIOS, read_cases, run_stage, simulate

class CapacityTests(unittest.TestCase):
    def test_one_worker_fcfs(self):
        self.assertEqual(run_stage([(0,"b",5),(0,"a",3),(2,"c",1)],1),{"a":(0,3),"b":(3,8),"c":(8,9)})
    def test_two_workers(self):
        self.assertEqual(run_stage([(0,"a",5),(0,"b",3),(2,"c",1)],2),{"a":(0,5),"b":(0,3),"c":(3,4)})
    def test_tandem_ready_order(self):
        cases=[Case("A",0,10,1),Case("B",1,1,5)]
        rows, _=simulate(cases,Scenario("example",2,1))
        self.assertEqual([(r["case_id"],r["analysis_start"],r["analysis_end"]) for r in rows],[("A",10,11),("B",2,7)])
    def test_sla_inclusive(self):
        rows, summary=simulate([Case("A",0,2,3)],Scenario("example",1,1),5)
        self.assertEqual(rows[0]["sla_met"],1)
        self.assertEqual(summary["sla_pct"],100)
        self.assertEqual(summary["cost_brl"],"5.00")
    def test_p95_nearest_rank(self):
        _, summary=simulate([Case(str(i),0,1,1) for i in range(20)],Scenario("example",20,1))
        self.assertEqual(summary["p95_lead_min"],20)
    def test_no_overlap_and_reconciliation(self):
        cases=read_cases(Path("data/cases.csv"))
        for s in SCENARIOS:
            rows, metrics=simulate(cases,s)
            self.assertEqual(len(rows),len(cases))
            self.assertEqual(len({r["case_id"] for r in rows}),len(cases))
            for row in rows:
                orig=next(c for c in cases if c.case_id==row["case_id"])
                self.assertGreaterEqual(row["review_start"],orig.arrival)
                self.assertGreaterEqual(row["analysis_start"],row["review_end"])
                self.assertEqual(row["lead_time"], row["review_wait"]+orig.review+row["analysis_wait"]+orig.analysis)
            for prefix, workers in (("review",s.review_staff),("analysis",s.analysis_staff)):
                for t in range(metrics["horizon_min"]):
                    self.assertLessEqual(sum(r[prefix+"_start"]<=t<r[prefix+"_end"] for r in rows),workers)
    def test_duplicate_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"bad.csv"
            path.write_text("case_id,arrival_min,review_min,analysis_min\nA,0,2,3\nA,1,3,4\n")
            with self.assertRaisesRegex(ValueError,"duplicate"):
                read_cases(path)
    def test_bad_duration_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"bad.csv"
            path.write_text("case_id,arrival_min,review_min,analysis_min\nA,0,0,3\n")
            with self.assertRaisesRegex(ValueError,"nonpositive"):
                read_cases(path)
    def test_bad_columns_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"bad.csv"
            path.write_text("case_id,arrival_min,review_min,analysis_min\nA,0,2,3,4\n")
            with self.assertRaisesRegex(ValueError,"column count"):
                read_cases(path)
    def test_invalid_staffing_sla(self):
        with self.assertRaises(ValueError):
            run_stage([],0)
        with self.assertRaises(ValueError):
            simulate([Case("A",0,2,3)],Scenario("example",1,1),0)

if __name__ == "__main__":
    unittest.main()
