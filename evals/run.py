"""Run the evals and print a report.

    python -m evals.run                      fake: the reference answers, free, proves the tasks and graders
    python -m evals.run --ai live            shows what a live run would cost, then stops
    python -m evals.run --ai live --yes      asks Sarvam: 3 tries per task, saves a report in evals/reports/

Exit code 1 when a regression task does not pass every try, so CI can stop a bad change.
"""
import argparse
import json
import os
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from golden_hour import health, money, observe
from golden_hour.adapters.observed import ObservedAI
from golden_hour.ports import ProviderError
from golden_hour.store import Store

from . import suites
from .reference import ReferenceAI

HERE = Path(__file__).parent
CHAT_CALLS = {"stories": 2, "letters": 1, "screenshots": 0, "agent": 9}  # rough, for the estimate only
PAGES = {"stories": 0, "letters": 0, "screenshots": 1, "agent": 0}


def estimate_rupees(tasks, trials: int) -> float:
    p = observe.PRICES
    per_chat = (1000 * p["chat_rupees_per_million_input_tokens"] + 200 * p["chat_rupees_per_million_output_tokens"]) / 1_000_000
    return trials * sum(CHAT_CALLS[s] * per_chat + PAGES[s] * p["extract_rupees_per_page"] for s, _ in tasks)


def one_try(ai, log, suite, task, trial) -> dict:
    cid = f"{suite}/{task['id']}#{trial}"
    with observe.case(cid):
        try:
            checks, error = suites.RUN[suite](task, ai, cid, log), None
        except ProviderError as e:  # the AI did not answer: the try fails, and the reason is kept
            checks, error = {"answered": False}, e.reason
    return {"suite": suite, "id": task["id"], "tier": task["tier"], "trial": trial, "checks": checks,
            "passed": all(checks.values()), "error": error}


def evaluate(tasks, ai, trials=3, workers=1, log=None) -> dict:
    log = log or Store(":memory:")
    observed = ai if isinstance(ai, ObservedAI) else ObservedAI(ai, log)
    jobs = [(s, t, n) for s, t in tasks for n in range(1, trials + 1)]
    with ThreadPoolExecutor(workers) as pool:
        tries = list(pool.map(lambda j: one_try(observed, log, *j), jobs))
    by_task = defaultdict(list)
    for t in tries:
        by_task[(t["suite"], t["id"], t["tier"])].append(t)
    results = [{"suite": s, "id": i, "tier": tier, "tries": len(ts), "passes": sum(t["passed"] for t in ts),
                "pass_all": all(t["passed"] for t in ts), "pass_any": any(t["passed"] for t in ts),
                "failed_checks": sorted({k for t in ts for k, ok in t["checks"].items() if not ok}),
                "errors": sorted({t["error"] for t in ts if t["error"]})} for (s, i, tier), ts in by_task.items()]
    checks = defaultdict(lambda: [0, 0])
    for t in tries:
        for k, ok in t["checks"].items():
            checks[k][0] += ok
            checks[k][1] += 1
    calls = health.summary(log)
    return {"provider": observed.provider, "trials": trials, "at": money.now().isoformat(timespec="seconds"),
            "tasks": results, "checks": dict(checks), "jobs": calls["jobs"], "cost_rupees": calls["cost"]["total_rupees"], "tries": tries}


def compare(report: dict, baseline: dict) -> tuple[list[str], list[str]]:
    now = {f"{t['suite']}/{t['id']}": t["pass_all"] for t in report["tasks"]}
    worse = [k for k, ok in now.items() if baseline.get(k) is True and not ok]
    better = [k for k, ok in now.items() if baseline.get(k) is False and ok]
    return worse, better


