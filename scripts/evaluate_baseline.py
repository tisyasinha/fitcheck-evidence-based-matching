from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.assessment import local_assessments
from app.retrieval import lexical_scores

CASES = ROOT / "evaluation" / "baseline_cases.jsonl"


def run() -> None:
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    retrieval_hits = 0
    relevant_total = 0
    exact_status = 0
    unsupported_proven = 0
    status_rows = []

    for case in cases:
        evidence = case["evidence"]
        scores = lexical_scores(case["requirement"], [item["text"] for item in evidence])
        ranked = sorted(zip(evidence, scores), key=lambda pair: pair[1], reverse=True)[:3]
        retrieved = [item for item, score in ranked if score > 0]
        relevant = set(case["relevant_ids"])
        relevant_total += len(relevant)
        retrieval_hits += len(relevant.intersection(item["id"] for item in retrieved))

        requirement = {"id": "R1", "text": case["requirement"]}
        assessment = local_assessments([requirement], {"R1": retrieved})[0]
        exact_status += assessment["status"] == case["expected_status"]
        unsupported_proven += assessment["status"] == "proven" and not assessment["evidence_ids"]
        status_rows.append((case["id"], case["expected_status"], assessment["status"]))

    recall = retrieval_hits / relevant_total if relevant_total else 1.0
    accuracy = exact_status / len(cases) if cases else 0.0
    print(f"Cases: {len(cases)}")
    print(f"Evidence retrieval recall@3: {recall:.0%} ({retrieval_hits}/{relevant_total} relevant passages)")
    print(f"Local status agreement: {accuracy:.0%} ({exact_status}/{len(cases)})")
    print(f"Unsupported Proven claims: {unsupported_proven}")
    print("\nCase-by-case")
    for case_id, expected, actual in status_rows:
        marker = "OK" if expected == actual else "REVIEW"
        print(f"{marker:6} {case_id:24} expected={expected:10} actual={actual}")
    print("\nThis tiny hand-labeled set is a development baseline, not a validated benchmark.")


if __name__ == "__main__":
    run()

