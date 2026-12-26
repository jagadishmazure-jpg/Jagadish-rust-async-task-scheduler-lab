"""Eval gate: demo invariants must hold. Prints PASS/FAIL, exits non-zero on FAIL."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rust_async_task_scheduler.core import LazyFuture, Scheduler, TaskState, run_demo

def main():
    checks = []
    f = LazyFuture("lazy", 1, "v")
    checks.append(("future is lazy before first poll", f.state is TaskState.CREATED))
    _, results = run_demo()
    checks.append(("fast task ready", results["fetch-policy"][0] == "ready"))
    checks.append(("slow task timed out", results["slow-report"][0] == "timed_out"))
    s = Scheduler(); s.spawn(LazyFuture("a", 3, "v")); s.cancel("a")
    checks.append(("cancelled task never completes", s.run_until_done()["a"][0] == "cancelled"))
    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    print("PASS" if not failed else "FAIL")
    return 1 if failed else 0

if __name__ == "__main__":
    raise SystemExit(main())
