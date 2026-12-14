import sqlite3

from fastapi.testclient import TestClient

from backend import api


def test_accounts_keep_separate_histories(tmp_path, monkeypatch):
    database = tmp_path / "legacy.db"
    monkeypatch.setattr(api, "DATABASE", database)
    monkeypatch.setattr(api, "traffic_notices", lambda now: [])
    monkeypatch.setattr(api, "water_notices", lambda now, url: [])
    monkeypatch.setattr(api, "weather_snapshot", lambda: {
        "fetched_at": "2026-12-10T09:00:00Z", "warnings": []
    })
    with sqlite3.connect(database) as connection:
        connection.executescript("""
            CREATE TABLE checks (
                id INTEGER PRIMARY KEY,
                query TEXT NOT NULL,
                checked_at TEXT NOT NULL,
                matched_alert_id INTEGER
            );
            INSERT INTO checks VALUES (1, 'Legacy check', '2026-12-01', NULL);
        """)

    alice = {"username": "Alice", "password": "alice-test-password"}
    bob = {"username": "Bob", "password": "bob-test-password"}
    with TestClient(api.app) as first, TestClient(api.app) as second:
        assert first.get("/api/history").status_code == 401
        assert first.post("/api/check", json={"message": "Guest check"}).status_code == 200
        signup = first.post("/api/register", json=alice)
        assert signup.status_code == 201
        assert "HttpOnly" in signup.headers["set-cookie"]
        assert signup.json() == {"username": "alice"}
        assert first.get("/api/history").json() == []
        assert first.post("/api/check", json={"message": "Alice check"}).status_code == 200

        assert second.post("/api/register", json=alice).status_code == 409
        assert second.post("/api/register", json=bob).status_code == 201
        assert second.get("/api/history").json() == []
        assert second.post("/api/check", json={"message": "Bob check"}).status_code == 200
        assert [row["query"] for row in first.get("/api/history").json()] == ["Alice check"]
        assert [row["query"] for row in second.get("/api/history").json()] == ["Bob check"]

        token = first.cookies.get("crisischeck_session")
        assert first.post("/api/logout").status_code == 200
        replay = first.get("/api/history", headers={"Cookie": f"crisischeck_session={token}"})
        assert replay.status_code == 401
        assert first.post("/api/login", json={**alice, "password": "wrong-password"}).status_code == 401
        assert first.post("/api/login", json=alice).status_code == 200
        assert [row["query"] for row in first.get("/api/history").json()] == ["Alice check"]

    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM checks").fetchone()[0] == 3
        assert connection.execute("SELECT query FROM checks WHERE user_id IS NULL").fetchone()[0] == "Legacy check"
        assert connection.execute("SELECT password_hash FROM users WHERE username = 'alice'").fetchone()[0] != alice["password"].encode()


def test_account_validation_does_not_echo_credentials():
    with TestClient(api.app) as client:
        for path in ("/api/register", "/api/login"):
            response = client.post(path, json={"username": "student", "password": "short"})
            assert response.status_code == 422
            assert response.json() == {"detail": "Skontrolujte používateľské meno a heslo."}



def test_optional_email_login_migrates_existing_accounts(tmp_path, monkeypatch):
    from backend.core.accounts import password_hash

    database = tmp_path / "old-accounts.db"
    monkeypatch.setattr(api, "DATABASE", database)
    salt = b"old-test-salt"
    with sqlite3.connect(database) as connection:
        connection.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                salt BLOB NOT NULL,
                password_hash BLOB NOT NULL
            )
        """)
        connection.execute(
            "INSERT INTO users VALUES (?, ?, ?, ?)",
            (1, "olduser", salt, password_hash("old-password", salt)),
        )

    with TestClient(api.app) as client:
        assert client.post("/api/login", json={"username": "olduser", "password": "old-password"}).status_code == 200
        signup = {"username": "student", "password": "new-password", "email": "Student@Example.com"}
        assert client.post("/api/register", json=signup).status_code == 201
        duplicate = client.post("/api/register", json={**signup, "username": "another", "email": "student@example.com"})
        assert duplicate.status_code == 409
        invalid = client.post("/api/register", json={**signup, "username": "another", "email": "invalid"})
        assert invalid.status_code == 422
        assert client.post("/api/logout").status_code == 200
        login = client.post("/api/login", json={"username": "STUDENT@example.com", "password": signup["password"]})
        assert login.json() == {"username": "student"}
        assert client.get("/api/account").json() == {"username": "student"}
