import pytest

from backend.core.storage import Storage
from backend.core.verification import check_message


@pytest.fixture
def storage(tmp_path):
    db = Storage(tmp_path / "test.sqlite3")
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def catalog():
    return [{
        "title": "Palackého ulica",
        "description": "Obmedzená premávka.",
        "category": "Doprava",
        "region": "Košice",
        "status": "Potvrdené",
        "source_name": "Mesto Košice",
        "source_url": "https://example.com/traffic",
        "published_at": "",
    }]


@pytest.mark.parametrize("message", ["   ", "x" * 2001])
def test_invalid_message(storage, message):
    with pytest.raises(ValueError):
        check_message(storage, message, catalog=[])


def test_no_matching_notice(storage, catalog):
    alert, _ = check_message(storage, "Záhadná správa o úplne inej veci", catalog=catalog)
    assert alert is None


def test_guest_match_is_not_saved(storage, catalog):
    alert, score = check_message(storage, "palackeho", catalog=catalog)
    assert alert == catalog[0]
    assert score == 0.75
    assert storage.history() == []


def test_account_match_is_saved(storage, catalog):
    with storage.conn:
        storage.conn.execute("INSERT INTO users (id, username, salt, password_hash) VALUES (1, 'student', ?, ?)", (b"salt", b"hash"))
    check_message(storage, "palackeho", catalog=catalog, user_id=1)
    assert storage.history(1)[0]["matched_title"] == "Palackého ulica"


def test_repeated_match_reuses_the_saved_notice(storage, catalog):
    with storage.conn:
        storage.conn.execute("INSERT INTO users (id, username, salt, password_hash) VALUES (1, 'student', ?, ?)", (b"salt", b"hash"))
    check_message(storage, "palackeho", catalog=catalog, user_id=1)
    check_message(storage, "palackeho", catalog=catalog, user_id=1)
    history = storage.history(1)
    assert len(history) == 2
    assert history[0]["matched_alert_id"] == history[1]["matched_alert_id"]
