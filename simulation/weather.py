"""Deterministic weather-inspired wind, not precipitation or sensor physics."""
import numpy as np

WEATHER = {"clear":"Clear · steady wind", "gusty":"Gusty · variable wind", "rain":"Rain scenario · gust approximation"}
LIGHTING = {"day":"Daylight", "night":"Night (visual only)"}


class WeatherWind:
    def __init__(self, base_speed, weather):
        if weather not in WEATHER:
            raise ValueError("Unknown weather option")
        self.base_speed=float(base_speed)
        self.amplitude={"clear":0., "gusty":.7, "rain":.4}[weather]

    def update(self,t,position):
        return np.array([self.base_speed+self.amplitude*np.sin(2*np.pi*t/5),
                         .35*self.amplitude*np.sin(2*np.pi*t/7),0.])
