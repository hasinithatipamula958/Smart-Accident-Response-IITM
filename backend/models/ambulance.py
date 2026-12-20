from geoalchemy2 import Geography
from sqlalchemy import Boolean, Column, DateTime, Float, String
from backend.database import Base


class Ambulance(Base):
    __tablename__ = "ambulances"

    ambulance_id = Column(String, primary_key=True, index=True)
    vehicle_number = Column(String(40), unique=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location = Column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    available = Column(Boolean, default=True, nullable=False)
    assigned_incident_id = Column(String, nullable=True, index=True)
    dispatched_at = Column(DateTime(timezone=True), nullable=True)
    arrived_at = Column(DateTime(timezone=True), nullable=True)
    hospital_arrived_at = Column(DateTime(timezone=True), nullable=True)
