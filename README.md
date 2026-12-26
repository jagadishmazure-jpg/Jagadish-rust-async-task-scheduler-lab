# Rust Async Task Scheduler Lab

By Aventure Cloud

An offline Python simulation of Rust async ideas: lazy futures, polling
(Pending / Ready), a cooperative task scheduler, timeouts, and cancellation
by dropping the future.

## Honest limits

- This is a **simulation**. No Rust is compiled, no Tokio runtime runs, and
  no real I/O happens. Rust snippets in the companion document are shown,
  not compiled.
- The model is single-threaded and tick-based. Real executors wake tasks
  when I/O is ready instead of polling every task every tick.
- Standard library only. Nothing here needs a network or a Rust toolchain.

## Run

```bash
uv run --with pytest pytest -q
python3 scripts/demo.py
python3 scripts/eval_gate.py
```

## What to learn from it

1. Calling an `async fn` in Rust only builds a future; nothing runs until
   an executor polls it. `LazyFuture` starts in state `created`.
2. `poll` returns Pending or Ready - the heart of the Future trait.
3. A timeout wraps a future with a deadline; past it, the future is
   dropped, not paused.
4. Cancellation is dropping: a cancelled future is never polled again.
