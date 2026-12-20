from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.core.osm_nearby import MapUnavailable, NearbyPlaces, configured_endpoint

router = APIRouter(prefix="/api/local-market", tags=["Local market"])
service = NearbyPlaces()


class NearbyQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    latitude: float = Field(ge=-85, le=85, allow_inf_nan=False, strict=True)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False, strict=True)
    category: Literal["food", "retail", "service", "produce", "transport"]
    radius: Literal[500, 1000, 2000] = 1000


@router.get("/status")
async def map_status():
    return {"nearby_enabled": bool(configured_endpoint())}


@router.post("/nearby")
async def nearby(query: NearbyQuery):
    try:
        return await service.lookup(query.latitude, query.longitude, query.category, query.radius)
    except MapUnavailable:
        raise HTTPException(503, "Nearby listings are temporarily unavailable. You can still open the map.") from None
