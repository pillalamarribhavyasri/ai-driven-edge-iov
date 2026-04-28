import time
import random
import uuid
import threading
from django.core.management.base import BaseCommand
from django.utils import timezone
from vehicles.models import VehicleData
from task_offloading.models import DDQNLog
from edge_computing.ddqn_engine import run_ddqn_decision

# Hyderabad bounds
LAT_MIN, LAT_MAX = 17.30, 17.50
LNG_MIN, LNG_MAX = 78.30, 78.60

def run_simulation_loop(stop_event=None):
    """Core simulation loop, can be run in a thread or management command."""
    vehicles = [f"VH-{uuid.uuid4().hex[:5].upper()}" for _ in range(5)]
    
    while stop_event is None or not stop_event.is_set():
        for v_id in vehicles:
            lat = random.uniform(LAT_MIN, LAT_MAX)
            lng = random.uniform(LNG_MIN, LNG_MAX)
            speed = random.uniform(20.0, 80.0)
            hazard = random.random() < 0.05  # 5% chance of hazard

            # 1. Create Vehicle Data
            v_data = VehicleData.objects.create(
                vehicle_id=v_id,
                latitude=lat,
                longitude=lng,
                speed=speed,
                hazard_detected=hazard
            )

            # 2. Simulate DDQN Task & Reward (Populate Graph)
            priority = 'high' if hazard else 'normal'
            priority_weight = {'high': 0.75, 'normal': 0.50}.get(priority, 0.5)
            
            # Simple simulation of result
            latency = random.uniform(10, 50) if not hazard else random.uniform(5, 20)
            reward = (100.0 / (latency + 1.0)) * priority_weight

            DDQNLog.objects.create(
                task_id=f"SIM-{v_id}-{uuid.uuid4().hex[:4]}",
                decision='EDGE' if random.random() > 0.3 else 'CLOUD',
                latency=latency,
                reward=reward
            )
            
        time.sleep(random.uniform(2, 4))


class Command(BaseCommand):
    help = 'Simulate live IoT data generation for multiple vehicles'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting IoV Data Simulation...'))
        try:
            run_simulation_loop()
        except KeyboardInterrupt:
            self.stdout.write(self.style.SUCCESS('Simulation stopped.'))
