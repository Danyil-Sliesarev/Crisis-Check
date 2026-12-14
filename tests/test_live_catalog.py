from fastapi.testclient import TestClient

from backend import api
from backend.core.storage import Storage


def test_catalog_and_comparison_use_live_warnings(tmp_path, monkeypatch):
    database = tmp_path / "crisischeck.db"
    monkeypatch.setattr(api, "DATABASE", database)
    storage = Storage(database)
    storage.remember_alert({
        "title": "Modelová odstávka vody v Košiciach",
        "description": "Starý testovací záznam.",
        "category": "Voda",
        "region": "Košice",
        "status": "Nepotvrdené",
        "source_name": "DEMO",
        "source_url": "https://example.com/archived",
        "published_at": "",
    })
    storage.close()
    live_title = "Snow warning for Michalovce"
    monkeypatch.setattr(api, "traffic_notices", lambda now: [])
    monkeypatch.setattr(api, "water_notices", lambda now, url: [])
    monkeypatch.setattr(api, "weather_snapshot", lambda: {
        "fetched_at": "2026-12-10T09:00:00Z",
        "warnings": [{
            "title": live_title, "event": "Snow warning", "region": "Michalovce",
            "source_url": "https://meteoalarm.org?region=SK", "updated_at": "2026-12-10T08:00:00Z"
        }],
    })
    client = TestClient(api.app)
    assert [item["title"] for item in client.get("/api/alerts").json()] == [live_title]
    assert client.post("/api/register", json={"username": "student", "password": "test-password"}).status_code == 201
    result = client.post("/api/check", json={"message": live_title})
    assert result.json()["match"]["title"] == live_title
    assert client.get("/api/history").json()[0]["matched_title"] == live_title
    old_match = client.post("/api/check", json={"message": "Modelová odstávka vody v Košiciach"})
    assert old_match.json()["result"] == "not_found"

    assert api.matches_district("Bratislava", "Bratislava")
    assert all(api.matches_district(f"Bratislava {district}", "Bratislava")
               for district in ("I", "II", "III", "IV", "V"))
    assert not api.matches_district("Bratislava V", "Bratislava I")
    assert not api.matches_district("Pezinok", "Bratislava")
    assert not api.matches_district("Košice-okolie", "Košice")
