from __future__ import annotations

import os
import subprocess
from pathlib import Path


def run_energyplus(idf: Path, weather: Path, output: Path) -> dict:
    executable = os.environ.get("ENERGYPLUS_EXE", "")
    if not executable:
        return {"ran": False, "reason": "ENERGYPLUS_EXE is not configured"}
    output.mkdir(parents=True, exist_ok=True)
    process = subprocess.run([executable, "-w", str(weather), "-d", str(output), str(idf)], capture_output=True, text=True, timeout=600)
    return {"ran": process.returncode == 0, "returncode": process.returncode, "stdout": process.stdout[-2000:], "stderr": process.stderr[-2000:]}
