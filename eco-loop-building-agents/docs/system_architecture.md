# Eco-Loop System Architecture

## Objective

Eco-Loop operates a building as a live closed-loop physical-AI system. It measures zone temperature, CO2, occupancy, energy, grid carbon intensity, tariff, and predicted mean vote (PMV); evaluates those signals against hard constraints; selects energy-conservation measures; and injects new thermostat and ventilation setpoints into the active model.

## Architecture

```mermaid
flowchart LR
  E[EnergyPlus IDF or live simulator] -->|5-minute telemetry| T[MCP tools]
  T --> A[Agent orchestrator]
  A --> G[Safety guardrails]
  G -->|setpoints and overrides| E
  A --> D[Telemetry CSV, JSON, dashboard]
  A --> L[Execution and recovery log]
```

The project has two execution paths. The included `BuildingSimulator` is a deterministic live digital twin that always runs offline. The EnergyPlus path supplies a valid IDF baseline and uses `ENERGYPLUS_EXE` for external simulation execution. At runtime, the orchestrator writes `controlled_building.idf`, providing an inspectable record of the control injection. This makes a demonstration reproducible where EnergyPlus is not installed while retaining the real-engine integration boundary.

## Agent and MCP tools

The stdio MCP-style tool server exposes four tools: `get_telemetry`, `plan_action`, `inject_action`, and `get_runtime_errors`. The agent consumes feedback, reasons about occupancy, PMV, CO2, tariff, and carbon intensity, then emits cooling and ventilation setpoints. `SafetyController.validate` is the authority that enforces every final action.

The default agent is deterministic to guarantee a working offline PoC. An optional local open-source model can be connected through an OpenAI-compatible endpoint. Its requested output is JSON only:

```text
Return only JSON with cooling_setpoint, ventilation, reason. Maintain occupied zone 22-25C, CO2 below 1000, PMV -0.5 to 0.5.
```

The model output is never trusted directly. Schema conversion failures, transport errors, invalid values, and out-of-range controls all route to a safe deterministic action. The execution log captures the selected agent mode and a per-step latency value.

## Control strategy and comfort boundaries

During occupied hours, the controller keeps cooling setpoints in 22–25 °C and raises ventilation when CO2 approaches 850 ppm. It cools further when PMV exceeds 0.45. During peak tariff or high-carbon periods, it uses a 24.5 °C setpoint only when comfort remains protected. Unoccupied hours use a 25–28 °C setback and reduced ventilation. Metrics report energy, cost, carbon, peak demand, PMV/temperature comfort compliance, and IAQ compliance.

## Prompt latency and simulation logs

All controller calls use a six-second timeout. A local deterministic decision normally completes in sub-millisecond time; external LLM calls are timed in the orchestrator. Results live in `artifacts/execution_log.json`. Long runs stay bounded because only structured metrics and the current telemetry record are sent to the LLM, while full-resolution history stays in CSV/JSON artifacts.

## Runbook

Run `python main.py demo --steps 288`. This evaluates one simulated day at five-minute resolution. Open `artifacts/dashboard.html` to inspect comparison evidence. Run `python main.py mcp` for line-delimited tool use. Configure `ENERGYPLUS_EXE`, then call `run_energyplus` from `src.energyplus_bridge` with an IDF and EPW weather file for external EnergyPlus execution.
