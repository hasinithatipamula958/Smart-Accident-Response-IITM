from uuid import uuid4
from geoalchemy2.shape import from_shape
from shapely.geometry import Point

from backend.database import Base, SessionLocal, engine
from backend.models.ambulance import Ambulance
from backend.models.hospital import Hospital

Base.metadata.create_all(bind=engine)


def seed() -> None:
    db = SessionLocal()
    try:
        if db.query(Hospital).count() == 0:
            hospitals = [
                ("Apollo Trauma Center", 13.0604, 80.2496),
                ("Government General Hospital", 13.0815, 80.2755),
                ("MIOT Emergency Care", 13.0238, 80.1846),
            ]
            for name, lat, lon in hospitals:
                db.add(
                    Hospital(
                        hospital_id=str(uuid4()),
                        name=name,
                        latitude=lat,
                        longitude=lon,
                        location=from_shape(Point(lon, lat), srid=4326),
                        available=True,
                    )
                )

        if db.query(Ambulance).count() == 0:
            ambulances = [
                ("TN-01-G-1081", 13.0580, 80.2450),
                ("TN-01-G-1082", 13.0710, 80.2620),
            ]
            for veh, lat, lon in ambulances:
                db.add(
                    Ambulance(
                        ambulance_id=str(uuid4()),
                        vehicle_number=veh,
                        latitude=lat,
                        longitude=lon,
                        location=from_shape(Point(lon, lat), srid=4326),
                        available=True,
                        assigned_incident_id=None,
                    )
                )

        db.commit()
        print("Seeded demo hospitals and ambulances.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
