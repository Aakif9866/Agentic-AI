"""Parser eval: message text -> constraints, scored against hand-written gold labels.

    GATEWAY_ORDER=deepseek,groq uv run python evals/run_parser_eval.py [requests.jsonl ...]

Compares MEANING, not wording: a day_off is expanded to the exact (day, shift)
cells it blocks, so "Mon-Fri" and five explicit dates score the same.
Any parse exception aborts the run (a crashed case scored as wrong is how a fake
baseline happened in Module 10).
"""
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from model import Assign, AvoidPairing, DayOff, PreferShift, day_off_days, load_customer, load_requests  # noqa: E402
from parser import parse  # noqa: E402


def norm(c, rules, people):
    """Constraint -> hashable meaning (hard flag kept separately)."""
    P = {p.id: p for p in people}
    if isinstance(c, DayOff):
        shifts = c.shifts or (P[c.person].shifts if c.person in P else list(rules.shifts))
        return ("day_off", c.person, frozenset((d, s) for d in day_off_days(c, rules) for s in shifts))
    if isinstance(c, PreferShift):
        return ("prefer", c.person, c.shift, c.avoid)
    if isinstance(c, AvoidPairing):
        return ("pair", frozenset({c.person, c.other}), frozenset(c.shifts or rules.shifts))
    if isinstance(c, Assign):
        return ("assign", c.person, c.date, c.shift)


def run(path: pathlib.Path):
    rules, people, _ = load_customer(path.parent)
    roster = {p.id for p in people}
    gold = load_requests(path)

    def one(r):
        parsed, provider = parse(r.message, r.person, rules, people)
        return r, parsed, provider

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(one, gold))

    rows, tp, fp, fn = [], 0, 0, 0
    for r, p, provider in results:
        pred_status = p.status if p.status != "ok" or p.confidence == "high" else "ambiguous"
        if pred_status != "ok":
            pred_items = {}
        else:
            pred_items = {norm(c, rules, people): getattr(c, "hard", False) for c in p.constraints}
        gold_items = {norm(c, rules, people): getattr(c, "hard", False) for c in r.constraints}
        hit = set(pred_items) & set(gold_items)
        tp, fp, fn = tp + len(hit), fp + len(set(pred_items) - hit), fn + len(set(gold_items) - hit)
        rows.append({
            "id": r.id, "message": r.message, "gold_status": r.status, "pred_status": pred_status,
            # routing is what matters: any non-"ok" label sends the message to the manager
            "exact": (pred_status == "ok") == (r.status == "ok") and set(pred_items) == set(gold_items),
            "hard_wrong": sum(pred_items[k] != gold_items[k] for k in hit),
            "invented_people": sum(1 for c in p.constraints
                                   if c.person not in roster or getattr(c, "other", c.person) not in roster),
            "provider": provider, "pred": [c.model_dump(mode="json") for c in p.constraints]})
    return rows, tp, fp, fn


if __name__ == "__main__":
    files = [pathlib.Path(f) for f in sys.argv[1:]] or [ROOT / "customers/hospital/requests.jsonl",
                                                       ROOT / "customers/darkstore/requests.jsonl",
                                                       ROOT / "customers/hospital/scenario_xmas_leave.jsonl"]
    t0, all_rows, TP, FP, FN = time.time(), [], 0, 0, 0
    for f in files:
        rows, tp, fp, fn = run(f)
        all_rows += rows
        TP, FP, FN = TP + tp, FP + fp, FN + fn
    for r in all_rows:
        if not r["exact"] or r["hard_wrong"]:
            print(f"  x {r['id']:<4} gold={r['gold_status']:<14} pred={r['pred_status']:<14} {r['message'][:60]}")
    n = len(all_rows)
    summary = {
        "messages": n, "seconds": round(time.time() - t0), "providers": sorted({r["provider"] for r in all_rows}),
        "exact_match": f"{sum(r['exact'] for r in all_rows)}/{n}",
        "constraint_precision": round(TP / (TP + FP), 3) if TP + FP else None,
        "constraint_recall": round(TP / (TP + FN), 3) if TP + FN else None,
        "over_asked (clear msg sent to manager)": sum(r["gold_status"] == "ok" and r["pred_status"] != "ok" for r in all_rows),
        "under_asked (unclear msg auto-applied)": sum(r["gold_status"] != "ok" and r["pred_status"] == "ok" for r in all_rows),
        "hard_flag_wrong": sum(r["hard_wrong"] for r in all_rows),
        "invented_people": sum(r["invented_people"] for r in all_rows),
    }
    print(json.dumps(summary, indent=2))
    tag = "_".join(f.parent.name + ("" if f.name == "requests.jsonl" else "-" + f.stem) for f in files)
    (ROOT / "evals" / f"parser_{tag}.json").write_text(json.dumps({"summary": summary, "rows": all_rows}, indent=2))
