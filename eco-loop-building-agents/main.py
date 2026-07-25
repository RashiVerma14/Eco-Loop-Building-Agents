from __future__ import annotations

import argparse
import json
from pathlib import Path
from src.orchestrator import EcoLoop
from src.mcp_server import run_stdio


ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(prog="eco-loop")
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo")
    demo.add_argument("--steps", type=int, default=288)
    demo.add_argument("--llm-endpoint", default="")
    demo.add_argument("--llm-model", default="")
    sub.add_parser("mcp")
    sub.add_parser("serve")
    args = parser.parse_args()
    if args.command == "demo":
        result = EcoLoop(ROOT, args.llm_endpoint, args.llm_model).run(args.steps)
        print(json.dumps(result["summary"], indent=2))
    elif args.command == "mcp":
        run_stdio(ROOT)
    else:
        from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
        import os
        os.chdir(ROOT / "artifacts")
        print("Dashboard available at http://localhost:8000/dashboard.html")
        ThreadingHTTPServer(("", 8000), SimpleHTTPRequestHandler).serve_forever()


if __name__ == "__main__":
    main()
