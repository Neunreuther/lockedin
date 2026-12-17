from datetime import datetime

import pytest

from lockedin.session import Distraction, Session, Span, State
from lockedin.storage import SessionStore, StorageError

SESSION = Session(60.5, (Distraction(State.PHONE, 10.0, 20.25),), (Span(0.0, 0.5),))


@pytest.fixture
def store(tmp_path):
    return SessionStore(tmp_path / "sessions")


def add(store, day):
    session_id = store.create(datetime(2026, 12, day, 14, 30, 5))
    store.save(session_id, SESSION)
    return session_id


def test_round_trip(store):
    session_id = add(store, 17)
    assert session_id == "2026-12-17_14-30-05"
    assert store.load(session_id) == SESSION


def test_ids_are_sorted_and_skip_unfinished_sessions(store):
    second, first = add(store, 18), add(store, 17)
    store.create(datetime(2026, 12, 19))
    assert store.ids() == [first, second]


def test_no_sessions_yet(store):
    assert store.ids() == [] and store.load_all() == []


def test_two_sessions_cannot_share_a_folder(store):
    add(store, 17)
    with pytest.raises(StorageError):
        add(store, 17)


def test_delete_removes_photos_and_nothing_else(store):
    gone, kept = add(store, 17), add(store, 18)
    store.photo_path(gone, 0).write_bytes(b"jpg")
    store.delete(gone)
    assert not store.photo_path(gone, 0).parent.exists()
    assert store.ids() == [kept]


@pytest.mark.parametrize("bad", ["..", "", ".", "../../x", "C:/Windows", "2026-12-17_14-30-05/.."])
def test_unsafe_ids_are_refused(store, bad):
    add(store, 17)
    with pytest.raises(StorageError):
        store.delete(bad)
    with pytest.raises(StorageError):
        store.load(bad)


def test_missing_session(store):
    with pytest.raises(StorageError):
        store.delete("2020-01-01_00-00-00")
    with pytest.raises(StorageError):
        store.load("2020-01-01_00-00-00")


@pytest.mark.parametrize("content", ["{oops", "[]", '{"version": 99}'])
def test_damaged_session_is_reported_and_does_not_block_the_others(store, content):
    bad, good = add(store, 17), add(store, 18)
    (store.root / bad / "session.json").write_text(content, encoding="utf-8")
    with pytest.raises(StorageError):
        store.load(bad)
    assert store.load_all() == [store.load(good)]
