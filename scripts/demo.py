"""Demo: lazy futures, cooperative scheduling, timeout. Offline simulation."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rust_async_task_scheduler.core import run_demo

if __name__ == "__main__":
    log, results = run_demo()
    for line in log:
        print(line)
    print("results:", results)
