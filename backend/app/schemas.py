from typing import List, Optional
from pydantic import BaseModel, Field, validator


class Location(BaseModel):
    lat: Optional[float] = Field(None, description="Latitude value")
    lon: Optional[float] = Field(None, description="Longitude value")
    city: Optional[str] = Field(None, description="City name")
    district: Optional[str] = Field(None, description="District or neighborhood")

    @validator("lat")
    def validate_latitude(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and not -90 <= value <= 90:
            raise ValueError("Latitude must be between -90 and 90")
        return value

    @validator("lon")
    def validate_longitude(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and not -180 <= value <= 180:
            raise ValueError("Longitude must be between -180 and 180")
        return value


class RecommendationRequest(BaseModel):
    name: Optional[str] = Field(None, description="Optional patient name")
    age: int = Field(..., ge=0, le=120, description="Patient age")
    sex: Optional[str] = Field(None, description="Patient sex")
    weight_kg: Optional[float] = Field(None, ge=0, description="Weight in kilograms")
    height_cm: Optional[float] = Field(None, ge=0, description="Height in centimeters")
    diseases: List[str] = Field(default_factory=list, description="List of known diseases")
    symptoms: List[str] = Field(default_factory=list, description="Current symptoms")
    activity_level: Optional[str] = Field(None, description="Planned activity level")
    location: Location
    language: Optional[str] = Field(
        None, description="Requested response language (fr/en/ar)", regex="^(fr|en|ar)$"
    )


class RecommendationResponse(BaseModel):
    short_term: str
    today: str
    general: str
    weather: Optional[dict] = None
    air_quality: Optional[dict] = None
