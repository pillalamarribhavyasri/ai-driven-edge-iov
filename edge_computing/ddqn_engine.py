"""
DDQN (Double Deep Q-Network) Simulation Engine for IoV Task Offloading
Simulates intelligent decision-making for edge vs cloud processing.
"""
import random
import math
import numpy as np
from datetime import datetime


PRIORITY_WEIGHTS = {
    'critical': 1.0,
    'high': 0.75,
    'normal': 0.50,
    'low': 0.25,
}

EDGE_LOAD_THRESHOLD = 75.0   # percent
LATENCY_EDGE_BASE = 5.0       # ms
LATENCY_CLOUD_BASE = 50.0     # ms
ENERGY_EDGE_PER_MB = 0.5      # joules/MB
ENERGY_CLOUD_PER_MB = 2.0     # joules/MB


class DDQNAgent:
    """
    Simulated DDQN Agent.
    Uses a scoring-based approximation of Q-learning:
      Q(state, EDGE)  = weighted sum favoring speed & low load
      Q(state, CLOUD) = weighted sum favoring scalability
    Decision = argmax(Q-values)
    """

    def __init__(self):
        self.gamma = 0.95          # discount factor
        self.epsilon = 0.1         # exploration rate (low for inference)
        self.learning_rate = 0.001

    def _state_vector(self, task_priority, server_load, distance_km, network_latency_ms, task_size_mb):
        """Normalize state inputs to [0, 1]."""
        priority_score = PRIORITY_WEIGHTS.get(task_priority, 0.5)
        load_norm = min(server_load / 100.0, 1.0)
        dist_norm = min(distance_km / 50.0, 1.0)        # max 50km for edge
        lat_norm = min(network_latency_ms / 200.0, 1.0) # max 200ms
        size_norm = min(task_size_mb / 100.0, 1.0)      # max 100MB

        return np.array([priority_score, load_norm, dist_norm, lat_norm, size_norm])

    def compute_q_values(self, task_priority, server_load, distance_km, network_latency_ms, task_size_mb):
        """
        Compute Q-values for EDGE and CLOUD decisions.
        These simulate what a trained DDQN network would output.
        """
        state = self._state_vector(task_priority, server_load, distance_km, network_latency_ms, task_size_mb)
        priority_score, load_norm, dist_norm, lat_norm, size_norm = state

        # Q-value for EDGE processing:
        # Higher when: high priority, low load, short distance, low latency, small task
        q_edge = (
            0.40 * priority_score
            - 0.30 * load_norm
            - 0.15 * dist_norm
            - 0.10 * lat_norm
            - 0.05 * size_norm
        )
        # Add noise to simulate exploration
        q_edge += random.uniform(-0.02, 0.02)

        # Q-value for CLOUD processing:
        # Higher when: low priority, high load, large tasks
        q_cloud = (
            0.10 * priority_score
            + 0.20 * load_norm
            + 0.10 * dist_norm
            + 0.30 * (1 - lat_norm)   # better network → cloud is viable
            + 0.30 * size_norm         # large tasks → cloud
        )
        q_cloud += random.uniform(-0.02, 0.02)

        return round(float(q_edge), 4), round(float(q_cloud), 4)

    def decide(self, task_priority, server_load, distance_km, network_latency_ms, task_size_mb):
        """
        Main DDQN decision function.
        Returns: decision ('EDGE'/'CLOUD'), q_edge, q_cloud, latency, energy, reward
        """
        # Hard rules override (safety layer)
        if task_priority == 'critical' and server_load < EDGE_LOAD_THRESHOLD:
            decision = 'EDGE'
            q_edge, q_cloud = 0.90, 0.30
        elif server_load >= 95.0:
            decision = 'CLOUD'
            q_edge, q_cloud = 0.10, 0.80
        elif distance_km > 40.0:
            decision = 'CLOUD'
            q_edge, q_cloud = 0.20, 0.75
        else:
            q_edge, q_cloud = self.compute_q_values(
                task_priority, server_load, distance_km, network_latency_ms, task_size_mb
            )
            # Epsilon-greedy (mostly exploit)
            if random.random() < self.epsilon:
                decision = random.choice(['EDGE', 'CLOUD'])
            else:
                decision = 'EDGE' if q_edge >= q_cloud else 'CLOUD'

        # Calculate simulated results
        latency = self._simulate_latency(decision, distance_km, network_latency_ms, server_load)
        energy = self._simulate_energy(decision, task_size_mb)
        reward = self._compute_reward(decision, latency, energy, task_priority)

        return {
            'decision': decision,
            'q_value_edge': round(q_edge, 4),
            'q_value_cloud': round(q_cloud, 4),
            'latency_result': round(latency, 2),
            'energy_result': round(energy, 4),
            'reward': round(reward, 4),
        }

    def _simulate_latency(self, decision, distance_km, network_latency, server_load):
        if decision == 'EDGE':
            base = LATENCY_EDGE_BASE + (distance_km * 0.2) + (server_load * 0.05)
            return base + random.uniform(0, 5)
        else:
            base = LATENCY_CLOUD_BASE + network_latency + random.uniform(5, 20)
            return base

    def _simulate_energy(self, decision, task_size_mb):
        if decision == 'EDGE':
            return task_size_mb * ENERGY_EDGE_PER_MB + random.uniform(0, 0.5)
        else:
            return task_size_mb * ENERGY_CLOUD_PER_MB + random.uniform(0.5, 2.0)

    def _compute_reward(self, decision, latency, energy, priority):
        """Reward: negative cost function (lower latency + lower energy = higher reward)."""
        priority_multiplier = PRIORITY_WEIGHTS.get(priority, 0.5)
        latency_penalty = latency / 100.0
        energy_penalty = energy / 10.0
        reward = priority_multiplier - (0.6 * latency_penalty) - (0.4 * energy_penalty)
        return reward


# Singleton agent instance
_agent = DDQNAgent()


def run_ddqn_decision(task_priority, server_load, distance_km, network_latency_ms, task_size_mb=1.0):
    """Public API for DDQN decision-making."""
    return _agent.decide(task_priority, server_load, distance_km, network_latency_ms, task_size_mb)


def get_system_performance_stats():
    """Generate simulated real-time system performance stats."""
    return {
        'edge_avg_latency': round(random.uniform(8, 25), 2),
        'cloud_avg_latency': round(random.uniform(55, 120), 2),
        'edge_energy': round(random.uniform(0.5, 3.0), 3),
        'cloud_energy': round(random.uniform(2.0, 8.0), 3),
        'edge_tasks_percent': round(random.uniform(55, 80), 1),
        'cloud_tasks_percent': round(random.uniform(20, 45), 1),
        'ddqn_accuracy': round(random.uniform(87, 97), 1),
    }
