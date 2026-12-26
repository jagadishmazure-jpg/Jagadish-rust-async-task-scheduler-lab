from rust_async_task_scheduler.core import LazyFuture, Scheduler, TaskState, run_demo


def test_future_is_lazy_until_polled():
    f = LazyFuture("a", polls_needed=1, value=42)
    assert f.state is TaskState.CREATED and f.polls == 0


def test_poll_pending_then_ready():
    f = LazyFuture("a", polls_needed=2, value="done")
    assert f.poll() == (TaskState.PENDING, None)
    assert f.poll() == (TaskState.READY, "done")


def test_ready_future_poll_is_stable():
    f = LazyFuture("a", polls_needed=1, value=7)
    f.poll()
    assert f.poll() == (TaskState.READY, 7) and f.polls == 1


def test_cancel_before_ready():
    f = LazyFuture("a", polls_needed=5)
    f.poll(); f.cancel()
    assert f.state is TaskState.CANCELLED
    assert f.poll() == (TaskState.CANCELLED, None)


def test_cancel_after_ready_keeps_result():
    f = LazyFuture("a", polls_needed=1, value="x")
    f.poll(); f.cancel()
    assert f.state is TaskState.READY


def test_scheduler_runs_tasks_cooperatively():
    s = Scheduler()
    s.spawn(LazyFuture("one", 1, "1")); s.spawn(LazyFuture("two", 2, "2"))
    assert s.run_until_done() == {"one": ("ready", "1"), "two": ("ready", "2")}


def test_spawn_does_not_poll():
    s = Scheduler(); t = s.spawn(LazyFuture("a", 1, "v"))
    assert t.future.polls == 0 and "lazy" in s.log[0]


def test_timeout_marks_task_and_stops_polling():
    s = Scheduler(); t = s.spawn(LazyFuture("slow", 9, "r"), timeout_ticks=2)
    assert s.run_until_done()["slow"] == ("timed_out", None)
    assert t.future.polls == 2


def test_task_finishing_before_deadline_is_ready():
    s = Scheduler(); s.spawn(LazyFuture("fast", 2, "ok"), timeout_ticks=5)
    assert s.run_until_done()["fast"] == ("ready", "ok")


def test_cancel_by_name():
    s = Scheduler(); s.spawn(LazyFuture("a", 3, "v")); s.spawn(LazyFuture("b", 1, "w"))
    assert s.cancel("a") is True
    out = s.run_until_done()
    assert out["a"][0] == "cancelled" and out["b"] == ("ready", "w")


def test_cancel_unknown_name_returns_false():
    assert Scheduler().cancel("nope") is False


def test_max_ticks_bounds_run():
    s = Scheduler(); s.spawn(LazyFuture("forever", 10_000, "x"))
    s.run_until_done(max_ticks=4)
    assert s.tick == 4


def test_log_records_pending_and_ready():
    log, _ = run_demo()
    assert any("Pending" in line for line in log)
    assert any("Ready" in line for line in log)


def test_demo_results():
    _, results = run_demo()
    assert results["fetch-policy"] == ("ready", "policy-ok")
    assert results["slow-report"][0] == "timed_out"
    assert results["quick-check"] == ("ready", "checked")


def test_empty_scheduler_finishes_immediately():
    assert Scheduler().run_until_done() == {}


def test_poll_count_matches_polls_needed():
    f = LazyFuture("a", polls_needed=3, value=1)
    for _ in range(3):
        f.poll()
    assert f.polls == 3 and f.state is TaskState.READY


def test_zero_timeout_times_out_on_first_tick():
    s = Scheduler(); s.spawn(LazyFuture("a", 1, "v"), timeout_ticks=0)
    assert s.run_until_done()["a"][0] == "timed_out"


def test_tasks_are_independent():
    a, b = LazyFuture("a", 1, 1), LazyFuture("b", 2, 2)
    a.poll()
    assert a.state is TaskState.READY and b.state is TaskState.CREATED


def test_tick_increments():
    s = Scheduler(); s.spawn(LazyFuture("a", 2, "v"))
    s.run_tick(); assert s.tick == 1
    s.run_tick(); assert s.tick == 2


def test_state_values_are_stable_strings():
    assert TaskState.TIMED_OUT.value == "timed_out"
    assert TaskState.CREATED.value == "created"
