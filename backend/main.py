import os
import hashlib
import secrets
from typing import Optional
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from geoalchemy2 import Geography
from geoalchemy2.shape import from_shape
from pydantic import BaseModel, Field
from shapely.geometry import Point
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.database import Base, SessionLocal, engine
from backend.models.ambulance import Ambulance
from backend.models.emergency_contact import EmergencyContact
from backend.models.hospital import Hospital
from backend.models.hospital_response import HospitalResponse
from backend.models.incident import Incident, IncidentCreate
from backend.models.user import User, UserCreate

app = FastAPI(
    title="Smart Accident Response API",
    description="Backend for accident detection and emergency coordination",
    version="1.0.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str):
    salt = secrets.token_bytes(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
    return salt.hex() + ":" + hashed.hex()


def verify_password(password: str, stored_hash: str):
    salt_hex, hash_hex = stored_hash.split(":")
    salt = bytes.fromhex(salt_hex)
    new_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)
    return secrets.compare_digest(new_hash.hex(), hash_hex)


class EmergencyContactCreate(BaseModel):
    contact_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=20)
    relationship: Optional[str] = None


class UserLogin(BaseModel):
    email: str
    password: str


@app.get("/")
def home():
    return {"message": "Smart Accident Response API is running", "status": "online"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/users/register")
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(
        (User.email == user.email) | (User.phone == user.phone)
    ).first()
    if existing_user:
        raise HTTPException(status_code=409, detail="Email or phone number is already registered")

    db_user = User(
        user_id=str(uuid4()),
        full_name=user.full_name,
        phone=user.phone,
        email=user.email,
        password_hash=hash_password(user.password),
        vehicle_type=user.vehicle_type,
        vehicle_number=user.vehicle_number,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return {
        "message": "User registered successfully",
        "user_id": db_user.user_id,
        "full_name": db_user.full_name,
        "email": db_user.email,
        "phone": db_user.phone,
    }


@app.post("/users/login")
def login_user(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"message": "Login successful", "user_id": user.user_id, "full_name": user.full_name}


@app.post("/users/{user_id}/emergency-contacts")
def add_emergency_contact(user_id: str, contact: EmergencyContactCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.user_id == user_id).first() is None:
        raise HTTPException(status_code=404, detail="User not found")
    db_contact = EmergencyContact(
        contact_id=str(uuid4()),
        user_id=user_id,
        contact_name=contact.contact_name,
        phone=contact.phone,
        relationship=contact.relationship,
    )
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return {
        "message": "Emergency contact added",
        "contact_id": db_contact.contact_id,
        "contact_name": db_contact.contact_name,
        "phone": db_contact.phone,
        "relationship": db_contact.relationship,
    }


@app.get("/users/{user_id}/emergency-contacts")
def get_emergency_contacts(user_id: str, db: Session = Depends(get_db)):
    if db.query(User).filter(User.user_id == user_id).first() is None:
        raise HTTPException(status_code=404, detail="User not found")
    contacts = db.query(EmergencyContact).filter(EmergencyContact.user_id == user_id).all()
    return [
        {
            "contact_id": c.contact_id,
            "contact_name": c.contact_name,
            "phone": c.phone,
            "relationship": c.relationship,
        }
        for c in contacts
    ]


@app.post("/incidents")
def create_incident(incident: IncidentCreate, db: Session = Depends(get_db)):
    if incident.user_id and db.query(User).filter(User.user_id == incident.user_id).first() is None:
        raise HTTPException(status_code=404, detail="Registered user not found")

    db_incident = Incident(
        incident_id=str(uuid4()),
        user_id=incident.user_id,
        status="REPORTED",
        latitude=incident.latitude,
        longitude=incident.longitude,
        location=from_shape(Point(incident.longitude, incident.latitude), srid=4326),
        speed=incident.speed,
        description=incident.description,
    )
    db.add(db_incident)
    db.commit()
    db.refresh(db_incident)
    return {
        "incident_id": db_incident.incident_id,
        "user_id": db_incident.user_id,
        "status": db_incident.status,
        "latitude": db_incident.latitude,
        "longitude": db_incident.longitude,
        "speed": db_incident.speed,
        "description": db_incident.description,
        "created_at": db_incident.created_at.isoformat() if db_incident.created_at else None,
    }


@app.get("/incidents")
def get_incidents(db: Session = Depends(get_db)):
    incidents = db.query(Incident).order_by(Incident.created_at.desc()).all()
    return [
        {
            "incident_id": i.incident_id,
            "user_id": i.user_id,
            "status": i.status,
            "latitude": i.latitude,
            "longitude": i.longitude,
            "speed": i.speed,
            "description": i.description,
            "assigned_hospital_id": i.assigned_hospital_id,
            "assigned_ambulance_id": i.assigned_ambulance_id,
            "created_at": i.created_at.isoformat() if i.created_at else None,
        }
        for i in incidents
    ]


@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {
        "incident_id": incident.incident_id,
        "user_id": incident.user_id,
        "status": incident.status,
        "latitude": incident.latitude,
        "longitude": incident.longitude,
        "speed": incident.speed,
        "description": incident.description,
        "assigned_hospital_id": incident.assigned_hospital_id,
        "assigned_ambulance_id": incident.assigned_ambulance_id,
        "created_at": incident.created_at.isoformat() if incident.created_at else None,
    }


@app.get("/hospitals/nearby")
def get_nearby_hospitals(latitude: float, longitude: float, radius: int = 5000, db: Session = Depends(get_db)):
    accident_location = func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326).cast(Geography)
    distance = func.ST_Distance(Hospital.location, accident_location)
    hospitals = (
        db.query(Hospital.hospital_id, Hospital.name, Hospital.latitude, Hospital.longitude, distance.label("distance_metres"))
        .filter(Hospital.available.is_(True), func.ST_DWithin(Hospital.location, accident_location, radius))
        .order_by(distance)
        .all()
    )
    return [
        {
            "hospital_id": h.hospital_id,
            "name": h.name,
            "latitude": h.latitude,
            "longitude": h.longitude,
            "distance_metres": round(h.distance_metres, 2),
        }
        for h in hospitals
    ]


@app.get("/ambulances/nearby")
def get_nearby_ambulances(latitude: float, longitude: float, radius: int = 5000, db: Session = Depends(get_db)):
    accident_location = func.ST_SetSRID(func.ST_MakePoint(longitude, latitude), 4326).cast(Geography)
    distance = func.ST_Distance(Ambulance.location, accident_location)
    ambulances = (
        db.query(Ambulance.ambulance_id, Ambulance.vehicle_number, Ambulance.latitude, Ambulance.longitude, distance.label("distance_metres"))
        .filter(Ambulance.available.is_(True), func.ST_DWithin(Ambulance.location, accident_location, radius))
        .order_by(distance)
        .all()
    )
    return [
        {
            "ambulance_id": a.ambulance_id,
            "vehicle_number": a.vehicle_number,
            "latitude": a.latitude,
            "longitude": a.longitude,
            "distance_metres": round(a.distance_metres, 2),
        }
        for a in ambulances
    ]


@app.post("/incidents/{incident_id}/assign-ambulance")
def assign_ambulance(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).with_for_update().first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.assigned_ambulance_id:
        ambulance = db.query(Ambulance).filter(Ambulance.ambulance_id == incident.assigned_ambulance_id).first()
        return {
            "message": "Ambulance already assigned",
            "ambulance_id": incident.assigned_ambulance_id,
            "vehicle_number": ambulance.vehicle_number if ambulance else None,
        }

    accident_location = func.ST_SetSRID(func.ST_MakePoint(incident.longitude, incident.latitude), 4326).cast(Geography)
    distance = func.ST_Distance(Ambulance.location, accident_location)
    ambulance = (
        db.query(Ambulance)
        .filter(Ambulance.available.is_(True), func.ST_DWithin(Ambulance.location, accident_location, 5000))
        .order_by(distance)
        .with_for_update(skip_locked=True)
        .first()
    )
    if ambulance is None:
        raise HTTPException(status_code=409, detail="No available ambulance within 5 km")

    ambulance.available = False
    ambulance.assigned_incident_id = incident_id
    incident.assigned_ambulance_id = ambulance.ambulance_id
    incident.status = "AMBULANCE_ASSIGNED"
    assigned_distance = db.query(distance).filter(Ambulance.ambulance_id == ambulance.ambulance_id).scalar()
    db.commit()
    db.refresh(ambulance)
    return {
        "message": "Ambulance assigned successfully",
        "incident_id": incident_id,
        "ambulance_id": ambulance.ambulance_id,
        "vehicle_number": ambulance.vehicle_number,
        "status": incident.status,
        "distance_metres": round(assigned_distance, 2),
    }


VALID_STATUSES = {
    "REPORTED",
    "AMBULANCE_ASSIGNED",
    "HOSPITAL_NOTIFIED",
    "HOSPITAL_ACCEPTED",
    "AMBULANCE_DISPATCHED",
    "AMBULANCE_ARRIVED",
    "HOSPITAL_ARRIVED",
    "RESOLVED",
}


@app.patch("/incidents/{incident_id}/status")
def update_incident_status(incident_id: str, status: str, db: Session = Depends(get_db)):
    if status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid incident status")
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident.status = status
    db.commit()
    db.refresh(incident)
    return {
        "message": "Incident status updated",
        "incident_id": incident.incident_id,
        "status": incident.status,
        "assigned_hospital_id": incident.assigned_hospital_id,
    }


@app.get("/incidents/{incident_id}/details")
def get_incident_details(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    ambulance = None
    if incident.assigned_ambulance_id:
        ambulance = db.query(Ambulance).filter(Ambulance.ambulance_id == incident.assigned_ambulance_id).first()
    return {
        "incident_id": incident.incident_id,
        "user_id": incident.user_id,
        "status": incident.status,
        "assigned_hospital_id": incident.assigned_hospital_id,
        "latitude": incident.latitude,
        "longitude": incident.longitude,
        "description": incident.description,
        "created_at": incident.created_at.isoformat() if incident.created_at else None,
        "ambulance": {"ambulance_id": ambulance.ambulance_id, "vehicle_number": ambulance.vehicle_number} if ambulance else None,
    }


@app.post("/incidents/{incident_id}/notify-hospitals")
def notify_hospitals(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).with_for_update().first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    accident_location = func.ST_SetSRID(func.ST_MakePoint(incident.longitude, incident.latitude), 4326).cast(Geography)
    nearby_hospitals = db.query(Hospital).filter(
        Hospital.available.is_(True), func.ST_DWithin(Hospital.location, accident_location, 5000)
    ).all()
    if not nearby_hospitals:
        raise HTTPException(status_code=404, detail="No available hospitals within 5 km")

    existing_ids = {
        r.hospital_id for r in db.query(HospitalResponse).filter(HospitalResponse.incident_id == incident_id).all()
    }
    notified = []
    for hospital in nearby_hospitals:
        if hospital.hospital_id in existing_ids:
            continue
        response = HospitalResponse(
            response_id=str(uuid4()),
            incident_id=incident_id,
            hospital_id=hospital.hospital_id,
            response_status="PENDING",
        )
        db.add(response)
        notified.append({"hospital_id": hospital.hospital_id, "hospital_name": hospital.name, "response_status": "PENDING"})

    incident.status = "HOSPITAL_NOTIFIED"
    db.commit()
    return {"message": "Hospital notification records created", "incident_id": incident_id, "new_notifications": len(notified), "hospitals": notified}


@app.get("/incidents/{incident_id}/hospital-responses")
def get_hospital_responses(incident_id: str, db: Session = Depends(get_db)):
    if db.query(Incident).filter(Incident.incident_id == incident_id).first() is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    responses = (
        db.query(HospitalResponse, Hospital.name)
        .join(Hospital, Hospital.hospital_id == HospitalResponse.hospital_id)
        .filter(HospitalResponse.incident_id == incident_id)
        .order_by(Hospital.name)
        .all()
    )
    return [
        {
            "response_id": r.response_id,
            "hospital_id": r.hospital_id,
            "hospital_name": name,
            "response_status": r.response_status,
            "notified_at": r.notified_at.isoformat() if r.notified_at else None,
            "responded_at": r.responded_at.isoformat() if r.responded_at else None,
        }
        for r, name in responses
    ]


@app.patch("/incidents/{incident_id}/hospitals/{hospital_id}/respond")
def hospital_respond(incident_id: str, hospital_id: str, response_status: str, db: Session = Depends(get_db)):
    if response_status not in {"ACCEPTED", "REJECTED"}:
        raise HTTPException(status_code=400, detail="Response must be ACCEPTED or REJECTED")
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).with_for_update().first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    response = (
        db.query(HospitalResponse)
        .filter(HospitalResponse.incident_id == incident_id, HospitalResponse.hospital_id == hospital_id)
        .with_for_update()
        .first()
    )
    if response is None:
        raise HTTPException(status_code=404, detail="Hospital notification not found")
    if response.response_status != "PENDING":
        raise HTTPException(status_code=409, detail="This hospital has already responded")

    if response_status == "REJECTED":
        response.response_status = "REJECTED"
        response.responded_at = func.now()
        db.commit()
        return {"message": "Hospital rejected the incident", "hospital_id": hospital_id, "response_status": "REJECTED"}

    if incident.assigned_hospital_id is not None:
        raise HTTPException(status_code=409, detail="Another hospital has already accepted this incident")

    incident.assigned_hospital_id = hospital_id
    incident.status = "HOSPITAL_ACCEPTED"
    response.response_status = "ACCEPTED"
    response.responded_at = func.now()
    db.commit()
    return {"message": "Hospital accepted the incident", "incident_id": incident_id, "hospital_id": hospital_id, "response_status": "ACCEPTED"}


@app.post("/incidents/{incident_id}/dispatch-ambulance")
def dispatch_ambulance(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).with_for_update().first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.assigned_hospital_id is None:
        raise HTTPException(status_code=409, detail="A hospital must accept the incident first")
    ambulance = db.query(Ambulance).filter(Ambulance.assigned_incident_id == incident_id).with_for_update().first()
    if ambulance is None:
        raise HTTPException(status_code=404, detail="No ambulance assigned to this incident")
    if ambulance.dispatched_at is not None:
        raise HTTPException(status_code=409, detail="Ambulance has already been dispatched")

    ambulance.dispatched_at = func.now()
    incident.status = "AMBULANCE_DISPATCHED"
    db.commit()
    db.refresh(ambulance)
    return {
        "message": "Ambulance dispatched successfully",
        "incident_id": incident_id,
        "ambulance_id": ambulance.ambulance_id,
        "vehicle_number": ambulance.vehicle_number,
        "incident_status": incident.status,
        "dispatched_at": ambulance.dispatched_at.isoformat() if ambulance.dispatched_at else None,
    }


@app.post("/incidents/{incident_id}/ambulance-arrived")
def ambulance_arrived(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).with_for_update().first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    ambulance = db.query(Ambulance).filter(Ambulance.assigned_incident_id == incident_id).with_for_update().first()
    if ambulance is None:
        raise HTTPException(status_code=404, detail="No ambulance assigned")
    if ambulance.dispatched_at is None:
        raise HTTPException(status_code=409, detail="Ambulance has not been dispatched")
    if ambulance.arrived_at is not None:
        raise HTTPException(status_code=409, detail="Ambulance has already arrived")

    ambulance.arrived_at = func.now()
    incident.status = "AMBULANCE_ARRIVED"
    db.commit()
    db.refresh(ambulance)
    return {
        "message": "Ambulance arrival recorded",
        "incident_id": incident_id,
        "ambulance_id": ambulance.ambulance_id,
        "vehicle_number": ambulance.vehicle_number,
        "incident_status": incident.status,
        "arrived_at": ambulance.arrived_at.isoformat(),
    }


@app.post("/incidents/{incident_id}/hospital-arrived")
def hospital_arrived(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).with_for_update().first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.assigned_hospital_id is None:
        raise HTTPException(status_code=409, detail="No hospital has accepted this incident")
    ambulance = db.query(Ambulance).filter(Ambulance.assigned_incident_id == incident_id).with_for_update().first()
    if ambulance is None:
        raise HTTPException(status_code=404, detail="No ambulance assigned")
    if ambulance.arrived_at is None:
        raise HTTPException(status_code=409, detail="Ambulance has not arrived at the accident location")
    if ambulance.hospital_arrived_at is not None:
        raise HTTPException(status_code=409, detail="Hospital arrival has already been recorded")

    ambulance.hospital_arrived_at = func.now()
    incident.status = "HOSPITAL_ARRIVED"
    db.commit()
    db.refresh(ambulance)
    return {
        "message": "Hospital arrival recorded",
        "incident_id": incident_id,
        "ambulance_id": ambulance.ambulance_id,
        "vehicle_number": ambulance.vehicle_number,
        "incident_status": incident.status,
        "hospital_arrived_at": ambulance.hospital_arrived_at.isoformat() if ambulance.hospital_arrived_at else None,
    }


@app.post("/incidents/{incident_id}/resolve")
def resolve_incident(incident_id: str, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).with_for_update().first()
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.status == "RESOLVED":
        raise HTTPException(status_code=409, detail="Incident is already resolved")
    ambulance = db.query(Ambulance).filter(Ambulance.assigned_incident_id == incident_id).with_for_update().first()
    if ambulance is None:
        raise HTTPException(status_code=404, detail="Assigned ambulance not found")
    if ambulance.hospital_arrived_at is None:
        raise HTTPException(status_code=409, detail="Ambulance has not arrived at the hospital")

    ambulance.available = True
    ambulance.assigned_incident_id = None
    incident.status = "RESOLVED"
    db.commit()
    return {
        "message": "Incident resolved and ambulance released",
        "incident_id": incident_id,
        "ambulance_id": ambulance.ambulance_id,
        "incident_status": incident.status,
        "ambulance_available": ambulance.available,
    }


@app.get("/users/{user_id}/incidents")
def get_user_incidents(user_id: str, db: Session = Depends(get_db)):
    if db.query(User).filter(User.user_id == user_id).first() is None:
        raise HTTPException(status_code=404, detail="User not found")
    incidents = db.query(Incident).filter(Incident.user_id == user_id).order_by(Incident.created_at.desc()).all()
    return [
        {
            "incident_id": i.incident_id,
            "status": i.status,
            "latitude": i.latitude,
            "longitude": i.longitude,
            "description": i.description,
            "assigned_hospital_id": i.assigned_hospital_id,
            "assigned_ambulance_id": i.assigned_ambulance_id,
            "created_at": i.created_at.isoformat() if i.created_at else None,
        }
        for i in incidents
    ]
