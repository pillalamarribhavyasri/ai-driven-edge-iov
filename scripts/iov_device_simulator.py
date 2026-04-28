import requests
import time
import random
import json

# Configuration
API_URL = "http://127.0.0.1:8000/vehicles/api/send-data/"
VEHICLE_IDS = ["VH-SIM-01", "VH-SIM-02", "VH-SIM-03"]

def simulate_device():
    print(f"Starting IoT Device Simulator targeting {API_URL}")
    print("Press Ctrl+C to stop.")
    
    while True:
        for v_id in VEHICLE_IDS:
            # Generate random data
            lat = 17.3850 + random.uniform(-0.05, 0.05)
            lng = 78.4867 + random.uniform(-0.05, 0.05)
            speed = random.uniform(30, 70)
            hazard = random.random() < 0.03 # 3% hazard chance
            
            payload = {
                "vehicle_id": v_id,
                "speed": round(speed, 2),
                "location": f"{lat},{lng}",
                "hazard": hazard
            }
            
            try:
                response = requests.post(API_URL, json=payload, timeout=5)
                if response.status_code == 201:
                    data = response.json()
                    print(f"[SUCCESS] {v_id} -> Lat:{lat:.4f}, Lng:{lng:.4f} | Decision: {data['decision']} | Reward: {data['reward']}")
                else:
                    print(f"[FAILED] {v_id} -> Status: {response.status_code} | {response.text}")
            except Exception as e:
                print(f"[ERROR] Could not connect to API: {e}")
            
            time.sleep(1)
            
        time.sleep(random.uniform(2, 5))

if __name__ == "__main__":
    simulate_device()
