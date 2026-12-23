#!/usr/bin/env python3
"""Deterministic, hypothetical service-desk discrete-event capacity lab."""
from __future__ import annotations
import argparse
import csv
import heapq
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

@dataclass(frozen=True)
class Case:
    case_id: str
    arrival: int
    review: int
    analysis: int

@dataclass(frozen=True)
class Scenario:
    name: str
    review_staff: int
    analysis_staff: int

SCENARIOS = (
    Scenario("baseline", 1, 1),
    Scenario("review_plus_one", 2, 1),
    Scenario("analysis_plus_one", 1, 2),
    Scenario("both_plus_one", 2, 2),
)

def read_cases(path: Path) -> list[Case]:
    result: list[Case] = []
    seen: set[str] = set()
    fields = ["case_id", "arrival_min", "review_min", "analysis_min"]
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != fields:
            raise ValueError(f"expected columns {fields}")
        for line, row in enumerate(reader, 2):
            try:
                if None in row or any(row[n] is None for n in fields):
                    raise ValueError("column count")
                case = Case(row["case_id"].strip(), int(row["arrival_min"]), int(row["review_min"]), int(row["analysis_min"]))
                if not case.case_id or case.case_id in seen or case.arrival < 0 or min(case.review, case.analysis) < 1:
                    raise ValueError("blank/duplicate ID, negative arrival, or nonpositive service")
            except (TypeError, ValueError) as exc:
                raise ValueError(f"line {line}: {exc}") from exc
            seen.add(case.case_id)
            result.append(case)
    if not result:
        raise ValueError("input must contain a case")
    return sorted(result, key=lambda c: (c.arrival, c.case_id))

def run_stage(jobs: list[tuple[int, str, int]], workers: int) -> dict[str, tuple[int,int]]:
    """FCFS: each job seizes the earliest-free worker; IDs break exact arrival ties."""
    if workers < 1:
        raise ValueError("workers must be positive")
    slots = [(0, i) for i in range(workers)]
    heapq.heapify(slots)
    done = {}
    for ready, identity, duration in sorted(jobs):
        free, worker = heapq.heappop(slots)
        start = max(free, ready)
        end = start + duration
        done[identity] = (start, end)
        heapq.heappush(slots, (end, worker))
    return done

def simulate(cases: list[Case], scenario: Scenario, sla: int = 45) -> tuple[list[dict], dict]:
    if not cases or sla <= 0:
        raise ValueError("at least one case and positive SLA required")
    first = run_stage([(c.arrival, c.case_id, c.review) for c in cases], scenario.review_staff)
    second = run_stage([(first[c.case_id][1], c.case_id, c.analysis) for c in cases], scenario.analysis_staff)
    rows = []
    for c in sorted(cases, key=lambda c: (c.arrival, c.case_id)):
        rstart, rend = first[c.case_id]
        astart, aend = second[c.case_id]
        rows.append(dict(scenario=scenario.name, case_id=c.case_id, arrival_min=c.arrival,
                         review_start=rstart, review_end=rend, analysis_start=astart, analysis_end=aend,
                         review_wait=rstart-c.arrival, analysis_wait=astart-rend,
                         lead_time=aend-c.arrival, sla_met=int(aend-c.arrival <= sla)))
    n = len(rows)
    review_wait = sum(r["review_wait"] for r in rows)
    analysis_wait = sum(r["analysis_wait"] for r in rows)
    horizon = max(r["analysis_end"] for r in rows)
    staff_minutes = horizon * (scenario.review_staff + scenario.analysis_staff)
    # Hypothetical rate of R$30 per staff-hour, for staffed window [0,horizon].
    cost = Decimal(staff_minutes) * Decimal("0.5")
    leads = sorted(r["lead_time"] for r in rows)
    # Nearest-rank p95: ceil(0.95*n)-1 (integer implementation).
    p95 = leads[(95*n + 99)//100 - 1]
    summary = dict(scenario=scenario.name, cases=n, sla_min=sla,
                   sla_met=sum(r["sla_met"] for r in rows), sla_pct=round(100*sum(r["sla_met"] for r in rows)/n,2),
                   mean_lead_min=round(sum(leads)/n,2), p95_lead_min=p95,
                   mean_review_wait_min=round(review_wait/n,2), mean_analysis_wait_min=round(analysis_wait/n,2),
                   bottleneck=max(("review","analysis"),key=lambda k: {"review":review_wait,"analysis":analysis_wait}[k]) if review_wait != analysis_wait else "tie",
                   horizon_min=horizon, staff_minutes=staff_minutes, cost_brl=str(cost.quantize(Decimal("0.01"))))
    return rows, summary

def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/cases.csv"))
    parser.add_argument("--output", type=Path, default=Path("out"))
    parser.add_argument("--sla", type=int, default=45)
    args=parser.parse_args()
    cases=read_cases(args.input)
    all_rows, summaries = [], []
    for scenario in SCENARIOS:
        rows, summary = simulate(cases, scenario, args.sla)
        all_rows.extend(rows)
        summaries.append(summary)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output/"events.csv", all_rows)
    write_csv(args.output/"scenarios.csv", summaries)
    (args.output/"report.json").write_text(json.dumps({"data":"synthetic","assumptions":{"rate_brl_per_staff_hour":30,"staffed_window":"0 through last completion per scenario"},"scenarios":summaries}, indent=2)+"\n", encoding="utf-8")
    for s in summaries:
        print(f"{s['scenario']}: SLA {s['sla_met']}/{s['cases']}; p95 {s['p95_lead_min']} min; cost R$ {s['cost_brl']}; longest queue: {s['bottleneck']}")

if __name__ == "__main__":
    main()
