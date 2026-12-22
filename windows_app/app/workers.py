"""Background QRunnable workers for non-blocking API and file operations."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, Signal, Slot


class WorkerSignals(QObject):
    """Qt signals emitted by FunctionWorker."""

    finished = Signal(object)
    error = Signal(object)
    progress = Signal(str)


class FunctionWorker(QRunnable):
    """Executes a callable in QThreadPool and forwards result or exception safely."""

    def __init__(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            result = self.fn(*self.args, **self.kwargs)
        except Exception as exc:
            self.signals.error.emit(exc)
        else:
            self.signals.finished.emit(result)
