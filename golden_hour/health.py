"""The four golden signals from the call log: speed, traffic, errors and how full the system is, with simple targets.

Targets are our own first guesses, not promises. A flag means a person should look, nothing more.
"""
from collections import defaultdict
from datetime import datetime, timedelta

from . import money, observe

TARGET_P95_MS = {"read_story": 5000, "write_narrative": 5000, "read_letter": 5000, "pick_step": 3000,
                 "transcribe": 10000, "read_screenshot": 20000}
TARGET_ERROR_RATE = 0.05   # of the last 50 calls
TARGET_CHECK_FAILS = 0.10  # share of a job's answers that a code check did not like


def _pct(values: list[int], p: int) -> int | None:
    """Nearest-rank percentile."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, -(-p * len(ordered) // 100) - 1)]


def summary(store, running: int = 0, offline: bool = False, now: datetime | None = None) -> dict:
    now = now or money.now()
    rows = store.calls()
    by_job, by_case = defaultdict(list), defaultdict(float)
    for r in rows:
        by_job[r["job"]].append(r)
        if r["case_ref"]:
            by_case[r["case_ref"]] += observe.cost_rupees(r)

    jobs, flags = {}, []
    for job, rs in sorted(by_job.items()):
        times = [r["duration_ms"] for r in rs if r["ok"]]
        checked = [r for r in rs if r["check_result"] is not None]
        failed = [r for r in checked if r["check_result"] != "pass"]
        errors = defaultdict(int)
        for r in rs:
            if not r["ok"]:
                errors[r["error_type"]] += 1
        jobs[job] = {"calls": len(rs), "errors": dict(errors), "p50_ms": _pct(times, 50), "p95_ms": _pct(times, 95),
                     "target_p95_ms": TARGET_P95_MS.get(job), "checks_failed": len(failed), "checks": len(checked),
                     "model": rs[0]["model"], "prompt_version": rs[0]["prompt_version"]}
        p95, target = jobs[job]["p95_ms"], TARGET_P95_MS.get(job)
        if p95 and target and len(times) >= 5 and p95 > target:
            flags.append(f"{job} is slow: 95% of calls finish within {p95 / 1000:.1f} s, target {target / 1000:.0f} s")
        if len(checked) >= 5 and len(failed) / len(checked) > TARGET_CHECK_FAILS:
            flags.append(f"{job}: a code check failed on {len(failed)} of {len(checked)} answers")

    recent = rows[:50]
    error_rate = sum(not r["ok"] for r in recent) / len(recent) if recent else 0.0
    if len(recent) >= 10 and error_rate > TARGET_ERROR_RATE:
        flags.append(f"{error_rate:.0%} of the last {len(recent)} AI calls failed (target under {TARGET_ERROR_RATE:.0%})")
    if any(r["error_type"] == "no_credit" for r in recent[:5]):
        flags.append("The AI account is out of credit")

    hour_ago = (now - timedelta(hours=1)).isoformat(timespec="seconds")
    total = sum(by_case.values())
    return {
        "status": "attention" if flags else "ok", "checked_at": now.isoformat(timespec="seconds"), "offline": offline,
        "flags": flags,
        "traffic": {"calls": len(rows), "calls_last_hour": sum(r["at"] >= hour_ago for r in rows), "cases_stored": store.count_cases()},
        "errors": {"last_calls": len(recent), "rate": round(error_rate, 3)},
        "saturation": {"agent_runs_now": running},
        "jobs": jobs,
        "cost": {"total_rupees": round(total, 2), "cases": len(by_case),
                 "per_case_rupees": round(total / len(by_case), 2) if by_case else None,
                 "basis": "Sarvam list prices; speech counted at the 28-second limit"},
        "recent": [observe.as_span(r) for r in rows[:10]],
    }
