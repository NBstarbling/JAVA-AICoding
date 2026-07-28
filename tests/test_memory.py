from src.memory.store import SessionMemory


def test_append_and_get():
    m = SessionMemory()
    m.append("s1", "user", "hello")
    m.append("s1", "assistant", "hi")
    hist = m.get_history("s1")
    assert len(hist) == 2
    assert hist[0] == {"role": "user", "content": "hello"}


def test_isolation():
    m = SessionMemory()
    m.append("a", "user", "x")
    assert m.get_history("b") == []
