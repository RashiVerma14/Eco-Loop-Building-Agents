from __future__ import annotations

import json
import sys
from pathlib import Path
from .controller import SafetyController
from .simulator import BuildingSimulator


def run_stdio(root: Path) -> None:
    simulator = BuildingSimulator("controlled")
    controller = SafetyController()
    for raw in sys.stdin:
        try:
            request = json.loads(raw)
            name = request.get("tool")
            if name == "get_telemetry":
                result = simulator.conditions(int(request.get("step", 0))) | {"zone_temp": simulator.state.zone_temp, "co2": simulator.state.co2}
            elif name == "plan_action":
                telemetry = request["telemetry"]
                result = {"action": controller.plan(telemetry)[0]}
            elif name == "inject_action":
                result = simulator.step(int(request["step"]), controller.validate(request["action"], simulator.conditions(int(request["step"]))))
            elif name == "get_runtime_errors":
                result = {"errors": []}
            else:
                raise ValueError("unknown tool")
            print(json.dumps({"ok": True, "result": result}), flush=True)
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}), flush=True)