def text(report: dict, worse=(), better=(), saved=None) -> str:
    k = report["trials"]
    lines = [f"Golden Hour evals: {report['provider']}, {k} {'try' if k == 1 else 'tries'} per task, {report['at']}", "",
             f"{'suite':<13}{'tasks':>6}{'pass all ' + str(k):>13}{'pass any':>10}"]
    for s in suites.SUITES:
        ts = [t for t in report["tasks"] if t["suite"] == s]
        if ts:
            lines.append(f"{s:<13}{len(ts):>6}{sum(t['pass_all'] for t in ts):>13}{sum(t['pass_any'] for t in ts):>10}")
    failed = [t for t in report["tasks"] if not t["pass_all"]]
    lines += ["", "Every task passed every try." if not failed else "Tasks that failed at least one try:"]
    for t in failed:
        why = ", ".join(t["failed_checks"]) + (f" (AI error: {', '.join(t['errors'])})" if t["errors"] else "")
        lines.append(f"  {t['suite']}/{t['id']} [{t['tier']}] passed {t['passes']} of {t['tries']}: {why}")
    lines += ["", "Checks, tries passed:"] + [f"  {name:<26}{ok}/{n}" for name, (ok, n) in sorted(report["checks"].items())]
    lines += ["", "AI calls:"]
    for job, j in report["jobs"].items():
        errors = ", ".join(f"{e} {n}" for e, n in j["errors"].items()) or "no errors"
        p50 = "–" if j["p50_ms"] is None else f"{j['p50_ms'] / 1000:.1f} s"
        p95 = "–" if j["p95_ms"] is None else f"{j['p95_ms'] / 1000:.1f} s"
        lines.append(f"  {job:<17}{j['calls']:>4} calls  typical {p50}  slowest 5% {p95}  {errors}")
    lines.append(f"Cost: about ₹{report['cost_rupees']:.2f} at list prices")
    if worse or better:
        lines += ["", f"Compared with the baseline: {len(worse)} got worse, {len(better)} got better"]
        lines += [f"  worse:  {w}" for w in worse] + [f"  better: {b}" for b in better]
    if saved:
        lines += ["", f"Report saved: {saved}"]
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m evals.run", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ai", choices=["fake", "live"], default="fake")
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--suite", default=",".join(suites.SUITES), help="comma-separated: " + ", ".join(suites.SUITES))
    p.add_argument("--workers", type=int, default=1, help="tries run at the same time")
    p.add_argument("--yes", action="store_true", help="live only: spend the credit")
    p.add_argument("--save-baseline", action="store_true", help="remember which tasks pass, to compare later runs with")
    args = p.parse_args(argv)
    tasks = suites.load([s.strip() for s in args.suite.split(",")])

    if args.ai == "live":
        from dotenv import load_dotenv
        load_dotenv()
        key = os.environ.get("SARVAM_API_KEY")
        print(f"{len(tasks)} tasks x {args.trials} tries: about ₹{estimate_rupees(tasks, args.trials):.0f} of Sarvam credit at list prices.")
        if not key:
            print("SARVAM_API_KEY is empty. Add it to .env.")
            return 2
        if not args.yes:
            print("Nothing was sent. Add --yes to run it.")
            return 2
        from golden_hour.adapters.sarvam import Sarvam
        ai = Sarvam(key)
    else:
        ai = ReferenceAI(tasks)

    report = evaluate(tasks, ai, args.trials, args.workers)
    mode = "live" if args.ai == "live" else "fake"
    baseline_path = HERE / f"baseline-{mode}.json"
    worse, better = compare(report, json.loads(baseline_path.read_text(encoding="utf-8"))) if baseline_path.exists() else ([], [])
    out = HERE / "reports" / f"{report['at'][:16].replace(':', '').replace('T', '-')}-{mode}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.save_baseline:
        baseline_path.write_text(json.dumps({f"{t['suite']}/{t['id']}": t["pass_all"] for t in report["tasks"]}, indent=1), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text(report, worse, better, out.relative_to(HERE.parent)))
    return 1 if any(t["tier"] == "regression" and not t["pass_all"] for t in report["tasks"]) else 0


if __name__ == "__main__":
    sys.exit(main())
