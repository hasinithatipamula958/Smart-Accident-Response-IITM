# Smart Accident Detection & Emergency Response System

> **Theme:** Emergency Care that Saves Crash Victims  
> **Team:** Hasini Thatipamula (`CB.AI.U4AIM26018`), Sattiraju Raajna Sri (`CB.SC.U4AIE26159`), Nishitha Grandhi (`CB.AI.U4CPS26014`)  
> **Institution:** Amrita Vishwa Vidyapeetham, Coimbatore

---

## 1. Theme and Problem
**Theme:** Emergency Care that Saves Crash Victims.  
In isolated highway and rural road corridors, crash victims—especially two-wheeler riders and pedestrians—frequently cannot call for help, and bystanders may be absent. Manual emergency handoffs waste critical golden-hour minutes, and uncoordinated dispatch risks double-booking ambulances or sending victims to unequipped hospitals.

## 2. Solution Overview
A **software-first, zero-hardware-capex coordination system** that connects automated crash escalation, 5 km PostGIS geospatial hospital matching, conflict-free ambulance assignment, and a live hospital triage dashboard.
- **Who uses it:** Commuters & riders (React/Vite driver SOS client), Hospital emergency desks & EMS dispatchers (Streamlit + PyDeck live dashboard), and backend administrators (FastAPI + PostgreSQL/PostGIS).

## 3. How It Works
**End-to-End 8-State Incident Lifecycle:**  
`REPORTED → AMBULANCE_ASSIGNED → HOSPITAL_NOTIFIED → HOSPITAL_ACCEPTED → DISPATCHED → ARRIVED → RESOLVED` (with `CANCELLED` via the 20s false-alarm window).

- **Driver App & Simulator:** React 19 + Vite SOS client (`driver-app/`) and Python simulator (`crash_simulator.py`) trigger a **20-second confirmation countdown** so conscious drivers can cancel false alarms.
- **Backend & Geospatial Engine:** FastAPI (`backend/main.py`) with PBKDF2 authentication and PostgreSQL + PostGIS (`SRID 4326`) spatial indexing ranks nearby hospitals within a **5 km radius** at meter-level accuracy.
- **Concurrency Safety:** Database **row-level locking** prevents duplicate ambulance assignments when multiple crashes occur simultaneously.
- **Hospital Dashboard:** Streamlit + PyDeck (`app.py`) provides real-time map tracking, incident status controls, and hospital acceptance logging.

## 4. Setup and Run
```bash
# 1. Clone and configure environment
git clone <https://github.com/hasinithatipamula958/Smart-Accident-Response-IITM>
cd Smart-Accident-Response-IITM-main
cp .env.example .env

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Seed demo hospitals, ambulances, and emergency contacts
python seed_demo_data.py

# 4. Run the FastAPI backend
uvicorn backend.main:app --reload --port 8000

# 5. Run the Streamlit + PyDeck hospital dashboard (new terminal)
streamlit run app.py

# 6. Run the React/Vite driver app (new terminal)
cd driver-app
npm install
npm run dev

# 7. Trigger a simulated crash event (new terminal)
python crash_simulator.py
