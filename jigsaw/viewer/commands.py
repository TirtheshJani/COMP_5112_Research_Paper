"""Commands that do not come from speech (P1 S15): a queue fed by the viewer, and a merge of listeners.

Both have the listener interface of jigsaw.app.run: poll() -> command or None, never blocking.
"""
import threading
from collections import deque


class CommandQueue:
    """Thread-safe first-in first-out queue of command words."""

    def __init__(self) -> None:
        self._items: deque[str] = deque()
        self._lock = threading.Lock()

    def push(self, command: str) -> None:
        with self._lock:
            self._items.append(command)

    def poll(self) -> str | None:
        with self._lock:
            return self._items.popleft() if self._items else None


class Merged:
    """The first non-None poll() of its listeners, asked in order; later listeners are not polled that turn."""

    def __init__(self, *listeners) -> None:
        self.listeners = listeners

    def poll(self) -> str | None:
        for listener in self.listeners:
            command = listener.poll()
            if command is not None:
                return command
        return None

    def close(self) -> None:
        """Close every listener that has close(), such as voice.stt.CommandListener."""
        for listener in self.listeners:
            if hasattr(listener, "close"):
                listener.close()
