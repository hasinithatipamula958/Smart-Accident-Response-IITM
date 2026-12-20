from sqlalchemy import Column, DateTime, ForeignKey, String, func
from backend.database import Base


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"

    contact_id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.user_id"), nullable=False, index=True)
    contact_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=False)
    relationship = Column(String(60), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
