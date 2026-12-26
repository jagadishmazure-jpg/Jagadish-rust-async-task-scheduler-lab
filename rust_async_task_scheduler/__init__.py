# Rust async task scheduler simulation package (offline Python model, not compiled Rust).
"""Lazy futures, polling, timeout and cancellation - simulated."""
from .core import LazyFuture, Scheduler, TaskState, run_demo
__all__ = ["LazyFuture", "Scheduler", "TaskState", "run_demo"]
