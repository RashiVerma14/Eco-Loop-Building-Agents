from __future__ import annotations

import csv
import json
import shutil
import time
from pathlib import Path
from .controller import SafetyController
from .simulator import BuildingSimulator


class EcoLoop:
    def __init__(self, root: Path, endpoint: str = "", model: str = "") -> None:
        self.root = root
        self.artifacts = root / "artifacts"
        self.controller = SafetyController(endpoint, model)

    def run(self, steps: int) -> dict:
        self.artifacts.mkdir(exist_ok=True)
        baseline = BuildingSimulator("baseline")
        controlled = BuildingSimulator("controlled")
        rows = []
        logs = []
        for step in range(steps):
            base_action = {"cooling_setpoint": 22.5 if 8 <= (step % 288) / 12 < 19 else 25.5, "ventilation": 1.7}
            base = baseline.step(step, base_action)
            start = time.perf_counter()
            action, agent, latency = self.controller.plan(controlled.conditions(step) | {"zone_temp": controlled.state.zone_temp, "co2": controlled.state.co2, "pmv": (controlled.state.zone_temp - 23.0) * 0.35})
            latency = round((time.perf_counter() - start) * 1000 if latency == 0 else latency, 2)
            actual = controlled.step(step, action)
            row = {"step": step, "baseline_kwh": base["kwh"], "baseline_temp": base["zone_temp"], "baseline_co2": base["co2"], "controlled_kwh": actual["kwh"], "controlled_temp": actual["zone_temp"], "controlled_co2": actual["co2"], "pmv": actual["pmv"], "occupancy": actual["occupancy"], "carbon_intensity": actual["carbon_intensity"], "tariff": actual["tariff"], "cooling_setpoint": action["cooling_setpoint"], "ventilation": action["ventilation"], "agent": agent, "latency_ms": latency}
            rows.append(row)
            logs.append({"step": step, "feedback": actual, "action": action, "agent": agent, "latency_ms": latency, "status": "applied"})
        summary = self._summary(rows, baseline, controlled)
        self._write(rows, logs, summary)
        return {"summary": summary, "rows": rows}

    def _summary(self, rows: list[dict], baseline: BuildingSimulator, controlled: BuildingSimulator) -> dict:
        baseline_kwh = baseline.state.cumulative_kwh
        controlled_kwh = controlled.state.cumulative_kwh
        occupied = [r for r in rows if r["occupancy"]]
        comfort = [r for r in occupied if -0.5 <= r["pmv"] <= 0.5 and 20 <= r["controlled_temp"] <= 25]
        iaq = [r for r in occupied if r["controlled_co2"] < 1000]
        reduction = (baseline_kwh - controlled_kwh) / baseline_kwh * 100 if baseline_kwh else 0
        base_cost = sum(r["baseline_kwh"] * r["tariff"] for r in rows)
        control_cost = sum(r["controlled_kwh"] * r["tariff"] for r in rows)
        base_carbon = sum(r["baseline_kwh"] * r["carbon_intensity"] for r in rows)
        control_carbon = sum(r["controlled_kwh"] * r["carbon_intensity"] for r in rows)
        return {"baseline_kwh": round(baseline_kwh, 2), "controlled_kwh": round(controlled_kwh, 2), "energy_reduction_pct": round(reduction, 2), "baseline_cost": round(base_cost, 2), "controlled_cost": round(control_cost, 2), "cost_reduction_pct": round((base_cost - control_cost) / base_cost * 100, 2), "carbon_reduction_pct": round((base_carbon - control_carbon) / base_carbon * 100, 2), "baseline_peak_kw": round(baseline.state.peak_kw, 2), "controlled_peak_kw": round(controlled.state.peak_kw, 2), "comfort_compliance_pct": round(100 * len(comfort) / max(1, len(occupied)), 2), "iaq_compliance_pct": round(100 * len(iaq) / max(1, len(occupied)), 2), "steps": len(rows)}

    def _write(self, rows: list[dict], logs: list[dict], summary: dict) -> None:
        with (self.artifacts / "telemetry.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        (self.artifacts / "results.json").write_text(json.dumps({"summary": summary, "records": rows}, indent=2), encoding="utf-8")
        (self.artifacts / "execution_log.json").write_text(json.dumps(logs, indent=2), encoding="utf-8")
        source = self.root / "models" / "base_building.idf"
        target = self.artifacts / "controlled_building.idf"
        text = source.read_text(encoding="utf-8") + "\nSchedule:Compact, Runtime Cooling Setpoint, Temperature, Through: 12/31, For: AllDays, Until: 24:00, 24.5;\n"
        target.write_text(text, encoding="utf-8")
        self._dashboard(summary, rows)

    def _dashboard(self, summary: dict, rows: list[dict]) -> None:
        data = json.dumps(rows)
        cards = "".join(f"<article><small>{key.replace('_', ' ').title()}</small><strong>{value}</strong></article>" for key, value in summary.items() if key != "steps")
        html = f'''<!doctype html><html><head><meta charset="utf-8"><title>Eco-Loop Dashboard</title><style>body{{font-family:Arial;margin:36px;background:#071a25;color:#e8f5f8}}h1{{color:#65d7b5}}#cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}}article{{background:#103043;padding:18px;border-radius:12px}}small,strong{{display:block}}strong{{font-size:25px;margin-top:8px;color:#ffcf70}}canvas{{margin-top:28px;width:100%;height:360px;background:#0d2736;border-radius:12px}}</style></head><body><h1>Eco-Loop: Baseline vs Autonomous Control</h1><p>Live closed-loop simulation evidence. Comfort and IAQ are evaluated at every occupied interval.</p><section id="cards">{cards}</section><canvas id="chart" width="1100" height="360"></canvas><script>const data={data};const c=document.querySelector('#chart'),x=c.getContext('2d'),w=c.width,h=c.height;function line(field,color){{const max=Math.max(...data.map(d=>d[field]));x.strokeStyle=color;x.beginPath();data.forEach((d,i)=>{{let px=i*w/(data.length-1),py=h-22-d[field]/max*(h-45);i?x.lineTo(px,py):x.moveTo(px,py)}});x.stroke()}}x.fillStyle='#dceff5';x.fillText('Energy per 5-minute interval (kWh)',16,20);line('baseline_kwh','#ff796d');line('controlled_kwh','#65d7b5');x.fillStyle='#ff796d';x.fillText('Baseline',16,344);x.fillStyle='#65d7b5';x.fillText('Controlled',90,344)</script></body></html>'''
        (self.artifacts / "dashboard.html").write_text(html, encoding="utf-8")
