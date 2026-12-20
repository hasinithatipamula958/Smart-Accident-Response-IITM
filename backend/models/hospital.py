from geoalchemy2 import Geography
from sqlalchemy import Boolean, Column, Float, String
from backend.database import Base


class Hospital(Base):
    __tablename__ = "hospitals"

    hospital_id = Column(String, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location = Column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    available = Column(Boolean, default=True, nullable=False)
