import os
import time
import requests

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")


def simulate_crash(
    lat: float = 13.0620,
    lon: float = 80.2510,
    speed: float = 78.0,
    cancel_within_demo: bool = False,
) -> None:
    print("Potential crash detected. Starting 20s confirmation countdown...")
    for remaining in range(20, 0, -5):
        print(f"  Auto-escalating in {remaining}s...")
        time.sleep(0.5)

    if cancel_within_demo:
        print("User cancelled false alert.")
        return

    payload = {
        "latitude": lat,
        "longitude": lon,
        "speed": speed,
        "description": "Simulated high-impact deceleration (no user response)",
    }
    res = requests.post(f"{API_URL}/incidents", json=payload, timeout=10)
    res.raise_for_status()
    incident = res.json()
    inc_id = incident["incident_id"]
    print("Incident created:", inc_id)

    notify = requests.post(f"{API_URL}/incidents/{inc_id}/notify-hospitals", timeout=10)
    notify.raise_for_status()
    amb = requests.post(f"{API_URL}/incidents/{inc_id}/assign-ambulance", timeout=10)
    amb.raise_for_status()
    print("Ambulance assignment:", amb.json())


if __name__ == "__main__":
    simulate_crash()
