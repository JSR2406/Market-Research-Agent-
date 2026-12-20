import asyncio
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import local_market
from backend.core.osm_nearby import NearbyPlaces


def client():
    app = FastAPI()
    app.include_router(local_market.router)
    return TestClient(app)


def test_disabled_does_not_contact_provider(monkeypatch):
    monkeypatch.delenv("OSM_OVERPASS_URL", raising=False)
    service = NearbyPlaces()
    request = AsyncMock()
    monkeypatch.setattr(service, "_request", request)
    monkeypatch.setattr(local_market, "service", service)
    api = client()
    assert api.get("/api/local-market/status").json() == {"nearby_enabled": False}
    assert api.post("/api/local-market/nearby", json={
        "latitude": 18.52, "longitude": 73.857, "category": "food",
    }).status_code == 503
    request.assert_not_called()


def test_bad_coordinates_category_or_radius_are_rejected():
    api = client()
    base = {"latitude": 18.52, "longitude": 73.857, "category": "food"}
    for change in ({"latitude": 91}, {"longitude": "NaN"}, {"category": "unlisted"}, {"radius": 50_000}):
        assert api.post("/api/local-market/nearby", json=base | change).status_code == 422


def test_nearby_rounds_coordinates_parses_named_places_and_caches(monkeypatch):
    monkeypatch.setenv("OSM_OVERPASS_URL", "https://map.example/interpreter")
    service = NearbyPlaces()
    request = AsyncMock(return_value={"elements": [
        {"type": "node", "id": 15, "lat": 18.521, "lon": 73.857, "tags": {"name": "Bakery"}},
        {"type": "way", "id": 27, "center": {"lat": 18.520, "lon": 73.857}, "tags": {"name": "Cafe"}},
        {"type": "node", "id": 99, "lat": 18.520, "lon": 73.857, "tags": {"name": ""}},
    ]})
    monkeypatch.setattr(service, "_request", request)

    async def run():
        one = await service.lookup(18.52012, 73.85732, "food", 1000)
        two = await service.lookup(18.52022, 73.85722, "food", 1000)
        return one, two

    one, two = asyncio.run(run())
    assert one == two
    assert [p["name"] for p in one["places"]] == ["Cafe", "Bakery"]
    assert one["places"][0]["source_url"] == "https://www.openstreetmap.org/way/27"
    assert "contributors" in one["attribution"]
    assert "around:1000,18.520,73.857" in request.await_args.args[1]
    assert "18.52012" not in request.await_args.args[1]
    assert request.await_count == 1


def test_partial_provider_result_is_not_reported_as_empty(monkeypatch):
    monkeypatch.setenv("OSM_OVERPASS_URL", "https://map.example/interpreter")
    service = NearbyPlaces()
    monkeypatch.setattr(service, "_request", AsyncMock(return_value={"remark": "timeout", "elements": []}))
    monkeypatch.setattr(local_market, "service", service)
    response = client().post("/api/local-market/nearby", json={
        "latitude": 26.912, "longitude": 75.787, "category": "retail", "radius": 500,
    })
    assert response.status_code == 503
    assert "timeout" not in response.text


def test_incompatible_provider_proxy_is_reported_as_unavailable(monkeypatch):
    monkeypatch.setenv("OSM_OVERPASS_URL", "https://map.example/interpreter")
    service = NearbyPlaces()
    monkeypatch.setattr(service, "_request", AsyncMock(side_effect=ImportError("proxy dependency")))
    monkeypatch.setattr(local_market, "service", service)
    api = client()
    response = api.post("/api/local-market/nearby", json={
        "latitude": 18.52, "longitude": 73.857, "category": "food",
    })
    assert response.status_code == 503
    assert "proxy dependency" not in response.text


def test_unapproved_http_and_community_overpass_are_not_enabled(monkeypatch):
    for value in ("http://remote.test/api/interpreter", "https://overpass-api.de/api/interpreter"):
        monkeypatch.setenv("OSM_OVERPASS_URL", value)
        assert client().get("/api/local-market/status").json() == {"nearby_enabled": False}


def test_provider_rows_outside_the_search_radius_and_duplicates_are_removed(monkeypatch):
    monkeypatch.setenv("OSM_OVERPASS_URL", "https://map.example/interpreter")
    service = NearbyPlaces()
    near = {"type": "node", "id": 10, "lat": 18.521, "lon": 73.857, "tags": {"name": "Near"}}
    far = {"type": "node", "id": 11, "lat": 19.0, "lon": 73.857, "tags": {"name": "Far"}}
    monkeypatch.setattr(service, "_request", AsyncMock(return_value={"elements": [near, near, far]}))
    result = asyncio.run(service.lookup(18.52, 73.857, "food", 500))
    assert [row["name"] for row in result["places"]] == ["Near"]
    assert result["fetched_at"].endswith("+00:00")


def test_private_inputs_are_rejected_at_the_boundary():
    api = client()
    base = {"latitude": 18.52, "longitude": 73.857, "category": "food"}
    for extra in ({"latitude": "18.52"}, {"business_profile": "private notes"}, {"latitude": 89}):
        assert api.post("/api/local-market/nearby", json=base | extra).status_code == 422
