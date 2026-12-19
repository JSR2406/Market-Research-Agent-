"""Bounded, read-only OpenStreetMap neighborhood lookup via a configured Overpass provider."""

import asyncio
import math
import os
import time
from collections import OrderedDict

import httpx

ATTRIBUTION = "© OpenStreetMap contributors"
COPYRIGHT_URL = "https://www.openstreetmap.org/copyright"
CATEGORIES = {
    "food": ('amenity', 'restaurant|cafe|fast_food'),
    "retail": ('shop', 'supermarket|convenience|clothes|general'),
    "service": ('shop', 'hairdresser|beauty|tailor|car_repair|electronics_repair'),
    "produce": ('amenity', 'marketplace'),
    "transport": ('highway', 'bus_stop'),
}
_MAX_BYTES = 256_000
_MAX_PLACES = 25
_CACHE_SECONDS = 3600


class MapUnavailable(Exception):
    """The provider did not return a usable result."""


class NearbyPlaces:
    def __init__(self):
        self._cache = OrderedDict()
        self._slot = asyncio.Lock()
        self._last_call = float("-inf")

    async def lookup(self, lat: float, lon: float, category: str, radius: int) -> dict:
        endpoint = os.getenv("OSM_OVERPASS_URL", "").strip()
        if not endpoint:
            raise MapUnavailable
        lat, lon = round(lat, 3), round(lon, 3)
        key = (endpoint, lat, lon, category, radius)
        now = time.monotonic()
        cached = self._cache.get(key)
        if cached and now < cached[0]:
            self._cache.move_to_end(key)
            return cached[1]
        if self._slot.locked() or now - self._last_call < 2:
            raise MapUnavailable
        async with self._slot:
            self._last_call = time.monotonic()
            tag, values = CATEGORIES[category]
            query = (
                f'[out:json][timeout:5][maxsize:8388608];'
                f'nwr(around:{radius},{lat:.3f},{lon:.3f})'
                f'["{tag}"~"^({values})$"]["name"];out center {_MAX_PLACES + 1};'
            )
            try:
                payload = await asyncio.wait_for(self._request(endpoint, query), timeout=9)
                rows = payload["elements"]
                if not isinstance(rows, list) or payload.get("remark"):
                    raise ValueError("incomplete response")
            except (httpx.HTTPError, httpx.InvalidURL, TimeoutError, ImportError, TypeError, KeyError, ValueError) as exc:
                raise MapUnavailable from exc

            places = []
            for row in rows[:_MAX_PLACES + 1]:
                if not isinstance(row, dict):
                    continue
                kind, oid = row.get("type"), row.get("id")
                tags, pos = row.get("tags"), row.get("center", row)
                if (
                    kind not in ("node", "way", "relation")
                    or type(oid) is not int or oid <= 0
                    or not isinstance(tags, dict) or not isinstance(pos, dict)
                ):
                    continue
                name = tags.get("name")
                y, x = pos.get("lat"), pos.get("lon")
                if (
                    not isinstance(name, str) or not name.strip()
                    or type(y) not in (int, float) or type(x) not in (int, float)
                    or not (-90 <= y <= 90 and -180 <= x <= 180)
                ):
                    continue
                places.append({
                    "name": name.strip()[:150],
                    "latitude": y,
                    "longitude": x,
                    "distance_m": round(_distance(lat, lon, y, x)),
                    "source_url": f"https://www.openstreetmap.org/{kind}/{oid}",
                })
            places.sort(key=lambda place: place["distance_m"])
            result = {
                "places": places[:_MAX_PLACES],
                "limited": len(rows) > _MAX_PLACES,
                "attribution": ATTRIBUTION,
                "copyright_url": COPYRIGHT_URL,
            }
            self._cache[key] = (time.monotonic() + _CACHE_SECONDS, result)
            if len(self._cache) > 128:
                self._cache.popitem(last=False)
            return result

    @staticmethod
    async def _request(endpoint: str, query: str) -> dict:
        import json

        headers = {"User-Agent": "AI-Business-Saathi/1.0 (+https://github.com/JSR2406/Market-Research-Agent-)"}
        async with httpx.AsyncClient(timeout=7, follow_redirects=False, headers=headers) as client:
            async with client.stream("POST", endpoint, data={"data": query}) as response:
                response.raise_for_status()
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body.extend(chunk)
                    if len(body) > _MAX_BYTES:
                        raise ValueError("Overpass response too large")
        payload = json.loads(body)
        if not isinstance(payload, dict):
            raise ValueError("Invalid Overpass response")
        return payload


def _distance(lat, lon, y, x):
    p, q = math.radians(lat), math.radians(y)
    dlat, dlon = q - p, math.radians(x - lon)
    a = math.sin(dlat / 2)**2 + math.cos(p) * math.cos(q) * math.sin(dlon / 2)**2
    return 12_742_000 * math.asin(math.sqrt(min(1, max(0, a))))
