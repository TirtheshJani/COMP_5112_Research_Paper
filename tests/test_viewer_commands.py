"""On-screen commands (P1 S15): a thread-safe queue and a merge of several listeners."""
from jigsaw.viewer.commands import CommandQueue, Merged


def test_queue_is_first_in_first_out_and_empty_is_none():
    q = CommandQueue()
    q.push("again")
    q.push("next")
    assert [q.poll(), q.poll(), q.poll()] == ["again", "next", None]


def test_merged_returns_the_first_listener_with_a_command():
    a, b = CommandQueue(), CommandQueue()
    b.push("ask")
    m = Merged(a, b)
    assert m.poll() == "ask" and m.poll() is None
    a.push("next")
    b.push("again")
    assert m.poll() == "next"


def test_merged_close_closes_the_listeners_that_can_close():
    class Closing(CommandQueue):
        closed = False

        def close(self):
            self.closed = True

    a, b = CommandQueue(), Closing()
    Merged(a, b).close()
    assert b.closed
