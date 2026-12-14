"""Public notices from the municipality and water provider for Košice."""

import hashlib
import re
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup

TRAFFIC_URL = "https://modernizacie.kosice.sk/aktualne-dopravne-obmedzenia-v-meste"
WATER_BASE = "https://www.vodarne.eu/zakaznicka-zona/kalendar-odstavok/"
WATER_URL = WATER_BASE + "havarie-a-poruchy"
PLANNED_WATER_URL = WATER_BASE + "planovane-odstavky"
LOCAL_TIME = ZoneInfo("Europe/Bratislava")
MAX_HTML_BYTES = 12_000_000


def notice(title: str, description: str, region: str, category: str, source: str,
           url: str, starts: str = "", expires: str = "", place: str = "") -> dict[str, str]:
    identity = "|".join((url, region, title, starts, description))
    return {
        "id": hashlib.sha256(identity.encode("utf-8")).hexdigest(),
        "title": title,
        "description": description,
        "region": region,
        "place": place,
        "category": category,
        "source_name": source,
        "source_url": url,
        "status": "Potvrdené",
        "starts_at": starts,
        "expires_at": expires,
        "updated_at": "",
        "severity": "",
    }


def parse_traffic(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".elementor-widget-theme-post-content")
    if content is None:
        raise ValueError("Košice: missing notice content")

    notices = []
    title = ""
    for paragraph in content.find_all("p", recursive=False):
        text = paragraph.get_text(" ", strip=True)
        if not text:
            continue
        heading = paragraph.find("strong")
        if heading and heading.get_text(" ", strip=True) == text:
            title = text
        elif title:
            notices.append(notice(title, text, "Košice", "Doprava", "Mesto Košice", TRAFFIC_URL))
            title = ""
    return notices


WATER_EVENTS = re.compile(r"(?ms)^\s*events:\s*\[\s*\n(.*?)^\s*\],")
WATER_BLOCK = re.compile(r"(?ms)^\s*\{\s*\n(.*?)^\s*\},")
WATER_TEXT = re.compile(r"(?m)^\s*(city|type|district|address):\s*'((?:\\.|[^'\n])*)',")
WATER_DATE = re.compile(r"(?m)^\s*(startDate|endDate):\s*new Date\('([^']*)'\)")


def parse_water_date(value: str) -> datetime:
    return datetime.strptime(value, "%b %d, %Y %H:%M:%S").replace(tzinfo=LOCAL_TIME)


def parse_water(html: str, now: datetime, url: str) -> list[dict[str, str]]:
    events = WATER_EVENTS.search(html)
    if events is None:
        # The calendar can also render an inline empty array.
        if re.search(r"\bevents:\s*\[\s*\]", html):
            return []
        raise ValueError("VVS: missing calendar data")

    blocks = WATER_BLOCK.findall(events[1])
    if not blocks and events[1].strip():
        raise ValueError("VVS: unexpected event format")

    notices = {}
    for block in blocks:
        fields = dict(WATER_TEXT.findall(block))
        if "city" not in fields:
            raise ValueError("VVS: missing event city")
        city = fields["city"].strip()
        if not re.match(r"^Košice(?:$|[\s-])", city, re.IGNORECASE):
            continue
        if re.match(r"^Košice[\s-]*okolie\b", city, re.IGNORECASE):
            continue
        dates = dict(WATER_DATE.findall(block))
        try:
            starts = parse_water_date(dates["startDate"])
            ends = parse_water_date(dates["endDate"])
        except (KeyError, ValueError) as error:
            raise ValueError("VVS: invalid event dates") from error
        if ends <= now or ends < starts:
            continue

        parts = [fields.get("district", "").strip(), fields.get("address", "").strip()]
        location = ", ".join(dict.fromkeys(part for part in parts if part))
        kind = fields.get("type", "").strip() or "Oznámenie"
        title = f"{kind} vody – {location or city}"
        item = notice(
            title, f"{kind} dodávky vody · {city}", "Košice", "Voda",
            "Východoslovenská vodárenská spoločnosť", url, starts.isoformat(), ends.isoformat(), city,
        )
        notices[item["id"]] = item
    return sorted(notices.values(), key=lambda item: item["starts_at"])


@lru_cache(maxsize=3)
def load_html(url: str, interval: int) -> str:
    with httpx.stream("GET", url, timeout=7.0, follow_redirects=True) as response:
        response.raise_for_status()
        payload = bytearray()
        for chunk in response.iter_bytes():
            payload.extend(chunk)
            if len(payload) > MAX_HTML_BYTES:
                raise ValueError("Notice page exceeds size limit")
    return payload.decode("utf-8")


def traffic_notices(now: datetime) -> list[dict[str, str]]:
    return parse_traffic(load_html(TRAFFIC_URL, int(now.timestamp()) // 300))


def water_notices(now: datetime, url: str) -> list[dict[str, str]]:
    return parse_water(load_html(url, int(now.timestamp()) // 300), now, url)
