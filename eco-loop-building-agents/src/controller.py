from __future__ import annotations

import json
import urllib.request


class SafetyController:
    def __init__(self, endpoint: str = "", model: str = "") -> None:
        self.endpoint = endpoint
        self.model = model

    def plan(self, telemetry: dict) -> tuple[dict, str, float]:
        action = {"cooling_setpoint": 23.0, "ventilation": 1.4, "reason": "comfort default"}
        if telemetry["occupancy"] == 0:
            action = {"cooling_setpoint": 26.0, "ventilation": 0.45, "reason": "unoccupied setback"}
        elif telemetry["co2"] > 850:
            action = {"cooling_setpoint": 23.0, "ventilation": 2.5, "reason": "IAQ correction"}
        elif telemetry["pmv"] > 0.45:
            action = {"cooling_setpoint": 22.0, "ventilation": 1.8, "reason": "comfort correction"}
        elif telemetry["tariff"] > 0.2 or telemetry["carbon_intensity"] > 0.6:
            action = {"cooling_setpoint": 24.5, "ventilation": 1.2, "reason": "peak and carbon response"}
        if self.endpoint and self.model:
            try:
                action = self._ask_llm(telemetry, action)
                return self.validate(action, telemetry), "local_llm", 0.0
            except Exception as exc:
                action["reason"] = f"fallback after model error: {type(exc).__name__}"
                return self.validate(action, telemetry), "safety_fallback", 0.0
        return self.validate(action, telemetry), "deterministic_safety_agent", 0.0

    def _ask_llm(self, telemetry: dict, proposed: dict) -> dict:
        prompt = "Return only JSON with cooling_setpoint, ventilation, reason. Maintain occupied zone 22-25C, CO2 below 1000, PMV -0.5 to 0.5. Telemetry: " + json.dumps(telemetry) + ". Safe proposal: " + json.dumps(proposed)
        body = json.dumps({"model": self.model, "messages": [{"role": "user", "content": prompt}], "temperature": 0}).encode()
        request = urllib.request.Request(self.endpoint, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=6) as response:
            payload = json.loads(response.read().decode())
        return json.loads(payload["choices"][0]["message"]["content"])

    def validate(self, action: dict, telemetry: dict) -> dict:
        occupied = telemetry["occupancy"] > 0
        low, high = (22.0, 25.0) if occupied else (25.0, 28.0)
        cooling = min(high, max(low, float(action.get("cooling_setpoint", 23))))
        ventilation = min(3.0, max(0.4, float(action.get("ventilation", 1.2))))
        if occupied and telemetry["co2"] > 850:
            ventilation = max(ventilation, 2.3)
        return {"cooling_setpoint": cooling, "ventilation": ventilation, "reason": str(action.get("reason", "validated action"))[:160]}
