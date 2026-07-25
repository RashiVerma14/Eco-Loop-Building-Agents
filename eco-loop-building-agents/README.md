# Eco-Loop Building Agents

Eco-Loop is a runnable physical-AI proof of concept for closed-loop building operation. It runs a baseline and an autonomous controller against a thermal building model, records live sensor telemetry, protects thermal comfort and indoor-air-quality boundaries, exports results, and renders a dashboard.

## Quick start

Requires Python 3.10 or later and no third-party packages.

```powershell
py -3 main.py demo --steps 288
```

Open `artifacts/dashboard.html` in a browser after the run. The command writes the baseline and controlled metrics, a runtime-generated model file, an execution log, and a dashboard. Use `python main.py serve` to host the dashboard on `http://localhost:8000`.

## Commands

```powershell
py -3 main.py demo --steps 288
py -3 main.py demo --steps 288 --llm-endpoint http://localhost:11434/v1/chat/completions --llm-model llama3.1
py -3 main.py mcp
py -3 main.py serve
```

`demo` uses the deterministic local safety agent by default so it is fully runnable offline. With an OpenAI-compatible endpoint, it asks a local open-source model for a control recommendation, validates the returned action, and falls back safely when an endpoint or response fails. The `mcp` command exposes a line-delimited JSON tool server for telemetry, planning, action injection, and error inspection.

## EnergyPlus connection

`models/base_building.idf` defines the baseline EnergyPlus building model, including scheduled thermostat setpoints. Each demo run writes `artifacts/controlled_building.idf`, a modified runtime model with the agent's current setpoints. `src/energyplus_bridge.py` provides the EnergyPlus command integration point; set `ENERGYPLUS_EXE` to an EnergyPlus executable to run an IDF externally. The included live simulator mirrors the same control signals and is used automatically when EnergyPlus is unavailable, allowing the project to demonstrate end-to-end behavior on any machine.

## Deliverables

- `models/base_building.idf`: baseline building model
- `artifacts/controlled_building.idf`: runtime-generated controlled model
- `artifacts/results.json` and `artifacts/telemetry.csv`: quantitative evidence
- `artifacts/dashboard.html`: visual comparison
- `docs/system_architecture.md`: architecture, prompts, latency, and logs approach
- `docs/presentation.html`: ready-to-present slide deck

The dashboard reports total kWh reduction, cost reduction, carbon reduction, PMV comfort compliance, and IAQ compliance. All controls are constrained to an occupied cooling band of 22–25 °C, an occupied heating band of 20–23 °C, PMV of -0.5 to 0.5, and CO2 below 1000 ppm.
