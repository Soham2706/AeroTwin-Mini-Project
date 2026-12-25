"""Throttled snapshots of genuine controller-time vehicle states."""
import time
import numpy as np


class LiveStatePublisher:
    def __init__(self, callback, duration, min_interval=0.6, clock=time.monotonic, hover_speed=None):
        self.callback = callback
        self.duration = float(duration)
        self.min_interval = float(min_interval)
        self.clock = clock
        self.last_wall = float("-inf")
        self.hover_speed = hover_speed
        self.last_t = None
        self.last_load = 0.0
        self.energy = 0.0

    def publish(self, timestamp, state, reference, force=False):
        if self.hover_speed is not None and "rotor_speeds" in state:
            load = float(np.mean((np.abs(state["rotor_speeds"]) / self.hover_speed) ** 3))
            if np.isfinite(load):
                if self.last_t is not None and timestamp >= self.last_t:
                    self.energy += 0.5 * (self.last_load + load) * (timestamp - self.last_t)
                self.last_t = float(timestamp)
                self.last_load = load
        now = self.clock()
        if not force and now - self.last_wall < self.min_interval:
            return
        position = np.asarray(state["x"], dtype=float).copy()
        velocity = np.asarray(state["v"], dtype=float).copy()
        quaternion = np.asarray(state["q"], dtype=float).copy()
        target = np.asarray(reference["x"], dtype=float).copy()
        if not all(np.isfinite(a).all() for a in (position, velocity, quaternion, target)):
            return
        self.last_wall = now
        self.callback({
            "timestamp": float(timestamp),
            "planned_duration": self.duration,
            "position": position,
            "velocity": velocity,
            "quaternion": quaternion,
            "tracking_error": float(np.linalg.norm(position - target)),
            "estimated_battery": (
                float(np.clip(100 * (1 - self.energy / 420.0), 0, 100))
                if self.hover_speed is not None else None
            ),
        })
