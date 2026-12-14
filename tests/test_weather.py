from datetime import datetime, timezone

import httpx
from fastapi.testclient import TestClient

from backend import api
from backend.core.weather import parse_warnings


def test_parse_public_current_warnings():
    feed = b"""<feed xmlns="http://www.w3.org/2005/Atom"
        xmlns:cap="urn:oasis:names:tc:emergency:cap:1.2">
        <entry><id>current</id><title>Snow warning</title>
          <cap:status>Actual</cap:status><cap:scope>Public</cap:scope>
          <cap:message_type>Alert</cap:message_type><cap:areaDesc>District</cap:areaDesc>
          <cap:expires>2026-12-10T12:00:00Z</cap:expires>
          <link href="https://meteoalarm.org?region=SK"/>
        </entry>
        <entry><id>expired</id><title>Wind warning</title>
          <cap:status>Actual</cap:status><cap:scope>Public</cap:scope>
          <cap:message_type>Alert</cap:message_type><cap:areaDesc>District</cap:areaDesc>
          <cap:expires>2026-12-08T12:00:00Z</cap:expires>
        </entry>
        <entry><id>exercise</id><title>Exercise</title>
          <cap:status>Test</cap:status><cap:scope>Public</cap:scope>
          <cap:message_type>Alert</cap:message_type><cap:areaDesc>District</cap:areaDesc>
          <cap:expires>2026-12-10T12:00:00Z</cap:expires>
        </entry>
    </feed>"""
    warnings = parse_warnings(feed, datetime(2026, 12, 9, tzinfo=timezone.utc))
    assert [(item["id"], item["region"]) for item in warnings] == [("current", "District")]


def test_weather_reports_unavailable_feed(monkeypatch):
    def unavailable():
        raise httpx.ConnectError("unavailable")

    monkeypatch.setattr(api, "weather_snapshot", unavailable)
    response = TestClient(api.app).get("/api/weather")
    assert response.status_code == 503
    assert "MeteoAlarm" in response.json()["detail"]
