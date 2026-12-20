# Smart Accident Detection & Emergency Response System

**Theme:** Emergency Care that Saves Crash Victims

## 1. Theme and Problem
Accidents on isolated highways, remote roads, and low-traffic stretches often go unnoticed without bystanders, and manual hospital/ambulance coordination adds critical delays.

## 2. Solution Overview
- **Backend (`backend/main.py`):** FastAPI + PostgreSQL/PostGIS API for users, emergency contacts, incidents, 5 km nearby hospital/ambulance queries, hospital accept/reject responses, and ambulance dispatch/release.
- **Dashboard (`app.py`):** Streamlit + PyDeck Hospital Response Dashboard with metrics, distance/availability cards, status controls, and a live map.
- **Driver App (`driver-app/`):** React 19 + Vite SOS/crash-simulation client.

## 3. How It Works
- Geospatial queries use `ST_DWithin` and `ST_Distance` on PostGIS `Geography` points (SRID 4326).
- Row locking (`with_for_update`, `skip_locked=True`) prevents duplicate hospital acceptances or ambulance assignments.
- Lifecycle states: `REPORTED` -> `AMBULANCE_ASSIGNED` -> `HOSPITAL_NOTIFIED` -> `HOSPITAL_ACCEPTED` -> `AMBULANCE_DISPATCHED` -> `AMBULANCE_ARRIVED` -> `HOSPITAL_ARRIVED` -> `RESOLVED`.

## 4. Setup and Run
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
set DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/smart_accident_response
python seed_demo_data.py
uvicorn backend.main:app --reload --port 8000
