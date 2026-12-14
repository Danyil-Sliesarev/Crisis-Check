from datetime import datetime, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import api
from backend.core.local_notices import WATER_URL, parse_traffic, parse_water


def test_city_traffic_extracts_street_and_description():
    html = """
    <p>Unrelated website text</p>
    <div class="elementor-widget-theme-post-content">
      <p><strong>Hlavná ulica</strong></p><p>Uzavretý jeden pruh.</p>
      <p><strong>Parková ulica</strong></p><p>Obchádzka po bočnej ulici.</p>
    </div>
    """
    notices = parse_traffic(html)
    assert [item["title"] for item in notices] == ["Hlavná ulica", "Parková ulica"]
    assert notices[0]["region"] == "Košice"
    assert notices[0]["source_name"] == "Mesto Košice"


def water_event(city, day, street):
    return f"""
    {{
        type: 'Porucha',
        startDate: new Date('Dec {day}, 2026 10:00:00').toDateString(),
        endDate: new Date('Dec {day}, 2026 14:00:00').toDateString(),
        city: '{city}',
        district: '{street}',
        address: 'od č. 2',
    }},
    """


def test_water_uses_local_dates_and_only_relevant_unexpired_notices():
    rows = (
        water_event("Košice - Juh", 10, "Južná")
        + water_event("Košice", 11, "Hlavná")
        + water_event("Košice - okolie", 11, "Okolie")
        + water_event("Košice", 9, "Staršia")
        + water_event("Hencovce", 11, "Iné mesto")
    )
    now = datetime(2026, 12, 10, 11, tzinfo=timezone.utc)
    notices = parse_water(f"events: [\n{rows}\n],", now, WATER_URL)
    assert [item["place"] for item in notices] == ["Košice - Juh", "Košice"]
    assert notices[0]["expires_at"] == "2026-12-10T14:00:00+01:00"


def test_partial_source_failure_keeps_available_city_results(tmp_path, monkeypatch):
    def unavailable(now, url):
        raise httpx.ConnectError("unavailable")

    monkeypatch.setattr(api, "DATABASE", tmp_path / "notices.db")
    monkeypatch.setattr(api, "weather_snapshot", lambda: {"warnings": []})
    monkeypatch.setattr(api, "water_notices", unavailable)
    monkeypatch.setattr(api, "traffic_notices", lambda now: parse_traffic("""
      <div class="elementor-widget-theme-post-content">
        <p><strong>Palackého ulica</strong></p><p>Obmedzená premávka.</p>
      </div>
    """))

    client = TestClient(api.app)
    snapshot = client.get("/api/notices").json()
    assert [item["title"] for item in snapshot["warnings"]] == ["Palackého ulica"]
    assert [source["status"] for source in snapshot["sources"]] == ["ok", "ok", "unavailable", "unavailable"]
    national = client.get("/api/notices", params={"scope": "weather"}).json()
    assert [source["name"] for source in national["sources"]] == ["MeteoAlarm"]
    assert national["warnings"] == []
    local = client.get("/api/notices", params={"scope": "local"}).json()
    assert [source["name"] for source in local["sources"]] == [
        "Mesto Košice", "VVS · poruchy", "VVS · plánované odstávky"
    ]
    assert [item["title"] for item in local["warnings"]] == ["Palackého ulica"]
    search = client.get("/api/alerts", params={"q": "ULICA, palackeho"})
    assert [item["title"] for item in search.json()] == ["Palackého ulica"]
    kosice = client.post("/api/check", json={"message": "palackeho", "district": "Košice"})
    assert kosice.json()["match"]["source_name"] == "Mesto Košice"
    accented = client.post("/api/check", json={"message": "PALACKÉHO", "district": "Košice"})
    assert accented.json() == kosice.json()
    generic = client.post("/api/check", json={"message": "ulica", "district": "Košice"})
    assert generic.json()["result"] == "not_found"
    assert len(kosice.json()["unavailable_sources"]) == 2
    presov = client.post("/api/check", json={"message": "Palackého ulica", "district": "Prešov"})
    assert presov.json()["result"] == "not_found"


def test_water_distinguishes_empty_calendar_from_unrecognized_events():
    now = datetime(2026, 12, 10, 11, tzinfo=timezone.utc)
    assert parse_water("events: [],", now, WATER_URL) == []
    with pytest.raises(ValueError, match="unexpected event format"):
        parse_water("events: [\n  {city: 'Košice'},\n],", now, WATER_URL)
    with pytest.raises(ValueError, match="invalid event dates"):
        parse_water("events: [\n{\ncity: 'Košice',\n},\n],", now, WATER_URL)
