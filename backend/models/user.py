from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, String, func
from backend.database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(String, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    email = Column(String(160), unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    vehicle_type = Column(String(50), nullable=True)
    vehicle_number = Column(String(40), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=6, max_length=128)
    vehicle_type: str | None = None
    vehicle_number: str | None = None
