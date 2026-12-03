"""Monotonic timing helper."""

from time import perf_counter


class Timer:
    elapsed_ms: float = 0.0

    def __enter__(self) -> "Timer":
        self._start = perf_counter()
        return self

    def __exit__(self, *_: object) -> None:
        self.elapsed_ms = (perf_counter() - self._start) * 1000
