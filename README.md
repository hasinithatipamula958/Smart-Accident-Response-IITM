# Smart Accident Detection & Emergency Response System

**Theme:** Emergency Care that Saves Crash Victims  
**Event:** IIT Madras Road Safety Hackathon 2027  
**Institution:** Amrita Vishwa Vidyapeetham, Coimbatore  
**Team:** Hasini Thatipamula (`CB.AI.U4AIM26018`), Sattiraju Raajna Sri (`CB.SC.U4AIE26159`), Nishitha Grandhi (`CB.AI.U4CPS26014`)

---

## 1. Problem Statement
Accidents on isolated highways, remote roads, and low-traffic stretches often go unnoticed without bystanders, and manual hospital/ambulance coordination adds critical delays during the golden hour.

## 2. Solution Overview
- **Backend (`backend/main.py`):** FastAPI + PostgreSQL/PostGIS API managing users, emergency contacts, incidents, 5 km nearby hospital/ambulance lookup, hospital accept/reject responses, and ambulance dispatch/release.
- **Database Models (`backend/models/` & `backend/database.py`):** SQLAlchemy + GeoAlchemy2 models for `User`, `EmergencyContact`, `Incident`, `Hospital`, `Ambulance`, and `HospitalResponse`.
- **Hospital Dashboard (`app.py`):** Streamlit + PyDeck interface showing KPI metrics, incident table/details, nearby hospital availability/distance cards, status actions, and an interactive map.
- **Driver App (`driver-app/`):** React 19 + Vite client for incident reporting/simulation.
- **Simulation & Seeding (`crash_simulator.py`, `seed_demo_data.py`):** Scripts to populate sample records and trigger end-to-end demo incidents.

## 3. Architecture & Key Mechanics
- **Spatial Queries:** Uses PostGIS `Geography` points (SRID 4326) with `ST_DWithin` and `ST_Distance`.
- **Concurrency Safety:** Uses row-level locking (`with_for_update`, `skip_locked=True`) to avoid duplicate hospital acceptances or ambulance assignments.
- **Incident Lifecycle:**
  `REPORTED` -> `AMBULANCE_ASSIGNED` -> `HOSPITAL_NOTIFIED` -> `HOSPITAL_ACCEPTED` -> `AMBULANCE_DISPATCHED` -> `AMBULANCE_ARRIVED` -> `HOSPITAL_ARRIVED` -> `RESOLVED`

## 4. Setup and Run

### Backend & Database
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
set DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/smart_accident_response
python seed_demo_data.py
uvicorn backend.main:app --reload --port 8000
