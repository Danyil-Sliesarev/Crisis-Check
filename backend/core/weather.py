"""Read current Slovak weather warnings from the public MeteoAlarm feed."""

from datetime import datetime, timezone
from functools import lru_cache
from urllib.parse import urlsplit
from xml.etree import ElementTree

import httpx

FEED_URL = "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-slovakia"
SOURCE_URL = "https://meteoalarm.org?region=SK"
MAX_FEED_BYTES = 2_000_000
FEED_CACHE_SECONDS = 300
NS = {"atom": "http://www.w3.org/2005/Atom", "cap": "urn:oasis:names:tc:emergency:cap:1.2"}


def parse_warnings(payload: bytes, now: datetime) -> list[dict[str, str]]:
    if b"<!DOCTYPE" in payload.upper():
        raise ValueError("Unexpected document type in MeteoAlarm feed")
    root = ElementTree.fromstring(payload)
    if root.tag != f"{{{NS['atom']}}}feed":
        raise ValueError("Unexpected MeteoAlarm feed format")

    warnings: dict[str, dict[str, str]] = {}
    for entry in root.findall("atom:entry", NS):
        if entry.findtext("cap:status", namespaces=NS) != "Actual":
            continue
        if entry.findtext("cap:scope", namespaces=NS) != "Public":
            continue
        if entry.findtext("cap:message_type", namespaces=NS) not in {"Alert", "Update"}:
            continue

        expires = entry.findtext("cap:expires", namespaces=NS)
        identifier = entry.findtext("atom:id", namespaces=NS)
        title = entry.findtext("atom:title", namespaces=NS)
        region = entry.findtext("cap:areaDesc", namespaces=NS)
        if not (expires and identifier and title and region):
            continue
        expiration = datetime.fromisoformat(expires.replace("Z", "+00:00"))
        if expiration.tzinfo is None or expiration <= now:
            continue

        source_url = SOURCE_URL
        for link in entry.findall("atom:link", NS):
            url = link.get("href", "")
            parsed = urlsplit(url)
            if parsed.scheme == "https" and parsed.netloc == "meteoalarm.org":
                source_url = url
                break

        updated = entry.findtext("atom:updated", namespaces=NS) or ""
        warnings[identifier] = {
            "id": identifier,
            "title": title,
            "event": entry.findtext("cap:event", default=title, namespaces=NS),
            "region": region,
            "severity": entry.findtext("cap:severity", default="", namespaces=NS),
            "starts_at": entry.findtext("cap:onset", default="", namespaces=NS),
            "expires_at": expires,
            "updated_at": updated,
            "source_url": source_url,
        }

    return sorted(warnings.values(), key=lambda item: (item["region"], item["title"]))


@lru_cache(maxsize=1)
def _load_feed(interval: int) -> tuple[bytes, str]:
    # The interval argument limits refreshes across clients to one per time bucket.
    # This public feed works over a direct connection on the local setup.
    with httpx.stream("GET", FEED_URL, timeout=5.0, trust_env=False) as response:
        response.raise_for_status()
        payload = bytearray()
        for chunk in response.iter_bytes():
            payload.extend(chunk)
            if len(payload) > MAX_FEED_BYTES:
                raise ValueError("MeteoAlarm feed exceeds size limit")
    return bytes(payload), datetime.now(timezone.utc).isoformat()


def weather_snapshot() -> dict:
    now = datetime.now(timezone.utc)
    interval = int(now.timestamp()) // FEED_CACHE_SECONDS
    payload, fetched_at = _load_feed(interval)
    return {"fetched_at": fetched_at, "warnings": parse_warnings(payload, now)}
