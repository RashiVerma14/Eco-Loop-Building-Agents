from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class BuildingState:
    zone_temp: float = 23.0
    co2: float = 620.0
    cumulative_kwh: float = 0.0
    peak_kw: float = 0.0


class BuildingSimulator:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.state = BuildingState()

    def conditions(self, step: int) -> dict:
        hour = (step % 288) / 12
        outdoor = 31 + 7 * math.sin((hour - 8) * math.pi / 12)
        occupied = 1 if 8 <= hour < 19 else 0
        occupancy = int(occupied * (18 + 42 * max(0, math.sin((hour - 7) * math.pi / 12))))
        carbon = 0.44 + 0.22 * (1 if 17 <= hour < 22 else 0) + 0.07 * max(0, math.sin((hour - 13) * math.pi / 12))
        tariff = 0.11 + 0.15 * (1 if 17 <= hour < 22 else 0)
        return {"hour": round(hour, 2), "outdoor_temp": outdoor, "occupancy": occupancy, "carbon_intensity": carbon, "tariff": tariff}

    def step(self, step: int, action: dict) -> dict:
        c = self.conditions(step)
        cooling = float(action["cooling_setpoint"])
        ventilation = float(action["ventilation"])
        internal_gain = c["occupancy"] * 0.009
        envelope_gain = (c["outdoor_temp"] - self.state.zone_temp) * 0.085
        cooling_effect = max(0, self.state.zone_temp - cooling) * (0.24 + ventilation * 0.04)
        self.state.zone_temp += envelope_gain + internal_gain - cooling_effect
        outdoor_co2 = 420
        co2_source = c["occupancy"] * 7.2
        co2_removal = ventilation * 38
        self.state.co2 = max(outdoor_co2, self.state.co2 + co2_source - co2_removal)
        hvac_kw = 1.2 + max(0, c["outdoor_temp"] - cooling) * 0.62 + ventilation * 0.38 + c["occupancy"] * 0.016
        if not c["occupancy"]:
            hvac_kw *= 0.55
        kwh = hvac_kw / 12
        self.state.cumulative_kwh += kwh
        self.state.peak_kw = max(self.state.peak_kw, hvac_kw)
        pmv = (self.state.zone_temp - 23.0) * 0.35 + (0.2 if c["occupancy"] and self.state.co2 > 900 else 0)
        return {**c, "zone_temp": round(self.state.zone_temp, 3), "co2": round(self.state.co2, 1), "pmv": round(pmv, 3), "hvac_kw": round(hvac_kw, 3), "kwh": round(kwh, 4), "cumulative_kwh": round(self.state.cumulative_kwh, 3), "peak_kw": round(self.state.peak_kw, 3)}
