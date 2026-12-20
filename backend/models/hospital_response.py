from sqlalchemy import Column, DateTime, ForeignKey, String, func
from backend.database import Base


class HospitalResponse(Base):
    __tablename__ = "hospital_responses"

    response_id = Column(String, primary_key=True, index=True)
    incident_id = Column(
        String, ForeignKey("incidents.incident_id"), nullable=False, index=True
    )
    hospital_id = Column(
        String, ForeignKey("hospitals.hospital_id"), nullable=False, index=True
    )
    response_status = Column(String(20), default="PENDING", nullable=False)
    notified_at = Column(DateTime(timezone=True), server_default=func.now())
    responded_at = Column(DateTime(timezone=True), nullable=True)
