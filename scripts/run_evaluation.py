"""Honest evaluation of PipelineOps AI.

  python scripts/run_evaluation.py              rules only (no Ollama needed)
  python scripts/run_evaluation.py --llm        rules + LLM fallback (needs Ollama)
  python scripts/run_evaluation.py --retrieval  also measure Recall@3 (needs Ollama + indexed Chroma)

Cases are split into groups so the numbers cannot hide behind easy examples:
  coded          logs that contain an error code (the rules can just look it up)
  no_code_clear  natural logs without a code but with the usual wording
  no_code_hard   logs that use none of the usual wording
  out_of_scope   failures we do NOT cover; the right answer is 'unknown' (escalate)
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.agent.classifier import classify  # noqa: E402
from app.agent.logic import build_retrieval_query, parse_key_value_lines  # noqa: E402

CASES_FILE = ROOT / "evaluation" / "test_cases.json"
RESULTS_FILE = ROOT / "evaluation" / "latest_results.json"
GROUPS = ("coded", "no_code_clear", "no_code_hard", "out_of_scope")


def evaluate_classification(cases, use_llm):
    per_group = defaultdict(lambda: [0, 0])
    wrong = []
    predictions = {}
    for case in cases:
        predicted, method = classify(case["raw_log"], use_llm=use_llm)
        predictions[case["case_id"]] = predicted
        ok = predicted == case["expected_category"]
        per_group[case["group"]][0] += int(ok)
        per_group[case["group"]][1] += 1
        if not ok:
            wrong.append((case["case_id"], case["group"], case["expected_category"], predicted))
    return per_group, wrong, predictions


def evaluate_retrieval(cases, predictions, top_k=3):
    from app.rag.vector_store import search_knowledge

    hits = {"no_filter": 0, "with_filter": 0}
    total = 0
    for case in cases:
        expected = case.get("expected_runbook_id")
        if not expected:
            continue
        total += 1
        parsed = parse_key_value_lines(case["raw_log"])
        predicted = predictions[case["case_id"]]
        query = build_retrieval_query(
            case["raw_log"], predicted, parsed.get("ERROR_CODE", "UNKNOWN"), parsed.get("JOB_NAME", "UNKNOWN")
        )
        for name, use_filter in (("no_filter", False), ("with_filter", True)):
            docs = search_knowledge(query, predicted, top_k=top_k, use_filter=use_filter)
            if any(d["metadata"].get("runbook_id") == expected for d in docs):
                hits[name] += 1
    return {"cases": total, "top_k": top_k, **{k: v for k, v in hits.items()}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--llm", action="store_true", help="use the LLM fallback for unsure logs")
    parser.add_argument("--retrieval", action="store_true", help="also measure Recall@3")
    args = parser.parse_args()

    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    use_llm = args.llm
    per_group, wrong, predictions = evaluate_classification(cases, use_llm)

    mode = "rules + LLM fallback" if use_llm else "rules only"
    print(f"\nCLASSIFICATION ({mode}), {len(cases)} cases")
    print(f"{'group':<15}{'correct':>8}{'total':>7}{'accuracy':>10}")
    results = {"mode": mode, "groups": {}}
    for group in GROUPS:
        correct, total = per_group[group]
        print(f"{group:<15}{correct:>8}{total:>7}{correct / total:>10.0%}")
        results["groups"][group] = {"correct": correct, "total": total}
    all_correct = sum(v[0] for v in per_group.values())
    print(f"{'ALL':<15}{all_correct:>8}{len(cases):>7}{all_correct / len(cases):>10.0%}")
    if wrong:
        print("\nWrong answers:")
        for case_id, group, expected, predicted in wrong:
            print(f"  {case_id} [{group}] expected={expected} predicted={predicted}")
    results["overall"] = {"correct": all_correct, "total": len(cases)}

    if args.retrieval:
        retrieval = evaluate_retrieval(cases, predictions)
        n = retrieval["cases"]
        print(f"\nRETRIEVAL Recall@{retrieval['top_k']} over {n} in-scope cases")
        print(f"  semantic search only (no filter): {retrieval['no_filter']}/{n} = {retrieval['no_filter'] / n:.0%}")
        print(f"  with category filter            : {retrieval['with_filter']}/{n} = {retrieval['with_filter'] / n:.0%}")
        results["retrieval"] = retrieval

    RESULTS_FILE.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved to {RESULTS_FILE.relative_to(ROOT)}")
    print("Note: the cases were written by the project author; this is a small synthetic set, not a benchmark.")


if __name__ == "__main__":
    main()
