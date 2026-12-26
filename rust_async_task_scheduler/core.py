"""Offline Python simulation of Rust async ideas.

A Rust `async fn` does not run when called. It returns a Future - a state
machine. Nothing happens until an executor (for example Tokio) polls it.
Poll returns Pending (not ready, wake me later) or Ready(value).
This module models that laziness, a tiny cooperative scheduler, timeouts
and cancellation with plain Python. It is a simulation: no Rust is compiled
and no Tokio runtime runs here.
"""
from dataclasses import dataclass, field
from enum import Enum


class TaskState(Enum):
    CREATED = "created"
    PENDING = "pending"
    READY = "ready"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"


@dataclass
class LazyFuture:
    """A future that needs `polls_needed` polls before it is Ready.

    Creating it runs nothing - exactly like calling an async fn in Rust.
    """
    name: str
    polls_needed: int
    value: object = None
    polls: int = 0
    state: TaskState = TaskState.CREATED

    def poll(self):
        if self.state in (TaskState.READY, TaskState.CANCELLED, TaskState.TIMED_OUT):
            return self.state, self.value if self.state is TaskState.READY else None
        self.polls += 1
        if self.polls >= self.polls_needed:
            self.state = TaskState.READY
            return self.state, self.value
        self.state = TaskState.PENDING
        return self.state, None

    def cancel(self):
        """Cancellation in Rust is usually dropping the future."""
        if self.state is not TaskState.READY:
            self.state = TaskState.CANCELLED
        return self.state


@dataclass
class ScheduledTask:
    future: LazyFuture
    deadline_tick: int | None = None
    result: object = None


@dataclass
class Scheduler:
    """A cooperative, single-threaded executor model.

    Each tick polls every live task once, in spawn order. A task past its
    deadline is marked timed out and never polled again - the model of
    tokio::time::timeout wrapping a future.
    """
    tasks: list = field(default_factory=list)
    tick: int = 0
    log: list = field(default_factory=list)

    def spawn(self, future, timeout_ticks=None):
        deadline = None if timeout_ticks is None else self.tick + timeout_ticks
        task = ScheduledTask(future=future, deadline_tick=deadline)
        self.tasks.append(task)
        self.log.append(f"spawn {future.name} (lazy: not polled yet)")
        return task

    def _live(self):
        return [t for t in self.tasks
                if t.future.state in (TaskState.CREATED, TaskState.PENDING)]

    def run_tick(self):
        self.tick += 1
        for task in list(self._live()):
            if task.deadline_tick is not None and self.tick > task.deadline_tick:
                task.future.state = TaskState.TIMED_OUT
                self.log.append(f"tick {self.tick}: {task.future.name} TIMED_OUT")
                continue
            state, value = task.future.poll()
            if state is TaskState.READY:
                task.result = value
                self.log.append(f"tick {self.tick}: {task.future.name} Ready({value!r})")
            else:
                self.log.append(f"tick {self.tick}: {task.future.name} Pending")
        return self.tick

    def run_until_done(self, max_ticks=100):
        while self._live() and self.tick < max_ticks:
            self.run_tick()
        return {t.future.name: (t.future.state.value, t.result) for t in self.tasks}

    def cancel(self, name):
        for task in self.tasks:
            if task.future.name == name:
                task.future.cancel()
                self.log.append(f"cancel {name}")
                return True
        return False


def run_demo():
    sched = Scheduler()
    sched.spawn(LazyFuture("fetch-policy", polls_needed=2, value="policy-ok"))
    sched.spawn(LazyFuture("slow-report", polls_needed=9, value="report"), timeout_ticks=3)
    sched.spawn(LazyFuture("quick-check", polls_needed=1, value="checked"))
    results = sched.run_until_done()
    return sched.log, results
