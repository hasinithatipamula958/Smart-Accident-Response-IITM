from geoalchemy2 import Geography
from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, Float, ForeignKey, String, func
from backend.database import Base


class Incident(Base):
    __tablename__ = "incidents"

    incident_id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), nullable=True, index=True)
    status = Column(String(40), default="REPORTED", nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location = Column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    speed = Column(Float, nullable=True)
    description = Column(String(400), nullable=True)
    assigned_hospital_id = Column(String, nullable=True)
    assigned_ambulance_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class IncidentCreate(BaseModel):
    user_id: str | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed: float | None = Field(default=None, ge=0)
    description: str | None = None
